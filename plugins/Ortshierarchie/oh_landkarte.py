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
"""Rechnender Teil von „Landkarte und Globus“ (ohne GTK).

`Stand` sagt, wozu ein Ort in einem Jahr gehörte und wo das liegt: nach den eigenen Orten in
Gramps, nach der Ariadne Datenbank oder nach beiden. Nur was dort steht, wird benannt. `flaechen` liefert deren Grenzen, `Flach`
und `Kugel` rechnen Länge und Breite in Bildpunkte um. Alles hier liest nur, nie im Netz.
"""

import collections
import datetime
import functools
import math
import zlib

from gramps.gen.lib import Date
from gramps.gen.utils.location import get_location_list

import oh_ariadne as ariadne
import oh_frueh as frueh
import oh_kern as kern

EIGENE, ARIADNE, BEIDES = "eigene", "ariadne", "beides"  # woraus die Karte schöpft
ERSTES, LETZTES = 1, 1950  # danach ist die Karte lückenhaft
# Die Karte kennt nur Staaten. Diese Sätze aus 1900, 1925 und 1950 ergeben zusammen den Umriss
# des Festlands; die übrigen lägen nur doppelt (werkzeuge/festland.py rechnet sie aus).
FESTLAND = (
    213, 258, 473, 552, 602, 611, 623, 633, 723, 735, 810, 937, 946, 1216,
    1931, 1937, 1992, 2793, 2878, 2938, 3011, 3033, 3161, 3209, 3219, 3230, 3297, 3333,
    3415, 3443, 3780, 4338, 5160, 5182, 5826, 5972, 6176, 6201, 6383, 6415, 7244, 7472,
    7528, 7573, 7802, 7936, 8085, 8127, 8128, 8716, 8811, 8860, 8884, 8906, 8909, 8916,
    8919, 9000, 9009, 9022, 9031, 9038, 9286, 9684, 10069, 10202, 10591, 10745, 10752, 10761,
    10816, 10827, 10838, 10899,
)
STUFEN = (0, 0.02, 0.05, 0.12, 0.3, 0.8)  # Grad, die beim Vergröbern wegfallen dürfen
BOGEN = 0.15  # Grad: höchstens so weit vor und hinter einer Ecke beginnt die Rundung
ECKIG = 100  # zur Stufe addiert: ohne Runden, solange sich das Bild bewegt
RUND = 3  # bis zu dieser Stufe sieht man Ecken, darüber lohnt das Runden nicht
NORDEN = 84.0  # weiter reicht die flache Karte nicht

# handle: der Ort in Gramps oder None, wenn nur Ariadne ihn kennt
# woher, lage_woher: "Gramps" oder "Ariadne"
Station = collections.namedtuple(
    "Station", "kennung name art lage handle woher lage_woher", defaults=("Ariadne", "Ariadne")
)


