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
"""Herrschafts- und Verwaltungszugehörigkeit aus Wikipedia und anderen Texten."""

import html
import json
import re
import time
import urllib.parse
from collections import defaultdict

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import PlaceType, Url, UrlType

import oh_kern as kern

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

PT = PlaceType


class Seite:
    """Eine Webseite mit MediaWiki-Schnittstelle."""

    def __init__(self, name, technik, lesen, hierarchie=False):
        self.name = name
        self.hierarchie = hierarchie  # Artikel mit Zeile „Regional > Land > Kreis > Ort“
        self.technik = technik  # Ordner von api.php und index.php
        self.lesen = lesen  # Anfang der Artikeladresse

    def adresse(self, titel, version=None):
        if version:
            return self.technik + "index.php?oldid=%s" % version
        return self.lesen + urllib.parse.quote(titel.replace(" ", "_"))


WIKIPEDIA = Seite(
    "Wikipedia", "https://de.wikipedia.org/w/", "https://de.wikipedia.org/wiki/"
)


class Abschnitt:
    """Ein Zeitraum mit seiner Hierarchie, vom großen zum kleinen Gebiet."""

    def __init__(self, von, bis, kette, fundstelle, an):
        self.von = von  # Jahr oder None
        self.bis = bis  # Jahr oder None, einschließlich
        self.kette = kette
        self.fundstelle = fundstelle
        self.an = an
        self.artikel = None  # woher die Angabe stammt
        self.aus_liste = False


class Artikel:
    def __init__(self, titel, version, text):
        self.titel = titel
        self.version = version
        self.text = text
        self.seite = WIKIPEDIA
        self.adresse = None  # nur bei eingefügtem Text einer Webseite
        self.nur_geschichte = True  # Fließtext nur aus Geschichtsabschnitten
        self.teile = [self]

    @property
    def herkunft(self):
        return _("Website") if self.seite is None else self.seite.name

    def link(self):
        if self.seite is None:
            return self.adresse
        return self.seite.adresse(self.titel, self.version)


UEBERLASTET = ("ratelimited", "maxlag", "readonly", "cirrussearch-too-busy-error")


