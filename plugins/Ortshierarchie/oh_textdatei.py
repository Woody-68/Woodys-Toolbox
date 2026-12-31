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
"""Orte mit Zeitraum und Zugehörigkeit aus einer Textdatei (ohne GTK).

Eine Zeile je Angabe, Spalten mit Semikolon, Tabulator, senkrechtem Strich oder (nur mit
Kopfzeile) Komma getrennt. Verstanden werden deutsche und englische Überschriften. Nichts wird
geraten: Was nicht zu lesen ist, steht mit Zeilennummer in `Datei.probleme` und bleibt weg.
"""

import csv
import datetime
import re

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import PlaceType

import oh_ariadne as ariadne
import oh_kern as kern

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

PT = PlaceType
UEBERSCHRIFTEN = {
    "ort": "ort|ortsname|name|place|place name",
    "art": "art|typ|ortsart|art des ortes|type|place type|type of the place",
    "oben": "gehört zu|gehoert zu|oberort|oberorte|liegt in|zugehörigkeit|zugehoerigkeit|"
    "belongs to|enclosing place|enclosed by|parent",
    "von": "von|ab|seit|beginn|from|since|start",
    "bis": "bis|ende|until|to|end",
    "zeit": "zeitraum|zeit|datum|jahr|jahre|period|date|dates|year|years",
    "breite": "breite|breitengrad|lat|latitude",
    "laenge": "länge|laenge|längengrad|laengengrad|lon|long|longitude",
    "name": "weiterer name|anderer name|andere namen|additional name|other name|alternative name",
    "quelle": "quelle|fundstelle|source|reference",
}
SPALTE = {wort: feld for feld, worte in UEBERSCHRIFTEN.items() for wort in worte.split("|")}
OHNE_KOPF = ("ort", "art", "oben", "von", "bis", "quelle")
OFFEN = {"", "-", "–", "?", "…", "...", "heute", "today", "now"}

TAG = r"\d{1,2}\.\s?\d{1,2}\.\s?\d{3,4}|\d{1,2}\.\d{3,4}|\d{3,4}-\d{2}(?:-\d{2})?(?!\d)|\d{3,4}"
AB, BIS = r"(?:von|ab|seit|from|since)", r"(?:bis|until|to|till)"
ZEITRAUM = re.compile(
    r"(?:%s\s*)?(?P<a>%s)\s*(?:-|–|—|%s)\s*(?P<b>%s)"
    r"|(?:%s\s*)(?P<c>%s)|(?P<d>%s)\s*(?:-|–|—)"
    r"|(?:%s|-|–|—)\s*(?P<e>%s)|(?P<f>%s)" % (AB, TAG, BIS, TAG, AB, TAG, TAG, BIS, TAG, TAG),
    re.IGNORECASE,
)
ENDE = "ende"

MUSTER = _(
    "# One line per statement. Columns are separated by semicolons.\n"
    "# Empty cells are allowed. Lines beginning with # are ignored.\n"
    "# Belongs to: the next higher place. It gets its own line further down.\n"
    "# Two places with the same name: add the type, for example Example village (Town).\n"
    "Place;Type;Belongs to;From;Until;Latitude;Longitude;Additional name;Source\n"
    "Example village;Village;Example district;1850;30.9.1938;48.8;16.0;;Chronicle, page 12\n"
    "Example village;;New district;1.10.1938;8.5.1945;;;;\n"
    "Example village;;Example district;9.5.1945;;;;;\n"
    "Example village;;;1349;1400;;;Exampledorf;Charter of 1349\n"
    "Example district;District;Example province;1850;;;;;\n"
    "New district;District;New empire;1.10.1938;8.5.1945;;;;\n"
    "Example province;Province;Example empire;;27.10.1918;;;;\n"
    "Example province;;Successor state;28.10.1918;;;;;\n"
    "Example empire;Country;;;;;;;\n"
    "Successor state;Country;;;;;;;\n"
    "New empire;Country;;;;;;;\n"
)


class Zeitfehler(ValueError):
    pass