class Flaeche:
    """Ein Gebiet der Geschichtskarte in einem Zeitraum"""

    def __init__(self, karte, satz):
        self.satz = satz
        self.name = karte.gebiete[satz[0]][0]
        self.klammer = bool(satz[1])  # fasst andere Gebiete zusammen
        self.groesse = satz[4]
        t = karte.teiler
        self.kasten = tuple(w / t for w in satz[6:10])  # Länge, Breite: kleinste, größte
        self._ringe = [
            ([x / t for x in xs], [y / t for y in ys]) for xs, ys in karte._ringe(satz[5])
        ]
        self._rund = None
        self._stufen, self._raum, self._eben = {}, {}, {}

    def ringe(self, stufe=0):
        """[(Längen, Breiten)], je Stufe gröber, ab ECKIG ungerundet"""
        if stufe not in self._stufen:
            fein = STUFEN[stufe % ECKIG]
            if stufe <= RUND:
                if self._rund is None:
                    self._rund = [_rund(xs, ys) for xs, ys in self._ringe]
                fertig = self._rund
            else:
                fertig = self._ringe
            if fein:
                fertig = [_grob(xs, ys, fein) for xs, ys in fertig]
            self._stufen[stufe] = [r for r in fertig if len(r[0]) > 2]
        return self._stufen[stufe]

    def raum(self, stufe):
        """[(Mitte, Winkelradius, Punkte)] der Ringe auf der Einheitskugel"""
        if stufe not in self._raum:
            fertig = []
            for xs, ys in self.ringe(stufe):
                punkte = [vektor(x, y) for x, y in zip(xs, ys)]
                m = [sum(achse) for achse in zip(*punkte)]
                n = math.sqrt(sum(w * w for w in m)) or 1.0
                m = tuple(w / n for w in m)
                nah = min(m[0] * x + m[1] * y + m[2] * z for x, y, z in punkte)
                fertig.append((m, math.acos(max(-1.0, min(1.0, nah))), punkte))
            self._raum[stufe] = fertig
        return self._raum[stufe]

    def eben(self, stufe):
        """Die Ringe flach ausgebreitet, in Grad; y wächst nach unten wie im Bild"""
        if stufe not in self._eben:
            self._eben[stufe] = [
                [(x, -Flach.hoch(y)) for x, y in zip(xs, ys)] for xs, ys in self.ringe(stufe)
            ]
        return self._eben[stufe]

    @functools.cached_property
    def mitte(self):
        """Schwerpunkt des größten Teils, dort steht der Name"""
        bester = (0, None)
        for xs, ys in self._ringe:
            a = sx = sy = 0.0
            x0, y0 = xs[0], ys[0]
            for i in range(len(xs)):
                x1, y1 = xs[i - 1] - x0, ys[i - 1] - y0
                x2, y2 = xs[i] - x0, ys[i] - y0
                kreuz = x1 * y2 - x2 * y1
                a += kreuz
                sx += (x1 + x2) * kreuz
                sy += (y1 + y2) * kreuz
            if abs(a) > bester[0]:
                bester = (abs(a), (x0 + sx / (3 * a), y0 + sy / (3 * a), max(xs) - min(xs)))
        return bester[1]


def _grob(xs, ys, fein):
    """Punkte weglassen, die dem vorigen näher als 'fein' Grad liegen"""
    neu_x, neu_y = [xs[0]], [ys[0]]
    for x, y in zip(xs, ys):
        if abs(x - neu_x[-1]) > fein or abs(y - neu_y[-1]) > fein:
            neu_x.append(x)
            neu_y.append(y)
    return neu_x, neu_y


def _rund(xs, ys):
    """
    Ecken abrunden, denn die Karte hat nur etwa alle 25 km einen Punkt. Hängt allein von der
    Ecke und ihren Nachbarn ab, darum passen gemeinsame Grenzen weiter aufeinander.
    """
    if (xs[0], ys[0]) == (xs[-1], ys[-1]):
        xs, ys = xs[:-1], ys[:-1]
    neu_x, neu_y = [], []
    for i in range(len(xs)):
        x, y = xs[i], ys[i]
        if abs(x) > 179.9 or abs(y) > 89.9:  # Rand der Karte, keine Grenze
            neu_x.append(x)
            neu_y.append(y)
            continue
        ecken = []
        for j in (i - 1, (i + 1) % len(xs)):
            dx, dy = xs[j] - x, ys[j] - y
            teil = min(0.5, BOGEN / (math.hypot(dx, dy) or 1.0))
            ecken.append((x + dx * teil, y + dy * teil))
        (ax, ay), (bx, by) = ecken
        for t in (0, 0.25, 0.5, 0.75, 1):
            a, m, b = (1 - t) * (1 - t), 2 * t * (1 - t), t * t
            neu_x.append(a * ax + m * x + b * bx)
            neu_y.append(a * ay + m * y + b * by)
    return neu_x + neu_x[:1], neu_y + neu_y[:1]


