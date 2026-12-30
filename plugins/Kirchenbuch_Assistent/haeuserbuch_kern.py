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
# Co-authored-by: Claude Opus 5.5 <noreply@anthropic.com>
#
# Häuserbuch einlesen: Kern ohne Oberfläche (testbar)
#
"""Liest das Häuserbuch (Excel) und trägt es in Gramps ein.

Jeder Eintrag bekommt eine Kennung (z. B. „Zn 181 H001-B3“). Alles hängt an EINER Quelle, darüber findet ein
zweites Einlesen die eigenen Einträge wieder und aktualisiert sie, statt sie zu verdoppeln.
"""
import datetime
import os
import re
import shutil
import struct
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.db import DbTxn
from gramps.gen.lib import (Attribute, ChildRef, Citation, Date, Event, EventRef, EventRoleType, EventType, Family,
                            FamilyRelType, Media, MediaRef, Name, NameType, Note, NoteType, Person, Place, PlaceName,
                            PlaceRef, PlaceType, Source, SrcAttribute, Surname, Tag)
from gramps.gen.utils.file import expand_path, media_path, media_path_full

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

KENNUNG = "Häuserbuch-Kennung"
BUCH = "Zn 181"
QUELLE = "Grundbuch Kallendorf, Klein Tajax, Schattau (Zn 181), 1666–1805"
NOTIZ = "Häuserbuch"
PRUEFEN = "Häuserbuch: prüfen"
UEBERGABE, BESITZ = "Hausübergabe", "Hausbesitz"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


class Fehler(Exception):
    """Verständliche Meldung für den Nutzer."""


# -- Excel -------------------------------------------------------------------
def excel(pfad):
    """{Blattname: [ {Spalte: Wert} ]}. Zahlen als int, wenn sie ganz sind; leere Zellen fehlen als ''."""
    try:
        with zipfile.ZipFile(pfad) as z:
            namen = z.namelist()
            texte = []
            if "xl/sharedStrings.xml" in namen:
                for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(NS + "si"):
                    # Lautschrift (rPh) gehört nicht zum Text
                    texte.append("".join(t.text or "" for k in si if k.tag != NS + "rPh" for t in k.iter(NS + "t")))
            ziel = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
            aus = {}
            for blatt in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet"):
                weg = ziel[blatt.get(RNS + "id")]
                weg = weg.lstrip("/") if weg.startswith("/") else "xl/" + weg
                kopf, zeilen = None, []
                for r in ET.fromstring(z.read(weg)).iter(NS + "row"):
                    werte = {}
                    for nr, c in enumerate(r.iter(NS + "c")):
                        m = re.match(r"[A-Z]+", c.get("r") or "")
                        spalte = nr
                        if m:
                            spalte = 0
                            for b in m.group():
                                spalte = spalte * 26 + ord(b) - 64
                            spalte -= 1
                        werte[spalte] = _wert(c, texte)
                    if kopf is None:
                        kopf = {k: str(v).strip() for k, v in werte.items() if v != ""}
                    elif any(v != "" for v in werte.values()):
                        zeilen.append({n: werte.get(k, "") for k, n in kopf.items()})
                aus[blatt.get("name")] = zeilen
            return aus
    except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as err:
        raise Fehler(_("The file cannot be read:\n%s\n(%s)") % (pfad, err)) from err


def _wert(c, texte):
    if c.get("t") == "inlineStr":
        return "".join(t.text or "" for t in c.iter(NS + "t")).strip()
    v = c.find(NS + "v")
    if v is None or v.text is None:
        return ""
    if c.get("t") == "s":
        return texte[int(v.text)].strip()
    if c.get("t") in ("str", "b", "e", "d"):
        return v.text.strip()
    zahl = float(v.text)
    return int(zahl) if zahl == int(zahl) else zahl


def blatt(buch, name, spalten):
    if name not in buch:
        raise Fehler(_("The Excel file lacks the sheet “%s”.") % name)
    if buch[name]:
        fehlt = [s for s in spalten if s not in buch[name][0]]
        if fehlt:
            raise Fehler(_("The sheet “%s” lacks the column “%s”.") % (name, "“, „".join(fehlt)))
    return buch[name]


# -- Datum -------------------------------------------------------------------
def dmy(text):
    """'31.12.1804', '1804', 1804 oder Excel-Datum -> (Tag, Monat, Jahr); leer -> None."""
    if text in ("", None):
        return None
    t = str(text).strip()
    m = re.fullmatch(r"(?:(\d{1,2})\.(\d{1,2})\.)?(\d{4})", t)
    if m:
        d = (int(m.group(1) or 0), int(m.group(2) or 0), int(m.group(3)))
        if d[0]:
            try:
                datetime.date(d[2], d[1], d[0])
            except ValueError:
                raise Fehler(_("The date “%s” does not exist.") % t) from None
        return d
    raise Fehler(_("The date “%s” is not understood (expected: 31.12.1804 or 1804).") % t)


def datum(von=None, bis=None, art=None):
    d = Date()
    f = lambda x: (x[0], x[1], x[2], False)
    if von and bis:
        d.set(Date.QUAL_NONE, Date.MOD_SPAN, Date.CAL_GREGORIAN, f(von) + f(bis))
    elif von or bis:
        modus = art if art is not None else (Date.MOD_FROM if von else Date.MOD_TO)
        d.set(Date.QUAL_NONE, modus, Date.CAL_GREGORIAN, f(von or bis))
    return d


def zeitraeume(namen):
    """[(Name, von, bis)] mit Jahren oder Tagen -> dieselbe Liste mit genauen Tagen.

    Gramps vergleicht Ortsnamen tagesgenau: „bis 1804“ endet dort am 1.1.1804. Darum wird aus „bis 1804“ der
    31.12.1804 und aus „ab 1771“ der 1.1.1771. Wechselt ein Haus in einem Jahr ohne genauen Tag den Besitzer
    (bis 1718, ab 1718), gilt der neue Name ab dem 1.1. dieses Jahres."""
    aus = []
    for i, (name, von, bis) in enumerate(namen):
        folgt = namen[i + 1][1] if i + 1 < len(namen) else None
        if von and not von[0]:
            von = (1, 1, von[2])
        if bis and not bis[0]:
            bis = (31, 12, bis[2] - 1 if folgt and folgt == bis else bis[2])
        aus.append((name, von, bis))
    return aus


def name_datum(von, bis):
    """Datum eines Ortsnamens. Offene Enden als „vor“ und „nach“: Gramps schließt bei „bis“ und „von“ den
    genannten Tag selbst aus."""
    if von and bis:
        if (von[2], von[1], von[0]) > (bis[2], bis[1], bis[0]):
            return None
        return datum(von, bis)
    if von:
        return datum(tag_davor(von), art=Date.MOD_AFTER)
    if bis:
        x = datetime.date(bis[2], bis[1], bis[0]) + datetime.timedelta(1)
        return datum((x.day, x.month, x.year), art=Date.MOD_BEFORE)
    return Date()


