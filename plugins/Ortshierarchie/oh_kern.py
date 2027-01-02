#
# Copyright (C) 2026  Stefan Fleischmann
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the Free Software
# Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.
#
# Developed with the help of Claude (Anthropic).
#
"""Fachlogik ohne Oberfläche: GOV lesen, abgleichen, planen, prüfen."""

import datetime
import math
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from xml.sax.saxutils import escape

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.datehandler import displayer as date_displayer
from gramps.gen.db import DbTxn
from gramps.gen.display.name import displayer as name_displayer
from gramps.gen.lib import (
    Date, Note, NoteType, Place, PlaceName, PlaceRef, PlaceType, Url, UrlType,
)  # fmt: skip
from gramps.gen.merge.mergeplacequery import MergePlaceQuery
from gramps.gen.utils.location import get_location_list
from gramps.gen.utils.place import conv_lat_lon

import oh_namen as namen
import oh_sprachen as sprachen
from oh_typen import TYPEN

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

GOV = "https://gov.genealogy.net/"
DIENST = GOV + "services/ComplexService"
WS = "{http://gov.genealogy.net/data}"
SOAP = "{http://schemas.xmlsoap.org/soap/envelope/}"
NS = "{http://gov.genealogy.net/ontology.owl#}"
RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
RDFS = "{http://www.w3.org/2000/01/rdf-schema#}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
AGENT = "Gramps-Ortshierarchie/1.10 (Zusatzmodul; https://gramps-project.org)"

POLITISCH = "politisch"
KIRCHLICH = "kirchlich"

JAHR = 366  # so viele Tage gelten noch als unscharfe Jahresgrenze


class GovFehler(Exception):
    """GOV-Daten konnten nicht geladen oder gelesen werden."""


# ---------------------------------------------------------------- Zeiträume
# Ein Zeitraum ist (von, bis) als Tageszahl, beide einschließlich.
# None bedeutet offen.
SDN_NULL = Date(1, 1, 1).sortval - datetime.date(1, 1, 1).toordinal()


def gov_tag(text, ende):
    """'1866', '1866-05' oder '1866-05-03' -> Tageszahl."""
    treffer = re.match(r"\s*(\d{3,4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?", text or "")
    if not treffer:
        return None
    jahr, monat, tag = (int(t) if t else 0 for t in treffer.groups())
    try:
        if tag:
            return datetime.date(jahr, monat, tag).toordinal()
        if monat:
            if not ende:
                return datetime.date(jahr, monat, 1).toordinal()
            if monat == 12:
                return datetime.date(jahr, 12, 31).toordinal()
            return datetime.date(jahr, monat + 1, 1).toordinal() - 1
        return datetime.date(jahr, 12 if ende else 1, 31 if ende else 1).toordinal()
    except ValueError:
        return None


def _wert(tag, ende):
    """Tageszahl -> Gramps-Datumswert, als reines Jahr wo das genau ist."""
    dat = datetime.date.fromordinal(tag)
    if (dat.month, dat.day) == ((12, 31) if ende else (1, 1)):
        return (0, 0, dat.year, False)
    return (dat.day, dat.month, dat.year, False)


def als_datum(von, bis):
    """
    Zeitraum -> Gramps-Datum.

    Gramps vergleicht bei offenen Zeiträumen streng (größer/kleiner). Damit
    das Grenzjahr selbst dazugehört, wird "ab 1945" als "nach 31.12.1944"
    und "bis 1866" als "vor 1867" geschrieben.
    """
    datum = Date()
    if von is None and bis is None:
        return datum
    if von is not None and bis is not None:
        datum.set(
            Date.QUAL_NONE,
            Date.MOD_SPAN,
            Date.CAL_GREGORIAN,
            _wert(von, False) + _wert(bis, True),
        )
    elif von is not None:
        dat = datetime.date.fromordinal(von - 1)
        datum.set(
            Date.QUAL_NONE,
            Date.MOD_AFTER,
            Date.CAL_GREGORIAN,
            (dat.day, dat.month, dat.year, False),
        )
    else:
        datum.set(
            Date.QUAL_NONE,
            Date.MOD_BEFORE,
            Date.CAL_GREGORIAN,
            _wert(bis + 1, False),
        )
    return datum


def wirksam(datum):
    """
    Zeitraum, in dem Gramps diesen Eintrag tatsächlich verwendet
    (entspricht Date.match_exact). False: der Eintrag greift nie.
    """
    if datum.is_empty():
        return (None, None)
    if datum.get_modifier() == Date.MOD_TEXTONLY:
        return False
    sort = datum.sortval - SDN_NULL
    mod = datum.get_modifier()
    if mod == Date.MOD_NONE:
        return (sort, sort)
    if mod in (Date.MOD_BEFORE, Date.MOD_TO):
        return (None, sort - 1)
    if mod in (Date.MOD_AFTER, Date.MOD_FROM):
        return (sort + 1, None)
    if datum.is_compound():
        start, stop = datum.get_start_stop_range()
        return (Date(*start).sortval - SDN_NULL, Date(*stop).sortval - SDN_NULL)
    return False


def gemeint(datum):
    """Zeitraum, den der Benutzer mit 'von X' bzw. 'bis X' gemeint hat."""
    if (
        datum.get_modifier() in (Date.MOD_FROM, Date.MOD_TO)
        and datum.get_calendar() == Date.CAL_GREGORIAN
        and datum.get_year()
    ):
        ende = datum.get_modifier() == Date.MOD_TO
        text = "%04d" % datum.get_year()
        if datum.get_month():
            text += "-%02d" % datum.get_month()
            if datum.get_day():
                text += "-%02d" % datum.get_day()
        tag = gov_tag(text, ende)
        if tag is not None:
            return (None, tag) if ende else (tag, None)
    return wirksam(datum)


def ueberlappung(eins, zwei):
    """Gemeinsame Tage zweier Zeiträume (inf bei offenen Zeiträumen)."""
    von = max(-math.inf if z[0] is None else z[0] for z in (eins, zwei))
    bis = min(math.inf if z[1] is None else z[1] for z in (eins, zwei))
    return max(0, bis - von + 1)


def schnitt(eins, zwei):
    """Gemeinsamer Zeitraum (von, bis) oder None"""
    start = [z[0] for z in (eins, zwei) if z[0] is not None]
    ende = [z[1] for z in (eins, zwei) if z[1] is not None]
    von, bis = max(start) if start else None, min(ende) if ende else None
    return None if None not in (von, bis) and von > bis else (von, bis)


def umfasst(gross, klein):
    """Liegt der zweite Zeitraum ganz im ersten?"""
    if gross is False:
        return False
    return (gross[0] is None or (klein[0] is not None and gross[0] <= klein[0])) and (
        gross[1] is None or (klein[1] is not None and klein[1] <= gross[1])
    )


def namenszeit(place):
    """
    Zeiträume, in denen der Ort laut seinen datierten Namen bestand, zusammengefasst:
    „Kgr. Preußen“ 1701–1918 und „Freistaat Preußen“ 1918–1933 ergeben 1701–1933.
    """
    zeiten = [
        wirksam(n.get_date_object())
        for n in place.get_all_names()
        if n.get_value() and not n.get_date_object().is_empty()
    ]
    ergebnis = []
    for von, bis in sorted(
        (z for z in zeiten if z), key=lambda z: -math.inf if z[0] is None else z[0]
    ):
        # eine Lücke bis zu einem Jahr kommt nur vom Runden der Grenzjahre
        if ergebnis and (
            ergebnis[-1][1] is None or von is None or von <= ergebnis[-1][1] + JAHR + 1
        ):
            letzte = ergebnis[-1]
            letzte[1] = None if None in (letzte[1], bis) else max(letzte[1], bis)
        else:
            ergebnis.append([von, bis])
    return [tuple(z) for z in ergebnis]


def huelle(eins, zwei):
    """Kleinster Zeitraum, der beide umfasst"""
    von = None if None in (eins[0], zwei[0]) else min(eins[0], zwei[0])
    bis = None if None in (eins[1], zwei[1]) else max(eins[1], zwei[1])
    return von, bis


def erweitert(eigen, quelle):
    """Eigener Zeitraum, um die Angabe der Quelle verlängert; Offenes dort sagt nichts."""
    von = eigen[0] if None in (eigen[0], quelle[0]) else min(eigen[0], quelle[0])
    bis = eigen[1] if None in (eigen[1], quelle[1]) else max(eigen[1], quelle[1])
    return von, bis


def zeit_text(datum):
    return date_displayer.display(datum) if not datum.is_empty() else _("undated")


def kurz_datum(datum):
    """Zeitraum knapp fürs Diagramm: 1850–1942, ab 1945, bis 1866."""

    def text(jahr, monat, tag, ende):
        if not monat:
            return str(jahr)
        if not tag:
            return "%d/%d" % (monat, jahr)
        if (tag, monat) == ((31, 12) if ende else (1, 1)):
            return str(jahr)
        return "%d.%d.%d" % (tag, monat, jahr)

    def aus_tag(nummer, ende):
        wert = datetime.date.fromordinal(nummer)
        return text(wert.year, wert.month, wert.day, ende)

    if datum.is_empty():
        return _("undated")
    art = datum.get_modifier()
    if (
        datum.get_quality() != Date.QUAL_NONE
        or datum.get_calendar() != Date.CAL_GREGORIAN
        or datum.get_new_year()
        or not datum.get_year()
    ):
        return zeit_text(datum)
    try:
        if art == Date.MOD_BEFORE:
            return _("until ") + aus_tag(wirksam(datum)[1], True)
        if art == Date.MOD_AFTER and datum.get_day():
            return _("from ") + aus_tag(wirksam(datum)[0], False)
        jahr, monat, tag = datum.get_ymd()
        if art == Date.MOD_FROM:
            return _("from ") + text(jahr, monat, tag, False)
        if art == Date.MOD_TO:
            return _("until ") + text(jahr, monat, tag, True)
        if datum.is_compound() and datum.get_stop_date()[2]:
            tag2, monat2, jahr2 = datum.get_stop_date()[:3]
            von, bis = text(jahr, monat, tag, False), text(jahr2, monat2, tag2, True)
            return von if von == bis else "%s–%s" % (von, bis)
    except (ValueError, OverflowError, TypeError):
        pass  # Zeiten außerhalb des Kalenders zeigt Gramps selbst an
    return zeit_text(datum)


# ---------------------------------------------------------------- GOV-Daten
class NichtErreichbar(GovFehler):
    """Keine Verbindung zum Server, im Unterschied zu einer Fehlermeldung von ihm"""


class GovObjekt:
    def __init__(self, gov_id):
        self.id = gov_id
        self.namen = []  # (Name, Sprache, von, bis)
        self.typen = []  # (Nummer, von, bis)
        self.eltern = []  # (GOV-Kennung, von, bis)
        self.lat = self.lon = ""
        self.plz = ""
        self.suchnamen = []  # Kurzformen, nur zum Abgleich
        self.quellen = {}  # Eintrag aus eltern -> [Kennung der Quelle]
        self.stichjahre = set()  # Einträge aus eltern, die nur für ein Jahr belegt sind
        self.webseiten = []

    def hauptname(self):
        """Neuester deutscher Name, sonst neuester Name; angehakte Sprachen gehen vor."""
        if not self.namen:
            return (self.id, "", None, None)
        return max(
            self.namen,
            key=lambda n: (
                sprachen.erlaubt(n[1]),
                n[1] in ("deu", "ger"),
                math.inf if n[3] is None else n[3],
                -math.inf if n[2] is None else n[2],
            ),
        )

    def name_am(self, tag):
        # Gibt es deutsche Namen, zählen nur sie: Fremdsprachige sind im GOV oft
        # undatiert und würden sonst für alte Zeiten gewinnen.
        moeglich = sprachen.erlaubte(self.namen) or self.namen
        deutsch = [n for n in moeglich if n[1] in ("deu", "ger")]
        gueltig = [
            n
            for n in deutsch or moeglich
            if (n[2] is None or n[2] <= tag) and (n[3] is None or n[3] >= tag)
        ]
        return gueltig[0][0] if gueltig else self.hauptname()[0]

    def typ_nr(self):
        if not self.typen:
            return None
        return max(
            self.typen,
            key=lambda t: (
                math.inf if t[2] is None else t[2],
                -math.inf if t[1] is None else t[1],
            ),
        )[0]


def _kind_text(element, name):
    kind = element.find(name)
    return kind.text.strip() if kind is not None and kind.text else ""


def _spanne(element):
    return (
        gov_tag(_kind_text(element, NS + "timeBegin"), False),
        gov_tag(_kind_text(element, NS + "timeEnd"), True),
    )


def _kennung(adresse):
    """GOV-Kennung aus einer Adresse holen."""
    rest = adresse.split("genealogy.net/", 1)[-1]
    rest = re.sub(r"^(item/show|semanticWeb/about)/", "", rest)
    return urllib.parse.unquote(re.split(r"[/?#]", rest)[0])


def _baum(daten):
    try:
        wurzel = ET.fromstring(daten)
    except ET.ParseError:
        wurzel = None
    if wurzel is None or wurzel.tag != RDF + "RDF":
        raise GovFehler(
            _(
                "The answer contains no GOV data. The access protection of the GOV server "
                "has probably rejected the query."
            )
        )
    return wurzel


def _jahre(element):
    """Zeitraum einer Angabe aus dem GOV-Webdienst."""
    jahr = element.get("year")
    if jahr:
        return gov_tag("%04d" % int(jahr), False), gov_tag("%04d" % int(jahr), True)
    grenzen = []
    for ende, attribut in ((False, "begin-year"), (True, "end-year")):
        tag = None
        if element.get(attribut):
            tag = gov_tag("%04d" % int(element.get(attribut)), ende)
        zeit = element.find("%stimespan/%s%s" % (WS, WS, "end" if ende else "begin"))
        if zeit is not None:
            # julianische Tageszahl; Genauigkeit 0 = Jahr, 1 = Monat, 2 = Tag
            try:
                dat = datetime.date.fromordinal(int(zeit.get("jd")) - 1721425)
            except (ValueError, OverflowError):
                dat = None
            if dat:
                text = dat.isoformat()[: {"0": 4, "1": 7}.get(zeit.get("precision"), 10)]
                tag = gov_tag(text, ende)
        grenzen.append(tag)
    return tuple(grenzen)


WEBADRESSE = re.compile(r"https?://\S+$", re.I)


class Beleg:
    """Eine Quelle, auf die sich das GOV beruft."""

    def __init__(self, titel, adressen=()):
        self.titel = titel
        self.adressen = list(adressen)


def lies_beleg(daten):
    antwort = _antwort(daten)
    element = antwort.find(".//out") if antwort is not None else None
    if element is None:
        raise GovFehler(_("The source reference cannot be read."))
    teile = {"title": [], "subtitle": [], "author": [], "url": []}
    for kind in element:
        name, wert = kind.tag.replace(WS, ""), (kind.get("value") or "").strip()
        if name in teile and wert:
            teile[name].append(" ".join(wert.split()))
    titel = ". ".join(teile["author"][:1] + teile["title"][:1] + teile["subtitle"][:1])
    if not titel:
        raise GovFehler(_("The source reference has no title."))
    return Beleg(titel, [a for a in teile["url"] if WEBADRESSE.match(a)])