class WikiQuelle:
    """Fragt die offizielle Schnittstelle einer MediaWiki-Seite ab."""

    def __init__(self, holen=None, seite=WIKIPEDIA):
        self.seite = seite
        self._holen = holen or self._aus_dem_netz
        self._zuletzt = 0
        self.pause = 4  # Sekunden bis zum zweiten Versuch bei Überlastung

    def _aus_dem_netz(self, adresse):
        warten = 0.5 - (time.time() - self._zuletzt)
        if warten > 0:
            time.sleep(warten)
        try:
            return kern.netz_holen(adresse, _("server of %s") % self.seite.name)
        finally:
            self._zuletzt = time.time()

    def _frage(self, **werte):
        werte.update(format="json", formatversion="2")
        adresse = self.seite.technik + "api.php?" + urllib.parse.urlencode(werte)
        for versuch in range(2):
            try:
                antwort = json.loads(self._holen(adresse))
            except ValueError:
                raise kern.GovFehler(
                    _("The answer from %s cannot be read.") % self.seite.name
                )
            fehler = antwort.get("error") if isinstance(antwort, dict) else None
            if not fehler or fehler.get("code") not in UEBERLASTET:
                return antwort
            if not versuch:
                time.sleep(self.pause)
        raise kern.GovFehler(
            _("%s is overloaded right now. Please search again in a minute.")
            % self.seite.name
        )

    def volltext(self, worte, anzahl=12):
        """Suche im ganzen Artikeltext: [(Titel, Anfang oder Textstelle, Übersicht?)]"""
        antwort = self._frage(
            action="query", list="search", srsearch=worte, srlimit=str(anzahl)
        )
        treffer = (antwort.get("query") or {}).get("search")
        if treffer is None:
            raise kern.GovFehler(
                _("The search at %s did not work: %s")
                % (self.seite.name, (antwort.get("error") or {}).get("info", _("no reason")))
            )
        stellen = {
            t["title"]: " ".join(
                html.unescape(re.sub(r"<[^>]+>", "", t.get("snippet", ""))).split()
            )
            for t in treffer
        }
        if not stellen or self.seite is not WIKIPEDIA:
            return [(t, text, False) for t, text in stellen.items()]
        antwort = self._frage(
            action="query", prop="extracts|pageprops", ppprop="disambiguation",
            exintro="1", explaintext="1", exsentences="2", exlimit="max",
            titles="|".join(stellen),
        )  # fmt: skip
        seiten = {
            s.get("title"): s for s in (antwort.get("query") or {}).get("pages") or []
        }
        return [
            (
                titel,
                " ".join(seiten.get(titel, {}).get("extract", "").split()) or text,
                "disambiguation" in seiten.get(titel, {}).get("pageprops", {}),
            )
            for titel, text in stellen.items()
        ]

    def lagen(self, worte, genau=False):
        """
        Artikel mit Koordinaten: [(Titel, Beschreibung, Breite, Länge)]. 'genau' nimmt
        nur den Artikel dieses Namens, auch über eine Weiterleitung (Windhuk → Windhoek).
        """
        if genau:
            wahl = {"titles": worte, "redirects": "1"}
        else:
            wahl = {"generator": "search", "gsrsearch": worte, "gsrlimit": "20"}
        antwort = self._frage(
            action="query", prop="coordinates|description", colimit="max", **wahl
        )
        seiten = (antwort.get("query") or {}).get("pages") or []
        return [
            (
                s["title"], s.get("description", ""),
                s["coordinates"][0]["lat"], s["coordinates"][0]["lon"],
            )
            for s in sorted(seiten, key=lambda s: s.get("index", 0))
            if s.get("coordinates")
        ]  # fmt: skip

    def suche(self, name):
        """Artikel, deren Titel mit dem Namen beginnt."""
        antwort = self._frage(action="opensearch", search=name, limit="15")
        if not isinstance(antwort, list) or len(antwort) < 2:
            raise kern.GovFehler(_("The Wikipedia search returned no list."))
        return list(antwort[1])

    def treffer(self, name):
        """
        Artikel zur Auswahl: [(Titel, Beschreibung)]. Übersichtsseiten werden
        aufgelöst, damit auch heute anders benannte Orte auftauchen.
        """
        gesucht = kern.norm(name)
        titel = self.suche(name)
        # Die Suche liefert auch bloß ähnlich geschriebene Namen; die zählen nur,
        # wenn es sonst nichts gibt.
        titel = [t for t in titel if gesucht in kern.norm(t)] or titel
        auswahl = {}
        for eintrag in [t for t in titel if kern.norm(t) == gesucht][:1]:
            artikel = self.artikel(eintrag)
            if ist_begriffsklaerung(artikel):
                titel.remove(eintrag)
                auswahl.update(ziele(artikel))
        for eintrag in titel:
            auswahl.setdefault(eintrag, "")
        ohne = [t for t, text in auswahl.items() if not text]
        if ohne:
            auswahl.update(self._beschreibungen(ohne))
        return list(auswahl.items())

    def _beschreibungen(self, titel):
        antwort = self._frage(
            action="query", prop="description", titles="|".join(titel[:50])
        )
        seiten = (antwort.get("query") or {}).get("pages") or []
        return {
            s["title"]: s["description"]
            for s in seiten
            if s.get("description") and s.get("title") in titel
        }

    def artikel(self, titel):
        antwort = self._frage(
            action="parse", page=titel, prop="wikitext|revid", redirects="1"
        )
        if "parse" not in antwort:
            raise kern.GovFehler(_("The article “%s” does not exist at %s.") % (titel, self.seite.name))
        teil = antwort["parse"]
        artikel = Artikel(teil["title"], teil.get("revid"), teil["wikitext"])
        artikel.seite = self.seite
        if self.seite.hierarchie:
            artikel.text = self._mit_vorlagen(artikel)
        return artikel

    def _mit_vorlagen(self, artikel):
        """Bausteine in den Hierarchie-Zeilen durch ihren Inhalt ersetzen (GenWiki)."""
        text = re.sub(r"<!--.*?-->", "", artikel.text, flags=re.S)
        werte = dict(re.findall(r"\{\{#vardefine:\s*([^|{}]+)\|([^{}]*)\}\}", text))
        text = re.sub(r"\{\{PAGENAME\}\}", lambda _t: artikel.titel, text)
        text = re.sub(
            r"\{\{#var:\s*([^|{}]+)\}\}", lambda t: werte.get(t.group(1), t.group(0)), text
        )
        zeilen = text.split("\n")
        for nummer, zeile in enumerate(zeilen):
            if "{{" not in zeile or not (
                "{{Hierarchie" in zeile or ">" in re.sub(r"<[^<>]+>", "", zeile)
            ):
                continue
            try:
                antwort = self._frage(
                    action="expandtemplates", title=artikel.titel, prop="wikitext", text=zeile
                )
                zeilen[nummer] = antwort["expandtemplates"]["wikitext"]
            except (kern.GovFehler, KeyError, TypeError):
                pass  # dann bleibt es beim übrigen Text
        return "\n".join(zeilen)


