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
"""
Ariadne Datenbank: öffentliche Ortsdatenbank auf GitHub als Quelle (ohne GTK). Auf dem PC
liegt eine Kopie, damit es auch ohne Internet geht. Geladen wird nur, was sich geändert hat.
"""

import collections
import hashlib
import json
import os
import re
import subprocess
import time

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import PlaceType, Url, UrlType

import oh_kern as kern
import oh_namen as namen
import oh_wiki as wiki

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

PT = PlaceType
NAME = _("Ariadne Database")
SEITE = "https://github.com/Woody-68/Woodys-Orte"
# zweiter Name, falls das Projekt umbenannt wird
ROH = tuple(
    "https://raw.githubusercontent.com/Woody-68/%s/main/" % n
    for n in ("Woodys-Orte", "Ariadne-Datenbank")
)
LIZENZ = _("Ariadne Database (github.com/Woody-68/Woodys-Orte), CC BY-SA 4.0")
FORMAT = 1
GRUNDLAGE = ("daten/welt.json", "daten/historische-staaten.json")  # immer dabei
DATEI = re.compile(r"daten/([a-z0-9-]+)\.json")
KENNUNG = re.compile(r"ARI\d{7}")
BEITRAGENDER = re.compile(r"B\d{4}")  # Kennzeichen an einer Angabe
GEPRUEFT = "geprueft"  # Auswahl: nur ganz geprüfte Orte
TAG = 24 * 3600  # so oft wird nach neuen Daten gesehen
EIGEN = "ort"  # der gewählte Ort, wenn Ariadne ihn selbst nicht kennt

# Art in Ariadne -> (Gramps-Typ, Genauigkeit). Gelten mehrere Oberorte zugleich, zählt
# der mit der größeren Zahl, also das kleinere Gebiet.
ARTEN = {}
for _typ, _zahl, _arten in (
    (None, 0, "Planet"),
    (None, 1, "Kontinent"),
    (PT.COUNTRY, 2, "Staatenbund"),
    (PT.COUNTRY, 3, "Reich|Kaiserreich|Kalifat|historischer Staat|Staat"),
    (PT.COUNTRY, 4, "Königreich|Vizekönigreich|Republik|Sultanat|Khanat|Emirat|Kolonie|"
     "Protektorat|Generalgouvernement|Vasallenstaat|Kreuzfahrerstaat|Beylik"),
    (PT.STATE, 5, "Land|Kronland|Gliedstaat|Historisches Land|Kurfürstentum|Erzherzogtum|"
     "Großherzogtum|Herzogtum|Markgrafschaft|Landgrafschaft|Pfalzgrafschaft|Fürstentum|"
     "Fürstenstaat|Territorium|Hochstift|Erzstift|Fürstbistum|Fürsterzbistum|"
     "Taifa-Königreich|Signoria"),
    (PT.STATE, 6, "Grafschaft|Burggrafschaft|Stadtstaat|Freie Stadt|Reichsstadt|Reichsabtei|"
     "Fürstabtei|Fürstpropstei|Reichsgau"),
    (PT.REGION, 7, "Region|Regierungsbezirk"),
    (PT.COUNTY, 8, "Kreis"),
    (PT.COUNTY, 9, "Politischer Bezirk|Bezirk|Landkreis|Oberamt"),
    (PT.DISTRICT, 10, "Gerichtsbezirk|Herrschaft|Standesherrschaft|Amt|Pflegamt|Vogteiamt"),
    (PT.CITY, 11, "Stadt"),
):  # fmt: skip
    for _art in _arten.split("|"):
        ARTEN[_art] = _typ, _zahl
        if _typ is not None:
            kern.STAMM.setdefault(_art.casefold(), _typ)


def _stufe(art):
    """(Gramps-Art, Größe) einer Art; was die Liste nicht kennt („Dorf“), ordnet der Kern ein"""
    if art in ARTEN:
        return ARTEN[art]
    typ = kern.STANDARD.get(art, kern.STAMM.get(art.casefold()))
    return (typ, 5 + kern.RANG[typ]) if typ in kern.RANG else (None, 5)