def lies_tag(text, ende=False):
    """'1850', '5.1850', '1.5.1850' oder '1850-05-01' -> Tageszahl, sonst Zeitfehler"""
    text = text.strip()
    if "." in text:
        teile = [t.strip() for t in text.split(".")][::-1]
        text = "-".join([teile[0]] + [t.zfill(2) for t in teile[1:]])
    if not re.fullmatch(r"\d{3,4}(-\d{2}){0,2}", text):
        raise Zeitfehler(text)
    tag = kern.gov_tag(text, ende)
    if tag is None:
        raise Zeitfehler(text)
    return tag


def lies_zeit(text):
    """'1850–1938', 'ab 1850', 'bis 1938' oder '1850' -> (von, bis) als Tageszahlen"""
    text = text.strip()
    if text.casefold() in OFFEN:
        return None, None
    text = re.sub(r"\b(?:heute|today|now)$", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"\s*(?:bis|until|to)$", "–", text, flags=re.IGNORECASE)
    treffer = ZEITRAUM.fullmatch(text)
    if not treffer:
        raise Zeitfehler(text)
    a, b, c, d, e, f = treffer.group("a", "b", "c", "d", "e", "f")
    von = lies_tag(a or c or d or f) if a or c or d or f else None
    bis = lies_tag(b or e or f, True) if b or e or f else None
    return von, bis


def _zeit_der_zeile(zellen):
    """(von, bis) aus den Spalten Zeitraum, Von und Bis"""
    if zellen.get("zeit"):
        return lies_zeit(zellen["zeit"])
    von, bis = (zellen.get(k, "").strip() for k in ("von", "bis"))
    if bis.casefold() in OFFEN and not re.fullmatch(TAG, von):
        return lies_zeit(von)  # „1850–1938“ oder „ab 1850“ in der ersten Spalte
    von = re.sub("^%s " % AB, "", von, flags=re.IGNORECASE)
    bis = re.sub("^%s " % BIS, "", bis, flags=re.IGNORECASE)
    return (
        None if von.casefold() in OFFEN else lies_tag(von),
        None if bis.casefold() in OFFEN else lies_tag(bis, True),
    )


# ---------------------------------------------------------------- Art des Ortes
def _arten():
    ergebnis = {}
    for nummer, _name, englisch in PT._DATAMAP:
        if nummer not in (PT.UNKNOWN, PT.CUSTOM):
            ergebnis.setdefault(kern.norm(str(PT(nummer))), nummer)
            ergebnis.setdefault(kern.norm(englisch), nummer)
    return ergebnis


NEU = "neu"  # vom Benutzer bestätigt: diesen Ort gibt es in Gramps noch nicht
ARTEN = _arten()  # so, wie Gramps die Arten nennt
DEUTSCH = {kern.norm(name): nummer for name, nummer in kern.STANDARD.items()}


def typ_von(art):
    """PlaceType zu einer Art aus der Datei. Zuerst gelten die Namen, die Gramps anzeigt."""
    wort = kern.norm(art)
    if not wort:
        return PT(PT.UNKNOWN)
    if wort in ARTEN:
        return PT(ARTEN[wort])
    if wort in DEUTSCH:  # deutsche Liste in einem fremdsprachigen Gramps
        return PT(DEUTSCH[wort])
    if wort in kern.STAMM and kern.STAMM[wort] != PT.CUSTOM:
        return kern.genaue_art(art.strip(), kern.STAMM[wort])
    return PT((PT.CUSTOM, art.strip()))


def ist_art(text):
    wort = kern.norm(text)
    return wort in ARTEN or wort in kern.STAMM


# ---------------------------------------------------------------- Orte der Datei
class Ort(ariadne.Ort):
    def __init__(self, kennung, name, art="", gramps_id=""):
        super().__init__(kennung)
        self.name, self.art, self.gramps_id = name, art, gramps_id
        self.zeilen = []  # Nummern der Zeilen, in denen er steht
        self.namen = [(name, "", None, None)]
        self.eigen = False  # steht in der ersten Spalte, nicht nur als Oberort

    def hauptname(self):
        return self.namen[0]

    def titel(self):
        return "%s (%s)" % (self.name, self.art) if self.art else self.name