def tag_davor(d):
    if not d[0]:
        return d
    x = datetime.date(d[2], d[1], d[0]) - datetime.timedelta(1)
    return (x.day, x.month, x.year)


def text_datum(d):
    if not d:
        return ""
    return "%02d.%02d.%d" % d if d[0] else str(d[2])


# -- Daten des Buches --------------------------------------------------------
class Mensch:
    def __init__(self, kennung):
        self.kennung, self.ids = kennung, [kennung]
        self.vorname = self.geburtsname = self.ehename = self.pruefen = self.rolle = self.gruppe = ""
        self.weiblich, self.verwandt = None, "sicher"
        self.vater = self.mutter = self.partner = ""
        self.schreibungen, self.uebergaenge = [], []
        self.jahr = None
        self.tot_vor = None      # (d, m, j)
        self.pflicht = True      # Familie und Besitzer; Zeugen, Nachbarn usw. nicht
        self.wahl = None         # None = offen, "neu", "text" oder Handle
        self.fest = False        # schon früher eingelesen
        self.vorschlaege = []    # [(Punkte, Handle, Anzeige, Grund)]

    @property
    def nachname(self):
        return self.geburtsname or self.ehename

    @property
    def anzeige(self):
        t = ("%s %s" % (self.vorname, self.nachname)).strip()
        if self.geburtsname and self.ehename and self.ehename != self.geburtsname:
            t += " (verh. %s)" % self.ehename
        elif not self.geburtsname and self.ehename:
            t += " (Ehename)"
        return t


class Hausbuch:
    """Das eingelesene Häuserbuch samt den Namen aller Häuser."""

    def __init__(self, pfad, haeuserpfad=None):
        """haeuserpfad: nur für ältere Stände, bei denen die Hausnamen in einer eigenen Datei liegen."""
        b = excel(pfad)
        self.folge = blatt(b, "Besitzfolge", ["Übergang-Nr.", "Haus-Kennung", "Ort", "Tag", "Monat", "Jahr", "Preis (Buch)",
                                              "Bisheriger Besitzer", "Neuer Besitzer: Vorname", "Originaltext", "Buchblatt",
                                              "Neuer Besitzer: Familienname", "Familienname: Buchschreibung", "PDF-Seite"])
        self.personen = blatt(b, "Personen", ["Personen-Nr.", "Übergang-Nr.", "Gruppe", "Vorname", "Familienname", "Rolle",
                                              "Erbteil/Forderung"])
        self.vermerke = blatt(b, "Vermerke", ["Übergang-Nr.", "Tag", "Monat", "Jahr", "Art", "Betrag (Buch)", "PDF-Seite",
                                              "Empfänger wie im Buch", "Text aus dem Buch", "Buchblatt"])
        stamm = blatt(b, "Stammdaten", ["Person-Kennung", "Auch genannt als", "Vorname", "Geburtsname", "Ehename",
                                        "Geschlecht", "Vater", "Mutter", "Ehepartner", "Verwandtschaft"])
        self.ereignisse = blatt(b, "Ereignisse", ["Übergang-Nr.", "Art", "Beteiligte: Kennung", "Datum gilt", "Jahr"])
        self.menschen, self.haupt = {}, {}
        self._menschen(stamm)
        self.haeuser = {}
        h = excel(haeuserpfad) if haeuserpfad else b
        if "Ortsnamen" not in h:
            raise Fehler(_("This Excel file lacks the house names (sheet “Ortsnamen”). It is probably an older "
                           "version that kept them in a separate file. Please choose the new complete table."))
        for r in blatt(h, "Ortsnamen", ["Haus-Kennung", "Name in Gramps", "Von", "Bis"]):
            self.haeuser.setdefault(r["Haus-Kennung"], []).append((r["Name in Gramps"], dmy(r["Von"]), dmy(r["Bis"])))
        self.haeuser = {k: zeitraeume(v) for k, v in self.haeuser.items()}
        self.ort = {r["Haus-Kennung"]: r["Ort"] for r in blatt(h, _("Houses") if haeuserpfad else "Alle Häuser", ["Haus-Kennung", "Ort"])}
        self.pruefe()

    @property
    def dorf(self):
        orte = Counter(r["Ort"] for r in self.folge)
        if len(orte) != 1:
            raise Fehler(_("Please read the houses of only one village at a time. Found: %s") % ", ".join(orte))
        return next(iter(orte))

    def _menschen(self, stamm):
        for r in stamm:
            m = Mensch(r["Person-Kennung"])
            m.ids += [x.strip() for x in str(r["Auch genannt als"]).split(",") if x.strip()]
            m.vorname, m.geburtsname, m.ehename = r["Vorname"], r["Geburtsname"], r["Ehename"]
            m.weiblich = str(r["Geschlecht"]).lower().startswith("w")
            m.vater, m.mutter, m.partner = r["Vater"], r["Mutter"], r["Ehepartner"]
            m.verwandt, m.pruefen = r["Verwandtschaft"], r.get("Prüfen", "")
            for x in m.ids:
                if x in self.haupt:
                    raise Fehler(_("The identifier %s appears twice in the sheet “Stammdaten”.") % x)
                self.haupt[x] = m
            self.menschen[m.kennung] = m
        for r in self.personen:
            m = self.haupt.get(r["Personen-Nr."])
            if m is None:      # Zeugen, Nachbarn, Gläubiger: ohne Stammdaten
                m = Mensch(r["Personen-Nr."])
                m.vorname, m.geburtsname, m.pflicht = r["Vorname"], r["Familienname"], r["Gruppe"] == "Familie"
                m.weiblich = False if r["Gruppe"] != "Familie" else None
                m.pruefen = r.get("Prüfen", "")
                self.menschen[m.kennung] = self.haupt[m.kennung] = m
            m.gruppe, m.rolle = m.gruppe or r["Gruppe"], m.rolle or r["Rolle"]
            self._schreibung(m, r.get("Vorname: Buchschreibung", ""), r.get("Familienname: Buchschreibung", ""))
            m.uebergaenge.append(r["Übergang-Nr."])
        for r in self.folge:
            m = self.haupt.get(r["Übergang-Nr."])
            if m is None:
                raise Fehler(_("The owner %s is missing in the sheet “Stammdaten”.") % r["Übergang-Nr."])
            m.gruppe = m.rolle = "Besitzer"
            self._schreibung(m, r.get("Vorname: Buchschreibung", ""), r["Familienname: Buchschreibung"])
            m.uebergaenge.insert(0, r["Übergang-Nr."])
        jahr = {r["Übergang-Nr."]: r["Jahr"] for r in self.folge}
        for m in self.menschen.values():
            jahre = [jahr[u] for u in m.uebergaenge if u in jahr]
            m.jahr = min(jahre) if jahre else None
        for r in self.ereignisse:
            if r["Art"] == "Tod" and r["Datum gilt"] == "vor":
                self.haupt[r["Beteiligte: Kennung"]].tot_vor = (r["Tag"] or 0, r["Monat"] or 0, r["Jahr"])

    @staticmethod
    def _schreibung(m, vor, nach):
        x = ("%s|%s" % (vor, nach)).strip("|")
        if x and (vor, nach) not in m.schreibungen:
            m.schreibungen.append((vor, nach))

    def pruefe(self):
        ueb = {r["Übergang-Nr."] for r in self.folge}
        for r in self.personen + self.vermerke + self.ereignisse:
            if r["Übergang-Nr."] not in ueb:
                raise Fehler("Der Übergang %s fehlt im Blatt „Besitzfolge“." % r["Übergang-Nr."])
        for m in self.menschen.values():
            for x in (m.vater, m.mutter, m.partner):
                if x and x not in self.haupt:
                    raise Fehler("%s verweist auf %s, diese Kennung gibt es nicht." % (m.kennung, x))
        for r in self.ereignisse:
            for x in r["Beteiligte: Kennung"].split(","):
                if x.strip() not in self.haupt:
                    raise Fehler("Im Blatt „Ereignisse“ ist %s unbekannt." % x)
        for h in {r["Haus-Kennung"] for r in self.folge}:
            if h not in self.haeuser:
                raise Fehler("Das Haus %s fehlt im Blatt „Ortsnamen“." % h)

    def name_am(self, haus, d):
        """Name des Hauses an einem Tag, so wie Gramps ihn zeigen wird."""
        s = lambda x: (x[2], x[1] or 1, x[0] or 1)
        for name, von, bis in self.haeuser[haus]:
            if not name.startswith("(") and (not von or s(von) <= s(d)) and (not bis or s(d) <= s(bis)):
                return name
        return "%s %s" % (self.ort.get(haus) or "Haus", haus)

    def seiten(self, r):
        """Alle PDF-Seiten eines Übergangs, aufsteigend."""
        zeilen = [v for v in self.vermerke if v["Übergang-Nr."] == r["Übergang-Nr."]] + [r]
        return sorted({int(v["PDF-Seite"]) for v in zeilen if v["PDF-Seite"] != ""})