def _objekt_aus_dienst(element):
    obj = GovObjekt(element.get("id"))
    for kind in element:
        wert = kind.get("value") or ""
        if kind.tag == WS + "name" and wert:
            obj.namen.append((wert, kind.get("lang") or "") + _jahre(kind))
        elif kind.tag == WS + "type" and wert:
            obj.typen.append((wert,) + _jahre(kind))
        elif kind.tag in (WS + "part-of", WS + "located-in") and kind.get("ref"):
            eintrag = (kind.get("ref"),) + _jahre(kind)
            obj.eltern.append(eintrag)
            if kind.get("year"):
                obj.stichjahre.add(eintrag)
            quellen = [q.get("ref") for q in kind.findall(WS + "source") if q.get("ref")]
            if quellen:
                obj.quellen.setdefault(eintrag, []).extend(quellen)
        elif kind.tag == WS + "url" and WEBADRESSE.match(wert):
            obj.webseiten.append(wert)
        elif kind.tag == WS + "position":
            obj.lat, obj.lon = kind.get("lat") or "", kind.get("lon") or ""
        elif kind.tag == WS + "postal-code" and re.fullmatch(r"\d{5}", wert):
            obj.plz = wert
    return obj


def _antwort(daten):
    """Antwort des GOV-Webdienstes; None, wenn es keine ist."""
    try:
        wurzel = ET.fromstring(daten)
    except ET.ParseError:
        return None
    if wurzel.tag != SOAP + "Envelope":
        return None
    if wurzel.find(".//" + SOAP + "Fault") is not None:
        if b"NoSuchObject" in daten:
            raise GovFehler(_("There is no object with this ID in GOV."))
        raise GovFehler(_("The GOV web service reports an error."))
    return wurzel


def lies_objekt(daten, gov_id=None):
    """Daten eines GOV-Objekts lesen (Webdienst oder gespeicherte RDF-Datei)."""
    antwort = _antwort(daten)
    if antwort is not None:
        element = antwort.find(".//out")
        if element is None or not element.get("id"):
            raise GovFehler(_("There is no object with this ID in GOV."))
        return _objekt_aus_dienst(element)
    wurzel = _baum(daten)
    top = wurzel.find(NS + "GovObject")
    if top is None:
        raise GovFehler(_("There is no object with this ID in GOV."))
    obj = GovObjekt(_kennung(top.get(RDF + "about", "")) or gov_id)
    for halter in top:
        if halter.tag == NS + "hasName":
            for eintrag in halter.findall(NS + "PropertyName"):
                wert = _kind_text(eintrag, NS + "value")
                if wert:
                    sprache = _kind_text(eintrag, NS + "language")
                    obj.namen.append((wert, sprache) + _spanne(eintrag))
        elif halter.tag == NS + "hasType":
            for eintrag in halter.findall(NS + "PropertyType"):
                typ = eintrag.find(NS + "type")
                if typ is not None:
                    nummer = typ.get(RDF + "resource", "").split("#")[-1]
                    obj.typen.append((nummer,) + _spanne(eintrag))
        elif halter.tag in (NS + "isPartOf", NS + "isLocatedIn"):
            for eintrag in halter.findall(NS + "Relation"):
                ref = eintrag.find(NS + "ref")
                if ref is not None and ref.get(RDF + "resource"):
                    ziel = _kennung(ref.get(RDF + "resource"))
                    obj.eltern.append((ziel,) + _spanne(eintrag))
        elif halter.tag == NS + "position":
            for wert in halter.iter():
                feld = wert.tag.split("}")[-1]
                if feld == "lat" and wert.text:
                    obj.lat = wert.text.strip()
                elif feld in ("lon", "long") and wert.text:
                    obj.lon = wert.text.strip()
    return obj


def lies_typen(daten):
    """types.owl -> {Nummer: (deutscher Name, {Gruppennummern})}"""
    typen = {}
    for element in _baum(daten).iter():
        nummer = element.get(RDF + "about", "").split("#")[-1]
        if not nummer.isdigit():
            continue
        gruppen = set(re.findall(r"group_(\d+)$", element.tag))
        for typ in element.findall(RDF + "type"):
            gruppen |= set(re.findall(r"group_(\d+)$", typ.get(RDF + "resource", "")))
        namen = {
            label.get(XML_LANG, ""): (label.text or "").strip()
            for label in element.findall(RDFS + "label")
        }
        name = namen.get("de") or namen.get("en") or next(iter(namen.values()), "")
        alt = typen.get(nummer, ("", set()))
        typen[nummer] = (alt[0] or name, alt[1] | {int(g) for g in gruppen})
    if not typen:
        raise GovFehler(_("The list of GOV place types is empty."))
    if not any(gruppen for _name, gruppen in typen.values()):
        raise GovFehler(_("The list of GOV place types has an unknown format."))
    return typen


ABGESCHALTET = {}  # {Rechnername: Name} aus den Einstellungen, siehe oh_webseiten


def netz_holen(adresse, server, daten=None):
    name = ABGESCHALTET.get(urllib.parse.urlsplit(adresse).hostname)
    if name:
        raise GovFehler(
            _("%s is switched off in the settings (“Websites” tab).") % name
        )
    kopf = {"User-Agent": AGENT}
    if daten is not None:
        kopf.update({"Content-Type": "text/xml; charset=utf-8", "SOAPAction": '""'})
    anfrage = urllib.request.Request(adresse, data=daten, headers=kopf)
    try:
        with urllib.request.urlopen(
            anfrage, timeout=30, context=ssl.create_default_context()
        ) as antwort:
            return antwort.read()
    except urllib.error.HTTPError as err:
        if daten is not None and err.code == 500:
            return err.read()  # Fehlermeldung des Webdienstes, wird ausgewertet
        raise GovFehler(_("The %s answers with error %s.") % (server, err.code))
    except (OSError, ValueError) as err:
        raise NichtErreichbar(_("The %s cannot be reached: %s") % (server, err))


class GovQuelle:
    """Lädt GOV-Daten und merkt sie sich im Zwischenspeicher."""

    def __init__(self, ordner, holen=None, tage=90):
        self.ordner = ordner
        self.tage = tage
        self._holen = holen or self._aus_dem_netz
        self._typen = None
        self._objekte = {}
        self._belege = {}
        self._beleg_pause = 0  # ohne Verbindung nicht jede Quelle einzeln abwarten
        self._zuletzt = 0
        os.makedirs(ordner, exist_ok=True)

    def _pfad(self, schluessel):
        return os.path.join(
            self.ordner, urllib.parse.quote(schluessel, safe="") + ".rdf"
        )

    def _aus_dem_netz(self, befehl, wert):
        """Offizieller Webdienst des GOV (ComplexService)."""
        feld = "placename" if befehl == "searchByName" else "itemId"
        anfrage = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/" '
            'xmlns:ws="http://gov.genealogy.net/ws"><soap:Body>'
            "<ws:%s><%s>%s</%s></ws:%s></soap:Body></soap:Envelope>"
            % (befehl, feld, escape(wert), feld, befehl)
        ).encode()
        warten = 0.3 - (time.time() - self._zuletzt)
        if warten > 0:
            time.sleep(warten)
        try:
            return netz_holen(DIENST, _("GOV server"), anfrage)
        finally:
            self._zuletzt = time.time()

    def _daten(self, schluessel, lesen, befehl="getObject"):
        pfad = self._pfad(schluessel)
        vorhanden = os.path.exists(pfad)
        if vorhanden and time.time() - os.path.getmtime(pfad) < self.tage * 86400:
            with open(pfad, "rb") as datei:
                return lesen(datei.read())
        try:
            daten = self._holen(befehl, schluessel)
            ergebnis = lesen(daten)
        except GovFehler as err:
            if vorhanden:  # lieber ältere Daten als gar keine
                with open(pfad, "rb") as datei:
                    return lesen(datei.read())
            raise type(err)(
                _("%s\n\nAffected page: %s") % (err, gov_link(schluessel).get_path())
            )
        with open(pfad, "wb") as datei:
            datei.write(daten)
        return ergebnis

    def objekt(self, gov_id):
        if gov_id not in self._objekte:
            obj = self._daten(
                gov_id,
                lambda daten: lies_objekt(daten, gov_id),
            )
            obj.id = gov_id
            self._objekte[gov_id] = obj
        return self._objekte[gov_id]

    def beleg(self, kennung):
        """Titel und Adressen einer Quelle; ersatzweise nur ihre Kennung"""
        if kennung not in self._belege:
            ersatz = Beleg(_("%s (title currently not available)") % kennung)
            if time.time() < self._beleg_pause and not os.path.exists(self._pfad(kennung)):
                return ersatz
            try:
                self._belege[kennung] = self._daten(kennung, lies_beleg, "getSource")
            except NichtErreichbar:
                self._beleg_pause = time.time() + 600
                return ersatz
            except (GovFehler, OSError):  # nur diese Quelle ist nicht lesbar
                self._belege[kennung] = ersatz
        return self._belege[kennung]

    def typen(self):
        """Mitgelieferte Ortstypen, ergänzt um eine eingelesene types.owl."""
        if self._typen is None:
            self._typen = {
                str(nummer): (name, {gruppe} if gruppe else set())
                for nummer, (name, gruppe) in TYPEN.items()
            }
            pfad = self._pfad("types.owl")
            if os.path.exists(pfad):
                with open(pfad, "rb") as datei:
                    self._typen.update(lies_typen(datei.read()))
        return self._typen

    def suche(self, name, art=POLITISCH):
        """GOV-Objekte mit diesem Namen, die zur Verwaltungsart passen."""
        daten = self._holen("searchByName", name)
        antwort = _antwort(daten)
        if antwort is None:
            _baum(daten)  # meldet den Zugriffsschutz
            raise GovFehler(_("The answer of the GOV search cannot be read."))
        einordnung = Einordnung(self.typen())
        treffer = [_objekt_aus_dienst(e) for e in antwort.iter(WS + "object")]
        return [o for o in treffer if einordnung.passt(o, art)]

    def datei_aufnehmen(self, pfad):
        """Im Browser gespeicherte GOV-Datei übernehmen."""
        with open(pfad, "rb") as datei:
            daten = datei.read()
        try:
            obj = lies_objekt(daten)
            schluessel = obj.id
        except GovFehler:
            lies_typen(daten)
            schluessel = "types.owl"
        if not schluessel:
            raise GovFehler(_("The GOV ID is missing in the file."))
        with open(self._pfad(schluessel), "wb") as datei:
            datei.write(daten)
        self._objekte.pop(schluessel, None)
        self._typen = None
        return schluessel


# ---------------------------------------------------------------- Ortstypen
PT = PlaceType
# Größe der Ebene: kleine Zahl = großes Gebiet
RANG = {
    PT.COUNTRY: 1, PT.STATE: 2, PT.PROVINCE: 3, PT.REGION: 3, PT.DEPARTMENT: 4,
    PT.COUNTY: 4, PT.DISTRICT: 5, PT.PARISH: 6, PT.MUNICIPALITY: 6, PT.CITY: 7,
    PT.TOWN: 7, PT.VILLAGE: 7, PT.BOROUGH: 8, PT.NEIGHBORHOOD: 8,
    PT.LOCALITY: 8, PT.HAMLET: 8, PT.FARM: 9, PT.STREET: 10, PT.BUILDING: 11,
    PT.NUMBER: 12,
}  # fmt: skip
KLEINSTE = (PT.STREET, PT.BUILDING, PT.NUMBER)

SCHLUESSELWOERTER = [
    ("stadtteil|stadtbezirk", PT.BOROUGH),
    ("ortsteil|wohnplatz|ortschaft|siedlung", PT.LOCALITY),
    ("landkreis|oberamt|bezirksamt|^kreis|altkreis", PT.COUNTY),
    ("kreisfreie|stadtkreis", PT.CITY),
    ("regierungsbezirk", PT.REGION),
    ("provinz", PT.PROVINCE),
    ("bundesland|bundesstaat|freistaat", PT.STATE),
    ("gemeindeverband|verbandsgemeinde|samtgemeinde|^amt", PT.DISTRICT),
    ("gemeinde", PT.MUNICIPALITY),
    ("departement", PT.DEPARTMENT),
    ("stadt|^markt|flecken", PT.TOWN),
    ("dorf", PT.VILLAGE),
    ("weiler", PT.HAMLET),
    ("^hof|einzelhof|^gut|einöde|vorwerk|^mühle", PT.FARM),
    ("gebäude", PT.BUILDING),
]
GRUPPE = {
    26: PT.COUNTRY, 27: PT.STATE, 28: PT.REGION, 29: PT.COUNTY, 30: PT.DISTRICT,
    31: PT.MUNICIPALITY, 32: PT.LOCALITY,
}  # fmt: skip
POLITISCHE_GRUPPEN = {1, 8, 10} | set(range(26, 33))


# Diese Arten gibt es in Gramps unter demselben deutschen Namen. Alles andere kommt mit
# seinem genauen Namen als eigene Art dazu („Landkreis“ ist nicht „Kreis“).
STANDARD = {
    "Staat": PT.COUNTRY, "Bundesland": PT.STATE, "Land": PT.STATE, "Kreis": PT.COUNTY,
    "Stadt": PT.CITY, "Kirchengemeinde": PT.PARISH, "Ortschaft": PT.LOCALITY,
    "Provinz": PT.PROVINCE, "Region": PT.REGION, "Bezirk": PT.DISTRICT,
    "Stadtbezirk": PT.BOROUGH, "Gemeinde": PT.MUNICIPALITY, "Dorf": PT.VILLAGE,
    "Weiler": PT.HAMLET, "Hof": PT.FARM, "Gebäude": PT.BUILDING,
}  # fmt: skip
# In anderen Sprachen bleibt es bei den Arten, die Gramps übersetzen kann
GENAU = [str(getattr(glocale, "lang", "") or "de").lower().startswith("de")]
UNGENAU = re.compile(r"veraltet|zu überprüfen|Typ |\s*$")  # taugt nicht als Art


def _grundtyp(name, gruppen):
    klein = name.lower()
    if 3 in gruppen and not gruppen & POLITISCHE_GRUPPEN:
        return PT.PARISH if re.search("pfarrei|kirchspiel|kirchengemeinde", klein) else PT.CUSTOM
    for muster, typ in SCHLUESSELWOERTER:
        if re.search(muster, klein):
            return typ
    return next((GRUPPE[g] for g in sorted(gruppen) if g in GRUPPE), PT.CUSTOM)


# Genaue Art -> Gramps-Art, die ihr am nächsten kommt; danach richten sich alle Prüfungen
STAMM = {"staatenbund": PT.COUNTRY, "herrschaft": PT.DISTRICT, "gerichtsbezirk": PT.DISTRICT}
for _name, _gruppe in TYPEN.values():
    if _gruppe and not UNGENAU.match(_name):
        STAMM.setdefault(_name.casefold(), _grundtyp(_name, {_gruppe}))