KONTINENTAL = ("Planet", "Kontinent")
# Mal eigener Staat, mal Teil eines größeren
WECHSELND = (4, 5)
BEZIRK = re.compile(r"^(?:Politischer )?Bezirk\s+(.+)$")


def sprache():
    """Sprache von Gramps in der Schreibweise der Datenbank, etwa „de“ oder „pt-br“"""
    wert = str(getattr(glocale, "lang", "") or "de").split(".")[0].lower()
    if wert.startswith("pt_br"):
        return "pt-br"
    wert = wert.split("_")[0]
    return wert if re.fullmatch(r"[a-z]{2}", wert) else "de"


class Ort(kern.GovObjekt):
    """Ein Ort der Datenbank in der Form, die Abgleich und Diagramm verstehen"""

    art = zeit = ""
    vorzug = "de"

    def hauptname(self):
        """Der erste Name der Liste gilt, vorher der in der Sprache von Gramps."""
        if not self.namen:
            return (self.id, "", None, None)
        return max(
            self.namen,
            key=lambda n: (kern.sprachen.erlaubt(n[1]), n[1] == self.vorzug),
        )

    def name_am(self, tag):
        haupt = self.hauptname()
        for name in self.namen:
            if name[1] == haupt[1] and name[2:] != (None, None):
                if (name[2] is None or name[2] <= tag) and (name[3] is None or tag <= name[3]):
                    return name[0]
        return haupt[0]


class Einordnung:
    def __init__(self, kontinente=False):
        self.kontinente = kontinente

    @staticmethod
    def name(obj):
        return obj.art

    def passt(self, obj, _art=None):
        return self.kontinente or obj.art not in KONTINENTAL

    @staticmethod
    def genauigkeit(obj, _art=None):
        return _stufe(obj.art)[1]

    @staticmethod
    def gramps_typ(obj):
        typ, zahl = _stufe(obj.art)
        if obj.art in ARTEN and zahl in WECHSELND and typ != PT.REGION:
            typ = PT.COUNTRY if obj.oberst else PT.STATE
        if typ is None:
            return PlaceType((PT.CUSTOM, obj.art))
        if obj.art == "historischer Staat" or kern.STAMM.get(obj.art.casefold()) == PT.CUSTOM:
            return PlaceType(typ)  # „Kolonie“ ist im GOV eine Siedlung
        return kern.genaue_art(obj.art, typ)


def _spanne(angabe):
    return (
        kern.gov_tag(angabe["von"], False) if angabe.get("von") else None,
        kern.gov_tag(angabe["bis"], True) if angabe.get("bis") else None,
    )


def _begrenzt(zeit, *bestand):
    """
    Zeitraum auf die Zeit kürzen, in der es beide Gebiete laut Ariadne gab. Ohne Datum
    bleibt ohne Datum, und bei Widersprüchen bleibt die Angabe, wie sie ist.
    """
    if zeit == (None, None):
        return zeit
    neu = zeit
    for grenze in bestand:
        neu = kern.schnitt(neu, grenze)
        if neu is None:
            return zeit
    # weniger als ein Jahr Unterschied ist nur eine genauere Angabe desselben Jahres
    return tuple(
        a if a is not None and abs(a - n) <= kern.JAHR else n for a, n in zip(zeit, neu)
    )


def bestand(ort):
    """(erster, letzter Tag) des Gebietes, None ist offen"""
    angabe = ort.get("besteht") or {}
    return (None, None) if angabe.get("status") == "abgelehnt" else _spanne(angabe)


def _gueltig(ort, feld):
    return [a for a in ort.get(feld) or () if a.get("status") != "abgelehnt"]


def _woher(angabe, wer=""):
    """Fundstelle einer Angabe als Beleg: (Titel, Adressen)"""
    adresse = angabe.get("quelle") or ""
    titel = _("Information from the publisher")
    if "wikidata.org/" in adresse:
        titel = "Wikidata"
    elif "wikipedia.org/" in adresse:
        titel = "Wikipedia"
    elif adresse:
        titel = adresse.split("/")[2] if "://" in adresse else adresse
    beitrag = _("contributed by %s") % wer if wer else ""
    teile = [titel] + [t for t in (beitrag, angabe.get("hinweis"), angabe.get("status")) if t]
    return ", ".join(teile), adresse if re.match(r"https?://", adresse) else ""