def vektor(laenge, breite):
    a, b = math.radians(laenge), math.radians(breite)
    return math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)


@functools.lru_cache(4000)
def _flaeche(karte, nummer):
    return Flaeche(karte, karte.saetze[nummer])


@functools.lru_cache(8)
def flaechen(karte, jahr):
    """Gebiete dieses Jahres, große zuerst, damit sie kleine nicht verdecken"""
    liste = [
        _flaeche(karte, n) for n, s in enumerate(karte.saetze) if s[2] <= jahr <= s[3]
    ]
    return sorted(liste, key=lambda f: -f.groesse)


@functools.lru_cache(1)
def festland(karte):
    return [_flaeche(karte, nummer) for nummer in FESTLAND]


def farbton(name):
    """Fester Farbton (0 bis 1) je Kennung, damit ein Reich über die Jahre gleich aussieht"""
    return zlib.crc32(name.encode("utf-8")) % 360 / 360


# ---------------------------------------------------------------- Orte
def oberster_weg(db, place, jahr):
    """Orte vom gewählten nach oben, wie Gramps sie für dieses Jahr anzeigt"""
    datum, weg, gesehen = Date(jahr, 7, 1), [], set()
    while place is not None and place.handle not in gesehen:
        weg.append(place)
        gesehen.add(place.handle)
        naechster = next(
            (
                ref.ref for ref in place.get_placeref_list()
                if ref.get_date_object().is_empty() or datum.match_exact(ref.get_date_object())
            ),
            None,
        )  # fmt: skip
        place = kern.ort(db, naechster)
    return weg


def _tag(jahr):
    return datetime.date(jahr, 7, 1).toordinal()


def _jahr(tag):
    try:
        return datetime.date.fromordinal(tag).year
    except (ValueError, OverflowError, TypeError):
        return None