# ---------------------------------------------------------------- Wikitext
def bereinige(text):
    """Wikitext in einfachen Text umwandeln, Zeilen bleiben erhalten."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<ref[^>]*/>", "", text)
    text = re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    text = re.sub(r"\{\{(?:nowrap|lang\|\w+)\|([^{}|]*)\}\}", r"\1", text, flags=re.I)
    vorher = None
    while vorher != text:
        vorher = text
        text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = re.sub(r"\[\[(?:Datei|File|Bild|Image|Kategorie):(?:[^\[\]]|\[\[[^\]]*\]\])*\]\]",
                  "", text, flags=re.I)  # fmt: skip
    text = re.sub(r"\[\[(?:[^\[\]|]*\|)?([^\[\]|]*)\]\]", r"\1", text)
    text = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", text)
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text.replace("'''", "").replace("''", ""))
    return text.replace("\u00a0", " ").replace("\u00ad", "")


def ist_begriffsklaerung(artikel):
    return bool(re.search(r"\{\{\s*Begriffsklärung\s*[|}]", artikel.text, re.I))


def ziele(artikel):
    """{Titel: Beschreibung} der Artikel auf einer Begriffsklärungsseite."""
    ergebnis = {}
    for zeile in artikel.text.splitlines():
        treffer = re.search(r"\[\[([^\[\]|#:]+)", zeile)
        if zeile.startswith("*") and treffer:
            text = " ".join(bereinige(zeile).strip("* ").split())
            ergebnis.setdefault(treffer.group(1).strip(), text)
    return ergebnis


GEBIET = (
    r"(?:Heiliges Römisches Reich|(?:Reichs|Land|Mark|Burg|Pfalz|Wild|Rhein)?[Gg]rafschaft"
    r"|(?:Kur|Groß|Erz)?[Ff]ürstentum|(?:Groß|Erz)?[Hh]erzogtum|Königreich"
    r"|(?:Kur|Erz|Hoch|Reichs)[Ss]tift|(?:Erz|Fürst)?[Bb]istum|Fürstabtei|Reichsabtei"
    r"|Reichsritterschaft|Reichsstadt|(?:Reichs|Standes|Unter)?[Hh]errschaft|Kurpfalz"
    r"|Kurmainz|Kurköln|Kurtrier|Kursachsen|(?:Ober|Pfleg|Justiz|Oberjustiz|Kloster)?[Aa]mt"
    r"|Vogtei|Obervogtei|Kellerei|Zent|Reichsgau|(?:Land|Alt)?[Kk]reis"
    r"|(?:Gerichts|Amts|Land)?[Bb]ezirk|Okres)"
)
VERWALTUNG = re.compile(
    GEBIET + r"|[Kk]reis\b|Regierungsbezirk|Provinz|Reich\b|Republik|republik|Freistaat"
    r"|Departement|Département|Kanton|Distrikt|Besatzungszone|Volksstaat"
)
TAG = r"(?:\d{1,2}\.\s*(?:[A-Za-zä]+\.?|\d{1,2}\.)\s*)?"
ZEIT = re.compile(
    r"^\s*(?:(?P<wort>vor|bis|ab|seit|von|zwischen|um|nach|in)\s+)?"
    r"(?:(?:dem|der|zum|ca\.|etwa|circa|Jahre?)\s+)*"
    + TAG + r"(?P<eins>\d{3,4})"
    r"(?:\s*(?:–|—|-|bis|und)\s*(?:ca\.\s*)?" + TAG + r"(?P<zwei>\d{3,4}))?"
    r"\s*:\s*(?P<rest>.+)$",
    re.I,
)  # fmt: skip


def _teile_kette(text):
    """'Reich, Grafschaft, Amt' -> Liste; Klammerzusätze entfallen."""
    vorher = None
    while vorher != text:
        vorher = text
        text = re.sub(r"\([^()]*\)", " ", text)
    teile = [" ".join(t.split()).strip(" .;") for t in re.split(r"[,;]", text)]
    return [t for t in teile if t]


def lies_listen(artikel):
    """Listen wie '* ab 1712: Heiliges Römisches Reich, Fürstentum X, Amt Y'."""
    bloecke, block = [], []
    for zeile in bereinige(artikel.text).splitlines() + [""]:
        treffer = re.match(r"^[*:]\s*([^*:].*)$", zeile)
        zeit = ZEIT.match(treffer.group(1)) if treffer else None
        if zeit:
            kette = _teile_kette(zeit.group("rest"))
            passend = [t for t in kette if VERWALTUNG.search(t)]
            if passend and all(len(t) <= 70 for t in kette):
                block.append((zeit, kette, treffer.group(1).strip()))
        elif not re.match(r"^[*:]", zeile) and block:
            bloecke.append(block)
            block = []
    ergebnis = []
    for block in bloecke:
        # eine einzelne Zeile, die nur ein Gebiet nennt, ist meist ein Ereignis
        if len(block) == 1 and len(block[0][1]) < 2:
            continue
        roh = []
        for zeit, kette, text in block:
            wort = (zeit.group("wort") or "").lower()
            eins = int(zeit.group("eins"))
            zwei = int(zeit.group("zwei")) if zeit.group("zwei") else None
            if zwei is not None:
                von, bis = eins, zwei
            elif wort == "vor":
                von, bis = None, eins - 1
            elif wort == "bis":
                von, bis = None, eins
            else:
                von, bis = eins + (wort == "nach"), None
            roh.append([von, bis, kette, text])
        for index, eintrag in enumerate(roh):
            if eintrag[0] is None and index:  # "bis 1821" als Folgezeile
                vorher = roh[index - 1][1]
                if vorher is not None and vorher < eintrag[1]:
                    eintrag[0] = vorher + 1
            if eintrag[1] is None:
                spaeter = [e[0] for e in roh if e[0] and e[0] > eintrag[0]]
                eintrag[1] = min(spaeter) - 1 if spaeter else None
        for von, bis, kette, text in roh:
            if von is None or bis is None or von <= bis:
                ergebnis.append(Abschnitt(von, bis, kette, text, True))
                ergebnis[-1].aus_liste = True
    return ergebnis


NAME = r"(?:\s+(?:der|des|von|zu|zum|im|am|an))?\s+[A-ZÄÖÜ][\w-]+(?:\s+an\s+der\s+[A-Z]\w+)?"
GEBIET_IM_TEXT = re.compile(
    r"\b(?P<art>" + GEBIET + r")(?:e?s)?(?P<name>(?:-[A-ZÄÖÜ][\w-]+)?(?:" + NAME + r")?)"
    r"|\b(?P<staat>Tschechoslowakei|Österreich-Ungarn|Protektorat Böhmen und Mähren)\b"
)
BEZUG = re.compile(
    r"gehör|unterst|zähl|Teil |\bkam\b|\bfiel|gelang|zugeschlag|zugeordnet|Besitz|verkauf"
    r"|verpfänd|erwarb|\blag\b|\bging\b|übergegang|wechselt",
)
OHNE_NAMEN = (
    "Heiliges Römisches Reich", "Kur", "Tschechoslowakei", "Österreich-Ungarn", "Protektorat"
)  # fmt: skip


def _zeit_im_satz(satz):
    jahr = r"(?:dem |zum )?(?:Jahre? )?" + TAG + r"(\d{4})"
    treffer = re.search(r"(?:[Vv]on|[Zz]wischen) " + jahr + r" (?:bis|und) " + jahr, satz)
    treffer = treffer or re.search(r"\b(\d{4})\s*(?:–|—|-|bis)\s*(\d{4})\b", satz)
    if treffer:
        return int(treffer.group(1)), int(treffer.group(2))
    treffer = re.search(r"\b[Bb]is " + jahr, satz)
    if treffer:
        return None, int(treffer.group(1))
    treffer = re.search(r"\b(1[0-9]\d\d)\b", satz)
    if treffer:
        return int(treffer.group(1)), None
    for muster, beginn in KRIEGSENDE:
        if re.search(muster, satz):
            return beginn, None
    return None


KRIEGSENDE = (
    (r"\b[Nn]ach (?:dem )?(?:Ende des )?(?:Ersten|1\.) Weltkriegs?", 1918),
    (r"\b[Nn]ach (?:dem )?(?:Ende des )?(?:Zweiten|2\.) Weltkriegs?", 1945),
)


def lies_text(artikel, bezug=BEZUG):
    """Vorschläge aus dem Fließtext. Unsicher, daher nie vorab angehakt."""
    ergebnis, gesehen = [], set()
    in_geschichte, ebene = not artikel.nur_geschichte, 0
    for zeile in bereinige(artikel.text).splitlines():
        kopf = re.match(r"^(=+)\s*(.*?)\s*=+\s*$", zeile)
        if kopf:
            if not artikel.nur_geschichte:
                continue
            if in_geschichte and len(kopf.group(1)) <= ebene:
                in_geschichte = False
            if not in_geschichte and re.search("geschicht", kopf.group(2), re.I):
                in_geschichte, ebene = True, len(kopf.group(1))
            continue
        if not in_geschichte or not zeile.strip() or zeile[0] in "*:|{!#":
            continue
        for satz in re.split(r"(?<=[a-zäöüß\d)]{2}\.)\s+(?=[A-ZÄÖÜ])", zeile):
            zeit = _zeit_im_satz(satz)
            if zeit is None or not bezug.search(satz):
                continue
            namen = []
            for fund in GEBIET_IM_TEXT.finditer(satz):
                art, name = fund.group("art"), fund.group("name")
                if fund.group("staat"):
                    art, name = fund.group("staat"), ""
                if not name and not art.startswith(OHNE_NAMEN):
                    continue
                voll = " ".join((art + name).split())
                if voll not in namen:
                    namen.append(voll)
            if not namen:
                continue
            raenge = [kern.RANG.get(int(typ_von(n, 1)), 5) for n in namen]
            if len(set(raenge)) == len(raenge):
                ketten = [[n for _r, n in sorted(zip(raenge, namen))]]
            else:
                ketten = [[n] for n in namen]
            for kette in ketten:
                schluessel = (zeit, tuple(kette))
                if schluessel not in gesehen:
                    gesehen.add(schluessel)
                    text = satz.strip()
                    if not any(str(j) in satz for j in zeit if j):
                        text = _("Year derived from the end of the war: ") + text
                    ergebnis.append(Abschnitt(*zeit, kette, text, False))
    return ergebnis


# ---------------------------------------------------------------- GenWiki
# Wegweiser der Webseite, keine Gebiete
KEIN_GEBIET = re.compile(
    r"^(?:Portal|Kategorie):|^Region(?:al|en|ale Forschung)?$|Territori|^Ehemalige |^Historische "
)
JAHR = r"(1\d{3}|20\d\d)"
BEZUG_LISTE = re.compile(
    BEZUG.pattern + r"|^(?:[Aa]b|[Ss]eit|[Bb]is|[Vv]on|\d{4})\b[^,;]{0,25}\b(?:im|in|zum|zur)\b"
)


def _spanne(text):
    """(von, bis) aus „Ab 1945“, „bis 1945“ oder „1871-1918“, sonst None."""
    treffer = re.search(JAHR + r"\s*(?:–|—|-|bis|und)\s*" + JAHR, text)
    if treffer:
        von, bis = int(treffer.group(1)), int(treffer.group(2))
        return (von, bis) if von <= bis else None
    treffer = re.search(r"\b(ab|seit|nach|bis|vor)\s+(?:ca\. )?" + JAHR + r"\b", text, re.I)
    if not treffer:
        return None
    wort, jahr = treffer.group(1).lower(), int(treffer.group(2))
    if wort in ("bis", "vor"):
        return None, jahr - (wort == "vor")
    return jahr + (wort == "nach"), None


def lies_hierarchie(artikel, namen=()):
    """Zeilen wie „Bis 1945: Regional > Deutsches Reich > Preußen > Landkreis X > Ort“."""
    ergebnis, davor = [], ""
    eigene = {kern.norm(n) for n in namen} | {kern.norm(re.sub(r"\s*\(.*", "", artikel.titel))}
    for roh in re.sub(r"<br\s*/?>|</br>", "\n", artikel.text, flags=re.I).splitlines():
        zeile = " ".join(bereinige(roh).split()).lstrip("*:# ")
        if not zeile:
            continue
        kopf, davor = davor, zeile
        teile = [t.strip(" -") for t in zeile.split(">")]
        if len(teile) < 3 or len(zeile) > 400:
            continue
        zeit = None
        vorspann = re.match(r"^(.*?):\s+(.*)$", teile[0])
        if vorspann:
            zeit, teile[0] = _spanne(vorspann.group(1)), vorspann.group(2)
        ist_hierarchie = "Hierarchie" in kopf or "Hierarchie" in zeile
        if not ist_hierarchie and not KEIN_GEBIET.search(teile[0]):
            continue
        if zeit is None and "Hierarchie" in kopf and ">" not in kopf:
            zeit = _spanne(kopf)
        # das letzte Glied ist der Ort selbst, dort steht kein Verweis
        letztes = roh.split(">")[-1]
        if "[[" not in letztes or kern.norm(re.sub(r"\s*\(.*", "", teile[-1])) in eigene:
            teile.pop()
        kette = []
        for teil in teile:
            if KEIN_GEBIET.search(teil):
                continue
            spanne = _spanne(teil)  # „Deutschland 1871-1918“
            if spanne and None not in spanne:
                zeit = zeit or spanne
                teil = re.sub(JAHR + r"\s*(?:–|—|-|bis)\s*" + JAHR, "", teil)
            teil = " ".join(re.sub(r"\([^()]*\)", " ", teil).split())
            if teil and teil not in kette:
                kette.append(teil)
        if not kette:
            continue
        fundstelle = _("Line “Hierarchie”: “%s”") % zeile
        if zeit is None:
            fundstelle += _(
                " ATTENTION, the years are missing. Please enter them before checking this."
            )
        ergebnis.append(Abschnitt(*(zeit or (None, None)), kette, fundstelle, False))
    return ergebnis


def _lies_stand(text):
    """„1895 Olpe, Stadt in Deutschland, Königreich Preußen, …, Kreis Olpe“: gilt nur 1895."""
    ergebnis = []
    for zeile in text.splitlines():
        treffer = re.match(r"^\*+\s*" + JAHR + r"\b(?!\s*[-–/])[^,]*,.*?\bin\s+(.+)$", zeile)
        if not treffer:
            continue
        kette = []
        for teil in _teile_kette(treffer.group(2)):
            if len(teil) > 45 or not (
                VERWALTUNG.search(teil) or teil in ("Deutschland", "Preußen", "Österreich")
            ):
                break
            kette.append(teil)
        if len(kette) > 1:
            jahr = int(treffer.group(1))
            stelle = " ".join(zeile.strip("* ").split())[:300]
            ergebnis.append(
                Abschnitt(jahr, jahr, kette, _("Documented only for %d: “%s”") % (jahr, stelle), False)
            )
    return ergebnis


def lies_genwiki(artikel, namen=()):
    """GenWiki: Hierarchie-Zeile, Verwaltung und Geschichte, auch in Stichpunkten."""
    zeilen, drin, ebene = [], False, 0
    for zeile in bereinige(artikel.text).splitlines():
        kopf = re.match(r"^(=+)\s*(.*?)\s*=+\s*$", zeile)
        if kopf:
            if re.search(r"politisch|verwaltung|geschicht|zugehörig", kopf.group(2), re.I):
                if not re.search(r"kirch|pfarr|gesellschaft|quelle|bibliogra", kopf.group(2), re.I):
                    drin, ebene = True, len(kopf.group(1))
                    continue
            if len(kopf.group(1)) <= ebene or re.search("kirch", kopf.group(2), re.I):
                drin = False
        elif drin:
            zeilen.append(zeile)
    teil = Artikel(artikel.titel, artikel.version, "\n".join(z.lstrip("* ") for z in zeilen))
    teil.nur_geschichte = False
    listen = lies_listen(artikel)
    bekannt = {(t.von, t.bis, tuple(t.kette)) for t in listen}
    text = [
        t
        for t in _lies_stand("\n".join(zeilen)) + lies_text(teil, BEZUG_LISTE)
        if (t.von, t.bis, tuple(t.kette)) not in bekannt
    ]
    return lies_hierarchie(artikel, namen) + listen + text


# ---------------------------------------------------------------- Claude
CLAUDE = "https://claude.ai/new"
OHNE_ABSCHNITT = re.compile(
    r"einzelnachweis|literatur|weblink|persönlichkeit|söhne und töchter|verkehr|sport"
    r"|bildung|vereine|sehenswürdig|bauwerk|galerie|wirtschaft|kultur|klima|siehe auch"
    r"|partnerschaft|wappen|anmerkung|tourismus|veranstaltung", re.I,
)  # fmt: skip
LAENGE = 60000
FRAGE = """Du hilfst bei der Ahnenforschung. Unten steht der Text des Artikels „%(titel)s“. Suche darin, zu welchen Herrschaften und Verwaltungsgebieten der Ort „%(ort)s“ im Lauf der Zeit gehörte (zum Beispiel Reich, Königreich, Grafschaft, Hochstift, Provinz, Kreis, Amt).