def _angaben(ort):
    """Alle Angaben eines Ortes, auch abweichende"""
    for feld in ("art", "besteht", "lage"):
        if ort.get(feld):
            yield ort[feld]
    for feld in ("namen", "oberorte", "geschichte", "abweichend"):
        yield from ort.get(feld) or ()


def beitragende(index):
    """{Kennzeichen: „Name (Nr. 2)“}; die Nummer unterscheidet gleiche Namen"""
    liste = index.get("beitragende")
    return {
        k: _("%(name)s (no. %(number)d)") % {"name": w.get("name") or "?", "number": int(k[1:])}
        for k, w in (sorted(liste.items()) if isinstance(liste, dict) else ())
        if BEITRAGENDER.fullmatch(k) and isinstance(w, dict)
    }


def zeit_von(ort):
    """Von wann bis wann es das Gebiet gab, als Text"""
    return _zeittext(ort.get("besteht") or {})


def _zeittext(angabe):
    if angabe.get("status") == "abgelehnt":
        return ""
    von, bis = (str(angabe.get(f) or "")[:4].lstrip("0") for f in ("von", "bis"))
    if von and bis:
        return von if von == bis else "%s–%s" % (von, bis)
    return _("from ") + von if von else _("until ") + bis if bis else ""


def _lies_json(pfad):
    with open(pfad, encoding="utf-8") as datei:
        return json.load(datei)


def _pruefe_index(index):
    if not isinstance(index, dict) or not isinstance(index.get("teile"), list):
        raise kern.GovFehler(_("The index of the Ariadne Database cannot be read."))
    if index.get("format") != FORMAT:
        raise kern.GovFehler(
            _("The Ariadne Database has a new format. Please update the plugin.")
        )
    for teil in index["teile"]:
        if not DATEI.fullmatch(str(teil.get("datei"))):
            raise kern.GovFehler(_("The index of the Ariadne Database is faulty."))
    return index


def teile_der_kopie(ordner):
    """[(Datei, Titel, Zahl der Orte)] laut der Kopie auf dem PC, für die Einstellungen"""
    try:
        index = _pruefe_index(_lies_json(os.path.join(ordner, "index.json")))
    except (OSError, ValueError, kern.GovFehler):
        return []
    return [(t["datei"], str(t.get("titel")), t.get("orte")) for t in index["teile"]]


def ist_eigener_ordner(ordner):
    """Liegt hier die Datenbank zum Bearbeiten?"""
    return bool(ordner) and all(
        os.path.isfile(os.path.join(ordner, *teile))
        for teile in (("index.json",), ("werkzeuge", "bearbeiten.py"))
    )