class Stand:
    """
    Was Karte und Globus wissen, je nach Wahl:
    ARIADNE: die Datenbank, wie sie gerade auf dem PC liegt. Gramps sagt nur, welcher Ort
    gemeint ist und was darüber steht; Namen, Oberorte und Lagen kommen aus Ariadne.
    EIGENE: nur die Orte in Gramps. BEIDES: die Orte in Gramps; was dort fehlt (Lagen und
    Oberorte über dem letzten), kommt aus Ariadne.
    """

    def __init__(self, quelle, karte, wahl=ARIADNE):
        self.quelle, self.karte, self.wahl = quelle, karte, wahl
        self.orte = {} if wahl == EIGENE else quelle.orte
        self._titel = {}
        self._ketten, self._gebiete, self._benannt = {}, {}, {}
        self._nach_wikidata, self._nach_schluessel = {}, {}
        for kennung, ort in self.orte.items():
            if ort.get("wikidata"):
                self._nach_wikidata[ort["wikidata"]] = kennung
            if ort.get("schluessel"):
                self._nach_schluessel[ort["schluessel"]] = kennung
        for kennung, ort in self.orte.items():
            for alt in ort.get("zusammengelegt") or ():
                self._nach_wikidata.setdefault(alt.get("wikidata"), kennung)
                self._nach_schluessel.setdefault(alt.get("schluessel"), kennung)

    # --- Orte
    def gab_es(self, kennung, jahr):
        """Nach dem, was Ariadne weiß; ohne Jahre gilt ja"""
        von, bis = ariadne.bestand(self.orte[kennung])
        von, bis = _jahr(von), _jahr(bis)
        return (von is None or von <= jahr) and (bis is None or jahr <= bis)

    def name(self, kennung, jahr):
        return self.quelle.objekt(kennung).name_am(_tag(jahr))

    def _hierarchie(self, kennung):
        if kennung not in self._ketten:
            self._ketten[kennung] = ariadne.AriadneHierarchie(self.quelle, kennung)
        return self._ketten[kennung]

    def kette(self, kennung, jahr):
        """Kennungen vom Ort nach oben, nur was es in dem Jahr gab"""
        leisten, tag, weg = self._hierarchie(kennung).leisten, _tag(jahr), []
        while kennung and kennung not in weg and self.gab_es(kennung, jahr):
            weg.append(kennung)
            kennung = next(
                (
                    ziel for ziel, von, bis in leisten.get(kennung, ())
                    if (von is None or von <= tag) and (bis is None or tag <= bis)
                ),
                None,
            )  # fmt: skip
        return weg

    def kennung(self, place, jahr):
        """(Kennung, über Link oder GOV erkannt?); gleiche Namen nur, wenn eindeutig"""
        if self.wahl == EIGENE:
            return None, False
        fest = self.quelle.kennung(place)
        if fest:
            return fest, True
        moeglich = {
            k
            for name in kern.ortsnamen(place)
            for k, haupt in self.quelle.nach_name.get(name, {}).items()
            if haupt and self.gab_es(k, jahr)
            and kern.vertraeglich(
                place.get_type(), ariadne.Einordnung.gramps_typ(self.quelle.objekt(k))
            )
        }  # fmt: skip
        return (moeglich.pop() if len(moeglich) == 1 else None), False

    def folge(self, db, place, jahr):
        """
        ([Station] vom Ort nach oben, Gramps-Ort, mit dem es losgeht, sicher erkannt?).
        Endet Ariadne unterwegs, geht es mit dem nächsten Oberort aus Gramps weiter, den
        Ariadne kennt.
        """
        if self.wahl != ARIADNE:
            return self._folge_eigene(db, place, jahr)
        weg, anfang, sicher, in_gramps = [], None, True, {}
        for ort in oberster_weg(db, place, jahr):
            kennung, fest = self.kennung(ort, jahr)
            if not kennung:
                continue
            in_gramps.setdefault(kennung, ort.handle)
            if weg and self.quelle.objekt(weg[-1]).oberst:
                continue
            neu = self.kette(kennung, jahr)
            if neu and anfang is None:
                anfang = ort
            if neu:
                sicher = sicher and fest
            weg += [k for k in neu if k not in weg]
        return [self._station(k, jahr, in_gramps.get(k)) for k in weg], anfang, sicher

    def _lage(self, kennung):
        obj = self.quelle.objekt(kennung)
        return (float(obj.lat), float(obj.lon)) if obj.lat and obj.lon else None

    def _station(self, kennung, jahr, handle=None):
        art = self.quelle.objekt(kennung).art
        return Station(kennung, self.name(kennung, jahr), art, self._lage(kennung), handle)

    def _folge_eigene(self, db, place, jahr):
        """Die Orte aus Gramps; bei BEIDES mit Ariadne ergänzt, nie ersetzt"""
        datum, stationen, da, sicher, letzte = Date(jahr, 7, 1), [], set(), True, (None, False)
        for ort in oberster_weg(db, place, jahr):
            letzte = kennung, fest = self.kennung(ort, jahr)
            name = get_location_list(db, ort, datum)[0][0]
            if name == "?":
                name = ort.get_name().get_value() or "?"
            lage, woher = frueh.lage(ort), "Gramps"
            if lage is None and kennung:
                lage, woher = self._lage(kennung), "Ariadne"
                sicher = sicher and (fest or lage is None)
            if kennung is None or kennung in da:
                kennung = "gramps:" + ort.handle
            da.add(kennung)
            stationen.append(
                Station(kennung, name, str(ort.get_type()), lage, ort.handle, "Gramps", woher)
            )
        if letzte[0]:  # nur über dem obersten eigenen Ort geht es mit Ariadne weiter
            dazu = [k for k in self.kette(letzte[0], jahr)[1:] if k not in da]
            sicher = sicher and (letzte[1] or not dazu)
            stationen += [self._station(k, jahr) for k in dazu]
        return stationen, place, sicher

    def wechseljahre(self, db, place):
        """Jahre, in denen sich die Zugehörigkeit oder ein Name ändert"""
        tage, hierarchien = [], {}
        for handle in {place.handle} | kern.vorfahren(db, place.handle):
            ort = kern.ort(db, handle)
            if ort is None:
                continue
            for ref in ort.get_placeref_list():
                tage.append(kern.wirksam(ref.get_date_object()) or (None, None))
            for name in ort.get_all_names():
                tage.append(kern.wirksam(name.get_date_object()) or (None, None))
            if self.wahl == EIGENE:
                continue
            fest = self.quelle.kennung(ort)
            for k in [fest] if fest else [
                k for name in kern.ortsnamen(ort)
                for k, haupt in self.quelle.nach_name.get(name, {}).items() if haupt
            ]:  # fmt: skip
                hierarchien[k] = self._hierarchie(k)
        for hierarchie in hierarchien.values():
            for kennung, liste in hierarchie.leisten.items():
                tage += [eintrag[1:] for eintrag in liste]
                tage += [name[2:] for name in self.quelle.objekt(kennung).namen]
                tage.append(ariadne.bestand(self.orte[kennung]))
        jahre = set()
        for von, bis in set(tage):
            for tag, dazu in ((von, 0), (bis, 1)):
                j = _jahr(tag + dazu) if tag is not None and math.isfinite(tag) else None
                if j:
                    jahre |= {j, j + 1}  # der 1. Juli entscheidet, siehe _tag

        @functools.lru_cache(None)
        def stand(jahr):
            return [s[:2] for s in self.folge(db, place, jahr)[0]]

        return [
            j for j in sorted(jahre) if ERSTES < j <= LETZTES and stand(j) != stand(j - 1)
        ]

    # --- Flächen
    def gebiet(self, nummer, jahr):
        """Kennung zu einem Gebiet der Geschichtskarte oder None, wenn Ariadne es nicht kennt"""
        if self.wahl == EIGENE:
            return None
        if nummer not in self._gebiete:
            titel, _englisch, _auch, wikidata = self.karte.gebiete[nummer][:4]
            moeglich = [
                self._nach_wikidata.get(wikidata), self._nach_schluessel.get("Karte: " + titel)
            ]  # fmt: skip
            gleich = [k for k, h in self.quelle.nach_name.get(kern.norm(titel), {}).items() if h]
            self._gebiete[nummer] = [k for k in moeglich + gleich if k]
        return next((k for k in self._gebiete[nummer] if self.gab_es(k, jahr)), None)

    def _zuordnung(self, db, stationen):
        """
        [(Namen, Station)] der eigenen Orte, die eine Fläche haben können. Dörfer und Städte
        nicht: „Berg“ ist auch ein Herzogtum.
        """
        liste = []
        for station in stationen:
            ort = kern.ort(db, station.handle) if station.woher == "Gramps" else None
            if ort is not None and kern.RANG.get(kern.grund(ort.get_type()), 1) <= 5:
                liste.append((kern.ortsnamen(ort), station))
        return liste

    def _namen_von(self, nummer):
        if nummer not in self._titel:
            titel, _englisch, auch = self.karte.gebiete[nummer][:3]
            self._titel[nummer] = {kern.norm(n) for n in [titel, *auch]}
        return self._titel[nummer]

    def benannt(self, jahr, db=None, stationen=()):
        """{Fläche: (Kennung, Name)} für alles, was Ariadne oder die eigene Kette kennt"""
        if jahr not in self._benannt:
            if len(self._benannt) > 30:
                self._benannt.clear()
            paare = ((f, self.gebiet(f.satz[0], jahr)) for f in flaechen(self.karte, jahr))
            self._benannt[jahr] = {f: (k, self.name(k, jahr)) for f, k in paare if k}
        ergebnis = self._benannt[jahr]
        eigene = {s.kennung: s.name for s in stationen if s.woher == "Gramps"}
        if not eigene:
            return ergebnis
        ergebnis = {f: (k, eigene.get(k, name)) for f, (k, name) in ergebnis.items()}
        zuordnung = self._zuordnung(db, stationen)
        for f in flaechen(self.karte, jahr):
            if f in ergebnis and ergebnis[f][0] in eigene:
                continue
            for namen, station in zuordnung:
                if namen & self._namen_von(f.satz[0]):
                    ergebnis[f] = station.kennung, station.name
                    break
        return ergebnis

    @staticmethod
    def eigene(stationen, benannt):
        """(kleinstes Gebiet der Kette mit Fläche, größtes darüber) als Kennungen, je oder None"""
        da = {k for k, _name in benannt.values()}
        treffer = [s.kennung for s in stationen if s.kennung in da]
        if not treffer:
            return None, None
        return treffer[0], treffer[-1] if len(treffer) > 1 else None

    def _bei(self, lage, jahr, benannt):
        """[(Kennung, Name) oder None] der Gebiete an dieser Stelle, das kleinste zuerst"""
        da = self.karte.bei_im(*lage, jahr)
        da = [s for s in da if s[5]] or da  # an der Küste zählt auch knapp daneben
        nach_satz = {tuple(f.satz[:4]): paar for f, paar in benannt.items()}
        return [nach_satz.get(tuple(s[:4])) for s in sorted(da, key=lambda s: (s[1], s[4]))]

    def daneben(self, stationen, jahr, benannt):
        """
        (Ort, Gebiet), wenn die Grenzlinien den untersten Ort mit Lage in ein Gebiet legen,
        das in seiner Kette nicht vorkommt; sonst None
        """
        ort = next((s for s in stationen if s.lage), None)
        if ort is None:
            return None
        da = [paar for paar in self._bei(ort.lage, jahr, benannt) if paar]
        if not da or {s.kennung for s in stationen} & {k for k, _name in da}:
            return None
        return ort.name, da[0][1]

    def bei(self, lage, jahr, benannt, stationen=()):
        """
        Was an dieser Stelle bekannt ist: (Quelle, [Name, Name darüber …]). ("", []), wenn dort
        zwar ein Gebiet eingezeichnet, aber unbekannt ist; None, wenn dort nichts ist.
        """
        da = self._bei(lage, jahr, benannt)
        if not da:
            return None
        for kennung, name in filter(None, da):
            for nummer, station in enumerate(stationen):
                if station.kennung == kennung:
                    return station.woher, [s.name for s in stationen[nummer:]]
            return "Ariadne", [name] + [self.name(k, jahr) for k in self.kette(kennung, jahr)[1:]]
        return "", []