Antworte nur mit einem Codeblock. Darin steht je Zeitraum eine Zeile mit vier Feldern, getrennt durch einen senkrechten Strich:
von | bis | größtes Gebiet > ... > kleinstes Gebiet | wörtliches Zitat aus dem Text

Beispiel für den Aufbau (nicht übernehmen):
1500 | 1802 | Heiliges Römisches Reich > Hochstift Musterstadt > Amt Beispiel | Von 1500 bis 1802 gehörte der Ort zum Amt Beispiel im Hochstift Musterstadt.

Regeln:
- Verwende nur, was im Text steht. Ergänze nichts aus eigenem Wissen, auch nicht, wenn du es sicher weißt.
- von und bis sind Jahreszahlen, bis einschließlich. Steht ein Jahr nicht im Text, schreibe einen Bindestrich.
- Nenne Gebiete in der Grundform, also „Grafschaft Waldeck“ statt „der Grafschaft Waldeck“. Der Ort selbst gehört nicht in die Kette.
- Das Zitat muss Zeichen für Zeichen aus dem Text stammen, höchstens zwei Sätze.
- Kirchliche Zugehörigkeit, bloße Besitzer einzelner Höfe und Ereignisse ohne Gebietswechsel weglassen.
- Steht nichts Passendes im Text, schreibe nur: KEINE ANGABEN