class AriadneQuelle:
    """Kopie der Datenbank auf dem PC; dieselben Fragen wie bei kern.GovQuelle"""

    def __init__(self, ordner, holen=None):
        self.ordner = ordner
        self.holen = holen or (lambda adresse: kern.netz_holen(adresse, _("server of the ") + NAME))
        self.sprache = sprache()
        self.aus = set()  # abgewählte Teile
        self.eigener = ""  # Ordner des Herausgebers, geht der Kopie vor
        self.orte = None
        self.beitragende = {}  # Kennzeichen -> Name mit Nummer
        self.datum = ""
        self._stand = None  # woraus self.orte gelesen wurde
        self._pause = 0

    def einstellen(self, werte):
        self.aus = set(werte.get("ariadne_aus") or ()) - set(GRUNDLAGE)
        eigener = werte.get("ariadne_ordner") or ""
        self.eigener = eigener if ist_eigener_ordner(eigener) else ""
        self._stand = None

    # --- Kopie auf dem PC
    def _pfad(self, name):
        return os.path.join(self.ordner, *name.split("/"))

    def _hole(self, name):
        fehler = None
        for basis in ROH:
            try:
                return self.holen(basis + name)
            except kern.NichtErreichbar:
                raise
            except kern.GovFehler as err:
                fehler = fehler or err
                if "404" not in str(err):
                    break
        raise fehler

    def _schreibe(self, name, daten):
        pfad = self._pfad(name)
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        with open(pfad + ".neu", "wb") as datei:
            datei.write(daten)
        os.replace(pfad + ".neu", pfad)

    def _pruefsumme(self, name):
        try:
            with open(self._pfad(name), "rb") as datei:
                return hashlib.sha256(datei.read()).hexdigest()
        except OSError:
            return None

    def _sprachdatei(self, index, datei):
        """Namen in der Sprache von Gramps; deutsche stehen schon bei den Orten"""
        teil = DATEI.fullmatch(datei)[1]
        if self.sprache == "de" or self.sprache not in (index.get("sprachen") or {}).get(teil, {}):
            return None
        return "sprachen/%s/%s.json" % (teil, self.sprache)

    def _aktualisiere(self, melden):
        """Geändertes holen. Erst wenn alles da ist und stimmt, wird die Kopie ersetzt."""
        melden(NAME)
        roh = self._hole("index.json")
        try:
            index = _pruefe_index(json.loads(roh))
        except ValueError:
            raise kern.GovFehler(_("The index of the Ariadne Database cannot be read."))
        neu = []
        for teil in index["teile"]:
            datei = teil["datei"]
            if datei in self.aus:
                continue
            frisch = self._pruefsumme(datei) != teil.get("sha256")
            if frisch:
                melden("%s: %s" % (NAME, teil.get("titel")))
                daten = self._hole(datei)
                if hashlib.sha256(daten).hexdigest() != teil.get("sha256"):
                    raise kern.GovFehler(
                        _(
                            "The Ariadne Database is being updated right now. Please try "
                            "again in a few minutes."
                        )
                    )
                neu.append((datei, daten))
            name = self._sprachdatei(index, datei)
            if name and (frisch or not os.path.exists(self._pfad(name))):
                neu.append((name, self._hole(name)))
        for name, daten in neu:
            self._schreibe(name, daten)
        self._schreibe("index.json", roh)
        self._schreibe("geprueft", b"")  # das Dateidatum zählt
        if neu:
            self._stand = None

    def _zuletzt(self):
        try:
            return os.path.getmtime(self._pfad("geprueft"))
        except OSError:
            return 0

    def bereite_vor(self, melden=lambda text: None, sofort=False):
        """Daten bereitlegen; liefert einen Hinweis, falls nur die alte Kopie da ist."""
        hinweis = ""
        if not self.eigener:
            jetzt = time.time()
            fehlt = any(
                t[0] not in self.aus and not os.path.exists(self._pfad(t[0]))
                for t in teile_der_kopie(self.ordner)
            )
            alt = not 0 <= jetzt - self._zuletzt() < TAG
            if sofort or ((alt or fehlt) and jetzt >= self._pause):
                try:
                    self._aktualisiere(melden)
                except (kern.GovFehler, OSError) as err:
                    if not teile_der_kopie(self.ordner):
                        raise kern.GovFehler(str(err))
                    self._pause = jetzt + 600
                    hinweis = _("Using the copy from %s. %s") % (
                        time.strftime("%d.%m.%Y", time.localtime(self._zuletzt())), err,
                    )  # fmt: skip
        self._lies()
        return hinweis

    def _lies(self):
        basis = self.eigener or self.ordner
        pfad = os.path.join(basis, "index.json")
        try:
            stand = (pfad, os.path.getmtime(pfad))
            if self.orte is not None and self._stand == stand:
                return
            index = _pruefe_index(_lies_json(pfad))
            orte = {}
            self.uebersetzt = {}
            for teil in index["teile"]:
                datei = os.path.join(basis, *teil["datei"].split("/"))
                if teil["datei"] in self.aus or not os.path.exists(datei):
                    continue
                for ort in _lies_json(datei)["orte"]:
                    if KENNUNG.fullmatch(ort["id"]):
                        orte[ort["id"]] = ort
                name = self._sprachdatei(index, teil["datei"])
                if name and os.path.exists(os.path.join(basis, *name.split("/"))):
                    self.uebersetzt.update(
                        _lies_json(os.path.join(basis, *name.split("/")))["namen"]
                    )
        except (OSError, ValueError, KeyError, TypeError) as err:
            raise kern.GovFehler(_("The copy of the Ariadne Database cannot be read: %s") % err)
        self.orte, self._stand, self._objekte = orte, stand, {}
        self.beitragende = beitragende(index)
        # Tag der jüngsten Änderung, zum Anzeigen
        self.datum = max((str(t.get("stand") or "") for t in index["teile"]), default="")
        self.nach_name = collections.defaultdict(dict)  # Name -> {Kennung: Hauptname?}
        gov = collections.defaultdict(set)
        for kennung, ort in orte.items():
            for name in _gueltig(ort, "namen"):
                haupt = name.get("hinweis") != "weiterer Name"
                for wert in {kern.norm(name["name"]), kern.norm(namen.voll(name["name"]))}:
                    alt = self.nach_name[wert].get(kennung, False)
                    self.nach_name[wert][kennung] = alt or haupt
            if kennung in self.uebersetzt:
                self.nach_name[kern.norm(self.uebersetzt[kennung])][kennung] = True
            for fremd in ort.get("gov") or ():
                gov[fremd].add(kennung)
        # Eine GOV-Kennung zählt nur, wenn sie genau einen Ort meint
        # zusammengelegte Orte: alte Kennungen führen zu dem, der blieb
        self.umgezogen = {
            alt["id"]: kennung for kennung, ort in orte.items() for alt in ort.get("zusammengelegt") or ()
        }
        self.nach_gov = {g: next(iter(k)) for g, k in gov.items() if len(k) == 1}

    # --- Fragen
    @staticmethod
    def beleg(fund):
        return kern.Beleg(fund[0], [fund[1]] if fund[1] else [])

    def objekt(self, kennung):
        if kennung in self._objekte:
            return self._objekte[kennung]
        ort = self.orte.get(kennung)
        if ort is None:
            raise kern.GovFehler(_("is missing from the copy on this computer"))
        obj = Ort(kennung)
        obj.vorzug = self.sprache
        obj.art = (ort.get("art") or {}).get("wert") or "Gebiet"
        obj.zeit = zeit_von(ort)
        liste = _gueltig(ort, "namen")
        for name in liste:
            if name.get("hinweis") == "weiterer Name":
                obj.suchnamen.append(name["name"])  # nur zum Abgleich
            else:
                obj.namen.append((name["name"], name.get("sprache") or "", *_spanne(name)))
        eigen = self.uebersetzt.get(kennung)
        if eigen and not any(n[1] == self.sprache for n in obj.namen):
            obj.namen.append((eigen, self.sprache, None, None))
        if not obj.namen and liste:
            obj.namen = [(liste[0]["name"], liste[0].get("sprache") or "", None, None)]
        for name in [n[0] for n in obj.namen if n[1] == "de"]:
            if obj.art == "Gerichtsbezirk":
                break  # „Znaim“ meint eher den Bezirk darüber
            kurz = BEZIRK.match(name) or wiki.KURZ.match(name)
            if kurz and kurz[1] not in obj.suchnamen:
                obj.suchnamen.append(kurz[1])
        obj.oberst = True
        for oben in _gueltig(ort, "oberorte"):
            ziel = self.orte.get(oben["id"]) or {}
            zeit = _spanne(oben)
            enger = _begrenzt(zeit, bestand(ort), bestand(ziel))
            eintrag = (oben["id"], *enger)
            if eintrag in obj.eltern:
                continue
            obj.eltern.append(eintrag)
            titel, adresse = _woher(oben, self.wer(oben))
            if enger != zeit:
                titel += _(", shortened to the time when both territories existed")
            obj.quellen[eintrag] = [(titel, adresse)]
            if (ziel.get("art") or {}).get("wert") not in KONTINENTAL:
                obj.oberst = False
        lage = ort.get("lage") or {}
        if lage.get("status") != "abgelehnt" and "breite" in lage and "laenge" in lage:
            obj.lat, obj.lon = str(lage["breite"]), str(lage["laenge"])
        self._objekte[kennung] = obj
        return obj

    def kennung(self, place):
        """Kennung eines Ortes in Gramps: aus seinem Link oder über seine GOV-Kennung"""
        for url in place.get_url_list():
            fund = re.search(r"#(ARI\d{7})$", url.get_path())
            kennung = fund and self.umgezogen.get(fund[1], fund[1])
            if kennung in self.orte:
                return kennung
        return self.nach_gov.get(kern.gov_kennung(place))

    def wer(self, *angaben):
        """Wer diese Angaben beigetragen hat, als Text"""
        da = {k for a in angaben if a.get("status") != "abgelehnt" for k in a.get("beitrag") or ()}
        return ", ".join(name for k, name in self.beitragende.items() if k in da)

    def wer_am_ort(self, kennung):
        return self.wer(*_angaben(self.orte[kennung]))

    def passt(self, kennung, auswahl):
        """Gehört der Ort zur Auswahl? „“: alle, GEPRUEFT oder das Kennzeichen eines Beitragenden"""
        if not auswahl:
            return True
        angaben = list(_angaben(self.orte[kennung]))
        if auswahl == GEPRUEFT:
            return all(a.get("status") in ("geprüft", "abgelehnt") for a in angaben)
        return any(
            auswahl in (a.get("beitrag") or ()) for a in angaben if a.get("status") != "abgelehnt"
        )

    def auswahl(self):
        """[(Kennzeichen, Text)] für das Auswahlfeld; liest dafür nur die Übersicht"""
        namen_ = self.beitragende
        if self.orte is None:
            try:
                pfad = os.path.join(self.eigener or self.ordner, "index.json")
                namen_ = beitragende(_pruefe_index(_lies_json(pfad)))
            except (OSError, ValueError, kern.GovFehler):
                namen_ = {}
        return [("", _("All places")), (GEPRUEFT, _("Only verified places"))] + [
            (k, _("Only places from %s") % name) for k, name in namen_.items()
        ]

    def abweichend(self, kennung):
        """Was Beitragende anders angeben als die Datenbank, als Text"""
        texte = []
        for a in _gueltig(self.orte[kennung], "abweichend"):
            if a.get("feld") == "besteht":
                wert = "%s: %s" % (_("Existence"), _zeittext(a))
            elif a.get("feld") == "lage":
                wert = "%s: %s, %s" % (_("Location"), a.get("breite"), a.get("laenge"))
            else:
                wert = "%s: %s" % (_("Type"), a.get("wert"))
            wer = self.wer(a)
            texte.append("%s (%s)" % (wert, wer) if wer else wert)
        return "; ".join(texte)

    def vom_pc(self):
        """Lesen, was auf dem PC liegt, nie im Netz. False, wenn dort nichts Brauchbares ist"""
        try:
            self._lies()
            return True
        except kern.GovFehler:
            return False

    def suche(self, text):
        """Kennungen zu einem Namen: gleiche Namen zuerst, dann Namen, die ihn enthalten"""
        text = text.strip()
        if KENNUNG.fullmatch(text.upper()):
            kennung = self.umgezogen.get(text.upper(), text.upper())
            return [kennung] if kennung in self.orte else []
        gesucht = [w for w in {kern.norm(text), kern.norm(namen.voll(text))} if w]
        rang = {}
        for wort in gesucht:
            for kennung, haupt in self.nach_name.get(wort, {}).items():
                rang[kennung] = min(rang.get(kennung, 9), 0 if haupt else 1)
        teile = [set(w.split()) for w in gesucht]
        for name, kennungen in self.nach_name.items():
            worte = set(re.split(r"[\s,()/-]+", name))
            if any(t <= worte for t in teile):
                for kennung in kennungen:
                    rang.setdefault(kennung, 2)
        return sorted(
            rang, key=lambda k: (rang[k], kern.norm(self.objekt(k).hauptname()[0]), k)
        )

    def oberorte(self, db, handle):
        """Oberorte eines Ortes in Gramps, die Ariadne kennt: [(Kennung, Ort in Gramps)]"""
        ergebnis, gesehen, offen = [], {handle}, [handle]
        while offen:
            for ref in kern.ort(db, offen.pop(0)).get_placeref_list():
                place = kern.ort(db, ref.ref)
                if place is None or ref.ref in gesehen:
                    continue
                gesehen.add(ref.ref)
                offen.append(ref.ref)
                kennung = self.kennung(place)
                passend = [kennung] if kennung else [
                    k
                    for name in sorted(kern.ortsnamen(place))
                    for k, haupt in self.nach_name.get(name, {}).items()
                    if haupt
                    and kern.vertraeglich(
                        place.get_type(), Einordnung.gramps_typ(self.objekt(k))
                    )
                ]  # fmt: skip
                bekannt = [k for k, _p in ergebnis]
                ergebnis += [(k, place) for k in dict.fromkeys(passend) if k not in bekannt]
        return ergebnis

    def zeile(self, kennung):
        """Suchtreffer für die Tabelle: Name, Art, Zeit, gehört zu"""
        obj = self.objekt(kennung)
        oben = []
        for ziel, _von, _bis in obj.eltern:
            if ziel in self.orte and self.objekt(ziel).art not in KONTINENTAL:
                oben.append(self.objekt(ziel).hauptname()[0])
        oben = list(dict.fromkeys(oben))
        text = ", ".join(oben[:3]) + (" …" if len(oben) > 3 else "")
        return [obj.hauptname()[0], obj.art, obj.zeit, text]

    def bearbeite(self, kennung=None):
        """Die Bearbeitungsseite des Herausgebers starten"""
        befehl = ["cmd", "/c", "Ariadne bearbeiten.bat"]
        if kennung and KENNUNG.fullmatch(kennung):
            befehl += ["--ort", kennung]
        # Gramps bringt sein eigenes Python mit; dessen Angaben würden hier stören
        umgebung = {k: w for k, w in os.environ.items() if not k.upper().startswith("PYTHON")}
        subprocess.Popen(
            befehl, cwd=self.eigener, env=umgebung,
            creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
        )  # fmt: skip