# ---------------------------------------------------------------- Darstellungen
class Flach:
    """Landkarte: Winkeltreu wie bei Karten im Internet, Norden oben"""

    name = "karte"
    GRENZEN = 1.2, 4000.0  # Bildpunkte je Grad

    def __init__(self):
        self.laenge, self.breite, self.mass = 15.0, 49.0, 30.0
        self.b = self.h = 100

    @staticmethod
    def hoch(breite):
        breite = max(-NORDEN, min(NORDEN, breite))
        return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(breite) / 2)))

    @staticmethod
    def runter(y):
        return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)

    def punkt(self, laenge, breite):
        """(x, y, sichtbar)"""
        x = self.b / 2 + (laenge - self.laenge) * self.mass
        y = self.h / 2 - (self.hoch(breite) - self.hoch(self.breite)) * self.mass
        return x, y, True

    def erde(self, x, y):
        """(Breite, Länge) unter einem Bildpunkt oder None"""
        laenge = self.laenge + (x - self.b / 2) / self.mass
        breite = self.runter(self.hoch(self.breite) - (y - self.h / 2) / self.mass)
        return (breite, laenge) if abs(laenge) <= 180 and abs(breite) < NORDEN else None

    def schiebe(self, dx, dy):
        self.laenge = max(-180, min(180, self.laenge - dx / self.mass))
        self.breite = max(-80, min(80, self.runter(self.hoch(self.breite) + dy / self.mass)))

    def zoome(self, faktor, x=None, y=None):
        """Vergrößern; was unter der Maus liegt, bleibt dort"""
        x, y = self.b / 2 if x is None else x, self.h / 2 if y is None else y
        vorher = self.erde(x, y)
        self.mass = max(self.GRENZEN[0], min(self.GRENZEN[1], self.mass * faktor))
        if vorher:
            neu = self.punkt(vorher[1], vorher[0])
            self.schiebe(x - neu[0], y - neu[1])

    def zeige(self, lagen):
        """Ausschnitt so wählen, dass alle Lagen zu sehen sind, aber nicht zu eng"""
        lagen = lagen or [(49.0, 15.0)]
        xs, ys = [l for _b, l in lagen], [self.hoch(b) for b, _l in lagen]
        self.laenge = (min(xs) + max(xs)) / 2
        self.breite = self.runter((min(ys) + max(ys)) / 2)
        self.mass = max(3.0, min(
            60.0,
            self.b * 0.6 / max(max(xs) - min(xs), 0.1),
            self.h * 0.6 / max(max(ys) - min(ys), 0.1),
            self.b / 22,  # etwa 22 Grad: Mitteleuropa, damit man die Reiche erkennt
        ))  # fmt: skip

    def stufe(self, eilig=False):
        return _stufe(self.mass, eilig)

    def sichtbar(self, flaeche):
        x1, y1, x2, y2 = flaeche.kasten
        links, oben, _s = self.punkt(x1, y2)
        rechts, unten, _s = self.punkt(x2, y1)
        return rechts >= 0 and links <= self.b and unten >= 0 and oben <= self.h

    def rahmen(self):
        """(x, y, Maß): so liegt `Flaeche.eben` im Bild"""
        return (
            self.b / 2 - self.laenge * self.mass,
            self.h / 2 + self.hoch(self.breite) * self.mass,
            self.mass,
        )

    def zuege(self, flaeche, stufe):
        """Die Ringe als Listen von Bildpunkten; leer, wenn nichts davon zu sehen ist"""
        if not self.sichtbar(flaeche):
            return []
        dx, dy, m = self.rahmen()
        return [[(dx + x * m, dy + y * m) for x, y in ring] for ring in flaeche.eben(stufe)]

    def linie(self, von, nach):
        return [self.punkt(l, b)[:2] for b, l in (von, nach)]


