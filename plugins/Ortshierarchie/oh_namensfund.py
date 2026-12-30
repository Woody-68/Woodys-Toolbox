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
"""Andere Schreibweisen eines Ortes in Texten finden und als weitere Namen eintragen (ohne GTK)."""

import difflib
import re
import unicodedata

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import Date, PlaceName

import oh_kern as kern
import oh_schreibweise as schreibweise
import oh_wiki as wiki

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

ANZEIGE = {
    "de": _("German", "lowercase"), "cs": _("Czech", "lowercase"), "pl": _("Polish", "lowercase"),
    "sk": _("Slovak", "lowercase"), "hu": _("Hungarian", "lowercase"),
    "sl": _("Slovenian", "lowercase"), "hr": _("Croatian", "lowercase"),
    "ro": _("Romanian", "lowercase"), "fr": _("French", "lowercase"),
    "lb": _("Luxembourgish", "lowercase"), "nl": _("Dutch", "lowercase"),
    "it": _("Italian", "lowercase"), "en": _("English", "lowercase"), "da": _("Danish", "lowercase"),
    "sv": _("Swedish", "lowercase"), "lt": _("Lithuanian", "lowercase"),
    "lv": _("Latvian", "lowercase"), "et": _("Estonian", "lowercase"),
    "ru": _("Russian", "lowercase"), "uk": _("Ukrainian", "lowercase"),
    "la": _("Latin", "lowercase"), "nds": _("Low German", "lowercase"),
}  # fmt: skip
GENAU, AB, BIS, UM, VOR, ZWISCHEN = "genau", "ab", "bis", "um", "vor", "zwischen"
WORTE = {"seit": AB, "ab": AB, "bis": BIS, "um": UM, "ca.": UM, "etwa": UM, "gegen": UM, "vor": VOR}
MUNDART = _("Dialect")
SPRACHEN = {
    "deutsch": "de", "tschechisch": "cs", "polnisch": "pl", "slowakisch": "sk",
    "ungarisch": "hu", "slowenisch": "sl", "kroatisch": "hr", "rumänisch": "ro",
    "französisch": "fr", "luxemburgisch": "lb", "niederländisch": "nl",
    "italienisch": "it", "englisch": "en", "dänisch": "da", "schwedisch": "sv",
    "litauisch": "lt", "lettisch": "lv", "estnisch": "et", "russisch": "ru",
    "ukrainisch": "uk", "lateinisch": "la", "latein": "la", "plattdeutsch": "nds",
    "niederdeutsch": "nds",
}  # fmt: skip
NAME = {iso: wort for wort, iso in reversed(list(SPRACHEN.items()))}
WORT = {
    AB: _("from", "before a year"), BIS: _("until", "before a year"),
    UM: _("around", "before a year"), VOR: _("before", "before a year"),
}  # fmt: skip
ZITAT = re.compile(r"[„“”\"»«‚‘]\s*([^„“”\"»«‚‘’\n]{2,60}?)\s*[“”\"«»‘’]")
ZEIT = re.compile(
    r"(?:\b(ab|seit|bis|um|etwa|gegen|vor|ca\.)\s+(?:dem\s+|etwa\s+)?(?:Jahre?\s+)?)?"
    r"(?<![\d.,])(?:(\d{1,2})\.\s*(?:Jahrhundert|Jh\b)|([5-9]\d\d|1\d{3}|20\d\d)"
    r"(?:\s*[–/-]\s*(\d{4}|\d{3})\b)?(?![\d.,]*\d|\s*(?:Einwohner|Hektar|Meter|km|m)\b))",
    re.I,
)
# Der Satz handelt von der Schreibweise des Ortes
STARK = re.compile(
    r"Schreibweise|Schreibform|schrieb man|Namensform|Namensvariante|nannte man den Ort"
    r"|Ortsname\w*\s+(?:änderte|lautete|wandelte)|mundartlich|im Dialekt|in der Mundart"
    r"|(?:alte|ältere|frühere|historische) (?:Name|Bezeichnung)|der Ort hieß|hieß der Ort",
    re.I,
)
SCHWACH = re.compile(r"erwähn|urkund|urk\.|nannt|bezeichn|hieß|heißt|Namen?\b|verzeichnet|\bals\b|Ortschaft|\bDorf\b|\bOrt(?:es)?\b", re.I)
KOPF = re.compile(r"Ortsname|Namens|\bNamen?\b|Schreibweise|Etymologie", re.I)
ANDERER = re.compile(r"(?:Unterscheidung\s+(?:von|zu)|Gegensatz\s+zu)\s+(?:dem\s+|der\s+)?$", re.I)
HERKUNFT = re.compile(r"leitet sich|ableit|abgeleitet|bedeut|hochdeutsch|Wortstamm", re.I)
FAMILIE = re.compile(r"geschlecht|familie|herren von|adel", re.I)
VORSATZ = re.compile(r"^(?:(?:in|de|ad|apud|villa|oppidum|castrum|civitas|von)\s+)+(?=\S)", re.I)
BEIWORT = set("ober unter groß gross klein alt neu deutsch böhmisch windisch markt superior "
              "inferior maior minor bad sankt st".split())  # fmt: skip