def lies_name(text):
    """'Znaim (Kreis) [P0012]' -> (Name, Art, Gramps-Kennung)"""
    text, kennung, art = text.strip(), "", ""
    treffer = re.fullmatch(r"(.+?)\s*\[([^\[\]]+)\]", text)
    if treffer:
        text, kennung = treffer[1], treffer[2].strip()
    treffer = re.fullmatch(r"(.+?)\s*\(([^()]+)\)", text)
    if treffer and ist_art(treffer[2]):
        text, art = treffer[1], treffer[2].strip()
    return text.strip(), art, kennung


class Datei:
    """Alle Orte einer Textdatei. Erfüllt für `GovHierarchie` die Aufgabe der Quelle."""

    def __init__(self, text, titel=""):
        self.titel = titel
        self.probleme = []  # [Text]
        self.orte = {}  # Kennung -> Ort, in der Reihenfolge der Datei
        self.zeilen = 0
        self.ohne_kopf = False
        self._nach_name = {}  # Name -> [Ort]
        self.belegt = set()  # (unten, oben), nur aus „A > B > C“ bekannt
        zeilen = self._zeilen(text)
        self._sammle(zeilen)
        self._verbinde(zeilen)
        self._pruefe()

    def _problem(self, nummer, text):
        self.probleme.append(_("Line %d: %s") % (nummer, text))

    # --- Zeilen und Spalten
    def _zeilen(self, text):
        """[(Nummer, {Spalte: Inhalt})]"""
        roh = [
            (n, z)
            for n, z in enumerate(text.lstrip("\ufeff").splitlines(), 1)
            if z.strip(" \t;|,") and not z.lstrip().startswith("#")
        ]
        if not roh:
            return []
        erste = roh[0][1]
        trenner = next((t for t in "\t;|" if t in erste), None)
        if trenner is None:
            trenner = "," if len(self._kopf(self._teile(erste, ","))) > 1 else ";"
        kopf = self._kopf(self._teile(erste, trenner))
        if len(kopf) > 1 or list(kopf.values()) == ["ort"]:
            if "ort" not in kopf.values():
                self._problem(roh[0][0], _("The heading has no column “Place”."))
                return []
            roh = roh[1:]
        else:
            kopf, self.ohne_kopf = dict(enumerate(OHNE_KOPF)), True
        ergebnis, zuletzt = [], ""
        for nummer, zeile in roh:
            teile = self._teile(zeile, trenner)
            zellen = {f: teile[i].strip() for i, f in kopf.items() if i < len(teile)}
            zellen["ort"] = zellen.get("ort") or zuletzt  # leer: derselbe wie darüber
            if not zellen["ort"]:
                self._problem(nummer, _("The name of the place is missing."))
                continue
            zuletzt = zellen["ort"]
            ergebnis.append((nummer, zellen))
        self.zeilen = len(ergebnis)
        return ergebnis

    @staticmethod
    def _teile(zeile, trenner):
        try:
            return next(csv.reader([zeile], delimiter=trenner))
        except (csv.Error, StopIteration):
            return zeile.split(trenner)

    @staticmethod
    def _kopf(teile):
        ergebnis = {}
        for i, teil in enumerate(teile):
            feld = SPALTE.get(kern.norm(teil.strip(" :")))
            if feld and feld not in ergebnis.values():
                ergebnis[i] = feld
        return ergebnis

    # --- Orte unterscheiden
    @staticmethod
    def _oberorte(text):
        return [lies_name(t) for t in re.split(r"\s*(?:>|→|»|,)\s*", text) if t.strip()]

    def _sammle(self, zeilen):
        """
        Gleicher Name heißt gleicher Ort, solange Art und Kennung nicht widersprechen.
        Die genauesten Nennungen zuerst, damit „Znaim“ zu „Znaim (Stadt)“ findet.
        """
        alle = []
        for nummer, zellen in zeilen:
            name, art, kennung = lies_name(zellen["ort"])
            alle.append((name, art or zellen.get("art", ""), kennung))
            alle += self._oberorte(zellen.get("oben", ""))
        folge = {}
        for i, (name, art, kennung) in enumerate(alle):
            folge.setdefault((kern.norm(name), kern.norm(art), kennung), (i, name, art))
        for (wort, artwort, kennung), (i, name, art) in sorted(
            folge.items(), key=lambda e: (-bool(e[0][2]), -bool(e[0][1]), e[1][0])
        ):
            gleiche = self._passende(wort, artwort, kennung)
            if gleiche:
                if len(gleiche) == 1 and art and not gleiche[0].art:
                    gleiche[0].art = art
                continue
            ort = Ort(kennung or "text:%s|%s" % (wort, artwort), name, art, kennung)
            ort.stelle = i
            self.orte[ort.id] = ort
            self._nach_name.setdefault(wort, []).append(ort)
        self.orte = dict(sorted(self.orte.items(), key=lambda e: e[1].stelle))

    def _passende(self, wort, art, kennung):
        return [
            o
            for o in self._nach_name.get(wort, ())
            if (not kennung or not o.gramps_id or o.gramps_id == kennung)
            and (not art or not o.art or kern.norm(o.art) == art)
        ]

    def _finde(self, nummer, name, art, kennung, unten=None):
        gefunden = self._passende(kern.norm(name), kern.norm(art), kennung)
        andere = [o for o in gefunden if o is not unten]
        if len(andere) == 1:
            return andere[0]
        if not andere:
            self._problem(
                nummer,
                _(
                    "“%s” would belong to itself. If a different place with the same name is "
                    "meant, add its type, for example “%s (%s)”."
                )
                % (name, name, _("district", "kind of place")),
            )
        else:
            self._problem(
                nummer,
                _("“%s” is not clear, there are: %s. Please add the type like this.")
                % (name, ", ".join(o.titel() for o in andere)),
            )
        return None

    # --- Angaben eintragen
    def _verbinde(self, zeilen):
        ketten = {}  # (unten, oben) -> [(von, bis, Quelle)], nur aus „A > B > C“
        for nummer, zellen in zeilen:
            name, art, kennung = lies_name(zellen["ort"])
            ort = self._finde(nummer, name, art or zellen.get("art", ""), kennung)
            if ort is None:
                continue
            ort.eigen = True
            ort.zeilen.append(nummer)
            self._lage(nummer, ort, zellen)
            oben, weiterer = zellen.get("oben", ""), zellen.get("name", "")
            try:
                zeit = _zeit_der_zeile(zellen)
            except Zeitfehler as err:
                self._problem(
                    nummer,
                    _(
                        "“%s” is not a date that can be entered exactly. Possible are 1850, "
                        "5.1850 or 1.5.1850."
                    ) % err,
                )
                continue
            if None not in zeit and zeit[0] > zeit[1]:
                self._problem(nummer, _("The end is before the beginning."))
                continue
            quelle = zellen.get("quelle", "")
            if weiterer:
                eintrag = (weiterer, "", *zeit)
                if eintrag not in ort.namen:
                    ort.namen.append(eintrag)
            if not oben:
                if zeit != (None, None) and not weiterer:
                    self._problem(
                        nummer, _("There is a period, but no enclosing place and no name for it.")
                    )
                continue
            unten = ort
            for stufe, angabe in enumerate(self._oberorte(oben)):
                ziel = self._finde(nummer, *angabe, unten)
                if ziel is None:
                    break
                ziel.zeilen.append(nummer)
                if stufe:
                    ketten.setdefault((unten.id, ziel.id), []).append((*zeit, quelle))
                else:
                    self._dazu(unten, ziel, zeit, quelle)
                unten = ziel
        self._ketten(ketten)

    def _dazu(self, unten, ziel, zeit, quelle):
        eintrag = (ziel.id, *zeit)
        if eintrag not in unten.eltern:
            unten.eltern.append(eintrag)
        if quelle and quelle not in unten.quellen.setdefault(eintrag, []):
            unten.quellen[eintrag].append(quelle)
        if None not in zeit and zeit[1] - zeit[0] <= kern.JAHR:
            erster, letzter = (datetime.date.fromordinal(t) for t in zeit)
            if (erster.month, erster.day, letzter.month, letzter.day) == (1, 1, 12, 31):
                unten.stichjahre.add(eintrag)

    def _ketten(self, ketten):
        """
        „Dorf > Bezirk > Land; 1850; 1938“ sagt für den Bezirk nur, was in dieser Zeit galt.
        Steht er mit einer eigenen Zeile da, zählt nur diese.
        """
        eigene = {(o.id, e[0]) for o in self.orte.values() for e in o.eltern}
        for (unten, oben), angaben in ketten.items():
            if (unten, oben) in eigene:
                continue
            self.belegt.add((unten, oben))
            quellen = list(dict.fromkeys(q for _v, _b, q in angaben if q))
            zeiten = {(v, b) for v, b, _q in angaben}
            if len(zeiten) > 1:
                zeiten.discard((None, None))
            zusammen = []
            for von, bis in sorted(zeiten, key=lambda z: (z[0] is not None, z[0] or 0)):
                letzte = zusammen[-1] if zusammen else None
                if letzte and (letzte[1] is None or von is None or von <= letzte[1] + 1):
                    if letzte[1] is not None:
                        letzte[1] = None if bis is None else max(letzte[1], bis)
                else:
                    zusammen.append([von, bis])
            for zeit in zusammen:
                self._dazu(self.orte[unten], self.orte[oben], tuple(zeit), "")
                self.orte[unten].quellen[(oben, *zeit)] = list(quellen)

    def _lage(self, nummer, ort, zellen):
        werte = [zellen.get(k, "").replace(",", ".").strip(" °") for k in ("breite", "laenge")]
        if not any(werte):
            return
        try:
            breite, laenge = (float(w) for w in werte)
            if not (abs(breite) <= 90 and abs(laenge) <= 180):
                raise ValueError
        except ValueError:
            self._problem(nummer, _("The location is not readable. It should look like 48.8 and 16.0."))
            return
        if ort.lat and (ort.lat, ort.lon) != tuple(werte):
            self._problem(nummer, _("“%s” already has a different location in the file.") % ort.name)
            return
        ort.lat, ort.lon = werte

    def _pruefe(self):
        for ort in self.orte.values():
            datiert = [e for e in ort.eltern if e[1:] != (None, None)]
            for i, eins in enumerate(datiert):
                for zwei in datiert[i + 1:]:
                    if eins[0] != zwei[0] and kern.ueberlappung(eins[1:], zwei[1:]) > kern.JAHR:
                        self.probleme.append(
                            _("“%s” belongs to “%s” and “%s” at the same time. Please check.")
                            % (ort.name, self.orte[eins[0]].name, self.orte[zwei[0]].name)
                        )

    # --- Schnittstelle für die Hierarchie
    def objekt(self, kennung):
        return self.orte[kennung]

    @staticmethod
    def beleg(text):
        return kern.Beleg(text, re.findall(r"https?://[^\s;,]+", text))

    def auswahl(self):
        """Kennungen der Orte mit eigener Zeile, in der Reihenfolge der Datei"""
        return [k for k, o in self.orte.items() if o.eigen]

    def zeile(self, kennung):
        """Für die Tabelle: Name, Art, gehört zu"""
        ort = self.orte[kennung]
        teile = [
            "%s (%s)" % (self.orte[z].name, kern.kurz_datum(kern.als_datum(v, b)))
            if (v, b) != (None, None) else self.orte[z].name
            for z, v, b in ort.eltern
        ]  # fmt: skip
        return [ort.name, ort.art, ", ".join(teile[:3]) + (" …" if len(teile) > 3 else "")]