def grund(typ):
    """Nummer der Gramps-Art; eine eigene Art wie „Landkreis“ zählt wie „Kreis“"""
    nummer = int(typ)
    if nummer == PT.CUSTOM and isinstance(typ, PlaceType):
        return STAMM.get(norm(str(typ.string or "")), nummer)
    return nummer


def genaue_art(name, grundtyp):
    """PlaceType mit dem genauen Namen der Quelle"""
    if grundtyp == PT.CUSTOM:
        return PlaceType((PT.CUSTOM, name))
    if not GENAU[0] or UNGENAU.match(name):
        return PlaceType(grundtyp)
    if name in STANDARD:
        return PlaceType(STANDARD[name])
    STAMM.setdefault(name.casefold(), grundtyp)
    return PlaceType((PT.CUSTOM, name))


class Einordnung:
    """Ordnet GOV-Typen den Gramps-Typen und Hierarchien zu."""

    def __init__(self, typen):
        self.typen = typen

    def gruppen(self, obj):
        ergebnis = set()
        for nummer, _von, _bis in obj.typen:
            ergebnis |= self.typen.get(nummer, ("", set()))[1]
        return ergebnis

    def name(self, obj):
        nummer = obj.typ_nr()
        return self.typen.get(nummer, ("", set()))[0] or _("Type %s") % nummer

    def passt(self, obj, art):
        gruppen = self.gruppen(obj)
        if art == KIRCHLICH:
            return 3 in gruppen
        return bool(gruppen & POLITISCHE_GRUPPEN)

    def genauigkeit(self, obj, art):
        """Je größer, desto kleinräumiger ist das Gebiet."""
        if art == KIRCHLICH:
            name = self.name(obj).lower()
            if re.search("pfarr|kirchspiel|kirchengemeinde|filial", name):
                return 3
            if re.search("dekanat|kirchenkreis|superintend|inspektion", name):
                return 2
            return 1
        gruppen = self.gruppen(obj)
        ebenen = [g for g in gruppen if 26 <= g <= 32]
        if ebenen:
            return max(ebenen)
        return 33 if gruppen & {8, 10} else 29.5

    def gramps_typ(self, obj):
        name = self.name(obj)
        return genaue_art(name, _grundtyp(name, self.gruppen(obj)))


def vertraeglich(typ1, typ2):
    """Können beide Typen denselben Ort meinen?"""
    rang1, rang2 = RANG.get(grund(typ1)), RANG.get(grund(typ2))
    if rang1 is None or rang2 is None:
        return True
    if min(rang1, rang2) <= 5:  # Kreis Fulda ist nicht Stadt Fulda
        return max(rang1, rang2) <= 5 and abs(rang1 - rang2) <= 1
    return abs(rang1 - rang2) <= 2 and (rang1 >= 10) == (rang2 >= 10)


# ---------------------------------------------------------------- Hilfen DB
def norm(name):
    return " ".join(name.casefold().split())


def ortsnamen(place):
    """Alle Namen zum Vergleichen; „Kgr. Böhmen“ zählt auch als „Königreich Böhmen“"""
    werte = [n.get_value() for n in place.get_all_names() if n.get_value()]
    ergebnis = {norm(w) for w in werte} | {norm(namen.voll(w)) for w in werte}
    if any(namen.reichsform(w) for w in werte):  # derselbe Ort, nur später umbenannt
        ergebnis |= {norm(namen.REICH), norm(namen.NATION)}
    return ergebnis


def reich_datiert(place):
    """Stehen beide Namen des Reiches schon mit Zeitraum am Ort?"""
    return {namen.REICH, namen.NATION} <= {
        namen.reichsform(n.get_value())
        for n in place.get_all_names()
        if not n.get_date_object().is_empty()
    }


def setze_reichsnamen(place, jahr=namen.WECHSEL, kurz=False):
    """
    „Heiliges Römisches Reich“ bis zum Jahr davor, „… Deutscher Nation“ ab 'jahr'. Beide
    Zeiträume sind außen offen, damit Gramps nie ein „?“ statt des Namens zeigt.
    """
    haupt, tag = place.get_name(), gov_tag(str(jahr), False)
    neu = []
    for stufe in ((namen.kurz,) if kurz else ()) + (str,):
        for wert, von, bis in (
            (namen.REICH, None, tag - 1),
            (namen.NATION, tag, None),
        ):
            name = PlaceName()
            name.set_value(stufe(wert))
            name.set_language(haupt.get_language())
            name.set_date_object(als_datum(von, bis))
            neu.append(name)
    andere = [n for n in place.get_all_names() if not namen.reichsform(n.get_value())]
    if place.get_title() == haupt.get_value():
        place.set_title(neu[0].get_value())
    place.set_name(neu[0])
    place.set_alternative_names(neu[1:] + andere)


def setze_namensfolge(place, frueher, spaeter, jahr):
    """
    „Herzogtum Böhmen“ bis zum Jahr davor, „Königreich Böhmen“ ab 'jahr'. Was schon ein
    eigenes Datum hat, bleibt; Fehlendes kommt dazu, bei gekürztem Hauptnamen auch kurz.
    """
    haupt, tag = place.get_name(), gov_tag("%04d" % jahr, False)
    zeiten = {norm(frueher): (None, tag - 1), norm(spaeter): (tag, None)}
    alle = place.get_all_names()
    kuerzen = namen.voll(haupt.get_value()) != haupt.get_value()
    folge, andere = {wert: [] for wert in zeiten}, []
    for name in alle:
        wert = norm(namen.voll(name.get_value()))
        if wert not in zeiten:
            andere.append(name)
            continue
        if name.get_date_object().is_empty():
            name.set_date_object(als_datum(*zeiten[wert]))
        folge[wert].append(name)
    for voll in (frueher, spaeter):
        vorhanden = {n.get_value() for n in folge[norm(voll)]}
        for wert in ((namen.kurz(voll),) if kuerzen else ()) + (voll,):
            if wert not in vorhanden:
                name = PlaceName()
                name.set_value(wert)
                name.set_language(haupt.get_language())
                name.set_date_object(als_datum(*zeiten[norm(voll)]))
                folge[norm(voll)].append(name)
        # Gramps zeigt den ersten passenden Namen: der kurze zuerst
        folge[norm(voll)].sort(
            key=lambda n: kuerzen and namen.voll(n.get_value()) == n.get_value()
        )
    eigene = folge[norm(spaeter)] + folge[norm(frueher)]
    if norm(namen.voll(haupt.get_value())) in zeiten:
        kopf = next(n for n in eigene if n.get_value() == haupt.get_value())
    else:
        kopf = haupt  # ganz anderer Hauptname: den hat der Nutzer so gewählt
        andere = [n for n in andere if n is not haupt]
    place.set_name(kopf)
    place.set_alternative_names([n for n in eigene if n is not kopf] + andere)


def trennbar(db, eins, zwei):
    """Hängen die Orte höchstens unmittelbar aneinander? Dann lässt sich das lösen."""
    for unten, oben in ((eins, zwei), (zwei, eins)):
        for ref in ort(db, unten).get_placeref_list():
            if ref.ref != oben and oben in vorfahren(db, ref.ref):
                return False
    return True


def _loese(db, eins, zwei):
    """„Königreich Böhmen“ lag in „Herzogtum Böhmen“: vor dem Verschmelzen lösen"""
    with DbTxn(_("Separate places"), db) as trans:
        for unten, oben in ((eins, zwei), (zwei, eins)):
            place = ort(db, unten)
            refs = place.get_placeref_list()
            rest = [r for r in refs if r.ref != oben]
            if len(rest) < len(refs):
                place.set_placeref_list(rest)
                db.commit_place(place, trans)


def reichsorte(db):
    """Alle Orte, die das Heilige Römische Reich meinen"""
    return [
        p
        for p in db.iter_places()
        if RANG.get(grund(p.get_type()), 1) <= 2
        and any(namen.reichsform(n.get_value()) for n in p.get_all_names())
    ]


def suchname(place):
    """Name zum Suchen im GOV und in Wikipedia: ohne Abkürzung"""
    return namen.voll(place.get_name().get_value().strip())


def darf_kuerzen(typ):
    """Bei Kreisen und kleinen Orten kann „Herzogtum“ oder „Grafschaft“ zum Namen gehören."""
    return grund(typ) != PT.COUNTY and RANG.get(grund(typ), 1) <= 5


def neuer_name(name, typ):
    """So wird ein neuer Ort heißen (Einstellung „Lange Namen kürzen“)"""
    return namen.kurz(name) if namen.KUERZEN and darf_kuerzen(typ) else name


KENNUNG = re.compile(r"^(object_\d+|adm_\d+|[A-Z0-9_ÄÖÜ]{6}[A-R]{2}\d\d[A-X]{2})$")


def gov_kennung(place):
    """GOV-Kennung eines Gramps-Ortes, falls hinterlegt."""
    for url in place.get_url_list():
        if "gov.genealogy.net/" in url.get_path():
            kennung = _kennung(url.get_path())
            if kennung:
                return kennung
    for wert in (place.get_code(), place.gramps_id):
        if wert and KENNUNG.match(wert.strip()):
            return wert.strip()
    return None


def eingabe_kennung(text):
    text = text.strip()
    return _kennung(text) if "genealogy.net/" in text else text


def gov_link(gov_id):
    url = Url()
    url.set_path(GOV + "item/show/" + urllib.parse.quote(gov_id))
    url.set_description("GOV " + gov_id)
    url.set_type(UrlType.WEB_HOME)
    return url


def abstand_km(lat1, lon1, lat2, lon2):
    p1 = conv_lat_lon(lat1 or "", lon1 or "", "D.D8")
    p2 = conv_lat_lon(lat2 or "", lon2 or "", "D.D8")
    if not p1 or not p2 or None in p1 or None in p2:
        return None
    a1, o1, a2, o2 = (math.radians(float(w)) for w in (*p1, *p2))
    wert = (
        math.sin((a2 - a1) / 2) ** 2
        + math.cos(a1) * math.cos(a2) * math.sin((o2 - o1) / 2) ** 2
    )
    return 12742 * math.asin(math.sqrt(min(1, wert)))


def vorfahren(db, handle, bekannt=None):
    """
    Alle übergeordneten Orte (über alle Zeiten). 'bekannt' merkt sich {Ort: Oberorte}, wenn
    viele Orte nacheinander dran sind und sich dazwischen nichts ändert.
    """
    bekannt = {} if bekannt is None else bekannt
    gesehen = set()
    offen = [handle]
    while offen:
        jetzt = offen.pop()
        if jetzt not in bekannt:
            place = ort(db, jetzt)
            bekannt[jetzt] = [ref.ref for ref in place.get_placeref_list()] if place else ()
        for oben in bekannt[jetzt]:
            if oben not in gesehen:
                gesehen.add(oben)
                offen.append(oben)
    return gesehen


def ort(db, handle):
    if not handle or not db.has_place_handle(handle):
        return None
    return db.get_place_from_handle(handle)


def wer_text(db, klasse, handle):
    """Name einer Person oder der Eltern einer Familie."""
    if klasse == "Person":
        person = db.get_person_from_handle(handle)
        return "%s [%s]" % (name_displayer.display(person), person.gramps_id)
    familie = db.get_family_from_handle(handle)
    namen = [
        name_displayer.display(db.get_person_from_handle(h))
        for h in (familie.get_father_handle(), familie.get_mother_handle())
        if h
    ]
    return "%s [%s]" % (_(" and ").join(namen) or _("family"), familie.gramps_id)


def bezeichnung(place):
    return "%s [%s]" % (place.get_name().get_value() or "?", place.gramps_id)


def siedlung(db, place):
    """Von Hausnummer, Gebäude oder Straße zum umschließenden Ort gehen."""
    gesehen = set()
    while grund(place.get_type()) in KLEINSTE and place.handle not in gesehen:
        gesehen.add(place.handle)
        refs = place.get_placeref_list()
        oben = ort(db, refs[0].ref) if refs else None
        if oben is None:
            break
        place = oben
    return place


def sortiere_refs(place):
    """Datierte Zuordnungen zeitlich ordnen, undatierte ans Ende."""

    def schluessel(ref):
        zeit = wirksam(ref.get_date_object())
        if zeit is False:
            return (2, 0)
        if zeit == (None, None):
            return (1, 0)
        return (0, -math.inf if zeit[0] is None else zeit[0])

    place.set_placeref_list(sorted(place.get_placeref_list(), key=schluessel))


def kette_text(db, place, jahr):
    return ", ".join(
        name for name, _typ in get_location_list(db, place, Date(jahr, 7, 1))
    )


# ---------------------------------------------------------------- Zeitleiste
def zeitleiste(zuordnungen):
    """
    Aus (Ziel, von, bis, Genauigkeit) eine Folge ohne Überschneidungen machen.
    Zu jeder Zeit gewinnt das kleinräumigste Gebiet, bei Gleichstand der
    enger datierte Eintrag. Einträge ganz ohne Jahr gelten nur, wo kein datierter
    passt: Der kleinräumigste bleibt undatiert und steht am Ende, denn aus Lücken
    der anderen dürfen keine Jahre für ihn entstehen. Ergebnis: [(Ziel, von, bis)].
    """
    inf = math.inf
    undatiert = [e for e in zuordnungen if e[1] is None and e[2] is None]
    zuordnungen = [e for e in zuordnungen if e not in undatiert]
    liste = [
        [z, -inf if v is None else v, inf if b is None else b, g]
        for z, v, b, g in zuordnungen
    ]
    # "bis 1866" und "ab 1866": das Grenzjahr dem neuen Gebiet geben
    for alt in liste:
        for neu in liste:
            if alt[1] < neu[1] <= alt[2] < neu[2] and alt[2] - neu[1] < JAHR:
                alt[2] = neu[1] - 1
    grenzen = sorted({e[1] for e in liste} | {e[2] + 1 for e in liste})
    ergebnis = []
    for start, naechste in zip(grenzen, grenzen[1:]):
        ende = naechste - 1
        aktiv = [e for e in liste if e[1] <= start and e[2] >= ende]
        if not aktiv:
            continue
        ziel = max(aktiv, key=lambda e: (e[3], -(e[2] - e[1])))[0]
        if ergebnis and ergebnis[-1][0] == ziel and ergebnis[-1][2] + 1 == start:
            ergebnis[-1][2] = ende
        else:
            ergebnis.append([ziel, start, ende])
    folge = [
        (z, None if v == -inf else int(v), None if b == inf else int(b))
        for z, v, b in ergebnis
    ]
    if undatiert and abziehen((None, None), [e[1:] for e in folge]):
        folge.append((max(undatiert, key=lambda e: e[3])[0], None, None))
    return folge


def abziehen(zeitraum, belegt):
    """Teile des Zeitraums (von, bis), die keiner der belegten Zeiträume abdeckt."""
    inf = math.inf

    def weit(teil):
        return (-inf if teil[0] is None else teil[0], inf if teil[1] is None else teil[1])

    teile = [weit(zeitraum)]
    for von, bis in map(weit, belegt):
        neu = []
        for v, b in teile:
            if bis < v or b < von:
                neu.append((v, b))
                continue
            if v < von:
                neu.append((v, von - 1))
            if bis < b:
                neu.append((bis + 1, b))
        teile = neu
    return [(None if v == -inf else v, None if b == inf else b) for v, b in teile]