ENDUNG = ("s", "er", "ern", "ers", "erin", "isch", "ische", "ischen", "ischer")
ENTFERNT = 120


class Schreibweise:
    def __init__(self, name, zeit=None, sprache="", fundstelle="", artikel=None):
        self.name, self.zeit = name, zeit  # zeit: (Art, Jahr, zweites Jahr) oder None
        self.sprache = sprache  # Kürzel wie "cs", MUNDART oder ""
        self.fundstelle, self.artikel = fundstelle, artikel
        self.an = False


# ---------------------------------------------------------------- Zeit
def zeit_text(zeit):
    if zeit is None:
        return ""
    art, eins, zwei = zeit
    if art == ZWISCHEN:
        return "%d–%d" % (eins, zwei)
    return str(eins) if art == GENAU else "%s %d" % (WORT[art], eins)


def lies_zeit(text):
    """'1349', 'ab 1342', 'um 1120', '1101–1200' oder leer; ValueError bei anderem"""
    text = text.strip()
    if not text:
        return None
    for art, wort in WORT.items():  # so, wie zeit_text es anzeigt
        if text.lower().startswith(wort.lower() + " "):
            text = art + text[len(wort):]
    treffer = ZEIT.fullmatch(text)
    if not treffer:
        raise ValueError(text)
    return _zeit(treffer)


def _zeit(treffer):
    wort, jahrhundert, jahr, zweites = treffer.groups()
    if jahrhundert:
        zahl = int(jahrhundert)
        return (ZWISCHEN, zahl * 100 - 99, zahl * 100) if 5 <= zahl <= 21 else None
    eins = int(jahr)
    if zweites and int(zweites) > eins:
        return ZWISCHEN, eins, int(zweites)
    return WORTE.get((wort or "").lower(), GENAU), eins, None


def datum(zeit):
    if zeit is None:
        return Date()
    art, eins, zwei = zeit
    if art in (AB, BIS):  # so, dass das Grenzjahr in Gramps mitzählt
        tag = kern.gov_tag("%04d" % eins, art == BIS)
        return kern.als_datum(tag if art == AB else None, tag if art == BIS else None)
    ergebnis = Date()
    if art == ZWISCHEN:
        ergebnis.set(
            Date.QUAL_NONE, Date.MOD_RANGE, Date.CAL_GREGORIAN,
            (0, 0, eins, False, 0, 0, zwei, False),
        )  # fmt: skip
    else:
        art = {GENAU: Date.MOD_NONE, UM: Date.MOD_ABOUT, VOR: Date.MOD_BEFORE}[art]
        ergebnis.set(Date.QUAL_NONE, art, Date.CAL_GREGORIAN, (0, 0, eins, False))
    return ergebnis


