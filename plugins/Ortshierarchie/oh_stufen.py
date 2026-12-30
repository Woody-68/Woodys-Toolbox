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
Stufen zwischen dem Ort und dem großen Land vor 1806: Herrschaft, Kloster, Amt, Kreis
(ohne GTK). Das GOV kennt dafür fast nur die Länder, darum werden die Sätze der Artikel
über den Ort und über seine Herrschaften gelesen. Jeder Vorschlag nennt seinen Satz.
"""

import math
import re

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import PlaceType

import oh_kern as kern
import oh_suche as suche
import oh_wiki as wiki
from oh_luecke import KURZ, _innen, _ohne, _schnitt, _vereint, zeit as zeit_text

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

LETZTES = 1850  # was erst danach beginnt, gehört nicht hierher
REICH, LAND, KREIS, HERRSCHAFT = range(4)  # von oben nach unten
TYPEN = {
    REICH: PlaceType.COUNTRY, LAND: PlaceType.STATE, KREIS: PlaceType.COUNTY,
    HERRSCHAFT: PlaceType.DISTRICT,
}  # fmt: skip
GEISTLICH = re.compile(r"^(?:Hochstift|Erzstift|Kurmainz|Kurköln|Kurtrier|Fürst(?:erz)?bistum|Reichsabtei|Fürstabtei)")
HABSBURG = re.compile(r"Habsburg|Österreich|Böhmen|Mähren")  # Grundherrschaft bis 1848

_VOR = r"(?:Neu|Alt|Groß|Klein|Bad|Sankt|St\.|Markt|Ober|Unter|Mährisch|Böhmisch|Deutsch)"
_NAME = r"(?:(?:\s+(?:in|im|am|an der|zu|zum|von|ob der))?\s+(?:" + _VOR + r"[\s-])?[A-ZÄÖÜ][\wäöüß-]+)"
_UNTEN = (
    r"(?:(?:Grund|Guts|Kloster|Stifts|Burg|Schloss|Patrimonial|Allodial|Kameral|Reichs|Standes|Unter)?"
    r"[Hh]errschaft|(?:Zisterzienser|Benediktiner|Prämonstratenser|Augustiner|Kartäuser)?"
    r"(?:[Kk]loster|[Ss]tift|[Aa]btei)|Kollegiatstift|Damenstift|Domstift|Domkapitel|Reichsabtei|Fürstabtei"
    r"|(?:Pfleg|Ober|Unter|Kloster|Stifts|Justiz|Kasten|Richter|Vogt)?[Aa]mt|(?:Ober)?[Vv]ogtei|Kellerei|Zent"
    r"|(?:Land|Pfleg|Hof|Hals|Zent|Go|Stadt)?[Gg]ericht|Pflege|Gutsbezirk|Rittergut)"
)
_KREIS = r"(?:(?:Reichs)?[Kk]reis|Viertel|Rentamt|Weichbild)"
_LAND = (
    r"(?:(?:Mark|Land|Pfalz|Reichs|Burg)?[Gg]rafschaft|(?:Kur|Groß|Erz)?[Ff]ürstentum"
    r"|(?:Groß|Erz)?[Hh]erzogtum|Königreich|(?:Hoch|Erz|Kur)stift|Fürst(?:erz)?bistum)"
)
_ALLEIN = r"(?:Kur(?:pfalz|mainz|köln|trier|sachsen|bayern|brandenburg)|Deutsch(?:er|en) Orden)"
GEBIET = re.compile(
    r"\b(?:(?P<art>" + _UNTEN + "|" + _KREIS + "|" + _LAND + r")(?:e?s)?(?P<name>" + _NAME + r")"
    r"|(?P<vorn>(?:" + _VOR + r"[\s-])?[A-ZÄÖÜ][\wäöüß-]*er)\s+(?P<hinten>" + _KREIS + "|" + _UNTEN + "|" + _LAND + r")s?\b"
    r"|(?P<allein>" + _ALLEIN + r")|(?P<reich>Heilige[sn]? Römische[sn]? Reich)e?s?)"
)  # fmt: skip
# „Bamberger Hochstift“ ja, „Dieser Kreis“ nein
KEIN_NAME = re.compile(
    r"^(?:Dies|Jen|Ein|Kein|Sein|Ihr|Unser|All|Ander|Früher|Später|Ehemalig|Zuständig|Viert|Größ|Klein"
    r"|Damalig|Heutig|Neu|Alt|Eigen|Jed|Letzt|Erst|Weiter|Adlig|Geistlich|Weltlich|Unt|Ob)e?r$"
)
KEIN_ORT = re.compile(
    r"^(?:Jahr|Ende|Anfang|Mitte|Besitz|Zeit|Folge|Zuge|Teil|Graf|Herr|Familie|König|Kaiser|Haus|Januar|Februar|März"
    r"|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|Jahrhundert|Dorf|Ort|Gemeinde)"
)
BEZUG = re.compile(
    wiki.BEZUG.pattern + r"|untert[aä]n|unterstand|unterstell|verwalt|inkorpor|eingegliedert|einverleib"
    r"|schenkt|übereign|Eigentum|dienstbar|zinspflichtig|zugehör|übertrug|vermacht|überließ|bildete|Grundherr|[Hh]errschaft über|gelegen"
)
# worum es im Artikel des Ortes geht, wenn der Satz den Namen nicht wiederholt
ORT_GEMEINT = re.compile(
    r"\b(?:[Dd]er|[Dd]ieser|[Dd]es|[Dd]em|[Dd]en|[Dd]as|[Ii]m) (?:ganze |heutige )?(?:Ort|Dorf|Markt|Ortschaft|Ortes|Dorfes)\b"
    r"|\b(?:[Dd]ie|[Dd]er) (?:Ortschaft|Gemeinde|Stadt|Siedlung)\b(?!\s+(?:„|[A-ZÄÖÜ]))|^(?:Er|Es|Sie) |^(?:Teil|Zugehörig)"
)
SATZENDE = re.compile(
    r"(?<=[a-zäöüß\d)“]{2}\.)(?<!\bbzw\.)(?<!\bgest\.)(?<!\burk\.)\s+(?=[A-ZÄÖÜ„])(?!Jahrhundert|Jh)"
    r"(?!(?:Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)\b)"
)
EREIGNISSE = (  # „bis zu …“ ohne Jahreszahl
    (r"Säkularisation", 1803),
    (r"Reichsdeputationshauptschluss", 1803),
    (r"Ende des (?:Alten|Heiligen Römischen) Reich", 1806),
    (r"(?:Aufhebung|Auflösung|Ablösung|Ende) der (?:Grund|Patrimonial|Guts)", 1848),
)
AENDERT = re.compile(r"\bkam\b|\bfiel|gelang|\bging|erwarb|verkauf|schenkt|übereign|vermacht|inkorpor|überging|übertrug|\bwurde\b|\b[Aa]b\b|\b[Ss]eit\b")


class Stufe:
    """Ein Gebiet, zu dem der Ort (oder die Stufe darunter) in dieser Zeit gehörte."""

    def __init__(self, name, von, bis, satz, artikel, hinweis=""):
        self.name, self.von, self.bis = name, von, bis  # Jahre oder None
        self.satz, self.artikel = satz, artikel
        self.hinweis = hinweis
        self.verweis = None  # Titel des Artikels über das Gebiet, falls verlinkt
        self.oben = []  # Namen darüber aus derselben Fundstelle, von unten nach oben
        self.rang = rang(name)

    def herkunft(self):
        if self.artikel is None:
            return _("Entered by you")
        return _("%s, article “%s”") % (self.artikel.herkunft, self.artikel.titel)


def rang(name):
    if re.search(r"Heiliges Römisches Reich|Deutsches Reich", name):
        return REICH
    if re.match(r"(?:" + _LAND + "|" + _ALLEIN + r")(?:\s|$)", name) or re.search(
        r"(?:^|\s)" + _LAND + "$", name
    ):
        return LAND
    if re.match(_KREIS + r"\s", name) or re.search(r"\s" + _KREIS + "$", name):
        return KREIS
    return HERRSCHAFT


def gebiete(satz):
    """[(Name in Grundform, Stelle im Satz)]"""
    ergebnis = []
    for fund in GEBIET.finditer(satz):
        if fund.group("reich"):
            name = "Heiliges Römisches Reich"
        elif fund.group("allein"):
            name = fund.group("allein").replace("Deutschen", "Deutscher")
        elif fund.group("art"):
            zusatz = " ".join(fund.group("name").split())
            if KEIN_ORT.match(zusatz.split()[-1]) or re.match(r"(?:von|zum?|im|in) (?:Graf|Herr)", zusatz):
                continue
            name = "%s %s" % (fund.group("art"), re.sub(r"^(?:in|im) (?=[A-ZÄÖÜ])", "", zusatz))
            name = name[0].upper() + name[1:]
        else:
            if KEIN_NAME.match(fund.group("vorn")):
                continue
            name = "%s %s" % (fund.group("vorn"), fund.group("hinten"))
        if name not in [n for n, _s in ergebnis]:
            ergebnis.append((name, fund.start()))
    return ergebnis


def _jahrhundert(zahl, teil):
    anfang = (int(zahl) - 1) * 100
    teil = (teil or "").lower()
    if "mitte" in teil:
        return anfang + 50, anfang + 50
    if "anfang" in teil or "beginn" in teil:
        return anfang + 1, anfang + 20
    if "ende" in teil:
        return anfang + 81, anfang + 100
    return anfang + 1, anfang + 100


def zeit(satz):
    """(von, bis, genau) aus einem Satz; genau: Jahreszahlen, keine Jahrhunderte"""
    jh = re.compile(
        r"(?P<wort>[Bb]is|[Ss]eit|[Aa]b|[Vv]or|[Ii]m|[Ii]n|[Uu]m|[Zz]u|[Gg]egen|[Aa]m)?\s*(?:zum|zur|in|ins|dem|den|die|der)?\s*(?:die )?"
        r"(?P<teil>(?:Mitte|Anfang|Beginn|Ende|Laufe)\s+(?:des|dem)\s+)?(?:des |dem |das )?(?P<zahl>1?\d)\.\s*(?:Jahrhundert|Jh)"
    )
    # „während des Krieges (1618–1648) … ab 1628“: die Klammer ist nur ein Zusatz
    ohne = re.sub(r"\([^()]*\)", " ", satz)
    genau = wiki._zeit_im_satz(ohne) or wiki._zeit_im_satz(satz)
    for fund in jh.finditer(satz):
        von, bis = _jahrhundert(fund.group("zahl"), fund.group("teil"))
        wort = (fund.group("wort") or "").lower()
        if genau and genau[0] and genau[1] is None and wort == "bis" and bis >= genau[0]:
            return genau[0], bis, True
        if genau:
            continue
        if wort == "bis":
            return None, bis, False
        if wort in ("seit", "ab"):
            return von, None, False
        return von, bis, False
    for muster, jahr in EREIGNISSE:
        if re.search(r"\b[Bb]is (?:zu[mr]?|in)\b[^,.;]{0,30}" + muster, satz):
            return genau[0] if genau and genau[1] is None and genau[0] < jahr else None, jahr, True
    if genau is None:
        kurz = re.search(r"\b(?:Jahre?|[Uu]m|[Aa]b|[Ss]eit)\s+([89]\d\d)\b", satz)
        return (int(kurz.group(1)), None, True) if kurz else None
    return (*genau, True)


def _saetze(artikel):
    """Sätze mit Jahr: „in diesem Jahr“ bekommt das Jahr aus dem Satz davor."""
    for zeile in wiki._artikeltext(artikel).splitlines():
        if zeile.startswith(("=", "*", "#", ":")):
            continue
        davor = ""
        for satz in SATZENDE.split(zeile):
            if re.search(r"\b(?:[Ii]n diesem|[Ii]m (?:selben|gleichen)) Jahre?\b", satz):
                jahre = re.findall(r"\b1\d{3}\b", davor)
                if jahre and not re.search(r"\b1\d{3}\b", satz):
                    satz = "%s [%s]" % (satz.strip(), jahre[-1])
            davor = satz
            yield satz


def lies_ort(artikel, namen):
    """Stufen aus einem Artikel über den Ort"""
    ergebnis = []
    for teil in wiki.lies_listen(artikel):
        kette = [n for n in teil.kette if kern.norm(n) not in {kern.norm(x) for x in namen}]
        if kette and (teil.von or 0) <= LETZTES and any(rang(n) != REICH for n in kette):
            stufe = Stufe(kette[-1], teil.von, teil.bis, teil.fundstelle, artikel)
            stufe.oben = kette[-2::-1]
            ergebnis.append(stufe)
    if ergebnis:
        return ergebnis  # eine Liste ist genauer als die Sätze daneben
    for satz in _saetze(artikel):
        ergebnis += _aus_satz(satz, artikel, namen, True)
    return ergebnis


def _aus_satz(satz, artikel, namen, eigener):
    genannt = suche.nennt(satz, namen)
    if not BEZUG.search(satz) or not (genannt or eigener and ORT_GEMEINT.search(satz)):
        return []
    wann = zeit(satz)
    if wann is None or (wann[0] or wann[1]) > LETZTES:
        return []
    funde = [n for n, _s in gebiete(satz)]
    # „unter die Herrschaft der Kurpfalz“ meint die Kurpfalz
    funde = [n for n in funde if rang(n) != REICH]
    if not funde:
        return []
    von, bis, genau = wann
    hinweis = "" if genau else _("Only the century is given.")
    raenge = [rang(n) for n in funde]
    if len(funde) > 1 and len(set(raenge)) == len(raenge):
        kette = [n for _r, n in sorted(zip(raenge, funde), reverse=True)]
        stufe = Stufe(kette[0], von, bis, satz.strip(), artikel, hinweis)
        stufe.oben = kette[1:]
        return [stufe]
    if len(funde) > 1:
        hinweis += _(" The sentence names several territories, please read carefully.")
    return [Stufe(n, von, bis, satz.strip(), artikel, hinweis.strip()) for n in funde]


def lies_gebiet(artikel, namen):
    """Ein Artikel über Herrschaft, Kloster oder Amt nennt den Ort"""
    ergebnis = []
    titel = re.sub(r"\s*\([^)]*\)$", "", artikel.titel)
    text = wiki.bereinige(artikel.text)
    for satz in (s for z in text.splitlines() if z.strip() for s in SATZENDE.split(z)):
        # „Tochterkloster des Klosters Ebrach“ nennt nicht den Ort Ebrach
        if not suche.nennt(GEBIET.sub(" ", satz), namen):
            continue
        wann = zeit(satz)
        if wann and (wann[0] or wann[1]) > LETZTES:
            continue
        satz = " ".join(satz.strip("*#: ").split())
        stelle = suche._wort(next(n for n in namen if suche.nennt(satz, [n]))).search(satz)
        if len(satz) > 320:
            satz = "…%s…" % satz[max(0, stelle.start() - 150) : stelle.end() + 150]
        ergebnis.append(
            Stufe(titel, *(wann[:2] if wann else (None, None)), satz, artikel,
                  _("Please check whether the year refers to your place.") if wann else _("The sentence gives no year."))
        )  # fmt: skip
    # am besten ein Satz mit Jahr
    ergebnis.sort(key=lambda s: s.von is None and s.bis is None)
    return ergebnis[:1]


# ------------------------------------------------------------ Suche im Netz
WORTE = ("[Aa]mt", "[Hh]errschaft", "[Kk]loster", "[Ss]tift", "[Aa]btei", "[Vv]ogtei", "[Gg]rafschaft", "[Gg]ericht")
MEHR = 5  # so viele Gebiete werden höchstens selbst nachgeschlagen
AUFGEHOBEN = re.compile(
    r"aufgehoben|aufgelöst|Aufhebung|Auflösung|säkularisiert|Säkularisation|erlosch|endete|mediatisiert"
)
IST_IN = re.compile(r"\b(?:in|im|innerhalb|des|der|zu[mr]?|zählte|gehörte)\b")


def _schluessel(name):
    """„Neu-Titschein“ und „Neutitschein“ sind dasselbe"""
    return re.sub(r"[\s-]", "", kern.norm(name))


def _verweise(artikel):
    """{Name im Text: Titel des verlinkten Artikels}"""
    ergebnis = {}
    for ziel, text in re.findall(r"\[\[([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|([^\[\]]*))?\]\]", artikel.text):
        ergebnis.setdefault(_schluessel(text or ziel), ziel.strip())
    return ergebnis


def _lebenszeit(artikel):
    """(letztes Jahr oder None, Satz): bis wann es das Gebiet gab"""
    for satz in _saetze(artikel):
        if AUFGEHOBEN.search(satz) and not re.search(r"wieder|neu gegründet|nicht aufgehoben", satz):
            jahre = [int(j) for j in re.findall(r"\b(1[2-8]\d\d)\b", satz)]
            if jahre and jahre[-1] >= 1500:
                stelle = AUFGEHOBEN.search(satz).start()
                nah = min(re.finditer(r"\b1[2-8]\d\d\b", satz), key=lambda f: abs(f.start() - stelle))
                return int(nah.group()), satz.strip()
    return None, ""


def _darueber(artikel, stufe):
    """(Gebiet darüber, Satz) aus den ersten Sätzen eines Artikels über das Gebiet"""
    for nummer, satz in enumerate(_saetze(artikel)):
        if nummer > 3:
            break
        for name, stelle in gebiete(satz):
            if (
                REICH < rang(name) < stufe.rang and _schluessel(name) != _schluessel(stufe.name)
                and IST_IN.search(satz[max(0, stelle - 25) : stelle])
            ):  # fmt: skip
                return name, satz.strip()
    return None, ""


class Suche:
    """Liest die Artikel zum Ort und zu seinen Herrschaften; `stufen` ist das Ergebnis."""

    def __init__(self, db, place, quellen, melden=lambda text: None):
        self.quellen, self.melden = quellen, melden
        self.namen, self.oben = suche.suchworte(db, place)
        self.fehler, self.stufen, self.gelesen = [], [], []
        self._artikel = {}
        for seite in quellen:
            try:
                self._seite(seite)
            except kern.GovFehler as err:
                self.fehler.append(str(err))
        self._ordne()

    def _lies(self, seite, titel):
        if (seite, titel) not in self._artikel:
            self.melden("%s: %s" % (seite.name, titel))
            self._artikel[seite, titel] = self.quellen[seite].artikel(titel)
        return self._artikel[seite, titel]

    def _seite(self, seite):
        such = suche.Suche(self.quellen, self.melden)
        funde = such.suche(seite, self.namen, self.oben)
        self.fehler += such.fehler
        orte = [f for f in funde if f.art == suche.UEBER_ORT]
        for fund in orte:
            if not fund.an and not (len(orte) == 1 and not self.oben):
                continue
            artikel = self._lies(seite, fund.titel)
            self.gelesen.append(artikel)
            for name in re.findall(r"^[^(]*\((?:deutsch|früher)\s+([A-ZÄÖÜ][^,;()]*)", fund.auszug[:200]):
                self.namen += [name.strip()] if name.strip() not in self.namen else []
            eigene = self.namen + [re.sub(r"\s*\([^)]*\)$", "", fund.titel)]
            verweise = _verweise(artikel)
            for stufe in lies_ort(artikel, eigene):
                stufe.verweis = verweise.get(_schluessel(stufe.name))
                self.stufen.append(stufe)
        # Artikel über Herrschaften, die den Ort nennen
        worte = '"%s" intitle:/(%s) /' % (self.namen[0].replace('"', " "), "|".join(WORTE))
        gesehen = {f.titel for f in orte}
        self.melden(_("%s: dominions for %s") % (seite.name, self.namen[0]))
        for titel, _auszug, uebersicht in self.quellen[seite].volltext(worte, 8):
            kurz = re.sub(r"\s*\([^)]*\)$", "", titel)
            if uebersicht or titel in gesehen or not gebiete(kurz) or gebiete(kurz)[0][1]:
                continue
            artikel = self._lies(seite, titel)
            text = wiki.bereinige(artikel.text)
            for stufe in lies_gebiet(artikel, self.namen[:1]):
                if self.oben and not suche.nennt(text, self.oben):
                    continue  # wohl ein gleichnamiger Ort in einer anderen Gegend
                stufe.verweis = titel
                self.stufen.append(stufe)

    def _ordne(self):
        """Gleiches zusammenfassen, Gebiete nachschlagen, Zeiten ergänzen"""
        gruppen = {}
        for stufe in self.stufen:
            alt = next(
                (s for s in gruppen.get(_schluessel(stufe.name), ()) if s.oben == stufe.oben or not stufe.oben),
                None,
            )
            if alt is None:
                gruppen.setdefault(_schluessel(stufe.name), []).append(stufe)
            elif stufe.von is not None or stufe.bis is not None:
                if alt.von is None and alt.bis is None:
                    alt.von, alt.bis, alt.satz, alt.artikel, alt.hinweis = (
                        stufe.von, stufe.bis, stufe.satz, stufe.artikel, stufe.hinweis)  # fmt: skip
                elif stufe.satz != alt.satz:
                    werte = [j for j in (alt.von, stufe.von) if j]
                    alt.von = min(werte) if werte else None
                    enden = [j for j in (alt.bis, stufe.bis) if j]
                    alt.bis = max(enden) if enden else None
                    alt.satz += " / " + stufe.satz
        self.stufen = [s for g in gruppen.values() for s in g]
        for stufe in [s for s in self.stufen if s.rang > LAND][:MEHR]:
            if not stufe.oben or stufe.bis is None:
                self._schlage_nach(stufe)

    def _schlage_nach(self, stufe):
        seite = suche.WIKIPEDIA
        if seite not in self.quellen:
            return
        titel = stufe.verweis or stufe.name
        try:
            artikel = self._lies(seite, titel)
        except kern.GovFehler:
            return  # kein eigener Artikel
        if wiki.ist_begriffsklaerung(artikel) or not gebiete(artikel.titel + " X") and not re.search(
            WORTE_IM_TITEL, artikel.titel
        ):
            return
        if stufe.bis is None:
            ende, satz = _lebenszeit(artikel)
            if ende and ende > (stufe.von or 0) and ende <= LETZTES:
                stufe.bis = ende
                stufe.hinweis += _(" End according to the article “%s”: “%s”") % (artikel.titel, satz[:220])
        if not stufe.oben:
            name, satz = _darueber(artikel, stufe)
            if name:
                stufe.oben = [name]
                stufe.hinweis += _(" “%s” according to the article “%s”: “%s”") % (name, artikel.titel, satz[:220])
        stufe.hinweis = stufe.hinweis.strip()


WORTE_IM_TITEL = r"^(?:%s)\b" % "|".join(WORTE)


# ------------------------------------------------------------ Vorschläge
def _tage(von, bis):
    return _innen(
        kern.gov_tag("%04d" % von, False) if von else None,
        kern.gov_tag("%04d" % bis, True) if bis else None,
    )


def _ende(stufe, stufen, habsburg, grenze):
    """(Jahr, Begründung), wenn keine Fundstelle ein Ende nennt"""
    spaeter = [
        s for s in stufen
        if s is not stufe and s.rang == stufe.rang and s.von and s.von > (stufe.von or 0)
    ]  # fmt: skip
    if spaeter:
        danach = min(spaeter, key=lambda s: s.von)
        return danach.von - 1, _("assumed until the change to “%s”") % danach.name
    if GEISTLICH.match(stufe.name) or any(GEISTLICH.match(n) for n in stufe.oben):
        jahr, grund = 1802, _("end of the ecclesiastical states")
    elif stufe.rang >= KREIS and habsburg:
        jahr, grund = 1848, _("end of manorial rule in Austria, followed by districts")
    else:
        jahr, grund = grenze, _("new administrations begin after that")
    if stufe.von and stufe.von > jahr:
        jahr, grund = LETZTES, _("limit of this window")
    return jahr, _("assumed %d (%s)") % (jahr, grund)


class Einbau:
    """Nimmt die Stufen in die Vorschläge von oh_frueh.Suche auf."""

    def __init__(self, vorschlaege, unten, stufen):
        self.v, self.hier, self.db = vorschlaege, vorschlaege.hier, vorschlaege.db
        self.unten = unten
        self.verwendung = kern.Verwendung(self.db, unten)
        self.schluessel = {kern.norm(k): k for k in self.hier.objekte if k != self.hier.wurzel}
        self.zeilen = []  # [(Stufe, Schlüssel, Zeit, [Gründe])]
        self.orte = {}  # Schlüssel -> Handle vorhandener Orte
        eigene = kern.ortsnamen(kern.ort(self.db, unten))
        stufen = [s for s in stufen if kern.norm(s.name) not in eigene]
        habsburg = any(HABSBURG.search(a.gebiet) for a in vorschlaege.folge if a.von <= 1800 <= a.bis)
        grenze = max(1806, min(LETZTES, wiki.vorschlag_grenzjahr(kern.ort(self.db, unten))))
        for stufe in sorted(stufen, key=lambda s: (s.rang, s.von or 0)):
            gruende, bis = [], stufe.bis
            if bis is None:
                bis, grund = _ende(stufe, stufen, habsburg, grenze)
                gruende.append(_("The end is not given, %s.") % grund)
            if stufe.von is None:
                gruende.append(_("The beginning is not given."))
            if stufe.von and stufe.von > bis:
                continue
            self.zeilen.append((stufe, self._objekt(stufe.name, stufe), _tage(stufe.von, bis), gruende))
        for zeile in self.zeilen:
            self._darueber(*zeile)

    def _objekt(self, name, stufe=None):
        """Schlüssel eines Gebiets; dasselbe Gebiet der Karte nicht noch einmal"""
        norm = kern.norm(name)
        if norm not in self.schluessel:
            schluessel = self.schluessel[norm] = "wiki:" + norm
            obj = self.hier.objekte[schluessel] = kern.GovObjekt(schluessel)
            obj.namen = [(name, "deu", None, None)]
            obj.typ_gramps = TYPEN[rang(name)]
            self.hier.leisten[schluessel] = []
        schluessel = self.schluessel[norm]
        if stufe is not None and stufe.artikel is not None and stufe.artikel.link():
            self.hier._links.setdefault(schluessel, adresse(stufe.artikel))
        return schluessel

    def _vorhanden(self, handle):
        obj = self.hier.objekte[handle] = kern.GovObjekt(handle)
        obj.namen = [(kern.ort(self.db, handle).get_name().get_value(), "", None, None)]
        self.hier.leisten.setdefault(handle, [])
        self.orte[handle] = handle
        return handle

    def _haenge(self, unten, oben, teile):
        """oben für die Zeiten eintragen, in denen noch nichts steht"""
        leiste = self.hier.leisten[unten]
        if unten == oben or self._fuehrt_zu(oben, unten):
            return
        for teil in teile:
            for frei in _ohne([teil], [_innen(v, b) for _z, v, b in leiste]):
                if frei[1] - frei[0] >= KURZ:
                    leiste.append((oben, *(None if math.isinf(t) else int(t) for t in frei)))
        leiste.sort(key=lambda e: e[1] or 0)
        zusammen = []
        for ziel, von, bis in leiste:
            if zusammen and zusammen[-1][0] == ziel and zusammen[-1][2] and zusammen[-1][2] + 1 == von:
                zusammen[-1] = (ziel, zusammen[-1][1], bis)
            else:
                zusammen.append((ziel, von, bis))
        leiste[:] = zusammen

    def _fuehrt_zu(self, start, ziel):
        offen, gesehen = [start], set()
        while offen:
            stelle = offen.pop()
            if stelle == ziel:
                return True
            if stelle not in gesehen:
                gesehen.add(stelle)
                offen += [e[0] for e in self.hier.leisten.get(stelle, ())]
        return False

    def _darueber(self, stufe, schluessel, teil, gruende):
        """Was über dem Gebiet liegt: Fundstelle, größere Stufe des Ortes, sonst Gramps/Karte"""
        kette = [schluessel] + [self._objekt(n) for n in stufe.oben]
        for unten, oben in zip(kette, kette[1:]):
            self._haenge(unten, oben, [teil])
        if not stufe.oben:
            for andere, ziel, zeit2, _g in self.zeilen:
                if andere.rang < stufe.rang and _schnitt([teil], [zeit2]):
                    self._haenge(schluessel, ziel, _schnitt([teil], [zeit2]))
                    gruende.append(_("Above it is “%s” from another reference.") % andere.name)
        spitze = kette[-1]
        spitzenrang = rang(self.hier.objekte[spitze].namen[0][0])
        if spitzenrang != REICH:
            abgeleitet = self._ableiten(spitze, spitzenrang, teil)
            if abgeleitet and spitze == schluessel:
                gruende.append(
                    _("What applies now remains above it: %s (derived, no reference).") % ", ".join(abgeleitet)
                )

    def _ableiten(self, spitze, spitzenrang, teil):
        namen = []
        name = kern.norm(self.hier.objekte[spitze].namen[0][0])
        for stueck in self.v.raster(self.verwendung, self.unten, [teil]):
            weg = self.verwendung.gang(self.unten, self.v.mitte(*stueck))[0][1:]
            weg = [h for h in weg if name not in kern.ortsnamen(kern.ort(self.db, h))]
            gebiet = [h for h in weg if not self.v.staat(self.db, h)]
            staat = [h for h in weg if self.v.staat(self.db, h)]
            if gebiet and spitzenrang > LAND:
                ziele = [(self._vorhanden(gebiet[-1]), stueck)]
            elif staat:
                ziele = [(self._vorhanden(staat[0]), stueck)]
            else:
                ziele = [
                    (a.gebiet, t)
                    for a in self.v.folge
                    for t in _schnitt([a.tage()], [stueck])
                    if kern.norm(a.gebiet) != name
                ]
            for ziel, zeit in ziele:
                self._haenge(spitze, ziel, [zeit])
                titel = self.hier.objekte[ziel].namen[0][0]
                if titel not in namen:
                    namen.append(titel)
        return namen

    def fertig(self):
        """Nach dem Abgleich: vorhandene Orte festhalten"""
        for schluessel, handle in self.orte.items():
            self.v.treffer[schluessel] = kern.Treffer(handle, kern.SICHER, _("already in Gramps", "list entry"))

    def vorschlaege(self):
        """[(Handle, Schlüssel, Zeit, Stufe, [Gründe])], vom Land zur Herrschaft"""
        ergebnis = []
        for stufe, schluessel, teil, gruende in self.zeilen:
            handle = self.v.treffer[schluessel].handle
            offen = []
            for stueck in self.v.raster(self.verwendung, self.unten, [teil]):
                weg = self.verwendung.gang(self.unten, self.v.mitte(*stueck))[0]
                if not handle or handle not in weg:
                    offen.append(stueck)
            for stueck in _vereint(offen):
                if stueck[1] - stueck[0] >= KURZ:
                    ergebnis.append((self.unten, schluessel, stueck, stufe, gruende))
            if not handle or handle == self.unten:
                continue
            # das Gebiet gibt es schon in Gramps: Was fehlt darüber?
            verwendung = kern.Verwendung(self.db, handle)
            for ziel, von, bis in self.hier.leisten[schluessel]:
                oben = self.v.treffer[ziel].handle
                if oben == handle or oben and handle in kern.vorfahren(self.db, oben):
                    continue
                offen = [
                    s for s in self.v.raster(verwendung, handle, [_innen(von, bis)])
                    if len(verwendung.gang(handle, self.v.mitte(*s))[0]) == 1
                ]  # fmt: skip
                for stueck in _vereint(offen):
                    if stueck[1] - stueck[0] >= KURZ and not any(
                        e[0] == handle and e[1] == ziel and e[2] == stueck for e in ergebnis
                    ):
                        ergebnis.append((handle, ziel, stueck, None, [_("So that the chain continues upward.")]))
        return ergebnis


def adresse(artikel):
    """Artikel zum Nachlesen, ohne Versionsnummer"""
    if artikel is None:
        return None
    return artikel.seite.adresse(artikel.titel) if artikel.seite else artikel.link()