def ohne_kreise(leisten, wurzel):
    """Kreisverweise auftrennen und nur Erreichbares behalten."""
    fertig, weg = set(), []

    def pruefe(schluessel):
        weg.append(schluessel)
        for eintrag in list(leisten[schluessel]):
            if eintrag[0] in weg:
                leisten[schluessel].remove(eintrag)
            elif eintrag[0] not in fertig:
                pruefe(eintrag[0])
        weg.pop()
        fertig.add(schluessel)

    pruefe(wurzel)
    erreichbar, offen = [], [wurzel]
    while offen:
        schluessel = offen.pop(0)
        if schluessel not in erreichbar:
            erreichbar.append(schluessel)
            offen.extend(z for z, _v, _b in leisten[schluessel])
    return {g: leisten[g] for g in erreichbar}


class GovHierarchie:
    """Alle für einen Ort nötigen GOV-Objekte samt Zeitleisten."""

    herkunft = "GOV"
    vollstaendig = True  # deckt alle Zeiten ab, nicht nur einen Ausschnitt
    haupt = None  # Orte, die auch ohne „alle“ zu sehen sind
    wo, laut, linkart = _("in GOV"), _("according to GOV"), _("GOV link")  # Wortlaut der Hinweise

    GRENZE = 200

    def __init__(
        self, quelle, gov_id, art=POLITISCH, kuerzen=True, melden=None, alle=False
    ):
        self.quelle = quelle
        self.wurzel = gov_id
        self.art = art
        self.kuerzen = kuerzen
        self.melden = melden or (lambda text: None)
        self.melden(_("place types"))
        self.einordnung = self._ordne_ein(quelle)
        self.objekte = {}
        self.fehlend = {}
        self._roh = {}
        self.leisten = {}  # GOV-Kennung -> [(Oberort, von, bis)]
        self.weitere = {}  # ebenso, was neben der Zeitleiste noch im GOV steht
        self._lade(gov_id, pflicht=True)
        self._baue()
        if alle:
            self._ergaenze_weitere()
        for art in (self.leisten, self.weitere):  # Quellen jetzt laden, nicht beim Zeichnen
            for unten, eintraege in art.items():
                for eintrag in eintraege:
                    self.belege(unten, *eintrag)

    def _ordne_ein(self, quelle):
        return Einordnung(quelle.typen())

    def _lade(self, gov_id, pflicht=False):
        if gov_id in self.objekte:
            return self.objekte[gov_id]
        if gov_id in self.fehlend:
            return None
        if len(self.objekte) >= self.GRENZE:
            self.fehlend[gov_id] = _("Upper limit of %d places reached") % self.GRENZE
            return None
        self.melden(gov_id)
        try:
            self.objekte[gov_id] = self.quelle.objekt(gov_id)
        except GovFehler as err:
            if pflicht:
                raise
            self.fehlend[gov_id] = str(err)
            return None
        return self.objekte[gov_id]

    def _passende(self, gov_id):
        """Alle Oberorte dieser Hierarchieart: [(Ziel, von, bis, Genauigkeit)]"""
        ergebnis = []
        for ziel, von, bis in self.objekte[gov_id].eltern:
            oben = self._lade(ziel)
            if oben is None or ziel == gov_id:
                continue
            if von is not None and bis is not None and von > bis:
                continue
            if self.einordnung.passt(oben, self.art):
                genau = self.einordnung.genauigkeit(oben, self.art)
                ergebnis.append((ziel, von, bis, genau))
        return ergebnis

    def _leiste(self, gov_id):
        if gov_id not in self._roh:
            self._roh[gov_id] = zeitleiste(self._passende(gov_id))
        return self._roh[gov_id]

    def _einzeln(self, gov_id, weg):
        """Alle Oberorte einzeln, gleichnamige Gemeinden übersprungen."""
        ergebnis = []
        for ziel, von, bis, _genau in self._passende(gov_id):
            if ziel in weg:
                continue
            if self.kuerzen and self._gleichnamig(gov_id, ziel):
                for ziel2, von2, bis2 in self._einzeln(ziel, weg | {ziel}):
                    zeit = schnitt((von, bis), (von2, bis2))
                    if zeit:
                        ergebnis.append((ziel2, *zeit))
            else:
                ergebnis.append((ziel, von, bis))
        return ergebnis

    def belege(self, gov_id, ziel, von, bis, weg=()):
        """Quellen, die das GOV für diese Zugehörigkeit nennt"""
        ergebnis, obj = [], self.objekte[gov_id]
        for eintrag in obj.eltern:
            oben, *zeit = eintrag
            if oben in weg or oben not in self.objekte:
                continue
            ohne_jahr = (von, bis) == (None, None)
            if ohne_jahr != (tuple(zeit) == (None, None)) or not schnitt((von, bis), zeit):
                continue
            uebersprungen = (
                oben != ziel and self.kuerzen and self._gleichnamig(gov_id, oben)
            )
            if oben != ziel and not uebersprungen:
                continue
            funde = [self.quelle.beleg(q) for q in obj.quellen.get(eintrag, ())]
            if uebersprungen:
                weiter = self.belege(oben, ziel, von, bis, {gov_id, *weg})
                funde = funde + weiter if weiter else []
            ergebnis += [b for b in funde if b not in ergebnis]
        return ergebnis

    def stichjahr(self, gov_id, ziel, von, bis):
        """Nennt das GOV nur ein einzelnes Jahr, also keinen Zeitraum?"""
        return (ziel, von, bis) in self.objekte[gov_id].stichjahre

    def nur_belegt(self, _gov_id, _ziel, _von, _bis):
        """Galt die Zugehörigkeit nur mindestens in dieser Zeit? Dann nichts darauf kürzen"""
        return False

    def rest(self, gov_id):
        """Was im GOV steht, in der Zeitleiste aber nicht vorkommt."""
        ergebnis = []
        for ziel, von, bis in self._einzeln(gov_id, {gov_id}):
            belegt = [(v, b) for z, v, b in self.leisten[gov_id] if z == ziel]
            if (von, bis) == (None, None):
                teile = [] if belegt else [(None, None)]
            else:
                # verschobene Grenzjahre sind keine eigene Angabe
                teile = [
                    t
                    for t in abziehen((von, bis), belegt)
                    if t == (von, bis) or None in t or t[1] - t[0] > JAHR
                ]
            ergebnis += [(ziel, *t) for t in teile if (ziel, *t) not in ergebnis]
        return ergebnis

    def versteckt(self):
        """Zahl der nicht gezeigten Verbindungen an den gezeigten Orten"""
        if self.weitere:
            return 0
        return sum(
            not self._erreicht(eintrag[0], gov_id)
            for gov_id in self.leisten
            for eintrag in self.rest(gov_id)
        )

    def _erreicht(self, start, ziel):
        """Führt ein Weg nach oben von 'start' zu 'ziel'? Dann entstünde ein Kreis."""
        offen, gesehen = [start], set()
        while offen:
            stelle = offen.pop()
            if stelle == ziel:
                return True
            if stelle not in gesehen:
                gesehen.add(stelle)
                offen += [
                    e[0]
                    for art in (self.leisten, self.weitere)
                    for e in art.get(stelle, ())
                ]
        return False

    def _ergaenze_weitere(self):
        """Alle übrigen Verbindungen samt deren Oberorten dazunehmen."""
        self.haupt = set(self.leisten)
        offen = list(self.leisten)
        while offen:
            gov_id = offen.pop(0)
            if gov_id in self.weitere:
                continue
            if gov_id not in self.leisten:
                self.leisten[gov_id] = []
                for eintrag in self._gekuerzt(gov_id, {gov_id}):
                    if not self._erreicht(eintrag[0], gov_id):
                        self.leisten[gov_id].append(eintrag)
            self.weitere[gov_id] = []
            for eintrag in self.rest(gov_id):
                if not self._erreicht(eintrag[0], gov_id):
                    self.weitere[gov_id].append(eintrag)
            offen += [e[0] for e in self.leisten[gov_id] + self.weitere[gov_id]]

    def _gleichnamig(self, eins, zwei):
        def namen(obj):
            return {norm(n[0]) for n in obj.namen}

        if self.einordnung.genauigkeit(self.objekte[zwei], self.art) < 31:
            return False
        return bool(namen(self.objekte[eins]) & namen(self.objekte[zwei]))

    def _gekuerzt(self, gov_id, weg):
        """Gleichnamige Gemeinde zwischen Dorf und Kreis überspringen."""
        ergebnis = []
        for ziel, von, bis in self._leiste(gov_id):
            if ziel in weg:
                continue
            if self.kuerzen and self._gleichnamig(gov_id, ziel):
                eigene = [e[1:] for e in ergebnis]
                for ziel2, von2, bis2 in self._gekuerzt(ziel, weg | {ziel}):
                    zeit = schnitt((von, bis), (von2, bis2))
                    if zeit == (None, None):
                        ergebnis.append((ziel2, None, None))
                    elif zeit:  # datierte Angaben des Ortes selbst gehen vor
                        ergebnis += [(ziel2, *t) for t in abziehen(zeit, eigene)]
            else:
                ergebnis.append((ziel, von, bis))
        zusammen = []
        for ziel, von, bis in ergebnis:
            if (
                zusammen
                and zusammen[-1][0] == ziel
                and zusammen[-1][2] is not None
                and von == zusammen[-1][2] + 1
            ):
                zusammen[-1] = (ziel, zusammen[-1][1], bis)
            else:
                zusammen.append((ziel, von, bis))
        # Undatiertes ans Ende: gilt nur, wo nichts Datiertes passt
        return sorted(zusammen, key=lambda e: e[1:] == (None, None))

    def _baue(self):
        offen = [self.wurzel]
        while offen:
            gov_id = offen.pop(0)
            if gov_id in self.leisten:
                continue
            self.leisten[gov_id] = self._gekuerzt(gov_id, {gov_id})
            offen.extend(z for z, _v, _b in self.leisten[gov_id])
        self.leisten = ohne_kreise(self.leisten, self.wurzel)

    @staticmethod
    def kennung(place):
        return gov_kennung(place)

    def link_fehlt(self, place):
        return gov_kennung(place) is None

    @staticmethod
    def link(gov_id):
        return gov_link(gov_id)

    @staticmethod
    def hinweis(gov_id):
        return _("GOV ID ") + gov_id

    def kette(self, jahr):
        tag = datetime.date(jahr, 7, 1).toordinal()
        namen, gov_id = [], self.wurzel
        while gov_id:
            namen.append(self.objekte[gov_id].name_am(tag))
            gov_id = next(
                (
                    z
                    for z, von, bis in self.leisten[gov_id]
                    if (von is None or von <= tag) and (bis is None or tag <= bis)
                ),
                None,
            )
        return ", ".join(namen)


# ---------------------------------------------------------------- Abgleich
SICHER = "sicher"
WAHRSCHEINLICH = "wahrscheinlich"
PRUEFEN = _("please check")
MEHRDEUTIG = "mehrdeutig"
NEU = "neu"


# vom Nutzer entschieden: Kennung -> [Handles], siehe oh_gleiche.Merker
GEWAEHLT = {}
OBERSTE = set()  # Handles: vom Benutzer als oberster Ort bestätigt, hier fehlt kein Oberort


class Treffer:
    def __init__(self, handle, guete, grund, kandidaten=()):
        self.handle = handle
        self.guete = guete
        self.grund = grund
        self.kandidaten = list(kandidaten)


def gleiche_ab(db, hierarchie, wurzel_handle):
    """Jedem GOV-Objekt einen vorhandenen Gramps-Ort zuordnen."""
    nach_name, nach_gov = defaultdict(list), {}
    for place in db.iter_places():
        kennung = hierarchie.kennung(place)
        if kennung:
            nach_gov.setdefault(kennung, place.handle)
        if kennung != place.gramps_id:
            nach_gov.setdefault(place.gramps_id, place.handle)
        for name in ortsnamen(place):
            nach_name[name].append(place.handle)
    eigene = vorfahren(db, wurzel_handle)
    ergebnis = {hierarchie.wurzel: Treffer(wurzel_handle, SICHER, _("chosen place"))}
    belegt = {wurzel_handle}
    for gov_id in hierarchie.leisten:  # sichere Treffer zuerst vergeben
        handle = nach_gov.get(gov_id)
        if gov_id not in ergebnis and handle and handle not in belegt:
            ergebnis[gov_id] = Treffer(handle, SICHER, _("same ID"))
            belegt.add(handle)
    for gov_id in hierarchie.leisten:
        for handle in GEWAEHLT.get(gov_id, ()):
            if gov_id not in ergebnis and handle not in belegt and ort(db, handle):
                if hierarchie.kennung(ort(db, handle)) in (None, gov_id):
                    ergebnis[gov_id] = Treffer(handle, SICHER, _("chosen by you"))
                    belegt.add(handle)
    for gov_id in hierarchie.leisten:
        if gov_id in ergebnis:
            continue
        obj = hierarchie.objekte[gov_id]
        typ = hierarchie.einordnung.gramps_typ(obj)
        eltern = {
            norm(n[0])
            for z, _v, _b in hierarchie.leisten[gov_id]
            for n in hierarchie.objekte[z].namen
        }
        wertung = {}
        genau = {norm(n[0]) for n in obj.namen}
        if not any(name in nach_name for name in genau):
            genau = set()
        for name in genau or {norm(n) for n in obj.suchnamen}:
            for handle in nach_name.get(name, ()):
                if handle in belegt or handle in wertung:
                    continue
                place = db.get_place_from_handle(handle)
                if hierarchie.kennung(place) not in (None, gov_id):
                    continue
                if not vertraeglich(place.get_type(), typ):
                    continue
                punkte, gruende = 0, [_("same name") if genau else _("similar name")]
                weite = abstand_km(place.lat, place.long, obj.lat, obj.lon)
                klein = RANG.get(grund(typ), 6) >= 6
                if weite is not None and klein:
                    if weite > 25:
                        continue
                    if weite <= 5:
                        punkte += 3
                        gruende.append(_("same location"))
                if grund(place.get_type()) == grund(typ) != PT.CUSTOM:
                    punkte += 2
                    gruende.append(_("same type"))
                if handle in eigene:
                    punkte += 3
                    gruende.append(_("already an enclosing place"))
                oben = {
                    n
                    for r in place.get_placeref_list()
                    if ort(db, r.ref)
                    for n in ortsnamen(ort(db, r.ref))
                }
                if oben & eltern:
                    punkte += 2
                    gruende.append(_("same enclosing place"))
                wertung[handle] = (punkte, ", ".join(gruende))
        if not wertung:
            ergebnis[gov_id] = Treffer(None, NEU, _("not present"))
            continue
        beste = max(p for p, _g in wertung.values())
        spitze = [h for h, (p, _g) in wertung.items() if p == beste]
        if len(spitze) > 1:
            ergebnis[gov_id] = Treffer(
                None, MEHRDEUTIG, _("%d places with the same name") % len(spitze), spitze
            )
            continue
        guete = WAHRSCHEINLICH if beste >= 2 and genau else PRUEFEN
        ergebnis[gov_id] = Treffer(spitze[0], guete, wertung[spitze[0]][1])
        belegt.add(spitze[0])
    return ergebnis


