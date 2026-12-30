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
Allgemeine Suche nach einem Ort auf mehreren Webseiten (ohne GTK).

Gesucht wird im ganzen Artikeltext, zusammen mit einem Oberort. So taucht zu
„Kallendorf“ bei Znaim der Artikel „Chvalovice“ auf, obwohl der Name nicht im
Titel steht. Alle Seiten haben die offizielle MediaWiki-Schnittstelle.
"""

import re
import urllib.parse

from gramps.gen.const import GRAMPS_LOCALE as glocale

import oh_kern as kern
import oh_namen as namen_modul
import oh_wiki as wiki

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

WIKIPEDIA = wiki.WIKIPEDIA
GENWIKI = wiki.Seite(
    "GenWiki", "https://wiki.genealogy.net/", "https://wiki.genealogy.net/", True
)
WIKISOURCE = wiki.Seite(
    "Wikisource", "https://de.wikisource.org/w/", "https://de.wikisource.org/wiki/"
)
ZUERST = (WIKIPEDIA, GENWIKI)  # werden immer durchsucht
WEITERE = (WIKISOURCE,)

UEBER_ORT = _("about the place")
UEBER_GEBIET = _("territory, mentions the place")
GLEICHER_NAME = _("same name")
ERWAEHNT = _("mentions the place")
KI = _("AI overview")  # kopiert aus Google, steht nicht in der Fundliste
RANG = (UEBER_ORT, UEBER_GEBIET, GLEICHER_NAME, ERWAEHNT)

GEBIET_TITEL = re.compile(
    r"^(?:" + wiki.GEBIET + r"|Okres|Kreis|Provinz|Regierungsbezirk|Kanton|Distrikt"
    r"|Departement)\b|^\S+(?:kreis|bezirk|amt|herrschaft)$"
)


class Fund:
    """Ein gefundener Artikel."""

    def __init__(self, seite, titel, art, auszug):
        self.seite, self.titel, self.art, self.auszug = seite, titel, art, auszug
        self.an = False


def _wort(name):
    return re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)", re.I)


def nennt(text, namen):
    return any(_wort(n).search(text) for n in namen)


def einordnen(titel, auszug, namen):
    """Handelt der Artikel vom Ort selbst, von einem Gebiet oder nennt er ihn nur?"""
    kurz = re.sub(r"\s*\([^)]*\)$", "", titel.split(":")[-1]).strip()
    if GEBIET_TITEL.search(kurz):
        return UEBER_GEBIET
    # „Chvalovice (deutsch Kallendorf) ist eine Gemeinde …“
    anfang = re.split(r"\s(?:ist|war|sind|waren|bezeichnet)\s", auszug[:400])[0]
    if "(Familienname)" in titel:
        return ERWAEHNT
    if kern.norm(kurz) in {kern.norm(n) for n in namen}:
        return UEBER_ORT
    # nur als eigener Name, nicht „Osterkopf bei Usseln“
    genannt = "|".join(re.escape(n) for n in namen)
    if len(anfang) < len(auszug[:400]) and re.search(
        r"^(?:%s)\b|\([^()]*(?:deutsch|früher|ehemals|auch|bis \d{4})[^()]*?\b(?:%s)\b"
        % (genannt, genannt), anfang, re.I,
    ):  # fmt: skip
        return UEBER_ORT
    return ERWAEHNT


def suchworte(db, place, weitere=()):
    """(Namen des Ortes, Namen naher Oberorte) für die Suche."""
    namen = [namen_modul.voll(n.get_value().strip()) for n in place.get_all_names()] + list(weitere)
    namen = [n for n in dict.fromkeys(namen) if n and n != "?"]
    oben, offen, gesehen = [], [place], {place.handle}
    while offen and len(oben) < 3:
        for ref in offen.pop(0).get_placeref_list():
            ziel = kern.ort(db, ref.ref)
            if ziel is None or ref.ref in gesehen:
                continue
            gesehen.add(ref.ref)
            offen.append(ziel)
            name = kern.suchname(ziel)
            if name and name not in oben + namen:
                oben.append(name)
    return namen, oben[:3]


def lagen(quelle, namen, oben):
    """
    Wo auf der Erde liegt der Ort? ([(Titel, Beschreibung, Breite, Länge)], eindeutig).
    Eindeutig nur, wenn mit dem Oberort gesucht wurde und genau ein Artikel so heißt.
    """
    gesucht = {kern.norm(n) for n in namen}
    for zusatz in oben[:2] + [""]:
        funde = {}
        for name in namen[:2]:
            worte = '"%s" %s' % (name.replace('"', " "), zusatz.replace('"', " "))
            for fund in quelle.lagen(worte.strip()):
                kurz = re.split(r"\s*[(,]", fund[0])[0]
                if kern.norm(kurz) in gesucht:
                    funde.setdefault(fund[0], fund)
        if funde:
            return list(funde.values()), bool(zusatz) and len(funde) == 1
    for name in namen[:3]:
        funde = quelle.lagen(name.replace("|", " "), True)
        if funde:
            return funde, False
    return [], False


class Suche:
    def __init__(self, quellen, melden=lambda text: None):
        self.quellen = quellen  # {Seite: WikiQuelle}
        self.melden = melden
        self.fehler = []

    def _frage(self, seite, name, zusatz, namen):
        self.melden("%s: %s %s" % (seite.name, name, zusatz))
        worte = '"%s"' % name.replace('"', " ")
        if zusatz:
            worte += " " + zusatz.replace('"', " ")
        funde = []
        for titel, auszug, uebersicht in self.quellen[seite].volltext(worte):
            if not uebersicht and not auszug.upper().startswith(("#REDIRECT", "#WEITERLEITUNG")):
                funde.append(Fund(seite, titel, einordnen(titel, auszug, namen), auszug))
        return funde

    def suche(self, seite, namen, oben, nur_name=False):
        """
        Funde einer Webseite, die besten zuerst. Netzfehler stehen in `fehler`.
        nur_name: allein nach dem ersten Namen suchen, ohne Oberort.
        """
        bekannt, gefragt = oben, namen[:3]
        if nur_name:
            oben, gefragt = [], namen[:1]
        funde, sicher = {}, set()

        def merke(neue, passend):
            for fund in neue:
                funde.setdefault(fund.titel, fund)
                if passend:
                    sicher.add(fund.titel)

        def ort_da():
            return any(f.art == UEBER_ORT for f in funde.values())

        try:
            for name in gefragt:
                merke(self._frage(seite, name, oben[0] if oben else "", namen), bool(oben))
            for zusatz in oben[1:2] + [""] if oben else ():
                if not ort_da():
                    merke(self._frage(seite, namen[0], zusatz, namen), bool(zusatz))
            if seite is WIKIPEDIA and not ort_da():
                self.melden(_("%s: places named %s") % (seite.name, namen[0]))
                for titel, text in self.quellen[seite].treffer(namen[0]):
                    if titel not in funde or funde[titel].art == ERWAEHNT:
                        funde[titel] = Fund(seite, titel, GLEICHER_NAME, text)
        except kern.GovFehler as err:
            self.fehler.append(str(err))
        ergebnis = sorted(funde.values(), key=lambda f: RANG.index(f.art))
        orte = [f for f in ergebnis if f.art == UEBER_ORT]
        for fund in ergebnis:
            # Mehrere gleichnamige Orte oder ohne Oberort gesucht: nicht raten
            fund.an = fund.titel in sicher and (
                fund.art == UEBER_GEBIET or (fund.art == UEBER_ORT and len(orte) == 1)
            )
        if len(orte) == 1 and not oben:
            # allein nach dem Namen gesucht: es kann ein gleichnamiger Ort sein
            orte[0].an = not bekannt or nennt(orte[0].auszug, bekannt)
        return ergebnis


def _jahre(text):
    """((von, bis), Satz) aus der Beschreibung eines Gebiets."""
    von = bis = None
    belege = []
    for satz in re.split(r"(?<=[a-zäöüß\d)]{2}\.)\s+(?=[A-ZÄÖÜ])", text[:2500]):
        satz = " ".join(satz.split())
        spanne = re.search(
            r"\b(?:von|zwischen)\s+(\d{4})\s+(?:bis|und)\s+(\d{4})|\b(\d{4})\s*–\s*(\d{4})\b",
            satz, re.I,
        )  # fmt: skip
        if spanne and re.search(r"\b(?:war|bestand|existierte|gab)\b", satz):
            zahlen = [int(z) for z in spanne.groups() if z]
            return tuple(zahlen), satz
        jahr = re.search(r"\b(1\d{3}|20\d\d)\b", satz)
        if not jahr or not re.search(r"\b(?:wurde|entstand|erfolgte|bestand|bis)\b", satz):
            continue
        if von is None and re.search(
            r"gebildet|gegründet|geschaffen|eingerichtet|errichtet|entstand", satz
        ):
            von = int(jahr.group(1))
            belege.append(satz)
        elif bis is None and re.search(r"aufgelöst|aufgehoben|bestand bis", satz):
            bis = int(jahr.group(1))
            belege.append(satz)
    if None not in (von, bis) and von > bis:
        return (None, None), ""
    return (von, bis), " ".join(belege)


def lies_gebiet(artikel, namen):
    """Vorschlag, wenn ein Artikel über ein Gebiet den Ort nennt. Nie angehakt."""
    text = wiki.bereinige(artikel.text)
    stelle = next((t for t in (_wort(n).search(text) for n in namen) if t), None)
    if stelle is None:
        return []
    zeile = text[max(0, stelle.start() - 40) : stelle.end() + 50]
    zeile = " ".join(zeile.replace("*", " ").split())
    (von, bis), beleg = _jahre(
        "\n".join(z for z in text.splitlines() if z.strip() and z[0] not in "=*:|{!")
    )
    name = re.sub(r"\s*\([^)]*\)$", "", artikel.titel)
    fundstelle = _("Article “%s” mentions the place: “…%s…” ") % (artikel.titel, zeile)
    if beleg:
        fundstelle += _("Years from: “%s”") % beleg
    else:
        fundstelle += _("ATTENTION, the years are missing. Please enter them before checking this.")
    teil = wiki.Abschnitt(von, bis, [name], fundstelle, False)
    teil.artikel = artikel
    return [teil]


def lies(artikel, art, namen):
    """Zeiträume aus einem Artikel, je nachdem, wovon er handelt."""
    if art == UEBER_GEBIET:
        return lies_gebiet(artikel, namen)
    if art == KI:
        teile = lies_ki(artikel)
    elif art == ERWAEHNT:
        teile = [t for t in wiki.lies_text(artikel) if nennt(t.fundstelle, namen)]
    elif artikel.seite is GENWIKI:
        teile = wiki.lies_genwiki(artikel, namen)
    else:
        teile = wiki.lies_listen(artikel) + wiki.lies_text(artikel)
    for teil in teile:
        teil.artikel = artikel
    return teile


def zusammen(artikel):
    """Mehrere Artikel als einer, damit Claude alle auf einmal liest."""
    if len(artikel) == 1:
        return artikel[0]
    text = "\n\n".join("Artikel „%s“:\n%s" % (a.titel, a.text) for a in artikel)
    ergebnis = wiki.Artikel(", ".join(a.titel for a in artikel), None, text)
    ergebnis.teile = list(artikel)
    return ergebnis


def browser_suche(namen, oben):
    """Adresse einer Suche im Browser; enthält nur Ortsnamen."""
    worte = " OR ".join('"%s"' % n for n in namen[:3])
    if oben:
        worte += " " + oben[0]
    return "https://www.google.com/search?" + urllib.parse.urlencode(
        {"q": worte + " Geschichte Herrschaft Bezirk", "hl": "de"}
    )


# ------------------------------------------- Google, Übersicht mit KI
KI_ANFANG = re.compile(r"^\s*Übersicht mit KI\s*$", re.M)
KI_ENDE = re.compile(r"^\s*(?:KI.Antworten können Fehler|Webergebnisse\s*$)", re.M)
KI_BEIWERK = re.compile(
    r"\s*(?:\+\d+|Mehr anzeigen|Weniger anzeigen|Weitere Informationen)?\s*$"
)
# Zeilen wie „1938–1945: Landkreis Znaim“ gelten auch ohne „gehörte zu“
KI_BEZUG = re.compile(
    wiki.BEZUG.pattern + r"|^\W*(?:(?:[Aa]b|[Bb]is|[Vv]on|[Ss]eit|[Vv]or|[Nn]ach|[Uu]m)\s+)?"
    r"\d{4}\b[^:]{0,20}:"
)


def namen_suche(name):
    """Adresse der Google-Suche allein nach dem Ortsnamen."""
    return "https://www.google.com/search?" + urllib.parse.urlencode(
        {"q": name, "hl": "de"}
    )


def ki_text(kopiert):
    """
    Die „Übersicht mit KI“ aus dem kopierten Text: die ganze Google-Seite oder nur
    die Übersicht. Leer, wenn die Seite keine enthält.
    """
    text = kopiert.replace("\r\n", "\n").replace("\u2060", "").replace("\xa0", " ")
    text = re.sub(r"\s*\[(?:Beginn|Ende) der Markierung\]\s*", " ", text)
    anfang = KI_ANFANG.search(text)
    if anfang:
        text = text[anfang.end() :]
    elif re.search(r"^\s*Webergebnisse\s*$", text, re.M):
        return ""
    ende = KI_ENDE.search(text)
    if ende:
        text = text[: ende.start()]
    zeilen = [" ".join(z.split()) for z in text.splitlines() if not KI_BEIWERK.fullmatch(z)]
    return "\n".join(zeilen)


def lies_ki(artikel):
    """
    Zeiträume aus der Übersicht mit KI. Sie behandelt oft mehrere gleichnamige Orte
    und kann sich irren: immer mit ACHTUNG, nie vorab angehakt.
    """
    ergebnis = []
    for zeile in artikel.text.splitlines():
        teil = wiki.Artikel(artikel.titel, None, zeile)
        teil.nur_geschichte = False
        # „Kalno (Schlesien): …“ sagt, von welchem Ort die Zeile handelt
        kopf = re.match(r"\W*([^:.]{3,70}):\s", zeile)
        for fund in wiki.lies_text(teil, KI_BEZUG):
            text = fund.fundstelle
            if kopf and not re.search(r"\d{4}", kopf.group(1)) and kopf.group(1) not in text:
                text = "%s: … %s" % (kopf.group(1), text)
            fund.fundstelle = _("ATTENTION, written by an AI, please verify: ") + text
            ergebnis.append(fund)
    return ergebnis
