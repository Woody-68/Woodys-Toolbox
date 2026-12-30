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
Vorschläge für die frühe Zeit, Jahr 1 bis 1850, in Übersee bis 1950 (ohne GTK).

Quelle ist `oh_karte.dat`: ein verkleinerter Auszug der Geschichtskarten „Cliopatria“
(Seshat, CC BY 4.0), gebaut mit werkzeuge/karte_bauen.py. Die Karte sagt zu einem Punkt,
in welchen Jahren er in welchem Reich lag. Sie ist grob, darum ist nie etwas vorab
gewählt. Kleine Herrschaften innerhalb eines Reiches sind darin oft falsch (Regensburg
bei Kurtrier) und kommen nur auf Wunsch dazu (fein). Für Zeiten ohne Reich auf der Karte wird nichts behauptet.
"""

import array
import functools
import json
import lzma
import math
import os
import struct
import sys
import urllib.parse

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import PlaceType, Url, UrlType
from gramps.gen.utils.place import conv_lat_lon

import oh_kern as kern
import oh_stufen as stufenmodul
from oh_luecke import (
    KURZ, _aussen, _innen, _mache_vorrang, _ohne, _schnitt, _stoert, _vereint, zeit,
)  # fmt: skip

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

LETZTES, UEBERSEE = 1850, 1950  # wo die Karte erst spät beginnt, reicht sie bis 1950
QUELLE = "Cliopatria 0.2.2 (Seshat Global History Databank)"
ADRESSE = kern.FRUEH_ADRESSE
NENNUNG = (
    _(
        "Historical map: Cliopatria 0.2.2, Seshat Global History Databank, J. S. Bennett et "
        "al. (2025), license CC BY 4.0 (creativecommons.org/licenses/by/4.0). Shortened to "
        "the years 1 to 1950, borders simplified, names in German based on Wikidata."
    )
)
REICH, KRONE = "Heiliges Römisches Reich", 962  # die Karte rechnet es ab 922
KURZZEIT = 6 * kern.JAHR  # kürzere Herrschaft war oft nur eine Besetzung
KNAPP = 5  # km: so weit darf ein Ort neben einem Gebiet liegen (Küste, grobe Grenze)
NAH = 25  # km: darunter wird auf die Grenze hingewiesen


class Karte:
    def __init__(self, datei):
        with lzma.open(datei) as strom:
            roh = strom.read()
        laenge = struct.unpack_from("<I", roh)[0]
        kopf = json.loads(roh[4 : 4 + laenge])
        self.daten = memoryview(roh)[4 + laenge :]
        self.teiler, self.gebiete = kopf["teiler"], kopf["gebiete"]
        self.saetze = kopf["saetze"]

    @functools.lru_cache(1)  # noqa: B019  (es gibt nur eine Karte)
    def lebenszeit(self):
        """{Name: (erstes, letztes Jahr auf der Karte)}"""
        zeiten = {}
        for satz in self.saetze:
            name = kern.norm(self.gebiete[satz[0]][0])
            alt = zeiten.get(name, (satz[2], satz[3]))
            zeiten[name] = min(alt[0], satz[2]), max(alt[1], satz[3])
        return zeiten

    def _ringe(self, ab):
        anzahl = struct.unpack_from("<H", self.daten, ab)[0]
        ab += 2
        for _nummer in range(anzahl):
            laenge = struct.unpack_from("<I", self.daten, ab)[0]
            ab += 4
            achsen = []
            for _achse in "xy":
                werte = array.array("i", bytes(self.daten[ab : ab + 4 * laenge]))
                if sys.byteorder == "big":
                    werte.byteswap()
                ab += 4 * laenge
                summe, achse = 0, []
                for wert in werte:
                    summe += wert
                    achse.append(summe)
                achsen.append(achse)
            yield achsen

    def _lage(self, ab, x, y, dehnung):
        """(liegt innen, Abstand zur Grenze in km)"""
        innen, nah = False, math.inf
        fern = 2 * NAH / 111.2 * self.teiler  # weiter weg fragt niemand nach dem Abstand
        for xs, ys in self._ringe(ab):
            x1, y1 = (xs[-1] - x) * dehnung, ys[-1] - y
            for px, py in zip(xs, ys):
                x2, y2 = (px - x) * dehnung, py - y
                if (y2 > 0) != (y1 > 0) and (x2 - x1) * -y1 / (y2 - y1) + x1 > 0:
                    innen = not innen
                if (
                    (y1 > fern and y2 > fern) or (y1 < -fern and y2 < -fern)
                    or (x1 > fern and x2 > fern) or (x1 < -fern and x2 < -fern)
                ):  # fmt: skip
                    x1, y1 = x2, y2
                    continue
                dx, dy = x2 - x1, y2 - y1
                n = dx * dx + dy * dy
                t = max(0, min(1, -(x1 * dx + y1 * dy) / n)) if n else 0
                nah = min(nah, (x1 + t * dx) ** 2 + (y1 + t * dy) ** 2)
                x1, y1 = x2, y2
        return innen, math.sqrt(nah) / self.teiler * 111.2

    @functools.lru_cache(8)  # noqa: B019  (es gibt nur eine Karte)
    def bei(self, breite, laenge):
        """[(Gebiet, Zusammenfassung, von, bis, Fläche, innen, Abstand)] zu einem Punkt"""
        return self._bei(breite, laenge)

    @functools.lru_cache(256)  # noqa: B019
    def bei_im(self, breite, laenge, jahr):
        """Wie bei, aber nur für ein Jahr und darum viel schneller"""
        return self._bei(breite, laenge, jahr)

    def _bei(self, breite, laenge, jahr=None):
        x, y = laenge * self.teiler, breite * self.teiler
        dehnung = math.cos(math.radians(breite))
        rand = KNAPP / 111.2 * self.teiler
        ergebnis, bekannt = [], {}
        for gebiet, klammer, von, bis, flaeche, ab, x1, y1, x2, y2 in self.saetze:
            if jahr is not None and not von <= jahr <= bis:
                continue
            if not (
                x1 - rand / dehnung <= x <= x2 + rand / dehnung
                and y1 - rand <= y <= y2 + rand
            ):
                continue
            if ab not in bekannt:
                bekannt[ab] = self._lage(ab, x, y, dehnung)
            innen, weit = bekannt[ab]
            if innen or weit <= KNAPP:
                ergebnis.append((gebiet, klammer, von, bis, flaeche, innen, weit))
        return ergebnis


@functools.lru_cache(1)
def karte():
    return Karte(os.path.join(os.path.dirname(os.path.abspath(__file__)), "oh_karte.dat"))


class Abschnitt:
    """Jahre, in denen die Karte für den Punkt dasselbe sagt."""

    def __init__(self, von, bis, gebiet, oben, innen, weit):
        self.von, self.bis = von, bis
        self.gebiet, self.oben = gebiet, oben  # Namen; oben: Reich darüber oder None
        self.innen, self.weit = innen, weit

    def tage(self):
        """Das Jahr 1 ist der Anfang der Karte, nicht der des Reiches: nach vorn offen."""
        von = -math.inf if self.von <= 1 else kern.gov_tag("%04d" % self.von, False)
        return von, kern.gov_tag("%04d" % self.bis, True)


def abschnitte(quelle, breite, laenge, fein=False, letztes=LETZTES):
    """
    Die Karte an diesem Punkt als Folge von Abschnitten, ab Jahr 1. Ohne 'fein' nur das
    größte Reich, sonst das kleinste Gebiet mit dem Reich darüber.
    """
    saetze = quelle.bei(breite, laenge)
    grenzen = {1, KRONE, letztes + 1}
    for _g, _k, von, bis, *_rest in saetze:
        if von <= letztes:
            grenzen |= {max(1, von), min(letztes, bis) + 1}
    grenzen = sorted(grenzen)
    ergebnis = []
    for von, danach in zip(grenzen, grenzen[1:]):
        da = [s for s in saetze if s[2] <= von <= s[3]]
        da = [s for s in da if s[5]] or da
        if not da:
            continue
        # das kleinste eigentliche Gebiet, darüber die größte Zusammenfassung
        unten = min(da, key=lambda s: (s[1], s[4]))
        name = quelle.gebiete[unten[0]][0]
        weiter = [
            s
            for s in da
            if s[1] and quelle.gebiete[s[0]][0] != name
            and (von >= KRONE or quelle.gebiete[s[0]][0] != REICH)
        ]  # fmt: skip
        oben = max(weiter, key=lambda s: s[4]) if weiter else None
        if oben and not fein:
            unten, oben = oben, None
            name = quelle.gebiete[unten[0]][0]
        oben = quelle.gebiete[oben[0]][0] if oben else None
        letzter = ergebnis[-1] if ergebnis else None
        if (
            letzter and letzter.bis == von - 1
            and (letzter.gebiet, letzter.oben, letzter.innen) == (name, oben, unten[5])
        ):  # fmt: skip
            letzter.bis = danach - 1
            letzter.weit = min(letzter.weit, unten[6])
        else:
            ergebnis.append(Abschnitt(von, danach - 1, name, oben, unten[5], unten[6]))
    return ergebnis


class _Einordnung:
    @staticmethod
    def gramps_typ(obj):
        # die Karte kennt nur Staaten und Reiche; so entstehen auch keine neuen Lücken
        return PlaceType(getattr(obj, "typ_gramps", PlaceType.COUNTRY))


class KartenHierarchie:
    """Gleiche Schnittstelle wie GovHierarchie, damit `Planer` sie versteht."""

    herkunft = _("Historical map")
    wurzel = "ort"
    haupt, weitere, vollstaendig, fehlend = None, {}, False, {}
    einordnung = _Einordnung()

    def __init__(self, quelle, folge):
        self.objekte, self._links, self.leisten = {}, {}, {self.wurzel: []}
        self.objekte[self.wurzel] = kern.GovObjekt(self.wurzel)
        gebraucht = {n for a in folge for n in (a.gebiet, a.oben) if n}
        for titel, englisch, auch, kennung, artikel, enwiki in quelle.gebiete:
            if titel not in gebraucht:
                continue
            obj = self.objekte.setdefault(titel, kern.GovObjekt(titel))
            obj.namen = [(titel, "deu", None, None)]
            obj.suchnamen = list(dict.fromkeys(obj.suchnamen + [englisch] + auch))
            self.leisten.setdefault(titel, [])
            if titel in self._links and not artikel:
                continue
            adresse = "https://www.wikidata.org/wiki/" + kennung if kennung else ""
            if artikel or enwiki:
                adresse = "https://%s.wikipedia.org/wiki/%s" % (
                    "de" if artikel else "en",
                    urllib.parse.quote((artikel or enwiki).replace(" ", "_")),
                )
            if adresse:
                self._links[titel] = adresse
        for a in folge:
            self.leisten[self.wurzel].append((a.gebiet, *_aussen(a.tage())))
            if a.oben:
                liste = self.leisten[a.gebiet]
                von, bis = _aussen(a.tage())
                if liste and liste[-1][0] == a.oben and liste[-1][2] + 1 == von:
                    liste[-1] = (a.oben, liste[-1][1], bis)
                else:
                    liste.append((a.oben, von, bis))
        self.leisten = kern.ohne_kreise(self.leisten, self.wurzel)
        doppelt = list(self._links.values())
        self._nach_link = {
            a: t for t, a in self._links.items() if doppelt.count(a) == 1
        }

    def kennung(self, place):
        """Ein Ort mit genau diesem Wikipedia-Verweis ist sicher derselbe."""
        for url in place.get_url_list():
            if url.get_path() in self._nach_link:
                return self._nach_link[url.get_path()]
        return None

    def adresse(self, titel):
        return self._links.get(titel)

    def link(self, titel):
        if titel not in self._links:
            return None
        return _url(self._links[titel], "Wikipedia: " + self.objekte[titel].namen[0][0])

    @staticmethod
    def belege(*_eintrag):
        return []


def _url(adresse, text):
    url = Url()
    url.set_path(adresse)
    url.set_description(text)
    url.set_type(UrlType.WEB_HOME)
    return url


def lage(place):
    """(Breite, Länge) als Zahlen oder None"""
    return lage_aus(place.lat, place.long)


def lage_aus(breite, laenge):
    breite, laenge = conv_lat_lon(breite or "", laenge or "", "D.D8")
    return (float(breite), float(laenge)) if breite and laenge else None


class Vorschlag:
    def __init__(self, text, grund, aktion, adresse, aendert):
        self.text, self.grund, self.aktion = text, grund, aktion
        self.adresse = adresse  # Wikipedia
        self.unklar = None  # Kennung mit mehreren gleichnamigen Orten
        self.ziel = self.ziel_name = self.teil = None
        self.achtung = False  # besonders gut prüfen
        self.stufe, self.zwischen = None, False  # Herrschaft oder Amt, siehe oh_stufen
        self.aendert = aendert  # greift in vorhandene Angaben ein


def bezugsorte(db, wurzel):
    """(Orte auf dem Weg nach oben vor 1806, der am besten geeignete)"""
    verwendung = kern.Verwendung(db, wurzel)
    dauer, orte = {}, [wurzel]
    for von, bis in _raster(verwendung, wurzel, [(-math.inf, kern.gov_tag("1806", True))]):
        weg = verwendung.gang(wurzel, _mitte(von, bis))[0]
        unten = [h for h in weg if not _staat(db, h)]
        orte += [h for h in unten if h not in orte]
        if len(unten) < len(weg) and unten:
            laenge = bis - max(1, von)
            dauer[unten[-1]] = dauer.get(unten[-1], 0) + laenge
    return orte, max(dauer, key=dauer.get) if dauer else wurzel


def _staat(db, handle):
    return kern.grund(kern.ort(db, handle).get_type()) == PlaceType.COUNTRY


def _mitte(von, bis):
    return int((max(1, von) + bis) // 2)


def _raster(verwendung, handle, teile):
    """Zeiten so zerlegen, dass Gramps in jedem Stück denselben Weg nach oben nimmt."""
    grenzen = set()
    for stelle in {handle} | kern.vorfahren(verwendung.db, handle):
        for _ref, spanne in (verwendung._zeiten(stelle) or ((), ()))[0]:
            if spanne:
                von, bis = _innen(*spanne)
                grenzen |= {von, bis + 1}
    for von, bis in teile:
        schnitte = sorted(g for g in grenzen if von < g <= bis)
        for a, b in zip([von] + schnitte, schnitte + [bis + 1]):
            yield a, b - 1


class Suche:
    """Vorschläge für einen Ort; punkt: (Breite, Länge)"""

    def __init__(self, db, handle, punkt, fein=False, quelle=None, getrennt=None, nur=None,
                 unten=None, stufen=()):  # fmt: skip
        """
        nur: Zeiten, auf die sich die Vorschläge beschränken, sonst alle. stufen: Herrschaften
        und Ämter (oh_stufen.Stufe), zu denen der Ort 'unten' gehörte.
        """
        self.db, self.handle, self.nur = db, handle, nur
        self.umbenannt = {}  # Gebiet der Karte -> Wechsel, siehe oh_umbenannt
        self.ort = kern.ort(db, handle)
        self.name = self.ort.get_name().get_value()
        quelle = quelle or karte()
        self.letztes = LETZTES
        self.folge = abschnitte(quelle, *punkt, fein)
        if not self.folge or self.folge[0].von > 1600:
            self.letztes = UEBERSEE
            self.folge = abschnitte(quelle, *punkt, fein, UEBERSEE)
        self.hier = KartenHierarchie(quelle, self.folge)
        self.hier.objekte["ort"].namen = [(self.name, "", None, None)]
        self.einbau = stufenmodul.Einbau(self, unten or handle, stufen)
        self.treffer = kern.gleiche_ab(db, self.hier, handle)
        self.einbau.fertig()
        self._selbst()
        self._andere_art()
        self._umbenannt(getrennt or (lambda _a, _b: False))
        self.planer = kern.Planer(db, self.hier, self.treffer)
        self.vorschlaege, self.stimmt = [], []
        self._vergleiche()
        for eintrag in self.einbau.vorschlaege():
            self._stufe(*eintrag)
        self.leer = self._ohne_angabe()

    def _selbst(self):
        """„Königreich Böhmen“ auf der Karte kann der gewählte Ort selbst sein"""
        rang = kern.RANG.get(kern.grund(self.ort.get_type()))
        if rang is not None and rang > 5:
            return  # Stadt oder Dorf, das nur so heißt wie das Land
        namen = kern.ortsnamen(self.ort)
        for titel in self.treffer:
            if titel != self.hier.wurzel and kern.norm(titel) in namen:
                self.treffer[titel] = kern.Treffer(self.handle, kern.SICHER, _("chosen place"))

    def _umbenannt(self, getrennt):
        """„Herzogtum Böhmen“ kann der gewählte Ort unter früherem Namen sein: erst fragen"""
        import oh_umbenannt as umbenannt  # braucht selbst die Karte

        rang = kern.RANG.get(kern.grund(self.ort.get_type()))
        if rang is not None and rang > 5:
            return
        eigene = [n.get_value() for n in self.ort.get_all_names() if n.get_value()]
        for titel, treffer in list(self.treffer.items()):
            anderer = treffer.handle
            if (
                titel == self.hier.wurzel or anderer == self.handle
                or getrennt(self.handle, kern.norm(titel))
                or (anderer and getrennt(self.handle, anderer))
            ):  # fmt: skip
                continue
            wechsel = umbenannt.aus_namen(eigene, [titel])
            if wechsel and (not anderer or kern.trennbar(self.db, self.handle, anderer)):
                self.umbenannt[titel] = wechsel
                self.treffer[titel] = kern.Treffer(
                    None, kern.MEHRDEUTIG, _("perhaps only renamed"),
                    [anderer] if anderer else [],
                )  # fmt: skip

    def _andere_art(self):
        """„Grafschaft Waldeck“ kann als Kreis eingetragen sein: nicht doppelt anlegen."""
        offen = {
            kern.norm(self.hier.objekte[k].namen[0][0]): k
            for k, t in self.treffer.items() if t.guete == kern.NEU
        }  # fmt: skip
        if not offen:
            return
        belegt = {t.handle for t in self.treffer.values() if t.handle}
        for place in self.db.iter_places():
            rang = kern.RANG.get(kern.grund(place.get_type()))
            if place.handle in belegt or (rang is not None and rang > 5):
                continue
            for name in kern.ortsnamen(place):
                if name in offen:
                    self.treffer[offen.pop(name)] = kern.Treffer(
                        place.handle, kern.PRUEFEN, _("same name, different type")
                    )
                    belegt.add(place.handle)
                    break

    def _vergleiche(self):
        verwendung = kern.Verwendung(self.db, self.handle)
        stuecke = []
        for a in self.folge:
            unten = self.treffer[a.gebiet].handle
            oben = self.treffer[a.oben].handle if a.oben else None
            for teil in _raster(verwendung, self.handle, self._tage(a)):
                weg = verwendung.gang(self.handle, _mitte(*teil))[0]
                if self.handle in (unten, oben):
                    # der Ort selbst: nur das Reich darüber kann noch fehlen
                    if oben != self.handle and a.oben and (oben is None or oben not in weg):
                        stuecke.append((self.handle, a.oben, teil, a, tuple(weg[1:])))
                    continue
                if unten and unten in weg:
                    if a.oben and oben not in weg and weg[-1] == unten:
                        stuecke.append((unten, a.oben, teil, a, ()))
                    else:
                        self.stimmt.append(teil)
                else:
                    stuecke.append((self.handle, a.gebiet, teil, a, tuple(weg[1:])))
        zusammen = []
        for handle, ziel, teil, a, weg in sorted(stuecke, key=lambda s: s[2]):
            letzter = next((z for z in reversed(zusammen) if z[0] == handle), None)
            if (
                letzter and letzter[1] == ziel and letzter[4] == weg
                and letzter[2][1] + 1 == teil[0]
            ):  # fmt: skip
                letzter[2] = (letzter[2][0], teil[1])
                letzter[3].append(a)
            else:
                zusammen.append([handle, ziel, teil, [a], weg])
        for eintrag in zusammen:
            if eintrag[2][1] - eintrag[2][0] >= KURZ:
                self._anlegen(*eintrag)

    def _anlegen(self, handle, ziel, teil, teile, weg):
        db, treffer = self.db, self.treffer[ziel]
        name = kern.ort(db, handle).get_name().get_value()
        gruende = []
        darueber = list(dict.fromkeys(a.oben for a in teile if a.oben and a.oben != ziel))
        if darueber:
            gruende.append(_("Belonged to the realm above: %s.") % ", ".join(darueber))
        if weg:
            jetzt = kern.ort(db, weg[0]).get_name().get_value()
            if treffer.handle is None or weg[-1] != treffer.handle:
                kette = [kern.ort(db, h).get_name().get_value() for h in weg]
                gruende.append(_("Gramps has for this period: %s.") % " → ".join(kette))
            if any(
                _stoert(kern.wirksam(r.get_date_object()), teil)
                for r in kern.ort(db, handle).get_placeref_list()
            ):
                gruende.append(_("“%s” is left out in this period.") % jetzt)
        if not all(a.innen for a in teile):
            gruende.append(
                _("Caution: On the map the place lies just next to this territory.")
            )
        elif min(a.weit for a in teile) < NAH:
            gruende.append(
                _("Caution: On the map it is at times only about %d km to the border or coast.") % max(1, round(min(a.weit for a in teile)))
            )
        if teil[1] - teil[0] < KURZZEIT:
            gruende.append(_("Only a few years, perhaps it was just an occupation."))
        tun = _mache_vorrang(
            ziel, teil, [_url(ADRESSE, _("Source for the early period: ") + QUELLE)]
        )
        if self.planer.unklar(ziel) in self.umbenannt:
            tun = None
            gruende.append(
                _(
                    "Cannot be selected: “%s” is perhaps “%s” itself under a different name. "
                    "Please click “Clarify …” first."
                ) % (self.planer.unklar(ziel), name)
            )
        elif self.planer.offen(ziel):
            tun = None
            gruende.append(
                _(
                    "Cannot be selected: there are several places of the same name for this "
                    "in Gramps. Please first click “Clarify …” on the right."
                )
            )
        elif treffer.handle:
            gruende.append(_("In Gramps: %s.") % kern.bezeichnung(kern.ort(db, treffer.handle)))
            if treffer.guete == kern.PRUEFEN:
                gruende.append(_("Please check whether this is the same place."))
        else:
            gruende.append(_("Will be created."))
        text = "%s  →  %s,  %s" % (name, ziel, zeit(teil))
        self._dazu(handle, text, gruende, tun, self.hier.adresse(ziel), bool(weg))
        neu = self.vorschlaege[-1]
        neu.unklar = self.planer.unklar(ziel)
        neu.ziel, neu.ziel_name, neu.teil = ziel, ziel, teil
        neu.achtung = treffer.guete == kern.PRUEFEN or any(
            g.startswith((_("Caution"), _("Only a few years"))) for g in gruende
        )

    raster = staticmethod(_raster)
    mitte = staticmethod(_mitte)
    staat = staticmethod(_staat)

    def _stufe(self, handle, ziel, teil, stufe, gruende):
        """Vorschlag für Herrschaft, Kloster, Amt oder Kreis zwischen Ort und Land"""
        db, treffer = self.db, self.treffer[ziel]
        titel = self.hier.objekte[ziel].namen[0][0]
        name = kern.ort(db, handle).get_name().get_value()
        gruende, links = list(gruende), []
        if stufe is not None:
            if stufe.satz:
                gruende.insert(0, _("%s: “%s”.") % (stufe.herkunft(), stufe.satz[:400].rstrip(". ")))
            if stufe.hinweis:
                gruende.append(stufe.hinweis)
            fundstelle = stufenmodul.adresse(stufe.artikel)
            if fundstelle:
                links = [_url(fundstelle, _("Reference for “%s”: %s") % (titel, stufe.herkunft()))]
        aendert = any(
            _stoert(kern.wirksam(r.get_date_object()), teil)
            for r in kern.ort(db, handle).get_placeref_list()
        )
        if aendert:
            gruende.append(_(
                "Your current enclosing places with dates are left out in this period."
            ))
        tun = _mache_vorrang(ziel, teil, links)
        if self.planer.offen(ziel):
            tun = None
            gruende.append(_("Cannot be selected: please first click “Clarify …” on the right."))
        elif treffer.handle:
            gruende.append(_("In Gramps: %s.") % kern.bezeichnung(kern.ort(db, treffer.handle)))
            if treffer.guete == kern.PRUEFEN:
                gruende.append(_("Please check whether this is the same place."))
        else:
            gruende.append(_("Will be created."))
        self._dazu(
            handle, "%s  →  %s,  %s" % (name, titel, zeit(teil)), gruende, tun,
            stufenmodul.adresse(stufe.artikel) if stufe else self.hier.adresse(ziel), aendert,
        )  # fmt: skip
        neu = self.vorschlaege[-1]
        neu.unklar = self.planer.unklar(ziel)
        neu.ziel, neu.ziel_name, neu.teil = ziel, titel, teil
        neu.stufe, neu.zwischen = stufe, True
        neu.achtung = treffer.guete == kern.PRUEFEN

    def _dazu(self, handle, text, gruende, tun, adresse, aendert):
        aktion = kern.Aktion(
            handle, kern.bezeichnung(kern.ort(self.db, handle)), _("Add enclosing place"), "",
            text, False, tun,
        )  # fmt: skip
        self.vorschlaege.append(
            Vorschlag(text, " ".join(gruende), aktion, adresse, aendert)
        )

    def _tage(self, abschnitt):
        if self.nur is None:
            return [abschnitt.tage()]
        return _schnitt([abschnitt.tage()], self.nur)

    def _ohne_angabe(self):
        """Zeiten, für die weder die Karte noch Gramps etwas weiß"""
        ganz = [(-math.inf, kern.gov_tag(str(self.letztes), True))]
        if self.nur is not None:
            ganz = _schnitt(ganz, self.nur)
        rest = _ohne(ganz, _vereint([a.tage() for a in self.folge]))
        verwendung = kern.Verwendung(self.db, self.handle)
        return _vereint(
            [
                t
                for t in _raster(verwendung, self.handle, rest)
                if t[1] - t[0] >= KURZ
                and len(verwendung.gang(self.handle, _mitte(*t))[0]) == 1
            ]
        )

    def unterbrochen(self, wurzel):
        """Zeiten mit Vorschlag, in denen kein Weg vom gewählten Ort hierher führt"""
        if wurzel == self.handle:
            return []
        verwendung = kern.Verwendung(self.db, wurzel)
        alle = [t for a in self.folge for t in self._tage(a)]
        return _vereint(
            [
                t
                for t in _raster(verwendung, wurzel, alle)
                if self.handle not in verwendung.gang(wurzel, _mitte(*t))[0]
            ]
        )

    def eigener(self, handle):
        """Selbst gewählten Oberort für Zeiten ohne Karte vorschlagen; Fehler oder None"""
        if handle == self.handle or self.handle in kern.vorfahren(self.db, handle):
            return _("This place itself lies in “%s”.") % self.name
        name = kern.ort(self.db, handle).get_name().get_value()
        self.planer.treffer.setdefault(handle, kern.Treffer(handle, kern.SICHER, ""))
        for teil in self.leer:
            self._dazu(
                self.handle, "%s  →  %s,  %s" % (self.name, name, zeit(teil)),
                [_("Chosen by you, without a reference.")], _mache_vorrang(handle, teil), None,
                False,
            )  # fmt: skip
            neu = self.vorschlaege[-1]
            neu.aktion.an = True
            neu.ziel, neu.ziel_name, neu.teil = handle, name, teil
        self.leer = []
        return None

    def gewaehlt(self):
        return [v.aktion for v in self.vorschlaege if v.aktion.an and v.aktion.tun]

    def ausfuehren(self):
        return self.planer.ausfuehren(self.gewaehlt())