# ---------------------------------------------------------------- Vorschläge
class Aktion:
    """Eine einzelne, vom Benutzer an- und abwählbare Änderung."""

    def __init__(self, handle, ortstext, art, alt, neu, an, tun, hinweis="", kante=None
    ):
        self.handle = handle
        self.ort = ortstext
        self.art = art
        self.alt = alt
        self.neu = neu
        self.an = an
        self.tun = tun  # tun(place, planer) -> True, wenn geändert
        self.hinweis = hinweis
        # Zuordnung im Diagramm: (Ort, Oberort, von, bis), beim Entfernen
        # (Ort, Handle des Oberorts, Zeittext, Nummer)
        self.kante = kante


ISO = sprachen.ISO


def _ortsname(eintrag):
    name = PlaceName()
    name.set_value(eintrag[0])
    kurz = eintrag[1] if re.fullmatch(r"[a-z]{2}(-[a-z]{2})?", eintrag[1] or "") else ""
    name.set_language(ISO.get(eintrag[1], kurz))
    name.set_date_object(als_datum(eintrag[2], eintrag[3]))
    return name


class Fundstelle:
    """Quelle ohne Internetadresse. Sie kommt als Notiz an den Ort, eine Zeile je Angabe."""

    def __init__(self, text):
        self.text = text

    def eintragen(self, place, planer):
        alt = planer.notizen & set(place.get_note_list())
        if alt:  # an diesem Ort in diesem Schritt schon angelegt
            notiz = planer.db.get_note_from_handle(alt.pop())
            if self.text not in notiz.get().split("\n"):
                notiz.set(notiz.get() + "\n" + self.text)
                planer.db.commit_note(notiz, planer.trans)
            return
        for handle in place.get_note_list():
            if self.text in planer.db.get_note_from_handle(handle).get().split("\n"):
                return
        notiz = Note(self.text)
        notiz.set_type(NoteType.PLACE)
        handle = planer.db.add_note(notiz, planer.trans)
        planer.notizen.add(handle)
        place.add_note(handle)


def _links_dazu(place, links, planer=None):
    """Links und Fundstellen ergänzen, die der Ort noch nicht hat"""
    pfade = {u.get_path() for u in place.get_url_list()}
    for link in links:
        if isinstance(link, Fundstelle):
            link.eintragen(place, planer)
            continue
        if link.get_path() not in pfade:
            pfade.add(link.get_path())
            place.add_url(link)


# Fundstelle, die „Frühe Zeit“ an jeden damit ergänzten Ort hängt (siehe oh_frueh)
FRUEH_ADRESSE = "https://doi.org/10.1038/s41597-025-04516-9"


def aus_frueher_zeit(db, place, ref, gov_zeiten):
    """
    Zu diesem Eintrag kann das GOV nichts sagen: Er stammt aus „Frühe Zeit“ oder endet,
    bevor das GOV für den Ort etwas nennt. Er darf nicht als überzählig gelten.
    """
    zeit = wirksam(ref.get_date_object())
    if not zeit or zeit[1] is None:
        return False
    if gov_zeiten and all(von is not None and zeit[1] < von for von, _b in gov_zeiten):
        return True
    oben = ort(db, ref.ref)
    return (
        oben is not None
        and grund(oben.get_type()) == PT.COUNTRY
        and zeit[1] <= gov_tag("1950", True)
        and any(u.get_path() == FRUEH_ADRESSE for u in place.get_url_list())
    )


class Planer:
    """Stellt Vorschläge zusammen und führt die ausgewählten aus."""

    def __init__(self, db, hierarchie, treffer):
        self.db = db
        self.hier = hierarchie
        self.treffer = treffer
        self.neu_angelegt = {}
        self.notizen = set()  # in diesem Schritt angelegt
        self.frueher = {}  # {Kennung: [PlaceRef]}, siehe aus_frueher_zeit
        self.gedeckt = {}  # {Kante: [Datum in Gramps]}, die eigene Angabe schließt sie ein
        self.trans = None

    def _quellenlinks(self, gov_id, ziel, von, bis):
        """Adressen der GOV-Quellen als Links für den Ort"""
        ergebnis = []
        for beleg in self.hier.belege(gov_id, ziel, von, bis):
            if not beleg.adressen and getattr(self.hier, "notieren", False):
                name = self.hier.objekte[ziel].hauptname()[0]
                zeit = zeit_text(als_datum(von, bis))
                ergebnis.append(
                    Fundstelle(_("Source for “%s”, %s: %s") % (name, zeit, beleg.titel))
                )
            for adresse in beleg.adressen:
                url = Url()
                url.set_path(adresse)
                url.set_description(
                    _("Source %s for “%s”: %s")
                    % (self.hier.laut, self.hier.objekte[ziel].hauptname()[0], beleg.titel)
                )
                url.set_type(UrlType.WEB_HOME)
                ergebnis.append(url)
        return ergebnis

    def _zielname(self, gov_id):
        treffer = self.treffer[gov_id]
        if treffer.handle:
            return bezeichnung(self.db.get_place_from_handle(treffer.handle))
        return _("%s (will be created)") % self.hier.objekte[gov_id].hauptname()[0]

    def offen(self, gov_id):
        """Hängt dieser Ort an einer noch ungeklärten Zuordnung?"""
        return self.unklar(gov_id) is not None

    def unklar(self, gov_id):
        """Kennung, zu der es mehrere gleichnamige Orte gibt (diese oder eine darüber)"""
        treffer = self.treffer[gov_id]
        if treffer.guete == MEHRDEUTIG:
            return gov_id
        if treffer.handle:
            return None
        oben = (self.unklar(z) for z, _v, _b in self.hier.leisten[gov_id])
        return next((k for k in oben if k is not None), None)

    def aktionen(self):
        ergebnis, self.frueher, self.gedeckt = [], {}, {}
        for gov_id in self.hier.leisten:
            treffer = self.treffer[gov_id]
            if treffer.handle:
                place = self.db.get_place_from_handle(treffer.handle)
                sicher = treffer.guete in (SICHER, WAHRSCHEINLICH)
                if self.hier.haupt is not None and gov_id not in self.hier.haupt:
                    sicher = False  # nur über „alle Verbindungen“ dabei: nie vorab an
                if not getattr(self.hier, "vorab", True):
                    sicher = False
                ergebnis += self._zuordnungen(gov_id, place, sicher)
                ergebnis += self._angaben(gov_id, place, sicher)
        return ergebnis

    def _zuordnungen(self, gov_id, place, sicher):
        ergebnis = []
        text = bezeichnung(place)
        refs = place.get_placeref_list()
        frei = list(range(len(refs)))
        rest = []
        haupt = self.hier.leisten[gov_id]
        weitere = self.hier.weitere.get(gov_id, [])
        for ziel, von, bis in haupt + weitere:
            handle = self.treffer[ziel].handle
            genau = next(
                (
                    i
                    for i in frei
                    if handle
                    and refs[i].ref == handle
                    and wirksam(refs[i].get_date_object()) == (von, bis)
                ),
                None,
            )
            if genau is None:
                rest.append((ziel, von, bis))
            else:
                frei.remove(genau)
        for ziel, von, bis in rest:
            handle = self.treffer[ziel].handle
            datum = als_datum(von, bis)
            neu = "%s, %s" % (self._zielname(ziel), zeit_text(datum))
            zusatz = (ziel, von, bis) in weitere
            an = sicher and self.treffer[ziel].guete != PRUEFEN and not zusatz
            if self.offen(ziel):
                ergebnis.append(
                    Aktion(
                        place.handle, text, _("Assignment open"), "", neu, False, None,
                        _("Several places with the same name in Gramps: click the box first."),
                        (gov_id, ziel, von, bis),
                    )  # fmt: skip
                )
                continue
            if not self.hier.vollstaendig and handle:
                # Ausschnitt: vorhandene, weiter gefasste Angaben genügen
                if any(
                    r.ref == handle and umfasst(wirksam(r.get_date_object()), (von, bis))
                    for r in refs
                ):
                    continue
            if self.hier.vollstaendig and handle:
                fertig, aktion = self._eigener_eintrag(gov_id, place, refs, frei, (ziel, von, bis))
                if aktion:
                    ergebnis.append(aktion)
                if fertig:
                    continue
            index = next(
                (
                    i
                    for i in frei
                    if self.hier.vollstaendig and handle and refs[i].ref == handle
                ),
                None,
            )
            if index is not None:
                frei.remove(index)
                alt = refs[index].get_date_object()
                punkt = None not in (von, bis) and bis - von <= JAHR
                if not alt.is_empty() and (
                    (von, bis) == (None, None)
                    or (punkt and umfasst(wirksam(alt), (von, bis)))
                ):
                    continue  # die eigene Angabe ist genauer oder schließt sie ein
                if self.hier.nur_belegt(gov_id, ziel, von, bis) and (
                    alt.is_empty() or umfasst(wirksam(alt), (von, bis))
                ):
                    continue  # über Anfang und Ende sagt die Quelle nichts
                if not alt.is_empty() and not getattr(self.hier, "eigene_aendern", True):
                    ergebnis.append(
                        Aktion(
                            place.handle, text, _("Change period"), zeit_text(alt), neu,
                            False, None,
                            _("Your date in Gramps is kept. To change it, edit the place itself."),
                            (gov_id, ziel, von, bis),
                        )  # fmt: skip
                    )
                    continue
                ergebnis.append(
                    Aktion(
                        place.handle,
                        text,
                        _("Change period"),
                        zeit_text(alt),
                        neu,
                        an and alt.is_empty(),
                        self._mache_zeitraum(
                            handle, Date(alt), datum,
                            self._quellenlinks(gov_id, ziel, von, bis),
                        ),  # fmt: skip
                        "" if alt.is_empty() else _("You already have a date here."),
                        (gov_id, ziel, von, bis),
                    )
                )
                continue
            stoert = [
                refs[i]
                for i in frei
                if not refs[i].get_date_object().is_empty()
                and wirksam(refs[i].get_date_object())
                and ueberlappung(wirksam(refs[i].get_date_object()), (von, bis)) > JAHR
            ]
            hinweis = ""
            if stoert:
                andere = ort(self.db, stoert[0].ref)
                hinweis = _("Overlaps with your entry: %s, %s") % (
                    bezeichnung(andere) if andere else "?",
                    zeit_text(stoert[0].get_date_object()),
                )
            if zusatz:
                hinweis = (
                    _("Also recorded %s. Gramps uses only one enclosing place at any time. %s") % (self.hier.wo, hinweis)
                ).strip()
            ergebnis.append(
                Aktion(
                    place.handle, text, _("Add enclosing place"), "", neu,
                    an and not stoert,
                    self._mache_ref(
                        ziel, datum, self._quellenlinks(gov_id, ziel, von, bis)
                    ),
                    hinweis,
                    (gov_id, ziel, von, bis),
                )  # fmt: skip
            )
        for index in frei:
            if not haupt + weitere or not self.hier.vollstaendig:
                break
            if not getattr(self.hier, "entfernt", True):
                break
            if aus_frueher_zeit(
                self.db, place, refs[index], [(v, b) for _z, v, b in haupt + weitere]
            ):
                self.frueher.setdefault(gov_id, []).append(refs[index])
                continue
            andere = ort(self.db, refs[index].ref)
            alt = refs[index].get_date_object()
            ergebnis.append(
                Aktion(
                    place.handle,
                    text,
                    _("Remove enclosing place"),
                    "%s, %s" % (bezeichnung(andere) if andere else "?", zeit_text(alt)),
                    "",
                    False,
                    self._mache_weg(refs[index].ref, Date(alt)),
                    _("Not among the connections shown %s. Is kept if you do not check anything.") % self.hier.wo,
                    (gov_id, refs[index].ref, kurz_datum(alt), index),
                )
            )
        return ergebnis

    def _eigener_eintrag(self, gov_id, place, refs, frei, eintrag):
        """
        Der Oberort steht mit eigenem Zeitraum schon da. Decken seine datierten Namen diesen
        Zeitraum, bleibt er stehen und wird höchstens verlängert. Sonst zählt nur, dass
        derselbe Oberort nie ein zweites Mal für dieselbe Zeit dazukommt.
        Liefert (erledigt, Aktion oder None).
        """
        ziel, von, bis = eintrag
        handle = self.treffer[ziel].handle
        eigene = [
            (i, r, wirksam(r.get_date_object()))
            for i, r in enumerate(refs)
            if r.ref == handle and not r.get_date_object().is_empty()
        ]
        eigene = [e for e in eigene if e[2]]
        belegt = namenszeit(ort(self.db, handle))
        passend = sorted(
            (e for e in eigene
             if ueberlappung(e[2], (von, bis)) and any(
                 umfasst(n, e[2])
                 or ueberlappung(n, (von, bis)) and umfasst(huelle(n, (von, bis)), e[2])
                 for n in belegt)),
            key=lambda e: -math.inf if e[2][0] is None else e[2][0],
        )  # fmt: skip
        if passend:  # etwa 1701–1918 und 1918–1947: Die Quelle fasst beides zusammen
            for index, _ref, _zeit in passend:
                if index in frei:
                    frei.remove(index)
            stelle = 0
            ende = passend[-1][2][1]
            if None not in (ende, bis) and bis - ende > JAHR:
                stelle = -1  # am Ende verlängern
            index, ref, zeit = passend[stelle]
            neu = erweitert(zeit, (von, bis))
            if len(passend) > 1:
                neu = (zeit[0], neu[1]) if stelle else (neu[0], zeit[1])
            alt = Date(ref.get_date_object())
            andere = [z for i, _r, z in eigene if i != index]
            if all(
                n == z or None not in (n, z) and abs(n - z) <= JAHR for n, z in zip(neu, zeit)
            ) or any(ueberlappung(neu, z) > ueberlappung(zeit, z) for z in andere):
                self.gedeckt[(gov_id, *eintrag)] = [Date(e[1].get_date_object()) for e in passend]
                return True, None
            datum = als_datum(*neu)
            return True, Aktion(
                place.handle, bezeichnung(place), _("Change period"), zeit_text(alt),
                "%s, %s" % (self._zielname(ziel), zeit_text(datum)), False,
                self._mache_zeitraum(
                    handle, alt, datum, self._quellenlinks(gov_id, ziel, von, bis)
                ),
                _("Your date fits the names of the enclosing place. It would only be extended."),
                (gov_id, *eintrag),
            )  # fmt: skip
        for index, ref, zeit in eigene:
            if index not in frei and umfasst(zeit, (von, bis)):
                self.gedeckt[(gov_id, *eintrag)] = [Date(ref.get_date_object())]
                return True, None
        return False, None

    def _namen_anpassen(self, obj, place):
        """Namen, die schon am Ort stehen: nur ihr Zeitraum lässt sich anpassen"""
        ergebnis = []
        for wert in dict.fromkeys(norm(n[0]) for n in sprachen.erlaubte(obj.namen)):
            quelle = [n for n in obj.namen if norm(n[0]) == wert]
            eigene = [
                n for n in place.get_all_names()
                if wert in (norm(n.get_value()), norm(namen.voll(n.get_value())))
            ]  # fmt: skip
            if len(quelle) != 1 or len(eigene) != 1 or tuple(quelle[0][2:4]) == (None, None):
                continue
            name, zeit = eigene[0], tuple(quelle[0][2:4])
            alt = Date(name.get_date_object())
            ist = wirksam(alt)
            if ist is False or not alt.is_empty() and all(
                q is None or e is not None and abs(e - q) <= JAHR for e, q in zip(ist, zeit)
            ):
                continue
            if not alt.is_empty():  # was die Quelle offen lässt, bleibt
                zeit = tuple(e if q is None else q for e, q in zip(ist, zeit))
                if None not in zeit and zeit[0] > zeit[1]:
                    continue
            datum = als_datum(*zeit)
            ergebnis.append(
                Aktion(
                    place.handle, bezeichnung(place), _("Period of the name"),
                    "%s, %s" % (name.get_value(), zeit_text(alt)),
                    "%s, %s" % (name.get_value(), zeit_text(datum)), False,
                    self._mache_namenszeit(name.get_value(), alt, datum),
                    "" if alt.is_empty() else _("You already have a date here."),
                )  # fmt: skip
            )
        return ergebnis

    def _angaben(self, gov_id, place, sicher):
        ergebnis = []
        text = bezeichnung(place)
        if not self.hier.vollstaendig:
            pfade = [u.get_path() for u in place.get_url_list()]
            for link in self.hier.links(gov_id):
                if link.get_path() in pfade:
                    continue
                ergebnis.append(
                    Aktion(
                        place.handle, text, _("Source link"), "", link.get_description(),
                        True, self._mache_url(link),
                        _("Refers to exactly the version of the article that was read."),
                    )  # fmt: skip
                )
            return ergebnis
        obj = self.hier.objekte[gov_id]
        typ, jetzt = self.hier.einordnung.gramps_typ(obj), place.get_type()
        fehlt = int(jetzt) == PT.UNKNOWN
        if (
            int(typ) != PT.UNKNOWN
            and not (int(typ) == PT.CUSTOM and UNGENAU.match(typ.string or ""))
            and (fehlt or int(jetzt) != PT.CUSTOM and jetzt != typ and grund(jetzt) == grund(typ))
        ):
            ergebnis.append(
                Aktion(
                    place.handle, text, _("Type of the place"), str(jetzt),
                    str(typ) if fehlt else _("%s (instead of %s)") % (typ, jetzt),
                    fehlt and sicher, self._mache_art(jetzt, typ),
                    _("Gramps has no type for this place yet.")
                    if fehlt
                    else _(
                        "The source is this specific. Your entry is kept if you do not check "
                        "anything."
                    ),
                )  # fmt: skip
            )
        ergebnis += self._namen_anpassen(obj, place)
        vorhanden = ortsnamen(place)
        for eintrag in sprachen.erlaubte(obj.namen):
            if norm(eintrag[0]) not in vorhanden:
                vorhanden.add(norm(eintrag[0]))
                name = _ortsname(eintrag)
                neu = "%s, %s" % (eintrag[0], zeit_text(name.get_date_object()))
                ergebnis.append(
                    Aktion(
                        place.handle, text, _("Additional name"), "", neu, False,
                        self._mache_name(name),
                    )  # fmt: skip
                )
        if obj.lat and obj.lon and not place.lat and not place.long:
            ergebnis.append(
                Aktion(
                    place.handle, text, _("Coordinates"), _("empty"),
                    "%s / %s" % (obj.lat, obj.lon), sicher,
                    self._mache_lage(obj.lat, obj.lon),
                )  # fmt: skip
            )
        link = self.hier.link(gov_id)
        if link and self.hier.link_fehlt(place):
            ergebnis.append(
                Aktion(
                    place.handle, text, self.hier.linkart, "", gov_id, sicher,
                    self._mache_url(link),
                    _("This way the place is reliably recognized next time."),
                )  # fmt: skip
            )
        pfade = {u.get_path().rstrip("/") for u in place.get_url_list()}
        for adresse in obj.webseiten:
            if adresse.rstrip("/") in pfade:
                continue
            pfade.add(adresse.rstrip("/"))
            url = Url()
            url.set_path(adresse)
            url.set_description(_("Website according to GOV"))
            url.set_type(UrlType.WEB_HOME)
            ergebnis.append(
                Aktion(
                    place.handle, text, _("Website"), "", adresse, False,
                    self._mache_url(url),
                    _(
                        "This is how it is given in GOV. Whether the site still exists has "
                        "not been checked."
                    ),
                )  # fmt: skip
            )
        return ergebnis

    # --- die eigentlichen Änderungen
    @staticmethod
    def _mache_zeitraum(handle, alt, neu, links=()):
        def tun(place, planer):
            for ref in place.get_placeref_list():
                if ref.ref == handle and ref.get_date_object().is_equal(alt):
                    ref.set_date_object(Date(neu))
                    _links_dazu(place, links, planer)
                    return True
            return False

        return tun

    @staticmethod
    def _mache_namenszeit(wert, alt, neu):
        def tun(place, _planer):
            for name in place.get_all_names():
                if name.get_value() == wert and name.get_date_object().is_equal(alt):
                    name.set_date_object(Date(neu))
                    return True
            return False

        return tun

    @staticmethod
    def _mache_ref(ziel, datum, links=()):
        def tun(place, planer):
            handle = planer.sichere_ort(ziel)
            if handle == place.handle or place.handle in vorfahren(planer.db, handle):
                return False  # würde einen Kreis erzeugen
            ref = PlaceRef()
            ref.ref = handle
            ref.set_date_object(Date(datum))
            place.add_placeref(ref)
            _links_dazu(place, links, planer)
            return True

        return tun

    @staticmethod
    def _mache_weg(handle, alt):
        def tun(place, _planer):
            refs = place.get_placeref_list()
            for ref in refs:
                if ref.ref == handle and ref.get_date_object().is_equal(alt):
                    refs.remove(ref)
                    place.set_placeref_list(refs)
                    return True
            return False

        return tun

    @staticmethod
    def _mache_art(jetzt, neu):
        def tun(place, _planer):
            if place.get_type() != jetzt:
                return False
            place.set_type(neu)
            return True

        return tun

    @staticmethod
    def _mache_name(name):
        def tun(place, _planer):
            place.add_alternative_name(name)
            return True

        return tun

    @staticmethod
    def _mache_lage(lat, lon):
        def tun(place, _planer):
            if place.lat or place.long:
                return False
            place.set_latitude(lat)
            place.set_longitude(lon)
            return True

        return tun

    @staticmethod
    def _mache_url(url):
        def tun(place, _planer):
            place.add_url(url)
            return True

        return tun

    def neuer_ort(self, gov_id):
        """Der Ort aus der Quelle, noch ohne Oberorte und nicht gespeichert"""
        obj = self.hier.objekte[gov_id]
        place = Place()
        haupt = obj.hauptname()
        place.set_name(_ortsname(haupt))
        uebrige = sprachen.erlaubte(obj.namen)
        if haupt in uebrige:
            uebrige.remove(haupt)
        for eintrag in uebrige:
            place.add_alternative_name(_ortsname(eintrag))
        typ = self.hier.einordnung.gramps_typ(obj)
        kurz = neuer_name(haupt[0], typ)
        if kurz != haupt[0]:
            place.set_alternative_names([_ortsname(haupt)] + place.get_alternative_names())
            place.get_name().set_value(kurz)
        place.set_title(kurz)
        if namen.reichsform(haupt[0]) and all(
            n.get_date_object().is_empty() for n in place.get_all_names()
        ):
            setze_reichsnamen(place, kurz=namen.KUERZEN)
        place.set_type(typ)
        place.set_latitude(obj.lat)
        place.set_longitude(obj.lon)
        link = self.hier.link(gov_id)
        if link:
            place.add_url(link)
        return place

    def sichere_ort(self, gov_id):
        """Handle des Ortes; legt ihn samt Oberorten an, falls er fehlt."""
        if self.treffer[gov_id].handle:
            return self.treffer[gov_id].handle
        if gov_id in self.neu_angelegt:
            return self.neu_angelegt[gov_id]
        place = self.neuer_ort(gov_id)
        for ziel, von, bis in self.hier.leisten[gov_id]:
            ref = PlaceRef()
            ref.ref = self.sichere_ort(ziel)
            ref.set_date_object(als_datum(von, bis))
            place.add_placeref(ref)
            _links_dazu(place, self._quellenlinks(gov_id, ziel, von, bis), self)
        sortiere_refs(place)
        self.neu_angelegt[gov_id] = self.db.add_place(place, self.trans)
        return self.neu_angelegt[gov_id]

    def ausfuehren(self, aktionen):
        """Ausgewählte Aktionen in einem Schritt (rückgängig machbar)."""
        geaendert = 0
        self.neu_angelegt, self.notizen = {}, set()
        with DbTxn(_("Place hierarchy from ") + self.hier.herkunft, self.db) as self.trans:
            for aktion in aktionen:
                place = ort(self.db, aktion.handle)
                if aktion.tun is None or place is None:
                    continue
                if aktion.tun(place, self):
                    sortiere_refs(place)
                    self.db.commit_place(place, self.trans)
                    geaendert += 1
        return geaendert, len(self.neu_angelegt)