# ---------------------------------------------------------------- Ähnlichkeit
def _laut(name):
    """Grobe Lautform: Kalndorff und Kallendorf liegen dann nah beieinander"""
    text = unicodedata.normalize("NFKD", name.casefold().replace("ß", "ss"))
    text = "".join(z for z in text if z.isalpha() and not unicodedata.combining(z))
    for alt, neu in (("ph", "f"), ("pf", "f"), ("th", "t"), ("dt", "t"), ("ck", "k"), ("qu", "k")):
        text = text.replace(alt, neu)
    text = text.translate(str.maketrans("wvyczqj", "ffikski"))
    return re.sub(r"(.)\1+", r"\1", text)


def aehnlich(name, bekannt):
    eins = _laut(name)
    for anderer in bekannt:
        zwei = _laut(anderer)
        if not eins or not zwei:
            continue
        grenze = 0.75 if min(len(eins), len(zwei)) <= 4 else 0.62
        if difflib.SequenceMatcher(None, eins, zwei, False).ratio() >= grenze:
            return True
    return False


def _gebeugt(name, bekannt):
    """„Uslarer“, „Uslars“ sind keine andere Schreibweise"""
    klein = name.casefold()
    return any(
        klein.startswith(b.casefold()) and klein[len(b) :].strip("-") in ENDUNG for b in bekannt
    )


def _passt(name, bekannt, stark):
    worte = [w for w in re.split(r"[\s-]+", name) if w]
    if not 1 <= len(worte) <= 4 or re.search(r"\d", name) or not name[0].isupper():
        return False
    if len(name) < 3 or _gebeugt(name, bekannt):
        return False
    if stark:
        return True
    haupt = [w for w in worte if w.casefold().strip(".") not in BEIWORT]
    return len(haupt) <= 1 + max(b.count(" ") for b in bekannt) and (
        aehnlich(name, bekannt) or len(haupt) == 1 and aehnlich(haupt[0], bekannt)
    )


# ---------------------------------------------------------------- Text lesen
def _klartext(text):
    """Wikitext lesbar machen; Kursives bekommt Anführungszeichen"""
    text = re.sub(r"\{\{\s*([a-z]{2})S\s*\|\s*([^{}|]+)[^{}]*\}\}",
                  lambda t: "%s „%s“" % (NAME.get(t.group(1), ""), t.group(2)), text)  # fmt: skip
    text = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    text = text.replace("'''''", "").replace("'''", "")
    text = re.sub(r"''([^'\n]{2,60}?)''", r"„\1“", text)
    return wiki.bereinige(text)


def _saetze(text):
    """(Satz, steht unter einer Überschrift zum Namen)"""
    kopf = False
    for zeile in text.splitlines():
        ueber = re.match(r"^=+\s*(.*?)\s*=+\s*$", zeile)
        if ueber:
            kopf = bool(KOPF.search(ueber.group(1)))
        elif zeile.strip() and not zeile.startswith(("{|", "|-")):
            for satz in re.split(r"(?:(?<=[^\d\s][.!?])|(?<=\d{4}\.))\s+(?=[A-ZÄÖÜ])", zeile):
                yield satz.strip(" *#:|"), kopf


def _stelle(satz, anfang, ende):
    von, bis = max(0, anfang - ENTFERNT), min(len(satz), ende + ENTFERNT)
    return ("…" if von else "") + satz[von:bis].strip() + ("…" if bis < len(satz) else "")


def _zeiten(satz):
    return [(t.start(), t.end(), _zeit(t)) for t in ZEIT.finditer(satz)]


def _datiere(satz, stellen, davor_genannt):
    """
    [(Anfang, Ende, Name)] -> [(Anfang, Ende, Name, Zeit)]. davor_genannt: Jahr aus dem
    Satz davor, für „in diesem Jahr“.
    """
    zeiten, ergebnis = _zeiten(satz), []
    for nummer, (anfang, ende, name) in enumerate(stellen):
        vorher = stellen[nummer - 1][1] if nummer else 0
        nachher = stellen[nummer + 1][0] if nummer + 1 < len(stellen) else len(satz)
        klammer = re.match(r"\s*\(([^()]*)\)", satz[ende:])
        zeit = klammer and next((_zeit(t) for t in ZEIT.finditer(klammer.group(1))), None)
        if not zeit:
            davor = [z for a, e, z in zeiten if vorher <= a and e <= anfang and z]
            zeit = davor[-1] if davor else None
        if not zeit and nummer and re.fullmatch(
            r"[\s,/]*(?:bzw\.|und|oder|auch|beziehungsweise)?[\s,/]*(?:auch)?\s*", satz[vorher:anfang]
        ):
            zeit = ergebnis[-1][3]
        if not zeit and not nummer and re.search(r"Erwähnung|Urkunde|urkundlich", satz):
            zeit = next((z for a, _e, z in zeiten if ende <= a < nachher), None)
        if not zeit and re.search(r"\bin (?:diesem|demselben|jenem) Jahr", satz[:anfang], re.I):
            zeit = davor_genannt
        ergebnis.append((anfang, ende, name, zeit))
    return ergebnis