Text des Artikels:
%(text)s
"""


def _artikeltext(artikel):
    """Lesbarer Text ohne Abschnitte, in denen keine Zugehörigkeit steht."""
    zeilen, weg = [], 0
    for zeile in bereinige(artikel.text).splitlines():
        kopf = re.match(r"^(=+)\s*(.*?)\s*=+\s*$", zeile)
        if kopf:
            ebene = len(kopf.group(1))
            if weg and ebene <= weg:
                weg = 0
            if not weg and OHNE_ABSCHNITT.search(kopf.group(2)):
                weg = ebene
        if not weg and zeile.strip() and not zeile.startswith(("{|", "|", "!")):
            zeilen.append(zeile.strip())
    return "\n".join(zeilen)


def claude_frage(artikel, ortsname, laenge=LAENGE):
    """(Text zum Einfügen bei Claude, wurde gekürzt)"""
    text = _artikeltext(artikel)
    frage = FRAGE % {"titel": artikel.titel, "ort": ortsname, "text": text[:laenge]}
    return frage, laenge is not None and len(text) > laenge


def _glatt(text):
    text = re.sub(r"[„“”‚‘’«»\"'*`]", "", text)
    return " ".join(re.sub(r"[‐‑–—]", "-", text).casefold().split())


def ohne_frage(text):
    """
    (Text ohne die Vorlage der Frage, Frage war enthalten). Wer die ganze Seite von
    claude.ai kopiert, hat Frage und Antwort zusammen.
    """

    def kern_(zeile):
        return _glatt(zeile).strip("-• |")

    if "Du hilfst bei der Ahnenforschung. Unten steht der Text" not in text:
        return text, False
    vorlage = {kern_(z) for z in FRAGE.splitlines() if "%(" not in z}
    return "\n".join(z for z in text.splitlines() if kern_(z) not in vorlage), True


def nichts_gefunden(text):
    """Ist das die Antwort „KEINE ANGABEN“? Ein langer Text, der es nur erwähnt, nicht."""
    rest, ganze_seite = ohne_frage(text)
    rest = " ".join(rest.split())
    if ganze_seite:
        rest = rest[-300:]  # davor steht noch der Artikel
    return "KEINE ANGABEN" in rest and len(rest) <= 300


def lies_antwort(antwort, artikel):
    """
    Antwort von Claude in Abschnitte umwandeln. Jede Zeile wird mit dem Artikel
    verglichen; was dort nicht steht, wird gekennzeichnet. Nie vorab angehakt.
    """
    quelle = _glatt(bereinige(artikel.text))
    roh = []
    for zeile in ohne_frage(antwort)[0].splitlines():
        felder = [f.strip() for f in zeile.strip().strip("|").split("|", 3)]
        if len(felder) != 4:
            continue
        jahre = []
        for feld in felder[:2]:
            feld = feld.strip("*` ")
            zahlen = re.findall(r"(?<!\d)\d{3,4}(?!\d)", feld)
            if len(zahlen) == 1 and len(feld) <= 30:  # auch „1. Juli 1867“
                jahre.append(int(zahlen[0]))
            elif feld.lower() in ("", "-", "–", "—", "?", "heute", "unbekannt"):
                jahre.append(None)
        kette = [t.strip(" *`.") for t in re.split(r">|→|&gt;", felder[2])]
        kette = [t for t in kette if t and t not in ("-", "...", "…")]
        if len(jahre) != 2 or not kette or jahre == [None, None]:
            continue
        if None not in jahre and jahre[0] > jahre[1]:
            continue
        zitat = felder[3].strip(" |*`\"„“”")
        maengel = []
        stuecke = [s for s in map(_glatt, re.split(r"\[?(?:\.\.\.|…)\]?", zitat)) if s]
        if not stuecke or not all(s in quelle for s in stuecke):
            maengel.append(_("quote is not in the article in this form"))
        for jahr in jahre:
            if jahr and not re.search(r"\b%d\b" % jahr, quelle):
                maengel.append(_("year %d is not in the article") % jahr)
        for name in kette:
            # Beugung zulassen: "Hochstifts Würzburg", "Landgrafschaft Hessens"
            if not all(w[: max(4, len(w) - 2)] in quelle for w in _glatt(name).split()):
                maengel.append(_("“%s” is not in the article") % name)
        roh.append([jahre[0], jahre[1], kette, zitat, maengel])
    ergebnis = []
    for von, bis, kette, zitat, maengel in roh:
        text = _("Claude: “%s”") % zitat
        if bis is None:
            spaeter = [e[0] for e in roh if e[0] and e[0] > von]
            if spaeter:
                bis = min(spaeter) - 1
                text += _(" (end taken from the next entry)")
        if maengel:
            text = _("ATTENTION, %s. %s") % ("; ".join(maengel), text)
        ergebnis.append(Abschnitt(von, bis, kette, text, False))
        # bei mehreren Artikeln den merken, in dem das Zitat steht
        stueck = _glatt(zitat)[:60]
        ergebnis[-1].artikel = next(
            (a for a in artikel.teile if stueck and stueck in _glatt(bereinige(a.text))),
            artikel.teile[0],
        )
    return ergebnis


# ---------------------------------------------------------------- Typen
def typ_von(name, stelle):
    """Gramps-Ortstyp aus dem Namen, sonst aus der Stelle in der Kette."""
    klein = name.lower()
    muster = [
        (r"heiliges römisches reich|deutsches reich|bundesrepublik|^ddr$"
         r"|tschechoslowakei|österreich-ungarn"
         r"|deutsche demokratische", PT.COUNTRY),
        (r"königreich|kaiserreich", PT.COUNTRY if stelle == 0 else PT.STATE),
        (r"regierungsbezirk", PT.REGION),
        (r"provinz", PT.PROVINCE),
        (r"departement|département", PT.DEPARTMENT),
        (r"landkreis|^kreis|kreis$|oberamt|^okres|^bezirk|^politischer bezirk", PT.COUNTY),
        (r"grafschaft|fürstentum|herzogtum|stift|bistum|abtei|ritterschaft|reichsstadt"
         r"|herrschaft|^kur|^reichsgau|freistaat|volksstaat|bundesland", PT.STATE),
        (r"amt\b|vogtei|kellerei|^zent|bezirk|distrikt|kanton", PT.DISTRICT),
        (r"gemeinde", PT.MUNICIPALITY),
        (r"^stadt", PT.TOWN),
    ]  # fmt: skip
    for ausdruck, typ in muster:
        if re.search(ausdruck, klein):
            return PlaceType(typ)
    if "besatzungszone" in klein:
        return PlaceType((PT.CUSTOM, "Besatzungszone"))
    return PlaceType({0: PT.COUNTRY, 1: PT.STATE}.get(stelle, PT.DISTRICT))


KURZ = re.compile(r"^(?:" + GEBIET + r"|Freistaat|Volksstaat|Provinz|Landkreis|Kreis|"
                  r"Regierungsbezirk|Bundesrepublik|Bundesland)\s+(.+)$")  # fmt: skip


class _Einordnung:
    def __init__(self, stellen):
        self.stellen = stellen

    def gramps_typ(self, obj):
        return typ_von(obj.namen[0][0], self.stellen.get(obj.id, 2))

    def name(self, obj):
        if obj.id not in self.stellen:
            return ""
        return str(self.gramps_typ(obj))


class WikiHierarchie:
    """Gleiche Schnittstelle wie GovHierarchie, gespeist aus Abschnitten."""

    haupt, weitere = None, {}  # gibt es nur beim GOV
    vollstaendig = False
    fehlend = {}

    def __init__(self, ortsname, abschnitte, artikel=None, grenzjahr=None):
        quellen = [t.artikel for t in abschnitte if t.artikel] or (
            [artikel] if artikel else []
        )
        self.artikel = list({(a.herkunft, a.titel): a for a in quellen}.values())
        orte = {a.herkunft for a in self.artikel}
        self.herkunft = orte.pop() if len(orte) == 1 else _("Internet")
        self.wurzel = "ort"
        wurzel = kern.GovObjekt(self.wurzel)
        wurzel.namen = [(ortsname, "", None, None)]
        self.objekte = {self.wurzel: wurzel}
        stellen = {}
        zuordnungen = defaultdict(list)
        eigene = {kern.norm(v + ortsname) for v in ("", "Gemeinde ", "Stadt ", "Dorf ")}
        for teil in abschnitte:
            bis = teil.bis
            # Listen reichen oft bis heute und enden am Grenzjahr. Einzeln Angehaktes
            # gilt wie angegeben, nur ein offenes Ende wird begrenzt.
            if grenzjahr is not None and not teil.aus_liste:
                if bis is None and (teil.von is None or teil.von <= grenzjahr):
                    bis = grenzjahr
            elif grenzjahr is not None:
                bis = grenzjahr if bis is None else min(bis, grenzjahr)
                if teil.von is not None and teil.von > grenzjahr:
                    continue
            von_tag = kern.gov_tag("%04d" % teil.von, False) if teil.von else None
            bis_tag = kern.gov_tag("%04d" % bis, True) if bis else None
            if None not in (von_tag, bis_tag) and von_tag > bis_tag:
                continue
            kette = [n for n in teil.kette if kern.norm(n) not in eigene]
            schluessel = []
            for stelle, name in enumerate(kette):
                kennung = "wiki:" + kern.norm(name)
                if kennung not in self.objekte:
                    obj = kern.GovObjekt(kennung)
                    obj.namen = [(name, "deu", None, None)]
                    kurz = KURZ.match(name)
                    if kurz:
                        obj.suchnamen = [kurz.group(1)]
                    self.objekte[kennung] = obj
                    stellen[kennung] = stelle
                schluessel.append(kennung)
            for oben, unten in zip(schluessel, schluessel[1:] + [self.wurzel]):
                if oben != unten:
                    zuordnungen[unten].append((oben, von_tag, bis_tag, 1))
        self.einordnung = _Einordnung(stellen)
        leisten = {k: kern.zeitleiste(zuordnungen[k]) for k in self.objekte}
        self.leisten = kern.ohne_kreise(leisten, self.wurzel)

    @staticmethod
    def nur_belegt(*_eintrag):
        return False

    @staticmethod
    def kennung(_place):
        return None  # Wikipedia-Namen sind keine eindeutigen Kennungen

    def links(self, schluessel):
        """Verweise auf genau die gelesenen Fassungen, nur am gewählten Ort."""
        ergebnis = []
        for artikel in self.artikel if schluessel == self.wurzel else ():
            if not artikel.link():
                continue
            url = Url()
            url.set_path(artikel.link())
            url.set_description(
                _("%s: %s (affiliation)") % (artikel.herkunft, artikel.titel)
            )
            url.set_type(UrlType.WEB_HOME)
            ergebnis.append(url)
        return ergebnis

    @staticmethod
    def belege(*_eintrag):
        return []  # die Fundstelle ist der Artikel selbst, siehe links()

    @staticmethod
    def stichjahr(*_eintrag):
        return False

    def link(self, schluessel):
        return next(iter(self.links(schluessel)), None)

    kette = kern.GovHierarchie.kette


def vorschlag_grenzjahr(place):
    """Letztes Jahr vor den schon datierten Oberorten, sonst 1806."""
    beginne = []
    for ref in place.get_placeref_list():
        zeit = kern.wirksam(ref.get_date_object())
        if zeit and zeit != (None, None):
            if zeit[0] is None:
                continue
            beginne.append(zeit[0])
    if not beginne:
        return 1806
    return kern.datetime.date.fromordinal(min(beginne)).year - 1