# ---------------------------------------------------------------- Rückgängig
class Rueckgaengig:
    """
    Merkt sich die eigenen Änderungen und nimmt sie über die Verwaltung von
    Gramps zurück. Fremde Änderungen fasst es nie an.
    """

    def __init__(self):
        self.schritte = []  # [(Text, [Transaktionen])]
        self.laeuft = False  # mitten in einer Änderung nichts neu zeichnen

    @staticmethod
    def _liste(db):
        return list(getattr(getattr(db, "undodb", None), "undoq", None) or ())

    def ausfuehren(self, db, text, tun):
        """tun() ausführen und alles, was es ändert, als einen Schritt merken."""
        vorher = {id(t) for t in self._liste(db)}
        self.laeuft = True
        try:
            return tun()
        finally:
            self.laeuft = False
            neu = [t for t in self._liste(db) if id(t) not in vorher]
            neu = [t for t in neu if len(t.get_recnos())]
            if neu:
                self.schritte.append((text, neu))

    def _letzter(self, db):
        """Jüngster eigener Schritt, der noch vollständig zurückzunehmen ist."""
        vorhanden = {id(t) for t in self._liste(db)}
        for schritt in reversed(self.schritte):
            if all(id(t) in vorhanden for t in schritt[1]):
                return schritt
        return None

    def stand(self, db):
        """(Text oder None, Beschreibung einer fremden Änderung danach oder "")"""
        schritt = self._letzter(db)
        if schritt is None:
            return None, ""
        eigene = {id(t) for t in schritt[1]}
        for trans in reversed(self._liste(db)):
            if id(trans) in eigene:
                break
            if len(trans.get_recnos()):
                return schritt[0], trans.get_description() or "?"
        return schritt[0], ""

    def zuruecknehmen(self, db):
        """Letzten eigenen Schritt zurücknehmen; liefert dessen Text oder None."""
        schritt = self._letzter(db)
        if schritt is None or self.stand(db)[1]:
            return None
        offen = {id(t) for t in schritt[1]}
        self.laeuft = True
        try:
            while offen:
                oben = self._liste(db)[-1]
                if not db.undo():
                    return None
                offen.discard(id(oben))
        finally:
            self.laeuft = False
        self.schritte.remove(schritt)
        return schritt[0]


# ---------------------------------------------------------------- Lücken
class Luecke:
    """Zeitraum, in dem Gramps an einem Ort nicht weiterkommt."""

    def __init__(self, ort_handle, art, von, bis, ereignisse):
        self.ort = ort_handle
        self.art = art  # "oberort": keiner gilt, "name": Gramps zeigt ein ?
        self.von = von
        self.bis = bis
        self.ereignisse = ereignisse  # [(Datum, Klasse, Handle, Ort)]

    def zeit(self):
        return kurz_datum(als_datum(self.von, self.bis))


