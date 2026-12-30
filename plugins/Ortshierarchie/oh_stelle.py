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
"""„Nachlesen“: sucht im Artikel die passende Stelle und öffnet ihn genau dort."""

import re
import urllib.parse
from html.parser import HTMLParser

from gramps.gen.const import GRAMPS_LOCALE as glocale

import oh_kern as kern
import oh_namen as namen
import oh_wiki as wiki

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

BRUCH = "\x00"  # hier stehen im Artikel Fußnoten, neue Zeilen oder Zellen
BLOCK = {"p", "li", "dd", "dt", "tr", "caption", "blockquote", "figcaption", "h2", "h3", "h4"}
KOPF = {"h2", "h3", "h4"}
OHNE_ENDE = {"br", "img", "hr", "wbr", "link", "meta", "input", "source", "track", "col"}
WEG = {"style", "script", "math", "audio", "video"}
WEG_KLASSE = re.compile(
    r"\b(navbox\S*|navigation\S*|NavFrame|mw-editsection|references|noprint|toc|metadata|"
    r"hatnote|error|mw-hidden\S*|noviewer|BoxenVerschmelzen)\b"
)
WEG_ABSCHNITT = re.compile(
    r"(literatur|weblinks|einzelnachweise|anmerkungen|siehe auch|quellen|references|"
    r"see also|external links|further reading|notes|sources|bibliography|citations)\b",
    re.I,
)
GESCHICHTE = re.compile(r"geschicht|history|entstehung|entwicklung|gründung", re.I)
GEHOERTE = re.compile(
    r"gehör|\bteil\b|\bfiel\b|\bkam(en)?\b|erober|unterw|angeglieder|einverleib|erwarb|"
    r"herrschaft|gegründet|entstand|gebiet|part of|conquer|annex|belong|\brul",
    re.I,
)
LEBEN = re.compile(r"(\(r\.|\*|†|reg\.)[^)]*$")
SATZENDE = re.compile(r"(?<=[^\W\d]{3}[.!?])\s+(?=[„\"(]?[A-ZÄÖÜ])")
WORTE = 14  # so viele Wörter markiert der Browser höchstens
MERKEN = 12  # so viele Artikel bleiben bis zum Schließen von Gramps im Speicher