def link(kennung):
    if not KENNUNG.fullmatch(kennung):
        return None
    url = Url()
    url.set_path("%s#%s" % (SEITE, kennung))
    url.set_description("%s %s" % (NAME, kennung))
    url.set_type(UrlType.WEB_HOME)
    return url


class AriadneHierarchie(kern.GovHierarchie):
    """
    Hierarchie aus der Datenbank. 'ortsname': Der gewählte Ort steht selbst nicht darin,
    er liegt nach Angabe des Benutzers in 'kennung'; seit wann, ist offen.
    """

    herkunft = NAME
    wo, laut = _("in the Ariadne Database"), _("according to the Ariadne Database")
    linkart = _("Ariadne link")
    vorab = False  # nichts ist vorab angehakt
    eigene_aendern = False  # Zeiträume, die schon in Gramps stehen, nur zeigen
    entfernt = False  # die Datenbank ist im Aufbau: Fehlendes heißt nicht falsch

    def __init__(self, quelle, kennung, alle=False, kontinente=False, ortsname=None):
        self._kontinente, self._eigen = kontinente, None
        if ortsname:
            self._eigen = Ort(EIGEN)
            self._eigen.namen = [(ortsname, "", None, None)]
            self._eigen.eltern = [(kennung, None, None)]
            self._eigen.oberst = False
            kennung = EIGEN
        super().__init__(quelle, kennung, kern.POLITISCH, False, None, alle)

    def _ordne_ein(self, _quelle):
        return Einordnung(self._kontinente)

    def _lade(self, gov_id, pflicht=False):
        if gov_id == EIGEN:
            return self.objekte.setdefault(EIGEN, self._eigen)
        return super()._lade(gov_id, pflicht)

    def kennung(self, place):
        return self.quelle.kennung(place)

    def link_fehlt(self, place):
        return not any(re.search(r"#ARI\d{7}$", u.get_path()) for u in place.get_url_list())

    @staticmethod
    def link(gov_id):
        return link(gov_id)

    def hinweis(self, gov_id):
        obj = self.objekte[gov_id]
        if gov_id == EIGEN:
            return _("Is not in the Ariadne Database itself")
        return _("ID %s%s") % (gov_id, _("\nexisted %s") % obj.zeit if obj.zeit else "")