class Verwendung:
    """
    Wann ein Ort verwendet wird und wo dann die Hierarchie abbricht.

    Gramps vergleicht nur den Tageswert eines Datums mit den Zeiträumen
    (Date.match_exact, siehe `wirksam`). Deshalb reicht je Tag eine Prüfung.
    """

    def __init__(self, db, wurzel):
        self.db = db
        self.wurzel = wurzel
        self.tage = defaultdict(list)
        self.ohne_datum = 0
        self.personen, self.familien = set(), set()
        self.unterhalb = defaultdict(int)  # Lücken in enthaltenen Orten
        self.fertig = False
        self._orte = {}
        self._staaten = set()
        self._gaenge = {}

    def mit_neuen_orten(self):
        """Gleiche Verwendungen, aber die Orte frisch aus der Datenbank."""
        neu = Verwendung(self.db, self.wurzel)
        neu.tage, neu.ohne_datum = self.tage, self.ohne_datum
        neu.personen, neu.familien = self.personen, self.familien
        neu.unterhalb.update(
            {h: n for h, n in self.unterhalb.items() if ort(self.db, h)}
        )
        return neu

    @property
    def anzahl(self):
        return sum(len(liste) for liste in self.tage.values())

    def _zeiten(self, handle):
        """(Oberorte mit Zeitraum, Zeiträume der Namen) oder None"""
        if handle not in self._orte:
            place = ort(self.db, handle)
            if place and (grund(place.get_type()) == PT.COUNTRY or handle in OBERSTE):
                self._staaten.add(handle)
            self._orte[handle] = place and (
                [(r.ref, wirksam(r.get_date_object())) for r in place.get_placeref_list()],
                [wirksam(n.get_date_object()) for n in place.get_all_names()],
            )
        return self._orte[handle]

    def gang(self, handle, tag):
        """Weg nach oben an diesem Tag: (Orte, [(Ort, Art der Lücke)])"""
        if (handle, tag) in self._gaenge:
            return self._gaenge[handle, tag]

        def gilt(zeit):
            return (
                zeit is not False
                and (zeit[0] is None or zeit[0] <= tag)
                and (zeit[1] is None or tag <= zeit[1])
            )

        weg, fehler, stelle = [], [], handle
        while stelle not in weg and self._zeiten(stelle):
            weg.append(stelle)
            oben, namen = self._zeiten(stelle)
            if not any(gilt(z) for z in namen):
                fehler.append((stelle, "name"))
            weiter = next((ref for ref, zeit in oben if gilt(zeit)), None)
            if weiter is None:
                # ein Staat braucht keinen Oberort, auch wenn er früher einen hatte
                if oben and stelle not in self._staaten:
                    fehler.append((stelle, "oberort"))
                break
            stelle = weiter
        self._gaenge[handle, tag] = weg, fehler
        return weg, fehler

    def _merke(self, handle, datum, klasse, eigner):
        """Eine Verwendung einordnen; True, wenn sie zum gewählten Ort führt."""
        tag = datum.sortval - SDN_NULL
        if not datum.sortval or tag < 1:
            self.ohne_datum += 1
            return True
        if handle != self.wurzel:
            weg, fehler = self.gang(handle, tag)
            if self.wurzel not in weg:
                for stelle, _art in fehler:
                    self.unterhalb[stelle] += 1
                return False
        self.tage[tag].append((datum, klasse, eigner, handle))
        return True

    def sammeln(self):
        """
        Alle Verwendungen des Ortes und der darin liegenden Orte suchen. Läuft in
        kleinen Schritten (yield), damit das Fenster bedienbar bleibt.
        """
        db, offen, gesehen = self.db, [self.wurzel], {self.wurzel}
        while offen:
            handle = offen.pop()
            for klasse, eigner in list(db.find_backlink_handles(handle)):
                yield
                if klasse == "Place":
                    if eigner not in gesehen:
                        gesehen.add(eigner)
                        offen.append(eigner)
                elif klasse == "Event":
                    if not db.has_event_handle(eigner):
                        continue
                    ereignis = db.get_event_from_handle(eigner)
                    if self._merke(handle, ereignis.get_date_object(), klasse, eigner):
                        for art, wer in db.find_backlink_handles(
                            eigner, ["Person", "Family"]
                        ):
                            (self.personen if art == "Person" else self.familien).add(wer)
                elif klasse in ("Person", "Family"):  # Verordnungen mit Ort
                    person = klasse == "Person"
                    if not (db.has_person_handle if person else db.has_family_handle)(
                        eigner
                    ):
                        continue
                    lesen = db.get_person_from_handle if person else db.get_family_from_handle
                    for eintrag in lesen(eigner).get_lds_ord_list():
                        if eintrag.get_place_handle() == handle and self._merke(
                            handle, eintrag.get_date_object(), klasse, eigner
                        ):
                            (self.personen if person else self.familien).add(eigner)
        self.fertig = True

    def _fehler(self, tag, ganz):
        """Lücken an diesem Tag; Orte in 'ganz' brauchen immer einen Oberort"""
        weg, fehler = self.gang(self.wurzel, tag)
        ende = weg[-1] if weg else None
        if ganz and ende in ganz and ende not in self._staaten:
            if (ende, "oberort") not in fehler:
                return fehler + [(ende, "oberort")]
        return fehler

    def luecken(self, ganz=None):
        """
        Lücken des gewählten Ortes und seiner Oberorte, zeitlich geordnet. Mit 'ganz'
        (Menge von Orten) vom Jahr 1 bis heute, sonst nur, soweit etwas eingetragen ist.
        """
        anfaenge, enden = set(), set()
        for handle in {self.wurzel} | vorfahren(self.db, self.wurzel):
            oben, namen = self._zeiten(handle) or ((), ())
            for zeit in [z for _r, z in oben] + list(namen):
                if zeit and zeit[0] is not None:
                    anfaenge.add(max(1, zeit[0]))
                if zeit and zeit[1] is not None:
                    enden.add(max(1, zeit[1] + 1))
        grenzen = sorted(anfaenge | enden)
        if grenzen:
            abschnitte = [(a, b - 1) for a, b in zip(grenzen, grenzen[1:])]
            # davor und danach nur, wenn dort etwas eingetragen ist oder verwendet wird
            if grenzen[0] > 1 and (
                ganz or grenzen[0] in enden or (self.tage and min(self.tage) < grenzen[0])
            ):
                abschnitte.insert(0, (None, grenzen[0] - 1))
            if ganz or grenzen[-1] in anfaenge or (self.tage and max(self.tage) >= grenzen[-1]):
                abschnitte.append((grenzen[-1], None))
        else:
            abschnitte = [(None, None)]
        ergebnis, offen = [], {}
        for von, bis in abschnitte:
            fehler = self._fehler(von or bis or 1, ganz)
            for schluessel in fehler:
                if schluessel in offen:
                    offen[schluessel].bis = bis
                else:
                    offen[schluessel] = Luecke(*schluessel, von, bis, [])
                    ergebnis.append(offen[schluessel])
            offen = {s: l for s, l in offen.items() if s in fehler}
        for tag in sorted(self.tage):
            for schluessel in self._fehler(tag, ganz):
                for luecke in ergebnis:
                    if (
                        (luecke.ort, luecke.art) == schluessel
                        and (luecke.von is None or luecke.von <= tag)
                        and (luecke.bis is None or tag <= luecke.bis)
                    ):
                        luecke.ereignisse += self.tage[tag]
        # Jahresgrenzen ohne betroffene Ereignisse sind keine echte Lücke
        return [
            l
            for l in ergebnis
            if l.ereignisse or l.von is None or l.bis is None or l.bis - l.von >= JAHR
        ]

    def text(self, luecken):
        """Ein Satz zur Verwendung und zu den Lücken."""

        def zahl(anzahl, eins, viele):
            return "%d %s" % (anzahl, eins if anzahl == 1 else viele)

        teile = []
        if self.tage:
            jahre = [
                datetime.date.fromordinal(min(t, 3652059)).year
                for t in (min(self.tage), max(self.tage))
            ]
            teile.append(
                _("Used in %s: %s, %s, %s.")
                % (
                    "%d–%d" % tuple(jahre) if jahre[0] != jahre[1] else jahre[0],
                    zahl(self.anzahl, _("event"), _("events")),
                    zahl(len(self.personen), _("person"), _("persons")),
                    zahl(len(self.familien), _("family"), _("families")),
                )
            )
        elif not self.ohne_datum:
            teile.append(_("Is not used in any event."))
        if self.ohne_datum:
            teile.append(
                _("%s without a date, cannot be checked.")
                % zahl(self.ohne_datum, _("event"), _("events"))
            )
        betroffen = {(e[1], e[2]) for l in luecken for e in l.ereignisse}
        oben = self._zeiten(self.wurzel)
        if oben and not oben[0]:
            teile.append(_("No enclosing place entered."))
        elif betroffen:
            teile.append(
                _("For %s the hierarchy is incomplete.")
                % zahl(len(betroffen), _("event"), _("events", "dative"))
            )
        elif luecken:
            teile.append(_("There are gaps, but no event is affected."))
        else:
            teile.append(_("No gaps in time."))
        if self.unterhalb:
            namen = sorted(self.unterhalb, key=self.unterhalb.get, reverse=True)
            teile.append(
                _("Also gaps in enclosed places: %s%s.")
                % (
                    ", ".join(bezeichnung(ort(self.db, h)) for h in namen[:3]),
                    " …" if len(namen) > 3 else "",
                )
            )
        return " ".join(teile)


# ---------------------------------------------------------------- Prüfung
FEHLER = _("Error")
WARNUNG = _("Warning")
HINWEIS = _("Note", "severity")


class Befund:
    def __init__(self, stufe, place, text, vorschlag, tun=None):
        self.stufe = stufe
        self.handle = place.handle
        self.ort = bezeichnung(place)
        self.text = text
        self.vorschlag = vorschlag
        self.gleiche = []  # Handles gleichnamiger Orte
        self.wechsel = None  # (bleibt, geht, Wechsel), siehe oh_umbenannt
        self.adresse = None  # Fundstelle zum Nachlesen
        self.tun = tun  # tun(place) -> True, wenn geändert
        self.an = tun is not None


def _ordnen(place):
    sortiere_refs(place)
    return True


def _grenzen(place):
    geaendert = False
    for eintrag in place.get_placeref_list() + place.get_all_names():
        datum = eintrag.get_date_object()
        soll = gemeint(datum)
        if soll and soll != wirksam(datum):
            neu = als_datum(*soll)
            neu.set_quality(datum.get_quality())
            eintrag.set_date_object(neu)
            geaendert = True
    return geaendert


def _fassbar(datum):
    """Nur klare Zeiträume; „um 1850“, „zwischen …“ und Geschätztes bleiben, wie sie sind."""
    return (
        datum.get_quality() == Date.QUAL_NONE
        and datum.get_calendar() == Date.CAL_GREGORIAN
        and datum.get_modifier()
        in (Date.MOD_SPAN, Date.MOD_BEFORE, Date.MOD_AFTER, Date.MOD_FROM, Date.MOD_TO)
        and gemeint(datum) not in (False, (None, None))
    )


def _zeigt(eintraege):
    """[(Oberort, von, bis)] so, wie Gramps sie zeigt: Der erste passende gewinnt."""
    inf = math.inf
    liste = [
        (h, -inf if z[0] is None else z[0], inf if z[1] is None else z[1])
        for h, z in eintraege
        if z
    ]
    grenzen = sorted({e[1] for e in liste} | {e[2] + 1 for e in liste})
    ergebnis = []
    for start in grenzen:
        ziel = next((h for h, v, b in liste if v <= start <= b), None)
        if not ergebnis or ergebnis[-1][1] != ziel:
            ergebnis.append((start, ziel))
    return ergebnis


def zusammenfassbar(place):
    """
    Zuordnungen zum selben Oberort, die nahtlos anschließen oder sich überschneiden:
    [([Zuordnungen], (von, bis))]. Lücken bleiben Lücken, auch eintägige. Es zählt nur,
    was an keinem Tag etwas daran ändert, welchen Oberort Gramps zeigt.
    """
    refs = place.get_placeref_list()
    gruppen = defaultdict(list)
    for ref in refs:
        if _fassbar(ref.get_date_object()):
            gruppen[ref.ref].append((gemeint(ref.get_date_object()), ref))
    ergebnis = []
    for liste in gruppen.values():
        liste.sort(key=lambda e: -math.inf if e[0][0] is None else e[0][0])
        bloecke = []
        for (von, bis), ref in liste:
            if bloecke:
                (anfang, ende), teile = bloecke[-1]
                if ende is None or von is None or von <= ende + 1:
                    neu = None if None in (ende, bis) else max(ende, bis)
                    bloecke[-1] = ((anfang, neu), teile + [ref])
                    continue
            bloecke.append(((von, bis), [ref]))
        ergebnis += [(teile, zeit) for zeit, teile in bloecke if len(teile) > 1]
    vorher = [(r, r.ref, gemeint(r.get_date_object())) for r in refs]
    sicher = []
    for teile, zeit in ergebnis:
        nachher = [
            (r, h, zeit if r is teile[0] else z)
            for r, h, z in vorher
            if not any(r is t for t in teile[1:])
        ]
        if _zeigt([e[1:] for e in vorher]) == _zeigt([e[1:] for e in nachher]):
            sicher.append((teile, zeit))
            vorher = nachher
    return sicher


def _rand(teile, tag, ende):
    """
    Anfang oder Ende (Tag, Monat, Jahr) so genau, wie es in Gramps steht. Bei „von … bis …“
    wörtlich, sonst aus der Grenze berechnet („vor 1.1.1919“ endet am 31.12.1918).
    """
    moeglich = []
    for ref in teile:
        datum = ref.get_date_object()
        if gemeint(datum)[1 if ende else 0] != tag:
            continue
        if datum.is_compound():
            wert = datum.get_stop_date() if ende else datum.get_start_date()
            moeglich.append(tuple(wert[:3]))
        else:
            dat = datetime.date.fromordinal(tag)
            tag_da, monat_da = datum.get_day(), datum.get_month()
            moeglich.append((dat.day if tag_da else 0, dat.month if monat_da else 0, dat.year))
    return max(moeglich, key=lambda w: (w[0] > 0, w[1] > 0))


def fasse_datum(teile, zeit):
    """
    Datum für zusammengefasste Zuordnungen. Tag und Monat am Anfang und am Ende bleiben
    stehen, auch der 1.1. und der 31.12., die `als_datum` zum bloßen Jahr kürzt.
    """
    von, bis = zeit
    datum = Date()
    if None not in zeit:
        werte = _rand(teile, von, False) + (False,) + _rand(teile, bis, True) + (False,)
        datum.set(Date.QUAL_NONE, Date.MOD_SPAN, Date.CAL_GREGORIAN, werte)
    elif bis is not None:
        tag, monat, _jahr = _rand(teile, bis, True)
        dat = datetime.date.fromordinal(bis + 1)
        werte = (dat.day if tag else 0, dat.month if monat else 0, dat.year, False)
        datum.set(Date.QUAL_NONE, Date.MOD_BEFORE, Date.CAL_GREGORIAN, werte)
    else:
        return als_datum(von, bis)  # „nach 31.12.1849“ nennt den Tag immer
    return datum if wirksam(datum) == tuple(zeit) else als_datum(von, bis)


def _fasse_zusammen(handle):
    def tun(place):
        weg = []
        for teile, zeit in zusammenfassbar(place):
            if zeit == (None, None):
                continue  # „ohne Datum“ würde den fehlenden Anfang nur verstecken
            if teile[0].ref == handle:
                teile[0].set_date_object(fasse_datum(teile, zeit))
                weg += teile[1:]
        place.set_placeref_list(
            [r for r in place.get_placeref_list() if not any(r is w for w in weg)]
        )
        return bool(weg)

    return tun


def _tote_refs(db):
    def tun(place):
        refs = place.get_placeref_list()
        gut = [r for r in refs if db.has_place_handle(r.ref)]
        place.set_placeref_list(gut)
        return len(gut) != len(refs)

    return tun


def _beispiele(texte):
    texte = list(dict.fromkeys(texte))
    return "; ".join(texte[:3]) + (" …" if len(texte) > 3 else "")


def _tag_text(tag):
    dat = datetime.date.fromordinal(int(tag))
    return "%02d.%02d.%d" % (dat.day, dat.month, dat.year)