def _in_klammern(satz, bekannt):
    """„Chvalovice (deutsch Kallendorf)“: [(Anfang, Ende, Name, Sprache)]"""
    muster = "|".join(re.escape(b) for b in sorted(bekannt, key=len, reverse=True))
    for klammer in re.finditer(r"(?<!\w)(?:%s)\s*\(([^()]*)\)" % muster, satz, re.I):
        for teil in re.finditer(
            r"\b(%s|mundartlich|lokal|im Dialekt|in der Mundart)\b(?:[^„“\"();,]{0,28}?)[:\s]*"
            r"(?:[„“\"]([^„“”\"]{2,50})[“”\"]|((?!\w*isch\b)[A-ZÄÖÜŠČŽŘŁŚŻĽÚÁÉÍ][\w.'’-]+(?:[ -][A-ZÄÖÜŠČŽŘŁŚŻ][\w-]+){0,2}))"
            % "|".join(SPRACHEN),
            klammer.group(1),
        ):  # fmt: skip
            versatz = klammer.start(1)
            name = teil.group(2) or teil.group(3)
            yield (versatz + teil.start(), versatz + teil.end(), name.strip(),
                   SPRACHEN.get(teil.group(1), MUNDART))  # fmt: skip


def lies(artikel, namen):
    """[Schreibweise] aus einem Text über den Ort; namen: unter denen er bekannt ist"""
    bekannt = [n for n in dict.fromkeys(namen) if n]
    ergebnis = []
    if artikel.seite is not None:
        titel = re.sub(r"\s*\(.*\)$", "", artikel.titel).split("/")[-1].strip()
        if titel and titel not in bekannt:
            ergebnis.append(Schreibweise(titel, None, "", _("Title of the article"), artikel))
            bekannt.append(titel)
    if not bekannt:
        return []
    saetze = list(_saetze(_klartext(artikel.text)))
    for satz, _kopf in saetze:
        for anfang, ende, name, sprache in _in_klammern(satz, bekannt):
            ergebnis.append(Schreibweise(name, None, sprache, _stelle(satz, anfang, ende), artikel))
            if sprache != MUNDART and name not in bekannt:
                bekannt.append(name)
    vorige = None
    for satz, kopf in saetze:
        davor_genannt, vorige = vorige, next((z for *_o, z in reversed(_zeiten(satz)) if z), None)
        stark = bool(STARK.search(satz))
        if not stark and not kopf and not SCHWACH.search(satz) and not ZEIT.search(satz):
            continue
        stellen = []
        for treffer in ZITAT.finditer(satz):
            name = VORSATZ.sub("", treffer.group(1)).strip(" ,.;:")
            if not name or not _passt(name, bekannt, stark):
                continue
            falsch = ANDERER.search(satz[: treffer.start()]) or not stark and (
                name.casefold() in [b.casefold() for b in bekannt]
                or HERKUNFT.search(satz)
                or treffer.group(1).startswith("von ") and FAMILIE.search(satz)
            )
            if not falsch:
                stellen.append((treffer.start(), treffer.end(), name))
        if stark or kopf:
            belegt = [(t.start(), t.end()) for t in ZITAT.finditer(satz)]
            for treffer in re.finditer(r"(?<![\w-])[^\W\d_][\w'’-]{2,}", satz):
                name = treffer.group(0)
                if (
                    name not in bekannt
                    and _passt(name, bekannt, False)
                    and not any(a <= treffer.start() < e for a, e in belegt)
                ):
                    stellen.append((treffer.start(), treffer.end(), name))
        stellen.sort()
        for anfang, ende, name, zeit in _datiere(satz, stellen, davor_genannt):
            ergebnis.append(Schreibweise(name, zeit, "", _stelle(satz, anfang, ende), artikel))
    return _einmal(ergebnis)