# -- Seitenbilder aus einer PDF ----------------------------------------------
LANGE_SEITE = 4000      # Bildpunkte


def ghostscript():
    """Ghostscript liegt Gramps für Windows bei; sonst wird das installierte genommen."""
    for o in (os.path.dirname(sys.executable or ""), sys.prefix):
        for p in (os.path.join(o, "lib", "gswin64c.exe"), os.path.join(o, "gswin64c.exe")):
            if o and os.path.isfile(p):
                return p
    return shutil.which("gswin64c") or shutil.which("gs")


def _jpg_groesse(pfad):
    with open(pfad, "rb") as f:
        d = f.read()
    i = 2
    while i + 9 < len(d) and d[i] == 0xFF:
        if d[i + 1] in (0xC0, 0xC1, 0xC2):
            h, b = struct.unpack(">HH", d[i + 5:i + 9])
            return b, h
        i += 2 + struct.unpack(">H", d[i + 2:i + 4])[0]
    raise Fehler(_("Not a valid image: %s") % pfad)


def _pdf_seite(gs, pdf, nr, ziel, dpi, *mehr):
    befehl = [gs, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=jpeg", "-dJPEGQ=88", "-dShowAnnots=false", "-r%.4f" % dpi, *mehr,
              "-dFirstPage=%d" % nr, "-dLastPage=%d" % nr, "-sOutputFile=" + ziel.replace("%", "%%"), pdf]
    try:
        r = subprocess.run(befehl, stdin=subprocess.DEVNULL, capture_output=True, timeout=180,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as err:
        raise Fehler(_("PDF page %d cannot be read: %s") % (nr, err))
    if r.returncode:
        raise Fehler(_("The PDF cannot be read: %s") % (r.stderr or r.stdout).decode("utf-8", "replace").strip()[-300:])
    return os.path.isfile(ziel) and os.path.getsize(ziel) > 0


def medienpfad(db):
    """Der in Gramps eingestellte Basis-Medienpfad, oder None, wenn keiner eingestellt ist oder der Ordner fehlt."""
    p = db.get_mediapath()
    if not p:
        return None
    voll = expand_path(p, False)
    if not os.path.isabs(voll):
        voll = media_path(db)       # relativ zum Stammbaum
    return os.path.normpath(voll) if os.path.isdir(voll) else None


def bilderordner(db):
    """Ordnername nach dem Titel der Quelle, so wie sie im Stammbaum heißt."""
    h = Bestand(db).quelle
    titel = (db.get_source_from_handle(h).get_title() if h else "") or QUELLE
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", titel)[:120].strip(" .") or "Häuserbuch"


def pdf_seitenbilder(pdf, ordner, seiten, melden=None):
    """Schreibt die gebrauchten Seiten als 009.jpg usw. in den Ordner und gibt ihn zurück.
    Die PDF wird nur gelesen. Schon vorhandene Bilder bleiben; veraltete (älter als die PDF) werden erneuert."""
    if not os.path.isfile(pdf):
        raise Fehler(_("The PDF was not found: %s") % pdf)
    gs = ghostscript()
    if not gs:
        raise Fehler(_("Ghostscript is needed to read the PDF but is missing. Please choose a folder with page "
                       "images instead."))
    try:
        os.makedirs(ordner, exist_ok=True)
        stand = os.path.getmtime(pdf)
        fehlend = []
        for s in sorted(set(seiten)):
            p = os.path.join(ordner, "%03d.jpg" % s)
            if not (os.path.isfile(p) and os.path.getsize(p) and os.path.getmtime(p) >= stand):
                fehlend.append((s, p))
        for i, (s, p) in enumerate(fehlend, 1):
            if melden:
                melden(i, len(fehlend), s)
            teil = p + ".teil"
            # erst winzig und ohne Bilder: nur um die Seitengröße zu erfahren
            if not _pdf_seite(gs, pdf, s, teil, 72, "-dFILTERIMAGE"):
                continue            # Seite gibt es nicht; der Einleser meldet das fehlende Bild
            dpi = 72.0 * LANGE_SEITE / max(_jpg_groesse(teil))
            if _pdf_seite(gs, pdf, s, teil, dpi):
                os.replace(teil, p)
    except OSError as err:
        raise Fehler(_("The page images cannot be saved: %s") % err)
    return ordner


# -- Namen vergleichen -------------------------------------------------------
GLEICH = {}
for _g in ("johann johannes hans hannss hanss johan", "josef joseph", "mathias matthias mathes mathiass", "veith veit",
           "katharina catharina", "lorenz laurenz laurentius lorentz", "gertraud gertrud gertraudis", "jakob jacob",
           "elisabeth elisabetha", "margaretha margarethe margareta margareth", "kaspar caspar", "wenzel wenzl wenceslaus",
           "georg georgius joerg", "philipp philip", "theresia theresa", "franz franciscus", "anton antonius antoni",
           "andreas andre", "sebastian sebastianus", "simon simeon", "martin martinus", "maria marie", "juliana juliane"):
    for _n in _g.split():
        GLEICH[_n] = _g.split()[0]


def schluessel(name):
    n = str(name).lower().replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    n = "".join(c for c in unicodedata.normalize("NFD", n) if not unicodedata.combining(c))
    return re.sub(r"[^a-z ]", "", n).strip()


def vornamen(name):
    return [GLEICH.get(t, t) for t in schluessel(name).split()]


def vorname_gleich(a, b):
    """1 = gleich, 0.5 = einer hat nur einen Teil des anderen, 0 = verschieden."""
    a, b = vornamen(a), vornamen(b)
    if not a or not b or "n" in (a[0], b[0]):      # „N“ heißt: Vorname unbekannt
        return 0
    if a == b:
        return 1
    return 0.5 if set(a) <= set(b) or set(b) <= set(a) else 0


# -- Abgleich mit dem Stammbaum ---------------------------------------------
class Abgleich:
    """Sucht zu jedem Menschen des Buches passende Personen im Stammbaum. Entscheidet nichts allein, außer der
    Treffer ist eindeutig: gleicher Name, passende Zeit UND ein passender Angehöriger."""

    def __init__(self, db, buch):
        self.db, self.buch = db, buch
        gesucht = {schluessel(n) for m in buch.menschen.values() for n in (m.geburtsname, m.ehename) if n}
        self.index = {}
        for person in db.iter_people():
            for name in [person.get_primary_name()] + person.get_alternate_names():
                for s in name.get_surname_list():
                    k = schluessel(s.get_surname())
                    if k in gesucht:
                        self.index.setdefault(k, set()).add(person.handle)

    def jahr(self, person, tod):
        ref = person.get_death_ref() if tod else person.get_birth_ref()
        e = self.db.get_event_from_handle(ref.ref) if ref else None
        if e is None or not e.get_date_object().get_year():
            e = None
            typen = (EventType.BURIAL,) if tod else (EventType.BAPTISM, EventType.CHRISTEN)
            for r in person.get_event_ref_list():
                x = self.db.get_event_from_handle(r.ref)
                if x and int(x.get_type()) in typen and r.get_role() == EventRoleType.PRIMARY:
                    e = x
        if e is None:
            return None, False
        d = e.get_date_object()
        return d.get_year() or None, d.get_modifier() in (Date.MOD_BEFORE, Date.MOD_TO)

    def verwandte(self, person):
        aus = {"vater": [], "mutter": [], "partner": []}
        f = self.db.get_family_from_handle(person.get_main_parents_family_handle() or "") \
            if person.get_main_parents_family_handle() else None
        if f:
            aus["vater"], aus["mutter"] = [f.get_father_handle()], [f.get_mother_handle()]
        for h in person.get_family_handle_list():
            f = self.db.get_family_from_handle(h)
            aus["partner"].append(f.get_mother_handle() if f.get_father_handle() == person.handle else f.get_father_handle())
        return {k: [self.db.get_person_from_handle(h).get_primary_name().get_first_name() for h in v if h]
                for k, v in aus.items()}

    def bewerte(self, m, person):
        g = person.get_gender()
        if m.weiblich is not None and g in (Person.MALE, Person.FEMALE) and (g == Person.FEMALE) != m.weiblich:
            return None
        v = max(vorname_gleich(m.vorname, n.get_first_name())
                for n in [person.get_primary_name()] + person.get_alternate_names())
        if not v:
            return None
        punkte, grund = int(50 * v), [_("same name") if v == 1 else _("given name partly the same")]
        geb = self.jahr(person, False)[0]
        tod, tod_vor = self.jahr(person, True)
        besitzer = m.gruppe != "Familie" or m.partner
        if m.jahr and geb:
            alter = m.jahr - geb
            if alter < (14 if besitzer else 0) or alter > 95:
                return None
            punkte += 20
            grund.append(_("in %d about %d years old") % (m.jahr, alter))
        if tod and not tod_vor:
            if m.tot_vor and tod > m.tot_vor[2]:
                return None
            if not m.tot_vor and m.jahr and tod < m.jahr - 1:
                return None
            grund.append(_("† %d fits") % tod)
            punkte += 10
        treffer = 0
        ihre = self.verwandte(person)
        for art, wort in (("vater", _("Father")), ("mutter", _("Mother")), ("partner", _("Spouse or partner"))):
            k = getattr(m, art)
            if not k or not ihre[art]:
                continue
            name = self.buch.haupt[k].vorname
            if any(vorname_gleich(name, x) == 1 for x in ihre[art]):
                treffer += 1
                punkte += 25
                grund.append("%s %s" % (wort, name))
            elif art != "partner":
                punkte -= 30
                grund.append(_("%s has a different name") % wort)
        return punkte, treffer, ", ".join(grund)

    def angehoerige(self, m):
        """Personen, die über schon gefundene Angehörige in Frage kommen, auch mit anderem Nachnamen
        (Frauen stehen im Häuserbuch oft nur mit dem Ehenamen)."""
        db, haupt, aus = self.db, self.buch.haupt, set()
        da = lambda k: haupt[k].wahl if k and haupt[k].wahl not in (None, "neu", "text") else None
        h = da(m.partner)
        if h:
            for f in db.get_person_from_handle(h).get_family_handle_list():
                f = db.get_family_from_handle(f)
                aus |= {x for x in (f.get_father_handle(), f.get_mother_handle()) if x and x != h}
        for k in (m.vater, m.mutter):
            h = da(k)
            for f in db.get_person_from_handle(h).get_family_handle_list() if h else ():
                aus |= {c.ref for c in db.get_family_from_handle(f).get_child_ref_list()}
        for kind in self.buch.menschen.values():
            if m in (haupt.get(kind.vater), haupt.get(kind.mutter)) and kind.verwandt != "unsicher" and da(kind.kennung):
                f = db.get_person_from_handle(da(kind.kennung)).get_main_parents_family_handle()
                if f:
                    f = db.get_family_from_handle(f)
                    aus |= {x for x in (f.get_father_handle(), f.get_mother_handle()) if x}
        return aus

    def suche(self, m, nah=()):
        handles = set(nah)
        for n in (m.geburtsname, m.ehename):
            handles |= self.index.get(schluessel(n), set()) if n else set()
        liste = []
        for h in handles:
            person = self.db.get_person_from_handle(h)
            b = self.bewerte(m, person)
            if b:
                if h in nah and not b[1]:
                    b = (b[0] + 25, 1, b[2] + _(", belongs to the family"))
                n = person.get_primary_name()
                geb, tod = self.jahr(person, False)[0], self.jahr(person, True)[0]
                zeigt = "%s: %s %s (%s–%s)" % (person.get_gramps_id(), n.get_first_name(), n.get_surname(), geb or "?", tod or "?")
                liste.append((b[0], h, zeigt, b[2], b[1]))
        liste.sort(key=lambda x: (-x[0], x[2]))
        return liste


def vorschlagen(db, buch, bestand):
    """Setzt bei jedem Menschen Vorschläge und, wo eindeutig, die Wahl."""
    ab = Abgleich(db, buch)
    for m in buch.menschen.values():
        frueher = next((bestand.personen[k] for k in m.ids if k in bestand.personen), None)
        if frueher:
            p = db.get_person_from_handle(frueher)
            n = p.get_primary_name()
            m.wahl, m.fest = frueher, True
            m.vorschlaege = [(999, frueher, "%s: %s %s" % (p.get_gramps_id(), n.get_first_name(), n.get_surname()),
                              _("already read earlier"))]
            continue
    offen = [m for m in buch.menschen.values() if not m.fest]
    for _runde in range(6):        # jeder Fund kann weitere Angehörige finden
        vorher = [m.wahl for m in offen]
        for m in offen:
            liste = ab.suche(m, ab.angehoerige(m))
            m.vorschlaege = [x[:4] for x in liste]
            if not m.pflicht:
                m.wahl = "text"
            elif not liste:
                m.wahl = "neu"
            elif liste[0][4] and liste[0][0] >= 75 and (len(liste) == 1 or liste[0][0] - liste[1][0] >= 20):
                m.wahl = liste[0][1]
            else:
                m.wahl = None
        if [m.wahl for m in offen] == vorher:
            break
    # dieselbe Person nie zwei Menschen des Buches zuordnen
    z = Counter(m.wahl for m in buch.menschen.values() if m.wahl not in (None, "neu", "text"))
    for m in buch.menschen.values():
        if z[m.wahl] > 1 and not m.fest and m.wahl not in (None, "neu", "text"):
            m.wahl = None


# -- was schon eingelesen ist ------------------------------------------------
def kennungen(obj):
    """Alle Kennungen dieses Buches an einem Objekt, ohne „Zn 181 “."""
    aus = []
    for a in obj.get_attribute_list():
        if str(a.get_type()) == KENNUNG and a.get_value().startswith(BUCH + " "):
            aus.append(a.get_value()[len(BUCH) + 1:])
    return aus


class Bestand:
    def __init__(self, db):
        self.db = db
        self.quelle, self.zitate, self.personen, self.ereignisse = None, {}, {}, {}
        for q in db.iter_sources():
            if any(str(a.get_type()) == KENNUNG and a.get_value() == BUCH for a in q.get_attribute_list()):
                self.quelle = q.handle
                break
        if not self.quelle:
            return
        for _k, h in db.find_backlink_handles(self.quelle, ["Citation"]):
            for k in kennungen(db.get_citation_from_handle(h)):
                self.zitate[k] = h
        for z in self.zitate.values():
            for art, h in db.find_backlink_handles(z, ["Person", "Event"]):
                if art == "Person":
                    for k in kennungen(db.get_person_from_handle(h)):
                        self.personen[k] = h
                else:
                    for k in kennungen(db.get_event_from_handle(h)):
                        self.ereignisse[k] = h


def doerfer(db, name):
    """[(Handle, Anzeige)] der Orte, die das Dorf sein können."""
    from gramps.gen.display.place import displayer
    aus = []
    for p in db.iter_places():
        if name in [n.get_value() for n in p.get_all_names()] and p.get_type() not in (PlaceType.BUILDING, PlaceType.NUMBER):
            aus.append((p.handle, "%s: %s" % (p.get_gramps_id(), displayer.display(db, p) or name)))
    return sorted(aus, key=lambda x: x[1])


# -- Eintragen ---------------------------------------------------------------
ROLLEN = {"Vorbesitzer": "Bisheriger Besitzer", "Gläubiger": "Gläubiger", "Käufer": "Käufer"}


class Einleser:
    def __init__(self, db, buch, dorf=None, bilder="", unsicheres=False, alle_haeuser=False):
        self.db, self.buch, self.dorf = db, buch, dorf
        self.bilder, self.unsicheres, self.alle = bilder, unsicheres, alle_haeuser
        self.zahl, self.hinweise = Counter(), []

    def offen(self):
        return [m for m in self.buch.menschen.values() if m.wahl is None]

    def lauf(self):
        if self.offen():
            raise Fehler(_("The decision is still missing for %d persons.") % len(self.offen()))
        self.bestand = Bestand(self.db)
        self.person_h, self.zitat_h, self.haus_h = {}, dict(self.bestand.zitate), {}
        with DbTxn(_("Import house book"), self.db) as self.t:
            self.pruef_tag = self._tag()
            self._quelle()
            self._orte()
            for r in self.buch.folge:
                self._zitat(r)
            for m in self.buch.menschen.values():
                self._mensch(m)
            self._familien()
            for r in self.buch.folge:
                self._uebergang(r)
            for r in self.buch.ereignisse:
                self._ereignis(r)
        return self.zahl, self.hinweise

    # Hilfen
    def _tag(self):
        t = self.db.get_tag_from_name(PRUEFEN)
        if t:
            return t.handle
        t = Tag()
        t.set_name(PRUEFEN)
        t.set_color("#E0B000")
        self.db.add_tag(t, self.t)
        return t.handle

    @staticmethod
    def _setze(obj, art, wert, klasse=Attribute):
        """Setzt ein eigenes Merkmal; leerer Wert entfernt es. Fremde Merkmale bleiben."""
        alt = [a for a in obj.get_attribute_list() if str(a.get_type()) == art]
        if not wert:
            for a in alt:
                obj.remove_attribute(a)
            return
        if alt:
            alt[0].set_value(str(wert))
            return
        a = klasse()
        a.set_type(art)
        a.set_value(str(wert))
        obj.add_attribute(a)

    def _kennung(self, obj, k, klasse=Attribute):
        if k in kennungen(obj):
            return False
        a = klasse()
        a.set_type(KENNUNG)
        a.set_value("%s %s" % (BUCH, k))
        obj.add_attribute(a)
        return True

    def _notiz(self, obj, art, text):
        """Eine eigene Notiz je Eintrag: vorhandene ändern, sonst anlegen."""
        for h in obj.get_note_list():
            n = self.db.get_note_from_handle(h)
            if n and n.get_type() == art:
                if not text:
                    obj.remove_note(h)
                    self.db.remove_note(h, self.t)
                elif n.get() != text:
                    n.set(text)
                    self.db.commit_note(n, self.t)
                return
        if text:
            n = Note()
            n.set_type(art)
            n.set(text)
            obj.add_note(self.db.add_note(n, self.t))
            self.zahl[_("Notes")] += 1

    # Quelle und Orte
    def _quelle(self):
        self.q = self.bestand.quelle
        if self.q:
            return
        q = Source()
        q.set_title(QUELLE)
        q.set_abbreviation(BUCH)
        a = SrcAttribute()
        a.set_type(KENNUNG)
        a.set_value(BUCH)
        q.add_attribute(a)
        self.q = self.db.add_source(q, self.t)
        self.zahl[_("Source")] += 1

    def _orte(self):
        if not self.dorf:
            p = Place()
            p.set_name(PlaceName(value=self.buch.dorf))
            p.set_type(PlaceType.VILLAGE)
            self.dorf = self.db.add_place(p, self.t)
            self.zahl[_("Village")] += 1
        da = {}
        for _a, h in self.db.find_backlink_handles(self.dorf, ["Place"]):
            p = self.db.get_place_from_handle(h)
            if p.get_code():
                da[p.get_code()] = h
        noetig = {r["Haus-Kennung"] for r in self.buch.folge}
        # Namen aus einem früheren Einlesen, auch die alten „Haus Nr. 42“
        eigen = r"Haus |%s (Nr\. ?\d|H\d+ \(Nummer offen)" % re.escape(self.buch.dorf)
        for haus, namen in self.buch.haeuser.items():
            if haus not in noetig and not (self.alle and self.buch.ort.get(haus) == self.buch.dorf):
                continue
            echte = [n for n in namen if not n[0].startswith("(")]
            liste = []
            for n, von, bis in echte:
                d = name_datum(von, bis)
                if d is None:       # im selben Jahr zweimal gewechselt, ohne genauen Tag
                    self.hinweise.append(_("%s: “%s” has no time span of its own") % (haus, n))
                    continue
                name = PlaceName(value=n)
                name.set_date_object(d)
                liste.append(name)
            if len(echte) < len(namen):
                # Lücke (Nummer offen): undatierter Ersatzname GANZ HINTEN, sonst zeigt Gramps „?“
                liste.append(PlaceName(value="%s %s (Nummer offen)" % (self.buch.dorf, haus)))
            if not liste:
                continue
            if haus in da:
                p = self.db.get_place_from_handle(da[haus])
                eigene = {n.get_value() for n in liste}
                fremde = [n for n in p.get_all_names() if n.get_value() not in eigene
                          and not re.match(eigen, n.get_value())]
                neu = liste + fremde
                if [n.serialize() for n in p.get_all_names()] != [n.serialize() for n in neu]:
                    p.set_name(neu[0])
                    p.set_alternative_names(neu[1:])
                    self.db.commit_place(p, self.t)
                    self.zahl[_("Houses changed")] += 1
                self.haus_h[haus] = p.handle
                continue
            p = Place()
            p.set_type(PlaceType.BUILDING)
            p.set_code(haus)
            p.set_name(liste[0])
            p.set_alternative_names(liste[1:])
            ref = PlaceRef()
            ref.set_reference_handle(self.dorf)
            p.add_placeref(ref)
            self.haus_h[haus] = self.db.add_place(p, self.t)
            self.zahl[_("Houses")] += 1

    # Quellenangaben
    def _zitat(self, r):
        k = r["Übergang-Nr."]
        h = self.zitat_h.get(k)
        c = self.db.get_citation_from_handle(h) if h else Citation()
        verm = [v for v in self.buch.vermerke if v["Übergang-Nr."] == k]
        seiten = self.buch.seiten(r)
        blaetter = [r["Buchblatt"]] + [v["Buchblatt"] for v in verm]
        letzt = blaetter[-1]
        stelle = "Blatt %s" % blaetter[0] + (" bis %s" % letzt if letzt != blaetter[0] else "")
        stelle += ", PDF-Seite %d" % seiten[0] + ("–%d" % seiten[-1] if len(seiten) > 1 else "")
        c.set_reference_handle(self.q)
        c.set_page("%s, %s" % (stelle, k))
        c.set_date_object(datum(self._d(r), art=Date.MOD_BEFORE if r.get("Datum gilt") == "vor" else Date.MOD_NONE))
        c.set_confidence_level(Citation.CONF_NORMAL if r.get("Prüfen") else Citation.CONF_HIGH)
        self._notiz(c, NoteType.TRANSCRIPT, r["Originaltext"])
        if self.bilder:
            self._bilder(c, seiten)
        self._kennung(c, k, SrcAttribute)
        if h:
            self.db.commit_citation(c, self.t)
        else:
            self.zitat_h[k] = self.db.add_citation(c, self.t)
            self.zahl[_("Source citations")] += 1

    def _medienname(self, pfad):
        """Unterhalb des Basis-Medienpfads relativ, damit der Ordner als Ganzes umziehen kann."""
        if self.basis and os.path.normcase(pfad).startswith(os.path.normcase(os.path.join(self.basis, ""))):
            return os.path.relpath(pfad, self.basis)
        return pfad

    def _bilder(self, c, seiten):
        if not hasattr(self, "medien"):
            self.medien, self.medien_seite, self.basis = {}, {}, medienpfad(self.db)
            for m in self.db.iter_media():
                self.medien[os.path.normcase(os.path.normpath(media_path_full(self.db, m.get_path())))] = m.handle
                self.medien_seite[m.get_description()] = m.handle
        da = {m.get_reference_handle() for m in c.get_media_list()}
        for s in seiten:
            pfad = os.path.normpath(os.path.join(self.bilder, "%03d.jpg" % s))
            if not os.path.isfile(pfad):
                self.hinweise.append(_("Page image missing: %s") % pfad)
                continue
            titel = "Grundbuch Zn 181, PDF-Seite %d" % s
            h = self.medien.get(os.path.normcase(pfad))
            if not h and titel in self.medien_seite:     # dieselbe Seite aus einem früheren Einlesen, anderer Ordner
                h = self.medien[os.path.normcase(pfad)] = self.medien_seite[titel]
                m = self.db.get_media_from_handle(h)
                m.set_path(self._medienname(pfad))
                self.db.commit_media(m, self.t)
                self.zahl[_("Page images: folder changed")] += 1
            if not h:
                m = Media()
                m.set_path(self._medienname(pfad))
                m.set_mime_type("image/jpeg")
                m.set_description(titel)
                h = self.medien[os.path.normcase(pfad)] = self.medien_seite[titel] = self.db.add_media(m, self.t)
                self.zahl[_("Page images")] += 1
            if h not in da:
                ref = MediaRef()
                ref.set_reference_handle(h)
                c.add_media_reference(ref)
                da.add(h)

    @staticmethod
    def _d(r):
        return (r["Tag"] or 0, r["Monat"] or 0, r["Jahr"])

    # Personen
    def _name(self, vor, nach, art):
        n = Name()
        n.set_type(art)
        n.set_first_name(vor)
        s = Surname()
        s.set_surname(nach)
        s.set_primary(True)
        n.set_surname_list([s])
        return n

    def _mensch(self, m):
        if m.wahl == "text":
            return
        neu = m.wahl == "neu"
        p = Person() if neu else self.db.get_person_from_handle(m.wahl)
        if p is None:
            raise Fehler("Die Person zu %s gibt es im Stammbaum nicht mehr. Bitte neu prüfen." % m.kennung)
        zitate = [self.zitat_h[u] for u in dict.fromkeys(m.uebergaenge) if u in self.zitat_h]
        if neu:
            p.set_gender(Person.UNKNOWN if m.weiblich is None else Person.FEMALE if m.weiblich else Person.MALE)
            if m.geburtsname or not m.ehename:
                p.set_primary_name(self._name(m.vorname, m.geburtsname, NameType.BIRTH))
            else:
                p.set_primary_name(self._name(m.vorname, m.ehename, NameType.MARRIED))
            if zitate:
                p.get_primary_name().add_citation(zitate[0])
            if m.pruefen:
                p.add_tag(self.pruef_tag)
        da = {(n.get_first_name(), n.get_surname()) for n in [p.get_primary_name()] + p.get_alternate_names()}
        weitere = []
        if m.ehename and m.ehename != m.geburtsname:
            # bei vorhandenen Personen reicht der Ehename an irgendeinem Namen
            if neu or m.ehename not in {n[1] for n in da}:
                weitere.append((m.vorname, m.ehename, NameType(NameType.MARRIED)))
        for vor, nach in m.schreibungen:
            for v2, n2 in _paare(vor, nach):
                v2, n2 = v2.replace("[", "").replace("]", "") or m.vorname, n2.replace("[", "").replace("]", "")
                if n2:
                    weitere.append((v2, n2, NameType((NameType.CUSTOM, "variant"))))
        for vor, nach, art in weitere:
            if (vor, nach) not in da:
                da.add((vor, nach))
                n = self._name(vor, nach, art)
                if zitate:
                    n.add_citation(zitate[0])
                p.add_alternate_name(n)
        for k in m.ids:
            self._kennung(p, k)
        for z in zitate:
            if z not in p.get_citation_list():
                p.add_citation(z)
        if neu:
            h = self.db.add_person(p, self.t)
            self.zahl[_("New persons")] += 1
        else:
            h = p.handle
            self.db.commit_person(p, self.t)
            self.zahl[_("Persons recognized") if m.fest else _("Persons linked")] += 1
        m.wahl, m.fest = h, True
        for k in m.ids:
            self.person_h[k] = h

    # Familien
    def _familie(self, vater, mutter, k):
        """Familie dieser Eltern finden oder anlegen."""
        for h in self.db.get_person_from_handle(vater or mutter).get_family_handle_list():
            f = self.db.get_family_from_handle(h)
            if (f.get_father_handle() or None, f.get_mother_handle() or None) == (vater, mutter):
                return f
        f = Family()
        f.set_father_handle(vater)
        f.set_mother_handle(mutter)
        f.set_relationship(FamilyRelType.MARRIED if vater and mutter else FamilyRelType.UNKNOWN)
        self.db.add_family(f, self.t)
        for x in (vater, mutter):
            if x:
                p = self.db.get_person_from_handle(x)
                p.add_family_handle(f.handle)
                self.db.commit_person(p, self.t)
        self.zahl[_("Families")] += 1
        return f

    def _belege(self, f, m):
        neu = False
        for u in m.uebergaenge:
            z = self.zitat_h.get(u)
            if z and z not in f.get_citation_list():
                f.add_citation(z)
                neu = True
        return neu

    def _familien(self):
        for m in self.buch.menschen.values():
            if m.wahl == "text" or not m.partner:
                continue
            x = self.buch.haupt[m.partner]
            if m.weiblich or x.kennung not in self.person_h:
                continue
            f = self._familie(self.person_h[m.kennung], self.person_h[x.kennung], m.kennung)
            if self._belege(f, m):
                self.db.commit_family(f, self.t)
        for m in self.buch.menschen.values():
            if m.wahl == "text" or not (m.vater or m.mutter):
                continue
            if m.verwandt == "unsicher" and not self.unsicheres:
                self.hinweise.append(_("%s %s: parents only assumed, not entered") % (m.kennung, m.anzeige))
                continue
            v = self.person_h.get(m.vater) if m.vater else None
            w = self.person_h.get(m.mutter) if m.mutter else None
            if not v and not w:
                continue
            kind = self.db.get_person_from_handle(self.person_h[m.kennung])
            schon = False
            for h in kind.get_parent_family_handle_list():
                f = self.db.get_family_from_handle(h)
                fv, fw = f.get_father_handle() or None, f.get_mother_handle() or None
                if (not v or v == fv) and (not w or w == fw):
                    if self._belege(f, m):
                        self.db.commit_family(f, self.t)
                    schon = True
            if schon:
                continue
            if kind.get_parent_family_handle_list():
                self.hinweise.append(_("%s %s has different or incomplete parents in the family tree. Nothing "
                                       "was changed, please look at it.")
                                     % (m.kennung, m.anzeige))
                continue
            f = self._familie(v, w, m.kennung)
            ref = ChildRef()
            ref.set_reference_handle(kind.handle)
            f.add_child_ref(ref)
            self._belege(f, m)
            self.db.commit_family(f, self.t)
            kind.add_parent_family_handle(f.handle)
            self.db.commit_person(kind, self.t)
            self.zahl[_("Children assigned")] += 1

    # Ereignisse
    def _event(self, k, art, d, ort, text, zitat, merkmale=(), notiz="", pruefen=False):
        h = self.bestand.ereignisse.get(k)
        e = self.db.get_event_from_handle(h) if h else Event()
        e.set_type(art)
        e.set_date_object(d)
        if ort:
            e.set_place_handle(ort)
        e.set_description(text)
        self._kennung(e, k)
        for a, w in merkmale:
            self._setze(e, a, w)
        self._notiz(e, NoteType((NoteType.CUSTOM, NOTIZ)), notiz)
        if zitat not in e.get_citation_list():
            e.add_citation(zitat)
        if pruefen and self.pruef_tag not in e.get_tag_list() and not h:
            e.add_tag(self.pruef_tag)
        if h:
            self.db.commit_event(e, self.t)
            self.zahl[_("Events updated")] += 1
        else:
            h = self.db.add_event(e, self.t)
            self.zahl[_("Events")] += 1
        return h

    def _teil(self, k, event, rolle, merkmale=(), tod=False):
        """Verbindet eine Person mit einem Ereignis (einmal)."""
        h = self.person_h.get(k)
        if not h:
            return False
        p = self.db.get_person_from_handle(h)
        ref = next((r for r in p.get_event_ref_list() if r.ref == event), None)
        neu = ref is None
        if neu:
            ref = EventRef()
            ref.set_reference_handle(event)
            ref.set_role(rolle)
        for a, w in merkmale:
            self._setze(ref, a, w)
        if neu:
            if tod:
                p.set_death_ref(ref)
            else:
                p.add_event_ref(ref)
        self.db.commit_person(p, self.t)
        return True

    def _uebergang(self, r):
        k, haus = r["Übergang-Nr."], r["Haus-Kennung"]
        schon = r.get("Datum gilt") == "vor"      # besaß das Haus schon vor dem ersten Eintrag
        d, z, ort = self._d(r), self.zitat_h[k], self.haus_h[haus]
        folge = [x for x in self.buch.folge if x["Haus-Kennung"] == haus]
        i = folge.index(r)
        neu = self.buch.haupt[k]
        leute = [p for p in self.buch.personen if p["Übergang-Nr."] == k]
        text = "an " + neu.anzeige
        if r.get("Anlass"):
            text += ": " + r["Anlass"]
        e = self._event(k, EventType((EventType.CUSTOM, UEBERGABE)), datum(d, art=Date.MOD_BEFORE if schon else Date.MOD_NONE), ort, text, z,
                        [("Preis", r["Preis (Buch)"]), ("Jährliche Rate", r.get("Jährliche Rate")),
                         ("Haus- und Besitzart", r.get("Haus- und Besitzart"))],
                        self._text(r, leute), bool(r.get("Prüfen")))
        self._teil(k, e, EventRoleType(EventRoleType.PRIMARY))
        vor = None
        if i and r["Bisheriger Besitzer"]:
            a = folge[i - 1]
            if vorname_gleich(r["Bisheriger Besitzer"], "%s %s" % (a["Neuer Besitzer: Vorname"],
                                                                    a["Neuer Besitzer: Familienname"])) == 1:
                vor = a["Übergang-Nr."]
        merk = {}
        for p in leute:
            m = self.buch.haupt[p["Personen-Nr."]]
            erbt = p["Erbteil/Forderung"]
            if m.kennung == vor or m is self.buch.haupt.get(vor):
                rolle = "Bisheriger Besitzer"
            elif p["Gruppe"] == "Zeuge":
                rolle = None
            elif p["Gruppe"] == "Nachbar":
                rolle = "Nachbar"
            else:
                rolle = ROLLEN.get(p["Gruppe"]) or ("Erbe" if erbt else "Angehörige Person")
            rolle = EventRoleType(EventRoleType.WITNESS if rolle is None else EventRoleType.NEIGHBOR
                                  if rolle == "Nachbar" else (EventRoleType.CUSTOM, rolle))
            merk[m.kennung] = (rolle, [("Rolle im Buch", p["Rolle"]), ("Erbteil/Forderung", erbt),
                                       ("Stand", p.get("Stand")), ("Wohnort", p.get("Wohnort"))])
        if vor and self.buch.haupt[vor].kennung not in merk:
            merk[self.buch.haupt[vor].kennung] = (EventRoleType((EventRoleType.CUSTOM, "Bisheriger Besitzer")), [])
        for x, (rolle, w) in merk.items():
            self._teil(x, e, rolle, w)
        # Besitz: Ende nur, wenn der nächste Eintrag ihn als bisherigen Besitzer nennt (sonst lag das Haus öd)
        bis = None
        if i + 1 < len(folge):
            f = folge[i + 1]
            if vorname_gleich(f["Bisheriger Besitzer"], "%s %s" % (r["Neuer Besitzer: Vorname"],
                                                                    r["Neuer Besitzer: Familienname"])) == 1:
                bis = tag_davor(self._d(f))
        b = self._event(k + " Besitz", EventType((EventType.CUSTOM, BESITZ)), datum(None if schon else d, bis), ort,
                        r.get("Haus- und Besitzart") or "", z)
        self._teil(k, b, EventRoleType(EventRoleType.PRIMARY))

    def _text(self, r, leute):
        """Notiz am Ereignis: Bemerkungen, Beteiligte ohne eigene Person, Zahlungen."""
        t = []
        if r.get("Bemerkung"):
            t.append("Bemerkung: " + r["Bemerkung"])
        if r.get("Prüfen"):
            t.append("Prüfen: " + r["Prüfen"])
        nur = [p for p in leute if p["Personen-Nr."] not in self.person_h]
        if nur:
            t.append("Weitere Genannte:\n" + "\n".join(
                "– %s %s (%s)" % (p["Vorname"], p["Familienname"], ", ".join(
                    str(x) for x in (p["Rolle"], p.get("Bezogen auf"), p["Erbteil/Forderung"], p.get("Wohnort")) if x))
                for p in nur))
        v = [x for x in self.buch.vermerke if x["Übergang-Nr."] == r["Übergang-Nr."]]
        if v:
            zeilen = []
            for x in v:
                teile = [text_datum(self._d(x)), x["Art"], x["Empfänger wie im Buch"], x["Betrag (Buch)"]]
                z = "  ".join(str(y) for y in teile if y)
                if x["Text aus dem Buch"]:
                    z += "\n    " + x["Text aus dem Buch"]
                if x.get("Prüfen"):
                    z += "\n    (Prüfen: %s)" % x["Prüfen"]
                zeilen.append(z)
            t.append("Zahlungen und Vermerke:\n" + "\n".join(zeilen))
        return "\n\n".join(t)

    def _ereignis(self, r):
        u, wer = r["Übergang-Nr."], [x.strip() for x in r["Beteiligte: Kennung"].split(",")]
        z, d, vor = self.zitat_h[u], self._d(r), r["Datum gilt"] == "vor"
        k = "%s %s %s" % (u, r["Art"], wer[0])
        d = datum(d, art=Date.MOD_BEFORE if vor else Date.MOD_NONE)
        text = r.get("Beschreibung", "")
        wer = [self.buch.haupt[x].kennung for x in wer]
        wer = [x for x in wer if x in self.person_h]
        if not wer:
            return
        if r["Art"] == "Tod":
            p = self.db.get_person_from_handle(self.person_h[wer[0]])
            if k not in self.bestand.ereignisse:
                begraben = any(int(self.db.get_event_from_handle(x.ref).get_type()) == EventType.BURIAL
                               and x.get_role() == EventRoleType.PRIMARY for x in p.get_event_ref_list())
                if p.get_death_ref() or begraben:
                    self.zahl[_("Death already known")] += 1
                    return
            e = self._event(k, EventType(EventType.DEATH), d, None, text, z, pruefen=bool(r.get("Prüfen")))
            self._teil(wer[0], e, EventRoleType(EventRoleType.PRIMARY), tod=True)
            return
        art = EventType(EventType.MARR_CONTR) if r["Art"] == "Heiratsvertrag" else EventType((EventType.CUSTOM, r["Art"]))
        ort = self.haus_h.get(next(x["Haus-Kennung"] for x in self.buch.folge if x["Übergang-Nr."] == u)) \
            if r.get("Ort") == self.buch.dorf else None
        e = self._event(k, art, d, self.dorf if ort else None, text, z, pruefen=bool(r.get("Prüfen")))
        if len(wer) == 2:
            a, b = (self.buch.haupt[x] for x in wer)
            mann, frau = (b, a) if a.weiblich else (a, b)
            f = self._familie(self.person_h[mann.kennung], self.person_h[frau.kennung], u)
            if all(x.ref != e for x in f.get_event_ref_list()):
                ref = EventRef()
                ref.set_reference_handle(e)
                ref.set_role(EventRoleType(EventRoleType.FAMILY))
                f.add_event_ref(ref)
                self.db.commit_family(f, self.t)
        else:
            for x in wer:
                self._teil(x, e, EventRoleType(EventRoleType.PRIMARY))


def _paare(vor, nach):
    """'Mahr; Willingerin' -> einzelne Schreibungen, Vorname jeweils der erste."""
    v = [x.strip() for x in str(vor).split(";")] or [""]
    return [(v[0], n.strip()) for n in str(nach).split(";")]