class _Leser(HTMLParser):
    """Zerlegt einen Artikel in [(Sprungmarke, Überschrift, Text, in Tabelle?)]"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stellen, self.text = [], []
        self.marke, self.titel = "", ""
        self.stapel = []  # offene Elemente
        self.weg = 0  # so tief steckt der Leser in Teilen, die nicht zählen
        self.tabelle = 0
        self.neue_marke = ""
        self.ohne = 0  # Ebene der Überschrift „Literatur“; auch alles darunter zählt nicht

    def handle_starttag(self, tag, werte):
        if tag in OHNE_ENDE:
            if tag == "br":
                self.text.append(BRUCH)
            return
        werte = dict(werte)
        stil = (werte.get("style") or "").replace(" ", "")
        weg = (
            tag in WEG
            or bool(WEG_KLASSE.search(werte.get("class") or ""))
            or "display:none" in stil
            or (tag == "sup" and "reference" in (werte.get("class") or ""))
        )
        if tag in BLOCK:
            self._fertig()
        if weg or tag in ("td", "th", "sup", "sub"):
            self.text.append(BRUCH)
        if tag in KOPF:
            self.neue_marke = werte.get("id") or ""
        elif not self.neue_marke and self.stapel and self.stapel[-1][0] in KOPF:
            self.neue_marke = werte.get("id") or ""  # ältere Schreibweise
        self.weg += weg
        self.tabelle += tag == "table"
        self.stapel.append((tag, weg))

    def handle_endtag(self, tag):
        if tag not in [t for t, _w in self.stapel]:
            return
        while self.stapel:
            offen, weg = self.stapel.pop()
            if offen in KOPF:
                self.titel = " ".join("".join(self.text).replace(BRUCH, " ").split())
                self.marke, self.neue_marke, self.text = self.neue_marke, "", []
                ebene = int(offen[1])
                if not self.ohne or ebene <= self.ohne:
                    self.ohne = ebene if WEG_ABSCHNITT.match(self.titel) else 0
            elif offen in BLOCK:
                self._fertig()
            self.weg -= weg
            self.tabelle -= offen == "table"
            if offen == tag:
                break

    def handle_data(self, daten):
        if not self.weg:
            self.text.append(daten)

    def _fertig(self):
        text = re.sub(r"[\u00ad\u200b-\u200f\u2060\ufeff]", BRUCH, "".join(self.text))
        text = " ".join(text.split())
        self.text = []
        if text.strip(BRUCH + " ") and not self.ohne:
            self.stellen.append((self.marke, self.titel, text, self.tabelle > 0))


def zerlege(seite):
    leser = _Leser()
    leser.feed(seite)
    leser.close()
    leser._fertig()
    return leser.stellen


class Stelle:
    def __init__(self, marke="", titel="", satz="", ort=None, jahr=None):
        self.marke, self.titel = marke, titel
        self.satz = satz  # Wortlaut, höchstens WORTE Wörter
        self.ort, self.jahr = ort, jahr  # was davon darin steht


def _namensmuster(name):
    """Findet auch „Mährens“ und „mährisch“"""
    stamm = re.escape(name)
    if name.endswith("en") and len(name) > 5:
        return re.compile(r"\b(%s(s\b|\b)|%sisch)" % (stamm, re.escape(name[:-2])), re.I)
    return re.compile(r"\b%s(s|es)?\b" % stamm, re.I)


def _jahre(text):
    """Jahreszahlen im Text; unter 1000 nur, wenn sie erkennbar Jahre sind"""
    werte = []
    for m in re.finditer(r"(?<![\d.,])(\d{1,4})(?![\d]|[.,]\d|\s*(?:km|m|Meter|Mann|%))", text):
        zahl = int(m.group(1))
        danach = text[m.end() : m.end() + 9]
        davor = text[max(0, m.start() - 12) : m.start()].lower()
        if re.match(r"\s*(v\. ?Chr|BC)", danach) or re.match(r"\. ", danach) and zahl < 32:
            continue
        sicher = re.match(r"\s*(n\. ?Chr|AD|CE)", danach) or re.search(
            r"(\bum|\bjahre?|\bab|\bseit|\bbis|\bnach|\bvor|\bvon|\bin|\bsince|\bfrom|"
            r"\bto|\buntil|\(|–|-|januar|februar|märz|april|mai|juni|juli|august|"
            r"september|oktober|november|dezember)\s*$",
            davor,
        )
        if 0 < zahl <= 2100 and (zahl >= 1000 or (sicher and zahl >= 32)):
            werte.append((zahl, m))
    return werte


def ortsnamen(place):
    """Alle Namen, auch ausgeschrieben und ohne Rang: „Mgft. Mähren“ → „Mähren“"""
    alle = []
    for name in [n.get_value() for n in place.get_all_names() if n.get_value()]:
        voll = namen.voll(name)
        fund = namen.rang(voll)
        alle += [name, voll] + ([voll[-len(fund[1]) :]] if fund else [])
    return list(dict.fromkeys(alle))


def finde(stellen, titel, orte, von=None, bis=None, weitere=()):
    """
    Der Satz, der am besten zu den Orten (weitere: Gebiete darüber) und Jahren passt. Steht nichts
    davon im Artikel, der Abschnitt über die Geschichte.
    """
    ueberall = kern.norm(titel)  # „Böhmen“ steht im Artikel „Königreich Böhmen“ ständig
    muster = [
        (name, _namensmuster(name), 8 if name in orte else 4.5)
        for name in dict.fromkeys([*orte, *weitere])
        if len(name) > 2 and kern.norm(name) not in ueberall
    ]
    beste, punkte = None, 0
    for marke, kopf, text, tabelle in stellen:
        for satz in SATZENDE.split(text):
            zaehler, ort, jahr, treffer = 0, None, None, None
            for name, such, wert in muster:
                m = such.search(satz)
                if m:
                    zaehler, ort, treffer = wert, name, m
                    break
            jahre = _jahre(satz)
            for zahl, m in jahre:
                wert = (
                    5 if zahl == von else 4 if zahl == bis
                    else 2 if von is not None and bis is not None and von < zahl < bis
                    else 0
                )  # fmt: skip
                if LEBEN.search(satz[max(0, m.start() - 12) : m.start()]):
                    wert = min(wert, 1)  # Lebensdaten oder Regierungszeit einer Person
                if wert > (jahr[0] if jahr else 0):
                    jahr = (wert, zahl, m)
            if jahre and not jahr:
                zaehler -= 3  # handelt von einer anderen Zeit
            if jahr:
                zaehler += jahr[0]
                treffer = treffer or jahr[2]
            if not treffer or (not ort and jahr[0] < 2):
                continue
            zaehler += bool(GEHOERTE.search(satz)) + 0.5 * bool(GESCHICHTE.search(kopf))
            zaehler -= 1.5 * tabelle
            if zaehler > punkte:
                stueck = _stueck(satz, treffer)
                if stueck:
                    punkte = zaehler
                    beste = Stelle(marke, kopf, stueck, ort, jahr and jahr[1])
    if beste:
        return beste
    koepfe = [(m, k) for m, k, _text, _tabelle in stellen if m and GESCHICHTE.search(k)]
    koepfe.sort(key=lambda e: not re.match(r"geschichte|history", e[1], re.I))
    return Stelle(*koepfe[0]) if koepfe else Stelle()


def _stueck(satz, treffer):
    """Zusammenhängender Wortlaut rund um den Treffer, ohne Fußnoten darin"""
    anfang = satz.rfind(BRUCH, 0, treffer.start()) + 1
    ende = satz.find(BRUCH, treffer.end())
    ende = len(satz) if ende < 0 else ende
    if BRUCH in satz[treffer.start() : treffer.end()]:
        return ""
    davor = satz[anfang : treffer.start()].split(" ")
    mitte = satz[treffer.start() : treffer.end()]
    danach = satz[treffer.end() : ende].split(" ")
    # das Wort des Treffers steckt am Ende von davor und am Anfang von danach
    vor, nach = davor[:-1], danach[1:]
    platz = WORTE - 1
    links = min(len(vor), max(platz // 2, platz - len(nach)))
    worte = vor[len(vor) - links :] + [davor[-1] + mitte + danach[0]] + nach[: platz - links]
    return " ".join(worte).strip(" ,;:")


def _genau(stellen, stelle):
    """Kommt der Wortlaut weiter oben noch einmal vor, würde der Browser dort halten."""
    for marke, _titel, text, _tabelle in stellen:
        if stelle.satz in text:
            return marke == stelle.marke
    return False


def ziel(adresse, stelle, genau=True):
    """Adresse mit Sprungmarke und dem Wortlaut, den der Browser farbig zeigt"""
    adresse = adresse.split("#")[0]
    if stelle.marke:
        adresse += "#" + urllib.parse.quote(stelle.marke)
    if stelle.satz and genau:
        text = urllib.parse.quote(stelle.satz, safe="").replace("-", "%2D")
        adresse += ("" if stelle.marke else "#") + ":~:text=" + text
    return adresse


class Leser:
    """Lädt Artikel von Wikipedia und merkt sie sich, solange das Fenster offen ist"""

    def __init__(self, holen=None):
        self._holen = holen
        self._artikel = {}
        self._quellen = {}

    def _lade(self, rechner, titel):
        if (rechner, titel) not in self._artikel:
            if rechner not in self._quellen:
                seite = wiki.Seite(
                    "Wikipedia", "https://%s/w/" % rechner, "https://%s/wiki/" % rechner
                )
                self._quellen[rechner] = wiki.WikiQuelle(self._holen, seite)
            antwort = self._quellen[rechner]._frage(
                action="parse", page=titel, prop="text", redirects="1",
                disableeditsection="1", disabletoc="1",
            )  # fmt: skip
            inhalt = antwort.get("parse") if isinstance(antwort, dict) else None
            if not inhalt or not isinstance(inhalt.get("text"), str):
                raise kern.GovFehler(_("The article “%s” does not exist.") % titel)
            if len(self._artikel) >= MERKEN:
                del self._artikel[next(iter(self._artikel))]
            self._artikel[rechner, titel] = (
                inhalt.get("title") or titel, zerlege(inhalt["text"]),
            )  # fmt: skip
        return self._artikel[rechner, titel]

    def suche(self, adresse, orte, von=None, bis=None, weitere=()):
        """(Adresse mit Sprung zur Stelle, Erklärung für den Nutzer)"""
        teile = urllib.parse.urlsplit(adresse)
        rechner = teile.hostname or ""
        if not rechner.endswith(".wikipedia.org") or not teile.path.startswith("/wiki/"):
            return adresse, ""
        titel = urllib.parse.unquote(teile.path[6:]).replace("_", " ")
        try:
            name, stellen = self._lade(rechner, titel)
        except kern.GovFehler as err:
            return adresse, _(
                "The passage could not be searched for, the article opens at the top. %s"
            ) % err
        # nach einer Weiterleitung gilt die Adresse des Zielartikels
        adresse = "https://%s/wiki/%s" % (rechner, urllib.parse.quote(name.replace(" ", "_")))
        stelle = finde(stellen, name, orte, von, bis, weitere)
        return ziel(adresse, stelle, _genau(stellen, stelle)), erklaere(stelle, orte, von, bis)


def erklaere(stelle, orte, von, bis):
    ort = _("“%s”") % orte[0] if orte else _("The place")
    zeit = "–".join(str(j) for j in dict.fromkeys((von, bis)) if j is not None)
    wo = _("section “%s”") % stelle.titel if stelle.titel else _("introduction")
    if not stelle.satz:
        text = _("The article contains neither %s nor a matching year%s.") % (
            ort, " (%s)" % zeit if zeit else "",
        )  # fmt: skip
        return text + (_(" Opened is the %s.") % wo if stelle.marke else "")
    text = _("Passage in the article, %s: “… %s …”") % (wo, stelle.satz)
    if not stelle.ort:
        text += _(" %s does not appear in the article together with this period.") % ort
    elif stelle.jahr is None:
        text += _(" There is no year from the period %s next to it.") % zeit if zeit else ""
    return text