def _stufe(mass, eilig):
    """Gröbste Stufe, bei der höchstens ein halber Bildpunkt fehlt; eilig: zwei, dafür eckig"""
    stufe = max(n for n, fein in enumerate(STUFEN) if fein * mass <= (2.0 if eilig else 0.6))
    return ECKIG + stufe if eilig else stufe


class Kugel:
    """Globus: Blick von weit draußen auf die Halbkugel"""

    name = "globus"
    GRENZEN = 0.6, 60.0  # Vielfaches der Größe, in der die Kugel ins Fenster passt

    def __init__(self):
        self.laenge, self.breite, self.mal = 15.0, 40.0, 1.0
        self.b = self.h = 100

    @property
    def radius(self):
        return max(20.0, min(self.b, self.h) / 2 - 12) * self.mal

    def _achsen(self):
        """Richtungen nach rechts, nach oben und zum Betrachter"""
        a, b = math.radians(self.laenge), math.radians(self.breite)
        sa, ca, sb, cb = math.sin(a), math.cos(a), math.sin(b), math.cos(b)
        return (-sa, ca, 0.0), (-sb * ca, -sb * sa, cb), (cb * ca, cb * sa, sb)

    def _lage(self, v):
        r, (rx, ry, _z), (ox, oy, oz), (vx, vy, vz) = self.radius, *self._achsen()
        return (
            self.b / 2 + (v[0] * rx + v[1] * ry) * r,
            self.h / 2 - (v[0] * ox + v[1] * oy + v[2] * oz) * r,
            v[0] * vx + v[1] * vy + v[2] * vz > 0,
        )

    def punkt(self, laenge, breite):
        return self._lage(vektor(laenge, breite))

    def erde(self, x, y):
        r = self.radius
        x, y = (x - self.b / 2) / r, (self.h / 2 - y) / r
        rest = 1 - x * x - y * y
        if rest < 0:
            return None
        z = math.sqrt(rest)
        p = [x * a + y * b + z * c for a, b, c in zip(*self._achsen())]
        return math.degrees(math.asin(max(-1, min(1, p[2])))), math.degrees(math.atan2(p[1], p[0]))

    def schiebe(self, dx, dy):
        grad = math.degrees(1 / self.radius)
        # weiter im Norden liegen die Längengrade enger: der Ort soll an der Maus bleiben
        quer = grad / max(0.3, math.cos(math.radians(self.breite)))
        self.laenge = (self.laenge - dx * quer + 180) % 360 - 180
        self.breite = max(-89, min(89, self.breite + dy * grad))

    def zoome(self, faktor, _x=None, _y=None):
        self.mal = max(self.GRENZEN[0], min(self.GRENZEN[1], self.mal * faktor))

    def zeige(self, lagen):
        self.breite, self.laenge = lagen[0] if lagen else (40.0, 15.0)
        self.breite = max(-89, min(89, self.breite))
        self.mal = 1.0

    def stufe(self, eilig=False):
        return _stufe(math.radians(1) * self.radius, eilig)

    def zuege(self, flaeche, stufe):
        r, (rx, ry, _z), (ox, oy, oz), (vx, vy, vz) = self.radius, *self._achsen()
        mx, my, fertig = self.b / 2, self.h / 2, []
        for (cx, cy, cz), weit, ring in flaeche.raum(stufe):
            if weit * r < 0.6:
                continue  # kleiner als ein Bildpunkt
            vorn = cx * vx + cy * vy + cz * vz
            abseits = math.acos(max(-1.0, min(1.0, vorn)))
            if abseits - weit >= math.pi / 2:
                continue  # ganz auf der Rückseite
            x, y = mx + (cx * rx + cy * ry) * r, my - (cx * ox + cy * oy + cz * oz) * r
            platz = weit * r
            if x + platz < 0 or x - platz > self.b or y + platz < 0 or y - platz > self.h:
                continue  # neben dem Bild
            if abseits + weit < math.pi / 2:  # ganz vorn: kein Rand zu beachten
                fertig.append([
                    (mx + (px * rx + py * ry) * r, my - (px * ox + py * oy + pz * oz) * r)
                    for px, py, pz in ring
                ])  # fmt: skip
                continue
            zug, da = [], False
            for px, py, pz in ring:
                x, y = px * rx + py * ry, px * ox + py * oy + pz * oz
                if px * vx + py * vy + pz * vz > 0:
                    da = True
                else:  # hinter dem Rand: auf den Rand legen
                    n = math.hypot(x, y) or 1.0
                    x, y = x / n, y / n
                zug.append((mx + x * r, my - y * r))
            if da:
                fertig.append(zug)
        return fertig

    def linie(self, von, nach):
        """Kürzester Weg auf der Kugel, nur der sichtbare Teil"""
        a, b = (vektor(l, br) for br, l in (von, nach))
        zug = []
        for i in range(25):
            v = [p + (q - p) * i / 24 for p, q in zip(a, b)]
            n = math.sqrt(sum(w * w for w in v)) or 1.0
            x, y, vorn = self._lage([w / n for w in v])
            if vorn:
                zug.append((x, y))
        return zug