def pruefe_ort(db, place, zeiten_pruefen=True, bekannt=None):
    """
    Einen Ort prüfen und Verbesserungen vorschlagen. Ohne zeiten_pruefen entfallen
    Lücken und Ereignisse, die im Diagramm schon `Verwendung` zeigt. 'bekannt': siehe `vorfahren`.
    """
    befunde = []
    refs = place.get_placeref_list()
    typ = grund(place.get_type())

    if any(not db.has_place_handle(r.ref) for r in refs):
        befunde.append(
            Befund(
                FEHLER, place, _("Refers to a deleted enclosing place."),
                _("Remove reference"), _tote_refs(db),
            )  # fmt: skip
        )
        refs = [r for r in refs if db.has_place_handle(r.ref)]
    if place.handle in vorfahren(db, place.handle, bekannt):
        befunde.append(
            Befund(
                FEHLER, place, _("The place encloses itself (circular reference)."),
                _("Correct the assignment by hand"),
            )  # fmt: skip
        )
    if typ == PT.UNKNOWN:
        befunde.append(
            Befund(WARNUNG, place, _("No place type given."), _("Add type"))
        )
    if not refs and typ != PT.COUNTRY and place.handle not in OBERSTE:
        befunde.append(
            Befund(
                WARNUNG, place, _("No enclosing place, the hierarchy ends here."),
                _("Add an enclosing place, e.g. on the “Build from GOV” tab"),
            )  # fmt: skip
        )

    # Größenordnung
    rang = RANG.get(typ)
    for ref in refs:
        oben = db.get_place_from_handle(ref.ref)
        rang_oben = RANG.get(grund(oben.get_type()))
        if rang and rang_oben and rang_oben - rang >= 2:
            befunde.append(
                Befund(
                    WARNUNG, place,
                    _("According to the entry, %s lies in %s (%s). That is the smaller level.")
                    % (place.get_type(), bezeichnung(oben), oben.get_type()),
                    _("Check type or assignment"),
                )  # fmt: skip
            )

    # Reihenfolge
    datiert = [r for r in refs if not r.get_date_object().is_empty()]
    undatiert = [r for r in refs if r.get_date_object().is_empty()]
    if undatiert and datiert and refs.index(undatiert[0]) < len(datiert):
        befunde.append(
            Befund(
                FEHLER, place,
                _(
                    "An undated enclosing place comes before dated ones. Gramps always takes "
                    "the first match, so the dated ones after it never apply."
                ),
                _("Dated ones first, undated one at the end"), _ordnen,
            )  # fmt: skip
        )
    if len(undatiert) > 1:
        befunde.append(
            Befund(
                WARNUNG, place,
                _("%d enclosing places without a date. Only the first one is used.")
                % len(undatiert),
                _("Add periods"),
            )  # fmt: skip
        )

    # Grenzjahre
    falsch = [
        e.get_date_object()
        for e in refs + place.get_all_names()
        if gemeint(e.get_date_object())
        and gemeint(e.get_date_object()) != wirksam(e.get_date_object())
    ]
    if falsch:
        neu = [als_datum(*gemeint(d)) for d in falsch]
        befunde.append(
            Befund(
                WARNUNG, place,
                _("In Gramps the boundary date itself does not count in “%s”.")
                % _beispiele(zeit_text(d) for d in falsch),
                _("Write as “%s”") % _beispiele(zeit_text(d) for d in neu),
                _grenzen,
            )  # fmt: skip
        )
    for ref in datiert:
        datum = ref.get_date_object()
        if wirksam(datum) is False or datum.get_modifier() == Date.MOD_NONE:
            befunde.append(
                Befund(
                    WARNUNG, place,
                    _("An assignment with the date “%s” does not apply to a period.")
                    % zeit_text(datum),
                    _("Enter as a period “from … to …”"),
                )  # fmt: skip
            )

    # Mehrere Zeiträume beim selben Oberort
    je_ort = defaultdict(list)
    for teile, zeit in zusammenfassbar(place):
        if zeit == (None, None):
            if db.has_place_handle(teile[0].ref):
                befunde.append(
                    Befund(
                        HINWEIS, place,
                        _(
                            "At %s the beginning is missing: “%s” also applies to all "
                            "centuries before."
                        )
                        % (
                            bezeichnung(db.get_place_from_handle(teile[0].ref)),
                            zeit_text(teile[0].get_date_object()),
                        ),
                        _("Enter since when the place belonged to it"),
                    )  # fmt: skip
                )
            continue
        je_ort[teile[0].ref].append((teile, zeit))
    for handle, bloecke in je_ort.items():
        if not db.has_place_handle(handle):
            continue
        fund = Befund(
            HINWEIS, place,
            _("Several periods at %s fit together without a gap: %s.")
            % (
                bezeichnung(db.get_place_from_handle(handle)),
                "; ".join(
                    " + ".join(zeit_text(r.get_date_object()) for r in teile)
                    for teile, _zeit in bloecke
                ),
            ),
            _("Combine to “%s”")
            % _("” and “").join(zeit_text(fasse_datum(*b)) for b in bloecke),
            _fasse_zusammen(handle),
        )  # fmt: skip
        fund.an = False  # Eingriff in eigene Datumsangaben
        befunde.append(fund)

    # Überschneidungen und Lücken
    zeiten = sorted(
        (
            (gemeint(r.get_date_object()), r)
            for r in datiert
            if gemeint(r.get_date_object())
        ),
        key=lambda z: -math.inf if z[0][0] is None else z[0][0],
    )
    for nummer, (zeit, ref) in enumerate(zeiten):
        for zeit2, ref2 in zeiten[nummer + 1 :]:
            if ueberlappung(zeit, zeit2) > JAHR and ref.ref != ref2.ref:
                befunde.append(
                    Befund(
                        WARNUNG, place,
                        _("Two enclosing places at the same time: %s (%s) and %s (%s).")
                        % (
                            bezeichnung(db.get_place_from_handle(ref.ref)),
                            zeit_text(ref.get_date_object()),
                            bezeichnung(db.get_place_from_handle(ref2.ref)),
                            zeit_text(ref2.get_date_object()),
                        ),
                        _("Delimit periods"),
                    )  # fmt: skip
                )
    if zeiten_pruefen and not undatiert:
        ende = None
        for zeit, _ref in zeiten:
            von, bis = zeit
            if ende is not None and von is not None and von - ende > JAHR:
                befunde.append(
                    Befund(
                        WARNUNG, place,
                        _("Gap: between %s and %s the enclosing place is missing.")
                        % (_tag_text(ende), _tag_text(von)),
                        _("Add period"),
                    )  # fmt: skip
                )
            ende = math.inf if bis is None else max(ende or bis, bis)

    # Namen
    namen = place.get_all_names()
    if namen[0].get_date_object().is_empty() and any(
        not n.get_date_object().is_empty() and n.get_language() == namen[0].get_language()
        # nur in einem Jahr so geschrieben: kein Zeitraum des Namens
        and n.get_date_object().get_modifier()
        not in (Date.MOD_NONE, Date.MOD_ABOUT, Date.MOD_RANGE)
        for n in namen[1:]
    ):
        befunde.append(
            Befund(
                WARNUNG, place,
                _(
                    "The main name has no date, but additional names do. That is why Gramps "
                    "always shows the main name."
                ),
                _("Give the main name a period as well"),
            )  # fmt: skip
        )

    # Ereignisse gegen die Zeiträume halten
    if not zeiten_pruefen:
        return befunde
    ohne_datum, ohne_ort = 0, []
    for _klasse, handle in db.find_backlink_handles(place.handle, ["Event"]):
        datum = db.get_event_from_handle(handle).get_date_object()
        if not datum.sortval:
            ohne_datum += 1
            continue
        kette = [place]
        gesehen = {place.handle}
        while True:
            oben = kette[-1].get_placeref_list()
            ziel = next(
                (
                    r.ref
                    for r in oben
                    if r.get_date_object().is_empty()
                    or datum.match_exact(r.get_date_object())
                ),
                None,
            )
            if ziel in gesehen or ort(db, ziel) is None:
                if oben and ziel is None:
                    ohne_ort.append(
                        _("%s at %s") % (zeit_text(datum), bezeichnung(kette[-1]))
                    )
                break
            gesehen.add(ziel)
            kette.append(ort(db, ziel))
    if ohne_ort:
        befunde.append(
            Befund(
                WARNUNG, place,
                _("For %d event(s) the hierarchy breaks off because no period matches: %s.") % (len(ohne_ort), _beispiele(ohne_ort)),
                _("Add periods at the place mentioned"),
            )  # fmt: skip
        )
    if ohne_datum and datiert and not undatiert:
        befunde.append(
            Befund(
                HINWEIS, place,
                _(
                    "%d event(s) without a date. Gramps cannot determine the matching "
                    "enclosing place for them."
                ) % ohne_datum,
                _("Give the events an approximate date"),
            )  # fmt: skip
        )
    return befunde


def verbessern(db, befunde):
    """Ausgewählte Korrekturen in einem Schritt ausführen."""
    anzahl = 0
    with DbTxn(_("Improve place hierarchy"), db) as trans:
        for befund in befunde:
            place = ort(db, befund.handle)
            if befund.tun and place and befund.tun(place):
                db.commit_place(place, trans)
                anzahl += 1
    return anzahl


# ---------------------------------------------------------------- Doppelte
class Paar:
    def __init__(self, behalten, weg, guete, grund):
        self.behalten = behalten
        self.weg = weg
        self.guete = guete
        self.grund = grund
        self.an = guete == SICHER
        self.wechsel = None  # nur umbenannt, siehe oh_umbenannt
        self.loesen = False  # einer liegt im anderen, diese Zuordnung entfällt


def finde_doppelte(db, schritt=None):
    """Vermutlich doppelte Orte suchen."""
    nach_name = defaultdict(set)
    infos, nutzung, kennungen = {}, {}, {}
    nach_gov = defaultdict(set)
    for place in db.iter_places():
        infos[place.handle] = place
        kennungen[place.handle] = gov_kennung(place)
        if kennungen[place.handle]:
            nach_gov[kennungen[place.handle]].add(place.handle)
        # Hausnummern nur je Oberort sammeln, "12" gibt es in jedem Dorf
        klein = grund(place.get_type()) in KLEINSTE
        for name in ortsnamen(place):
            if klein:
                for ref in place.get_placeref_list():
                    nach_name[(name, ref.ref)].add(place.handle)
            else:
                nach_name[name].add(place.handle)
        if schritt:
            schritt()
    namen = {h: ortsnamen(p) for h, p in infos.items()}
    eltern = {
        h: {r.ref for r in p.get_placeref_list() if r.ref in infos}
        for h, p in infos.items()
    }

    def benutzt(handle):
        if handle not in nutzung:
            nutzung[handle] = sum(1 for _x in db.find_backlink_handles(handle))
        return nutzung[handle]

    paare, gesehen = [], set()
    for gruppe in list(nach_gov.values()) + list(nach_name.values()):
        liste = sorted(gruppe)
        for index, eins in enumerate(liste):
            for zwei in liste[index + 1 :]:
                if (eins, zwei) in gesehen:
                    continue
                gesehen.add((eins, zwei))
                urteil = _vergleiche(infos, namen, eltern, kennungen, eins, zwei)
                if urteil is None:
                    continue
                if zwei in vorfahren(db, eins) or eins in vorfahren(db, zwei):
                    continue
                if benutzt(zwei) > benutzt(eins):
                    paare.append(Paar(zwei, eins, *urteil))
                else:
                    paare.append(Paar(eins, zwei, *urteil))
    # große Gebiete zuerst, damit deren Unterorte danach zusammenpassen
    paare.sort(
        key=lambda p: (
            [SICHER, WAHRSCHEINLICH, PRUEFEN].index(p.guete),
            RANG.get(grund(infos[p.behalten].get_type()), 6),
            infos[p.behalten].get_name().get_value(),
        )
    )
    return paare


def _vergleiche(infos, namen, eltern, kennungen, eins, zwei):
    p1, p2 = infos[eins], infos[zwei]
    gov1, gov2 = kennungen[eins], kennungen[zwei]
    if gov1 and gov2:
        return (SICHER, _("same GOV ID")) if gov1 == gov2 else None
    if not vertraeglich(p1.get_type(), p2.get_type()):
        return None
    gleiche_eltern = bool(eltern[eins] & eltern[zwei])
    if grund(p1.get_type()) in KLEINSTE or grund(p2.get_type()) in KLEINSTE:
        # Hausnummern nur innerhalb desselben Ortes vergleichen
        if gleiche_eltern and p1.get_type() == p2.get_type():
            return (SICHER, _("same name in the same enclosing place"))
        return None
    weite = abstand_km(p1.lat, p1.long, p2.lat, p2.long)
    gross = RANG.get(grund(p1.get_type()), 6) <= 5
    if weite is not None and weite > 25 and not gross:
        return None
    gleicher_typ = p1.get_type() == p2.get_type()
    if gleiche_eltern and gleicher_typ:
        return (SICHER, _("same name and type in the same enclosing place"))
    if weite is not None and weite <= 3 and gleicher_typ:
        return (SICHER, _("same name and type, same location"))
    oben1 = {n for h in eltern[eins] for n in namen[h]}
    oben2 = {n for h in eltern[zwei] for n in namen[h]}
    if gleiche_eltern or oben1 & oben2:
        return (WAHRSCHEINLICH, _("same name, enclosing place with the same name"))
    if weite is not None and weite <= 3:
        return (WAHRSCHEINLICH, _("same name, same location"))
    if grund(p1.get_type()) == PT.COUNTRY == grund(p2.get_type()):
        return (WAHRSCHEINLICH, _("country with the same name"))
    if not oben1 or not oben2:
        return (PRUEFEN, _("same name, one of them has no enclosing place"))
    return None


def _refs_bereinigen(place):
    """Selbstverweise und wortgleiche Zuordnungen entfernen."""
    alt = place.get_placeref_list()
    neu = []
    for ref in alt:
        if ref.ref == place.handle:
            continue
        if any(
            r.ref == ref.ref and r.get_date_object().is_equal(ref.get_date_object())
            for r in neu
        ):
            continue
        neu.append(ref)
    place.set_placeref_list(neu)
    sortiere_refs(place)
    return [r.serialize() for r in place.get_placeref_list()] != [
        r.serialize() for r in alt
    ]


def zusammenfuehren(dbstate, paare, schritt=None):
    """Ausgewählte Paare verschmelzen; nichts vom zweiten Ort geht verloren."""
    db = dbstate.db
    ersatz, betroffen, umbenannt, anzahl = {}, set(), [], 0

    def aktuell(handle):
        while handle in ersatz:
            handle = ersatz[handle]
        return handle

    for paar in paare:
        if schritt:
            schritt()
        ziel, weg = aktuell(paar.behalten), aktuell(paar.weg)
        if ziel == weg or not ort(db, ziel) or not ort(db, weg):
            continue
        if (paar.wechsel or paar.loesen) and trennbar(db, ziel, weg):
            _loese(db, ziel, weg)
        if weg in vorfahren(db, ziel) or ziel in vorfahren(db, weg):
            continue
        bleibt, geht = ort(db, ziel), ort(db, weg)
        # Gramps übernimmt diese Felder beim Verschmelzen nicht
        if not bleibt.lat and not bleibt.long:
            bleibt.set_latitude(geht.lat)
            bleibt.set_longitude(geht.long)
        if not bleibt.get_code():
            bleibt.set_code(geht.get_code())
        if grund(bleibt.get_type()) == PT.UNKNOWN:
            bleibt.set_type(geht.get_type())
        kennung = gov_kennung(geht)
        if kennung and gov_kennung(bleibt) is None:
            bleibt.add_url(gov_link(kennung))
        betroffen |= {
            h for _k, h in db.find_backlink_handles(weg, ["Place"]) if h != weg
        }
        MergePlaceQuery(dbstate, bleibt, geht).execute()
        ersatz[weg] = ziel
        betroffen.add(ziel)
        if paar.wechsel:
            umbenannt.append((ziel, paar.wechsel))
        anzahl += 1
    with DbTxn(_("Clean up duplicate assignments"), db) as trans:
        for handle in {aktuell(h) for h in betroffen}:
            place = ort(db, handle)
            if place is None:
                continue
            geaendert = _refs_bereinigen(place)
            alle = [n.get_value() for n in place.get_all_names()]
            if handle in ersatz.values() and all(
                n.get_date_object().is_empty() for n in place.get_all_names()
            ):
                # das Reich mit und ohne „Deutscher Nation“: jeder Name in seiner Zeit
                if {namen.REICH, namen.NATION} <= {namen.reichsform(n) for n in alle}:
                    setze_reichsnamen(place, kurz=any(n.startswith("HRR") for n in alle))
                    geaendert = True
            for ziel, wechsel in umbenannt:
                if aktuell(ziel) == handle and wechsel.jahr:
                    setze_namensfolge(place, wechsel.frueher, wechsel.spaeter, wechsel.jahr)
                    geaendert = True
            if geaendert:
                db.commit_place(place, trans)
    return anzahl