def entschluesseln(daten):
    """Bytes einer Textdatei -> Text; Excel und Editor speichern verschieden"""
    if daten[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return daten.decode("utf-16", "replace")
    try:
        return daten.decode("utf-8-sig")
    except UnicodeDecodeError:
        return daten.decode("cp1252", "replace")


class _Einordnung:
    @staticmethod
    def name(obj):
        return obj.art or _("Type missing")

    @staticmethod
    def passt(_obj, _art=None):
        return True

    @staticmethod
    def gramps_typ(obj):
        return typ_von(obj.art)

    @staticmethod
    def genauigkeit(obj, _art=None):
        return kern.RANG.get(kern.grund(typ_von(obj.art)), 5)


class TextHierarchie(kern.GovHierarchie):
    """Ein Ort der Datei mit allen Oberorten, für das vorhandene Flussdiagramm"""

    herkunft = _("Text file")
    wo, laut = _("in the text file"), _("according to the text file")
    entfernt = False  # was in der Datei fehlt, ist nicht falsch
    notieren = True  # Quellen ohne Internetadresse kommen als Notiz an den Ort

    def __init__(self, datei, kennung):
        super().__init__(datei, kennung, kern.POLITISCH, False, None, True)

    def _ordne_ein(self, _quelle):
        return _Einordnung()

    @staticmethod
    def kennung(_place):
        return None  # „[P0012]“ vergleicht der Abgleich selbst

    def nur_belegt(self, kennung, ziel, _von, _bis):
        return (kennung, ziel) in self.quelle.belegt

    def link_fehlt(self, _place):
        return False

    @staticmethod
    def link(_kennung):
        return None

    def hinweis(self, kennung):
        zeilen = sorted(set(self.objekte[kennung].zeilen))
        text = ", ".join(str(z) for z in zeilen[:8]) + (" …" if len(zeilen) > 8 else "")
        return _("Text file, line %s") % text


def zuordnung(db, datei, nach_name, gewaehlt):
    """Kennung der Datei -> [Handles in Gramps]; was der Benutzer bestätigt hat, gilt."""
    ergebnis = {}
    for kennung, ort in datei.orte.items():
        wahl = gewaehlt.get(kennung)
        if wahl == NEU:
            ergebnis[kennung] = []
        elif wahl and kern.ort(db, wahl):
            ergebnis[kennung] = [wahl]
        else:
            ergebnis[kennung] = kandidaten(db, ort, nach_name)
    return ergebnis


def ausschnitt(datei, wurzel, grenze):
    """
    Zusammengehörige Orte: 'wurzel' mit allem, was dazugehört, None: die ganze Datei.
    Höchstens 'grenze' Orte, dazu alle ihre Oberorte. Liefert (Kennungen, Zahl aller).
    """
    if wurzel is None:
        alle = list(datei.orte)
    else:
        kinder = unterorte(datei)
        alle, gesehen = [wurzel], {wurzel}
        for kennung in alle:  # wächst beim Durchlaufen
            for kind in kinder.get(kennung, ()):
                if kind not in gesehen:
                    gesehen.add(kind)
                    alle.append(kind)
    return mit_oberorten(datei, alle[:grenze]), len(alle)


def mit_oberorten(datei, kennungen):
    offen = list(kennungen)
    gesehen = set(offen)
    for kennung in offen:  # wächst beim Durchlaufen
        for ziel, _von, _bis in datei.orte[kennung].eltern:
            if ziel not in gesehen:
                gesehen.add(ziel)
                offen.append(ziel)
    return offen


def unterorte(datei):
    kinder = {}
    for kennung, ort in datei.orte.items():
        for ziel in dict.fromkeys(e[0] for e in ort.eltern):
            kinder.setdefault(ziel, []).append(kennung)
    return kinder


def stand_der_kante(db, unten, oben, zeit, nur_belegt):
    """Steht die Zugehörigkeit schon in Gramps? vorhanden, aendern (anderer Zeitraum), neu"""
    refs = [r for r in kern.ort(db, unten).get_placeref_list() if r.ref == oben]
    if not refs:
        return "neu"
    for ref in refs:
        ist = kern.wirksam(ref.get_date_object())
        if ist is False:
            continue
        if all(
            a == b or None not in (a, b) and abs(a - b) <= kern.JAHR for a, b in zip(ist, zeit)
        ) or ((nur_belegt or zeit == (None, None)) and kern.umfasst(ist, zeit)):
            return "vorhanden"
        if zeit == (None, None):  # die Datei nennt keinen Zeitraum, Gramps weiß mehr
            return "vorhanden"
    return "aendern"


def in_gramps(db):
    """Name -> [Handles], einmal für die ganze Datei"""
    ergebnis = {}
    for place in db.iter_places():
        for name in kern.ortsnamen(place):
            ergebnis.setdefault(name, []).append(place.handle)
    return ergebnis


def kandidaten(db, ort, nach_name):
    """Orte in Gramps, die gemeint sein können. Eine Kennung in der Datei entscheidet allein."""
    if ort.gramps_id:
        place = db.get_place_from_gramps_id(ort.gramps_id)
        return [place.handle] if place else []
    typ, ergebnis = typ_von(ort.art), []
    for handle in nach_name.get(kern.norm(ort.name), ()):
        place = kern.ort(db, handle)
        if place and kern.vertraeglich(place.get_type(), typ):
            ergebnis.append(handle)
    return ergebnis