def _einmal(liste):
    """Gleiches nur einmal; ohne Jahr nur, wenn dieselbe Schreibweise nirgends eines hat"""
    ergebnis, gesehen = [], {}
    for fund in liste:
        schluessel = fund.name.casefold(), fund.zeit
        if schluessel in gesehen:
            gesehen[schluessel].sprache = gesehen[schluessel].sprache or fund.sprache
            continue
        gesehen[schluessel] = fund
        ergebnis.append(fund)
    datiert = {f.name.casefold() for f in ergebnis if f.zeit}
    return [f for f in ergebnis if f.zeit or f.sprache or f.name.casefold() not in datiert]


def sammle(geladen, namen):
    """Aus mehreren Artikeln, nach Jahr sortiert, ohne Jahr zuerst"""
    funde = _einmal([f for artikel in geladen for f in lies(artikel, namen)])
    return sorted(funde, key=lambda f: (f.zeit is not None, f.zeit[1] if f.zeit else 0, f.name))


# ---------------------------------------------------------------- Eintragen
def was_tun(place, fund):
    """„neu“, „jahr“ (steht ohne Jahr schon da) oder None (steht schon da)"""
    wert = fund.name.casefold()
    if place.get_name().get_value().casefold() == wert:
        return None
    gleiche = [n for n in place.get_alternative_names() if n.get_value().casefold() == wert]
    if not gleiche:
        return "neu"
    if fund.zeit is None or any(n.get_date_object().is_equal(datum(fund.zeit)) for n in gleiche):
        return None
    return "jahr" if any(n.get_date_object().is_empty() for n in gleiche) else "neu"


def offene(place, funde):
    """Was am Ort noch fehlt; Namen in abgewählten Sprachen bleiben weg"""
    return [
        f
        for f in funde
        if was_tun(place, f)
        and (f.sprache in ("", MUNDART) or kern.sprachen.erlaubt(f.sprache))
    ]


def trage_ein(db, handle, funde, rueckgaengig):
    """Als weitere Namen eintragen, mit Notiz zur Fundstelle; liefert die Anzahl."""
    place, zeilen = kern.ort(db, handle), []
    for fund in funde:
        tun = fund.name and was_tun(place, fund)
        if not tun:
            continue
        wann = datum(fund.zeit)
        if tun == "jahr":
            next(
                n
                for n in place.get_alternative_names()
                if n.get_value().casefold() == fund.name.casefold()
                and n.get_date_object().is_empty()
            ).set_date_object(wann)
        else:
            name = PlaceName()
            name.set_value(fund.name)
            name.set_language("" if fund.sprache == MUNDART else fund.sprache)
            name.set_date_object(wann)
            place.add_alternative_name(name)
        zusatz = [t for t in (zeit_text(fund.zeit), sprachname(fund)) if t]
        quelle = [fund.artikel.herkunft, _("“%s”") % fund.artikel.titel, fund.artikel.link()]
        zeilen.append(
            "%s%s: %s"
            % (fund.name, " (%s)" % ", ".join(zusatz) if zusatz else "", ", ".join(filter(None, quelle)))
        )
    if zeilen:

        def tun_():
            with kern.DbTxn(_("Additional names of the place"), db) as trans:
                text = _("Other spellings and their references:\n") + "\n".join(zeilen)
                schreibweise._notiere(db, place, text, trans)
                db.commit_place(place, trans)

        rueckgaengig.ausfuehren(db, _("Additional names of %s") % kern.bezeichnung(place), tun_)
    return len(zeilen)


def sprachname(fund):
    if fund.sprache == MUNDART:
        return MUNDART
    return ANZEIGE.get(fund.sprache, NAME.get(fund.sprache, ""))
