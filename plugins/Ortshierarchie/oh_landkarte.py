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

`folge` sagt, wozu ein Ort in einem Jahr laut Gramps gehörte und wo das liegt,
`flaechen` liefert die Reiche der Geschichtskarte, `Flach` und `Kugel` rechnen
Länge und Breite in Bildpunkte um. Alles hier liest nur, geändert wird nichts.
"""

import collections
import datetime
import functools
import math
import zlib

from gramps.gen.lib import Date
from gramps.gen.utils.location import get_location_list

import oh_frueh as frueh
import oh_kern as kern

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
NORDEN = 84.0  # weiter reicht die flache Karte nicht

Station = collections.namedtuple("Station", "handle name typ lage woher")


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
        self._stufen, self._raum, self._eben = {}, {}, {}

    def ringe(self, stufe=0):
        """[(Längen, Breiten)], je Stufe gröber"""
        if stufe not in self._stufen:
            fein = STUFEN[stufe]
            fertig = [_grob(xs, ys, fein) for xs, ys in self._ringe] if fein else self._ringe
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


def gebiete_bei(karte, lage, jahr):
    """(kleinstes Gebiet, Reich darüber) an dieser Lage als Namen, je oder None"""
    da = karte.bei_im(*lage, jahr)
    da = [s for s in da if s[5]] or da  # an der Küste zählt auch knapp daneben
    if not da:
        return None, None
    name = lambda s: karte.gebiete[s[0]][0]
    unten = min(da, key=lambda s: (s[1], s[4]))
    oben = [
        s for s in da
        if s[1] and name(s) != name(unten) and (jahr >= frueh.KRONE or name(s) != frueh.REICH)
    ]  # fmt: skip
    return name(unten), name(max(oben, key=lambda s: s[4])) if oben else None


def farbton(name):
    """Fester Farbton (0 bis 1) je Name, damit ein Reich über die Jahre gleich aussieht"""
    return zlib.crc32(name.encode("utf-8")) % 360 / 360


# ---------------------------------------------------------------- Orte aus Gramps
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


def folge(db, place, jahr, lage_von):
    """[Station] vom Ort nach oben. lage_von(place) -> ((Breite, Länge), Quelle) oder None"""
    ergebnis, datum = [], Date(jahr, 7, 1)
    for ort in oberster_weg(db, place, jahr):
        lage, woher = lage_von(ort) or (None, "")
        name = get_location_list(db, ort, datum)[0][0]
        if name == "?":
            name = ort.get_name().get_value() or "?"
        ergebnis.append(Station(ort.handle, name, str(ort.get_type()), lage, woher))
    return ergebnis


def _jahr(tag):
    try:
        return datetime.date.fromordinal(tag).year
    except (ValueError, OverflowError, TypeError):
        return None


def wechseljahre(db, place, karte, lage):
    """Jahre, in denen sich laut Gramps oder Geschichtskarte die Zugehörigkeit ändert"""
    jahre = set()
    for handle in {place.handle} | kern.vorfahren(db, place.handle):
        ort = kern.ort(db, handle)
        if ort is None:
            continue
        daten = [r.get_date_object() for r in ort.get_placeref_list()]
        daten += [n.get_date_object() for n in ort.get_all_names()]
        for datum in daten:
            zeit = kern.wirksam(datum) or (None, None)
            for tag, dazu in ((zeit[0], 0), (zeit[1], 1)):
                j = _jahr(tag + dazu) if tag is not None else None
                if j:
                    jahre |= {j, j + 1}  # der 1. Juli entscheidet, siehe folge
    if lage:
        for satz in karte.bei(*lage):
            jahre |= {satz[2], satz[3] + 1}

    @functools.lru_cache(None)
    def stand(jahr):
        weg = tuple(n for n, _t in get_location_list(db, place, Date(jahr, 7, 1)))
        return weg, gebiete_bei(karte, lage, jahr) if lage else None

    return [
        j for j in sorted(jahre) if ERSTES < j <= LETZTES and stand(j) != stand(j - 1)
    ]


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

    def stufe(self):
        return _stufe(self.mass)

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


def _stufe(mass):
    """Gröbste Stufe, bei der höchstens etwa ein Bildpunkt fehlt"""
    return max(n for n, fein in enumerate(STUFEN) if fein * mass <= 1.2)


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

    def stufe(self):
        return _stufe(math.radians(1) * self.radius)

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
