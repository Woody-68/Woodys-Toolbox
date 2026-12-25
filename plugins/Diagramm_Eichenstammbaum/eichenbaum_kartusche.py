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
# Co-authored-by: Claude Opus 5.6 <noreply@anthropic.com>
#
# Eichen-Stammbaum – Zierschilde für Banner und Personen (cairo)
#
"""Eichen-Stammbaum: dreizehn alte Schildformen, vom schlichten Oval bis zum
Rollwerk der Renaissance. Alle sind hier als Kurven gezeichnet, es gehört
kein Bild dazu.

Eine Form besteht aus ihrem Umriss (Einheitsfeld 0…1), dem Platz für die
Schrift und ihrem Zierrat. Dieselbe Form dient als Umriss der Ritterschilde
(eichenbaum_wappen) und als Familienbanner (eichenbaum_banner)."""

import math
import random

import cairo

import eichenbaum_kunst as K
import eichenbaum_zeichnen as Z

# Rechte Hälften von oben nach unten: L = Linie (x, y), C = Bogen (6 Zahlen);
# die linke Hälfte ist das Spiegelbild. "voll" = ganzer Umriss.
_HALB = {
    "oval": ((0.5, 0.0), "C", (0.78, 0.0, 0.99, 0.22, 0.99, 0.5), "C", (0.99, 0.78, 0.78, 1.0, 0.5, 1.0)),
    "tropfen": ((0.5, 0.0), "C", (0.81, 0.0, 1.0, 0.16, 1.0, 0.37), "C", (1.0, 0.62, 0.72, 0.82, 0.5, 1.0)),
    "rund": ((0.5, 0.0), "C", (0.776, 0.0, 1.0, 0.224, 1.0, 0.5), "C", (1.0, 0.776, 0.776, 1.0, 0.5, 1.0)),
    "dachschild": ((0.5, 0.0), "L", (1.0, 0.0), "L", (0.92, 0.075), "L", (0.92, 0.74), "L", (0.5, 1.0)),
    "rechteckig": ((0.5, 0.0), "L", (1.0, 0.0), "L", (1.0, 0.84), "C", (1.0, 0.90, 0.97, 0.915, 0.91, 0.918),
                   "L", (0.66, 0.925), "C", (0.58, 0.93, 0.54, 0.95, 0.5, 1.0)),
    "raute": ((0.5, 0.0), "L", (1.0, 0.5), "L", (0.5, 1.0)),
    "rollwerk": ((0.5, 0.0), "C", (0.68, 0.0, 0.82, 0.03, 0.92, 0.07), "L", (0.92, 0.155),
                 "C", (1.0, 0.16, 1.01, 0.26, 0.92, 0.265), "C", (0.86, 0.40, 0.87, 0.55, 0.98, 0.655),
                 "C", (0.94, 0.74, 0.87, 0.785, 0.80, 0.80), "C", (0.77, 0.745, 0.70, 0.775, 0.73, 0.835),
                 "C", (0.70, 0.92, 0.59, 0.955, 0.5, 1.0)),
    "rahmen": ((0.5, 0.055), "C", (0.60, 0.045, 0.66, 0.075, 0.76, 0.06), "L", (0.77, 0.095),
               "C", (0.85, 0.06, 0.95, 0.10, 0.96, 0.20), "C", (0.91, 0.27, 0.90, 0.36, 0.925, 0.42),
               "C", (1.01, 0.43, 1.02, 0.60, 0.95, 0.675), "C", (0.93, 0.73, 0.89, 0.745, 0.85, 0.74),
               "C", (0.87, 0.83, 0.79, 0.87, 0.72, 0.88), "C", (0.68, 0.93, 0.58, 0.945, 0.5, 1.0)),
    "renaissance": ((0.5, 0.09), "L", (0.665, 0.09), "C", (0.69, 0.05, 0.74, 0.06, 0.73, 0.11),
                    "C", (0.75, 0.155, 0.81, 0.145, 0.82, 0.09), "L", (1.0, 0.165),
                    "C", (0.92, 0.25, 0.905, 0.34, 0.905, 0.43), "C", (0.905, 0.51, 0.93, 0.56, 0.97, 0.60),
                    "C", (0.94, 0.68, 0.90, 0.735, 0.85, 0.785), "C", (0.78, 0.755, 0.73, 0.80, 0.765, 0.86),
                    "C", (0.70, 0.92, 0.58, 0.94, 0.5, 1.0)),
    "spangen": ((0.5, 0.075), "L", (0.565, 0.075), "L", (0.58, 0.02), "C", (0.62, 0.0, 0.70, 0.02, 0.72, 0.09),
                "C", (0.735, 0.15, 0.79, 0.15, 0.80, 0.10), "C", (0.87, 0.06, 1.0, 0.13, 0.985, 0.245),
                "L", (0.95, 0.265), "L", (0.95, 0.325), "L", (0.90, 0.35), "L", (0.90, 0.63), "L", (0.955, 0.645),
                "C", (0.95, 0.74, 0.90, 0.81, 0.83, 0.875), "L", (0.81, 0.825),
                "C", (0.74, 0.885, 0.64, 0.89, 0.575, 0.875), "L", (0.555, 0.94), "L", (0.5, 0.955)),
    "akanthus": ((0.5, 0.05), "L", (0.64, 0.03), "C", (0.71, 0.06, 0.73, 0.15, 0.79, 0.20),
                 "C", (0.86, 0.26, 0.97, 0.24, 0.995, 0.31), "C", (1.0, 0.365, 0.95, 0.38, 0.92, 0.365),
                 "C", (0.885, 0.44, 0.88, 0.55, 0.915, 0.66), "L", (0.875, 0.695),
                 "C", (0.79, 0.69, 0.75, 0.74, 0.735, 0.79), "C", (0.71, 0.87, 0.67, 0.90, 0.61, 0.91),
                 "C", (0.60, 0.95, 0.55, 0.975, 0.5, 1.0)),
    "zierraute": ((0.5, 0.07), "L", (0.58, 0.085), "L", (0.70, 0.185), "C", (0.71, 0.225, 0.76, 0.205, 0.78, 0.23),
                  "L", (0.805, 0.275), "L", (0.85, 0.305), "C", (0.83, 0.34, 0.85, 0.375, 0.89, 0.375),
                  "L", (0.955, 0.40), "L", (0.955, 0.60), "L", (0.885, 0.64), "L", (0.70, 0.805),
                  "C", (0.67, 0.80, 0.64, 0.825, 0.64, 0.855), "C", (0.58, 0.87, 0.55, 0.92, 0.5, 0.955)),
    "turnier": ("voll", (0.13, 0.0), "C", (0.32, 0.07, 0.46, 0.115, 0.60, 0.12),
                "C", (0.73, 0.125, 0.83, 0.10, 0.92, 0.065), "L", (0.905, 0.12), "L", (0.985, 0.175),
                "L", (1.0, 0.275), "C", (0.93, 0.255, 0.87, 0.28, 0.855, 0.35), "C", (0.83, 0.46, 0.86, 0.56, 0.955, 0.59),
                "C", (0.96, 0.77, 0.77, 0.89, 0.55, 1.0), "L", (0.19, 0.845), "C", (0.12, 0.72, 0.06, 0.60, 0.015, 0.485),
                "C", (0.10, 0.465, 0.165, 0.39, 0.15, 0.30), "C", (0.14, 0.235, 0.08, 0.205, 0.0, 0.17)),
}
# Seitenverhältnis Breite : Höhe als Banner, Platz der Schrift von oben bis
# unten, Namensstreifen der Ritterschilde, unterste Schriftzeile dort
_MASSE = {
    "oval": (0.86, 0.20, 0.82, 0.24, 0.43, 0.90),
    "tropfen": (0.82, 0.16, 0.72, 0.18, 0.38, 0.84),
    "rund": (1.0, 0.21, 0.81, 0.21, 0.43, 0.93),
    "dachschild": (0.88, 0.10, 0.78, 0.17, 0.37, 0.86),
    "rechteckig": (0.96, 0.08, 0.88, 0.17, 0.37, 0.90),
    "raute": (1.05, 0.28, 0.74, 0.31, 0.48, 0.86),
    "rollwerk": (0.94, 0.12, 0.80, 0.18, 0.38, 0.86),
    "rahmen": (0.98, 0.22, 0.74, 0.21, 0.38, 0.78),
    "renaissance": (0.80, 0.20, 0.80, 0.21, 0.40, 0.88),
    "spangen": (0.94, 0.19, 0.78, 0.20, 0.38, 0.78),
    "akanthus": (0.90, 0.24, 0.74, 0.28, 0.45, 0.83),
    "zierraute": (0.92, 0.25, 0.73, 0.28, 0.45, 0.82),
    "turnier": (0.88, 0.17, 0.82, 0.17, 0.37, 0.88),
}
NAMEN = tuple(_HALB)
SCHLICHT = NAMEN[:6]                    # ohne Zierrat
_INNEN = ((0.5, 0.165), "L", (0.835, 0.135), "C", (0.80, 0.30, 0.86, 0.42, 0.85, 0.53),
          "C", (0.83, 0.61, 0.76, 0.62, 0.755, 0.68), "C", (0.73, 0.77, 0.60, 0.82, 0.5, 0.865))
_PUNKTE = {}


def ist(form):
    return form in _HALB


def seiten(form):
    return _MASSE[form][0]


def _bahn(stuecke):
    """Kurvenbeschreibung → Punkte (rechte Hälfte oder ganzer Umriss)."""
    voll = stuecke[0] == "voll"
    teile = stuecke[1:] if voll else stuecke
    pts = [teile[0]]
    for art, z in zip(teile[1::2], teile[2::2]):
        a = pts[-1]
        if art == "L":
            n = max(1, int(math.dist(a, z) / 0.03))
            pts += [(a[0] + (z[0] - a[0]) * j / n, a[1] + (z[1] - a[1]) * j / n) for j in range(1, n + 1)]
        else:
            pts += Z._bezier(a, z[:2], z[2:4], z[4:], 22)[1:]
    if voll:
        return pts
    return pts + [(1 - x, y) for x, y in reversed(pts[1:-1])]


def ist_tafel(form):
    """Banner, das kein Band ist: Zierschild oder japanische Form."""
    return ist(form) or eichenbaum_japan.ist(form)


def punkte(form):
    """Umriss im Einheitsfeld; "innen" ist der innere Schild des Rahmens."""
    if form not in _PUNKTE:
        _PUNKTE[form] = _bahn(_INNEN if form == "innen" else _HALB[form])
    return _PUNKTE[form]


def pfad(ctx, x, y, w, h, form):
    for j, (px, py) in enumerate(punkte(form)):
        (ctx.line_to if j else ctx.move_to)(x + px * w, y + py * h)
    ctx.close_path()


# ---------------------------------------------------------------------------
# Schrift
# ---------------------------------------------------------------------------

_RAENDER = {}


def _raender(form):
    """Freie Breite in 100 Höhenstufen: (links, rechts) um die Mitte."""
    if form not in _RAENDER:
        pts = punkte("innen" if form == "rahmen" else form)
        aus = []
        for r in range(100):
            y = (r + 0.5) / 100
            xs = [ax + (y - ay) * (bx - ax) / (by - ay)
                  for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]) if (ay > y) != (by > y)]
            li, re = [x for x in xs if x <= 0.5], [x for x in xs if x > 0.5]
            aus.append((max(li), min(re)) if li and re else (0.5, 0.5))
        _RAENDER[form] = aus
    return _RAENDER[form]


def frei(form, y0, y1):
    """(Mitte, Breite), die zwischen zwei Höhen überall frei ist."""
    zeilen = _raender(form)[max(0, int(y0 * 100)):max(1, min(100, int(math.ceil(y1 * 100))))]
    li, re = max(z[0] for z in zeilen), min(z[1] for z in zeilen)
    return (li + re) / 2, max(0.02, re - li)


def satz(text, zeilen, form, w, h, y0, y1, rand=8.0, lage=0.5):
    """Setzt Zeilen (Text, Schrift, Stil, Größe) so groß wie möglich in den
    Umriss. Liefert [(Layout, x, y)]. Jede Zeile nutzt die Breite, die der
    Schild in ihrer Höhe hat."""
    mass = [text.layout([z], None) for z in zeilen]
    bester = None
    for stufe in range(16):
        f = 0.94 ** stufe
        hoch = sum(m.h for m in mass) * f
        if hoch > (y1 - y0) * h:
            continue
        for ort in (lage, 0.25, 0.75):
            y, eng, aus = y0 * h + ((y1 - y0) * h - hoch) * ort, 1.0, []
            for m in mass:
                hz = m.h * f
                mitte, platz = frei(form, (y + hz * 0.12) / h, (y + hz * 0.88) / h)
                g = min(1.0, max(4.0, platz * w - rand) / max(1.0, m.w * f))
                aus.append((mitte * w, y, f * g, hz))
                eng = min(eng, g)
                y += hz
            # kleine Zeilen zählen mehr als eine einzelne lange
            note = f * (eng + sum(a[2] / f for a in aus) / len(aus)) - (0.02 if ort != lage else 0.0)
            if bester is None or note > bester[0]:
                bester = (note, aus)
    if bester is None:
        f = (y1 - y0) * h / max(1.0, sum(m.h for m in mass))
        return satz(text, [(t, a, s, g * f * 0.97) for t, a, s, g in zeilen], form, w, h, y0, y1, rand, lage) \
            if f < 0.99 else []
    fertig = []
    for (t, a, s, g), (x, y, f, hz) in zip(zeilen, bester[1]):
        lay = text.layout([(t, a, s, g * f)], None)
        fertig.append((lay, x, y + (hz - lay.h) / 2))
    return fertig


# ---------------------------------------------------------------------------
# Zierrat
# ---------------------------------------------------------------------------

class _Zier:
    """Zeichnet Rollen, Schnecken und Blätter im Einheitsfeld eines Schildes."""

    def __init__(self, ctx, w, h, farbe, tinte, rnd, flach):
        self.ctx, self.w, self.h, self.rnd = ctx, w, h, rnd
        self.farbe, self.tinte, self.flach = farbe, tinte, flach
        self.dunkel = farbe if flach else K._mischen(farbe, (0.25, 0.12, 0.05), 0.50)
        self.hell = farbe if flach else K._mischen(farbe, (1.0, 0.98, 0.88), 0.45)
        self.dick = max(0.55, 0.0085 * w)

    def p(self, x, y, sg=1):
        return ((0.5 + sg * (x - 0.5)) * self.w, y * self.h)

    def kontur(self, dick=1.0):
        c = self.ctx
        c.set_source_rgb(*self.tinte)
        c.set_line_width(self.dick * dick)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.stroke()

    def fuellen(self, x0, y0, x1, y1):
        """Füllt den Pfad mit Licht von (x0, y0) nach (x1, y1)."""
        g = cairo.LinearGradient(x0, y0, x1, y1)
        g.add_color_stop_rgb(0, *self.hell)
        g.add_color_stop_rgb(0.45, *self.farbe)
        g.add_color_stop_rgb(1, *self.dunkel)
        self.ctx.set_source(g)
        self.ctx.fill_preserve()

    def linie(self, pts, dick=0.8):
        for j, q in enumerate(pts):
            (self.ctx.line_to if j else self.ctx.move_to)(*q)
        self.kontur(dick)

    def schnecke(self, x, y, r, sg=1, dreh=1, start=0.0):
        """Eingerollte Schnecke; r in Schildbreiten."""
        c, (mx, my), r = self.ctx, self.p(x, y, sg), r * self.w
        c.new_path()
        c.arc(mx, my, r, 0, 2 * math.pi)
        self.fuellen(mx - r * 0.6, my - r, mx + r * 0.6, my + r)
        self.kontur()
        pts = []
        for j in range(34):
            t = j / 33.0
            a = start + dreh * t * 3.4 * math.pi
            q = r * (0.98 - 0.80 * t)
            pts.append((mx + sg * math.cos(a) * q, my + math.sin(a) * q))
        self.linie(pts, 0.85)
        c.arc(mx, my, r * 0.17, 0, 2 * math.pi)
        c.set_source_rgb(*self.tinte)
        c.fill()

    def rolle(self, a, b, d, sg=1, ende=1):
        """Eingerolltes Stück Rand von a nach b, d dick (Schildbreiten);
        ende: an welcher Seite man in die Rolle hineinsieht (0 = keine)."""
        c, (ax, ay), (bx, by), r = self.ctx, self.p(*a, sg), self.p(*b, sg), d * self.w / 2
        lang = math.hypot(bx - ax, by - ay) or 1.0
        c.save()
        c.translate(ax, ay)
        c.rotate(math.atan2(by - ay, bx - ax))
        c.new_path()
        c.move_to(0, -r)
        c.line_to(lang, -r)
        c.curve_to(lang + r * 0.55, -r, lang + r * 0.55, r, lang, r)
        c.line_to(0, r)
        c.curve_to(-r * 0.55, r, -r * 0.55, -r, 0, -r)
        c.close_path()
        self.fuellen(0, -r, 0, r)
        self.kontur()
        if not self.flach:
            for q in (0.30, 0.55, 0.74):
                von, bis = self.rnd.uniform(0.08, 0.3), self.rnd.uniform(0.6, 0.92)
                self.linie([(lang * von, r * q), (lang * bis, r * q)], 0.45)
        if ende:
            mx = lang if ende > 0 else 0.0
            c.save()
            c.translate(mx, 0)
            c.scale(0.55, 1.0)
            c.new_path()
            c.arc(0, 0, r, 0, 2 * math.pi)
            c.restore()
            c.set_source_rgb(*self.dunkel)
            c.fill_preserve()
            self.kontur(0.9)
            self.linie([(mx + 0.55 * r * (0.86 - 0.7 * t) * math.cos(9.5 * t), r * (0.86 - 0.7 * t) * math.sin(9.5 * t))
                        for t in (j / 24.0 for j in range(25))], 0.6)
        c.restore()

    def blatt(self, a, winkel, lang, breit, sg=1, bieg=0.35):
        """Akanthusblatt ab a; Winkel in Grad (0 = nach rechts, 90 = unten)."""
        c, (ax, ay) = self.ctx, self.p(*a, sg)
        lang, breit = lang * self.w, breit * self.w
        c.save()
        c.translate(ax, ay)
        c.scale(sg, 1)
        c.rotate(math.radians(winkel))

        def mitte(t):
            return lang * t, bieg * lang * t * t
        c.new_path()
        c.move_to(0, 0)
        for seite in (-1, 1):
            lappen = range(4) if seite < 0 else range(3, -1, -1)
            for k in lappen:
                t0, t1 = k / 4.0, (k + 1) / 4.0
                if seite > 0:
                    t0, t1 = t1, t0
                (x0, y0), (x1, y1) = mitte(t0), mitte(t1)
                b = breit * math.sin(math.pi * min(0.93, (k + 0.75) / 4.4))
                spitz = mitte(min(1.06, (k + 1.25) / 4.0))
                e0 = 0.0 if t0 in (0.0, 1.0) else breit * 0.34 * math.sin(math.pi * t0)
                e1 = 0.0 if t1 in (0.0, 1.0) else breit * 0.34 * math.sin(math.pi * t1)
                sx, sy = spitz[0] - lang * 0.03, spitz[1] + seite * b * 0.78
                if seite < 0:
                    c.curve_to(x0 + lang * 0.01, y0 + seite * (e0 + b * 0.8), sx - lang * 0.10, sy, sx, sy)
                    c.curve_to(sx - lang * 0.05, sy - seite * b * 0.25, x1, y1 + seite * (e1 + b * 0.15), x1, y1 + seite * e1)
                else:
                    c.curve_to(x0, y0 + seite * (e0 + b * 0.15), sx - lang * 0.05, sy - seite * b * 0.25, sx, sy)
                    c.curve_to(sx - lang * 0.10, sy, x1 + lang * 0.01, y1 + seite * (e1 + b * 0.8), x1, y1 + seite * e1)
        c.close_path()
        self.fuellen(0, -breit * 0.7, 0, breit * 0.9)
        self.kontur(0.9)
        self.linie([mitte(t / 12.0) for t in range(1, 12)], 0.6)
        for k in (1, 2, 3):
            x0, y0 = mitte(k / 4.6)
            for seite in (-1, 1):
                self.linie([(x0, y0), (x0 + lang * 0.13, y0 + seite * breit * 0.33)], 0.4)
        c.restore()

    def ranke(self, pts, dick, sg=1):
        """Geschwungener Steg: erst Umriss, dann Farbe."""
        kurve = [self.p(x, y, sg) for x, y in pts]
        n = len(kurve) - 1
        breiten = [dick * self.w * (0.35 + 0.65 * math.sin(math.pi * min(1.0, 0.15 + 0.85 * j / n))) for j in range(n + 1)]
        K._pinsel(self.ctx, kurve, [b + 2 * self.dick for b in breiten])
        self.ctx.set_source_rgb(*self.tinte)
        self.ctx.fill()
        K._pinsel(self.ctx, kurve, breiten)
        self.ctx.set_source_rgb(*self.farbe)
        self.ctx.fill()

    def lilie(self, x, y, gr):
        """Kleine Lilie; (x, y) ist ihr Band in der Mitte."""
        c, (mx, my), g = self.ctx, self.p(x, y), gr * self.w
        for sg in (-1, 1):
            c.new_path()
            c.move_to(mx, my)
            c.curve_to(mx + sg * g * 0.15, my - g * 0.75, mx + sg * g * 0.85, my - g * 0.85, mx + sg * g * 0.80, my - g * 0.20)
            c.curve_to(mx + sg * g * 0.68, my - g * 0.42, mx + sg * g * 0.42, my - g * 0.40, mx + sg * g * 0.22, my + g * 0.05)
            c.close_path()
            self.fuellen(mx, my - g, mx, my + g * 0.3)
            self.kontur(0.85)
        c.new_path()
        c.move_to(mx, my - g * 1.35)
        c.curve_to(mx + g * 0.48, my - g * 0.75, mx + g * 0.26, my - g * 0.35, mx + g * 0.13, my)
        c.line_to(mx + g * 0.24, my + g * 0.55)
        c.line_to(mx, my + g * 0.42)
        c.line_to(mx - g * 0.24, my + g * 0.55)
        c.line_to(mx - g * 0.13, my)
        c.curve_to(mx - g * 0.26, my - g * 0.35, mx - g * 0.48, my - g * 0.75, mx, my - g * 1.35)
        c.close_path()
        self.fuellen(mx - g * 0.3, my - g, mx + g * 0.3, my + g * 0.4)
        self.kontur(0.85)
        self.linie([(mx - g * 0.30, my), (mx + g * 0.30, my)], 1.5)

    def maske(self, x, y, gr):
        """Kleiner Maskenkopf, wie ihn Steinmetze über das Wappen setzten."""
        c, (mx, my), g = self.ctx, self.p(x, y), gr * self.w
        c.new_path()
        c.move_to(mx - g * 0.62, my - g * 0.45)
        c.curve_to(mx - g * 0.60, my - g * 0.95, mx + g * 0.60, my - g * 0.95, mx + g * 0.62, my - g * 0.45)
        c.curve_to(mx + g * 0.68, my + g * 0.35, mx + g * 0.30, my + g * 0.75, mx, my + g * 0.95)
        c.curve_to(mx - g * 0.30, my + g * 0.75, mx - g * 0.68, my + g * 0.35, mx - g * 0.62, my - g * 0.45)
        c.close_path()
        self.fuellen(mx - g * 0.6, my - g * 0.6, mx + g * 0.6, my + g * 0.7)
        self.kontur()
        for sg in (-1, 1):
            self.linie([(mx + sg * g * 0.12, my - g * 0.24), (mx + sg * g * 0.28, my - g * 0.36), (mx + sg * g * 0.46, my - g * 0.24)], 0.9)
            c.arc(mx + sg * g * 0.28, my - g * 0.10, g * 0.075, 0, 6.3)
            c.set_source_rgb(*self.tinte)
            c.fill()
            self.linie([(mx + sg * g * 0.05, my - g * 0.12), (mx + sg * g * 0.13, my + g * 0.20), (mx, my + g * 0.24)], 0.6)
        self.linie([(mx - g * 0.22, my + g * 0.46), (mx, my + g * 0.40), (mx + g * 0.22, my + g * 0.46)], 0.9)

    def perle(self, x, y, r, sg=1):
        c, (mx, my), r = self.ctx, self.p(x, y, sg), r * self.w
        c.new_path()
        c.arc(mx, my, r, 0, 6.3)
        self.fuellen(mx - r, my - r, mx + r, my + r)
        self.kontur(0.9)

    def leiste(self, pts, dick, sg=1):
        """Schmale Dicke des Brettes neben dem Umriss."""
        a = [self.p(x, y, sg) for x, y in pts]
        c = self.ctx
        c.new_path()
        for j, q in enumerate(a):
            (c.line_to if j else c.move_to)(*q)
        c.set_line_cap(cairo.LINE_CAP_BUTT)
        c.set_line_join(cairo.LINE_JOIN_MITER)
        c.set_source_rgb(*self.tinte)
        c.set_line_width(dick * self.w + 2 * self.dick)
        c.stroke_preserve()
        c.set_source_rgb(*self.farbe)
        c.set_line_width(dick * self.w)
        c.stroke()


def zierrat(ctx, form, w, h, farbe, tinte, rnd, flach=False):
    """Malt Rollen, Blätter und Schnecken über den fertigen Schild."""
    if form in SCHLICHT:
        return
    ctx.save()
    z = _Zier(ctx, w, h, farbe, tinte, rnd, flach)
    if form == "rollwerk":
        oben = Z._bezier((0.08, 0.07), (0.30, -0.015), (0.70, -0.015), (0.92, 0.07), 24)
        z.leiste([(x, y + 0.012) for x, y in oben], 0.035)
        for sg in (-1, 1):
            z.leiste([(0.915, 0.07), (0.915, 0.15)], 0.022, sg)
            z.schnecke(0.945, 0.21, 0.052, sg, 1, -1.9)
            z.leiste(Z._bezier((0.97, 0.665), (0.93, 0.74), (0.87, 0.78), (0.80, 0.795), 10), 0.022, sg)
            z.leiste(Z._bezier((0.725, 0.845), (0.69, 0.915), (0.59, 0.95), (0.5, 0.988), 12), 0.022, sg)
    elif form == "rahmen":
        for sg in (-1, 1):
            z.rolle((0.80, 0.115), (0.955, 0.205), 0.075, sg)
            z.schnecke(0.80, 0.115, 0.042, sg, -1, 1.2)
            z.blatt((0.955, 0.43), 96, 0.20, 0.055, sg, 0.18)
            z.schnecke(0.935, 0.445, 0.034, sg, 1, -1.6)
            z.schnecke(0.865, 0.715, 0.036, sg, 1, 0.5)
            z.ranke(Z._bezier((0.59, 0.085), (0.66, 0.12), (0.70, 0.10), (0.75, 0.085), 10), 0.022, sg)
            z.schnecke(0.60, 0.905, 0.026, sg, 1, 0.5)
        z.lilie(0.5, 0.075, 0.085)
    elif form == "renaissance":
        for sg in (-1, 1):
            z.leiste([(0.825, 0.095), (0.995, 0.167)], 0.030, sg)
            z.schnecke(0.70, 0.085, 0.034, sg, 1, 2.0)
            z.schnecke(0.80, 0.815, 0.030, sg, -1, 2.6)
        z.rolle((0.355, 0.065), (0.645, 0.065), 0.145)
        z.leiste([(0.5, -0.002), (0.5, 0.130)], 0.030)
        z.perle(0.5, 0.012, 0.026)
        z.perle(0.5, 0.118, 0.022)
    elif form == "spangen":
        for sg in (-1, 1):
            z.rolle((0.81, 0.135), (0.955, 0.225), 0.085, sg)
            z.schnecke(0.955, 0.235, 0.040, sg, 1, -1.0)
            z.rolle((0.60, 0.035), (0.71, 0.105), 0.075, sg, -1)
            z.leiste([(0.90, 0.35), (0.90, 0.63)], 0.018, sg)
            z.leiste([(0.95, 0.268), (0.95, 0.325), (0.90, 0.35)], 0.018, sg)
            z.ranke(Z._bezier((0.515, 0.925), (0.55, 1.03), (0.64, 1.01), (0.70, 0.955), 14), 0.040, sg)
            z.schnecke(0.60, 0.845, 0.044, sg, -1, 2.0)
        z.perle(0.5, 0.945, 0.026)
    elif form == "akanthus":
        for sg in (-1, 1):
            z.blatt((0.665, 0.055), 63, 0.27, 0.060, sg, -0.30)
            z.ranke(Z._bezier((0.79, 0.21), (0.86, 0.275), (0.93, 0.25), (0.965, 0.285), 12), 0.030, sg)
            z.schnecke(0.945, 0.325, 0.046, sg, 1, -1.2)
            z.blatt((0.885, 0.675), 151, 0.27, 0.054, sg, -0.42)
            z.schnecke(0.645, 0.885, 0.034, sg, 1, 0.4)
        z.rolle((0.375, 0.052), (0.625, 0.052), 0.105)
        z.leiste([(0.5, 0.0), (0.5, 0.106)], 0.032)
        z.blatt((0.5, 0.875), 90, 0.125, 0.075, 1, 0.0)
        z.perle(0.5, 0.875, 0.024)
    elif form == "zierraute":
        for sg in (-1, 1):
            z.leiste([(0.60, 0.105), (0.70, 0.188)], 0.022, sg)
            z.leiste([(0.89, 0.64), (0.70, 0.805)], 0.018, sg)
            z.rolle((0.952, 0.415), (0.952, 0.585), 0.070, sg, 0)
            z.schnecke(0.945, 0.400, 0.042, sg, -1, 1.2)
            z.schnecke(0.945, 0.600, 0.042, sg, 1, -1.2)
            z.leiste([(0.915, 0.5), (0.99, 0.5)], 0.028, sg)
            z.perle(0.995, 0.5, 0.026, sg)
            z.rolle((0.845, 0.680), (0.750, 0.765), 0.085, sg)
            z.perle(0.797, 0.722, 0.024, sg)
            z.schnecke(0.605, 0.880, 0.036, sg, 1, 0.4)
            z.blatt((0.52, 0.085), -18, 0.15, 0.050, sg, 0.45)
            z.blatt((0.5, 0.925), 48, 0.10, 0.040, sg, 0.0)
        z.blatt((0.5, 0.915), 90, 0.10, 0.045, 1, 0.0)
        z.maske(0.5, 0.095, 0.088)
    elif form == "turnier":
        z.leiste([(0.135, 0.012), (0.012, 0.165)], 0.034)
        z.leiste([(0.025, 0.495), (0.185, 0.832)], 0.026)
        z.leiste([(0.180, 0.833), (0.55, 0.985)], 0.034)
        z.leiste([(0.915, 0.075), (0.905, 0.12), (0.975, 0.178), (0.988, 0.262)], 0.020)
        z.blatt((0.16, 0.385), -82, 0.19, 0.050, 1, -0.25)
        z.schnecke(0.075, 0.232, 0.042, 1, -1, 0.6)
        z.blatt((0.855, 0.530), -100, 0.23, 0.052, 1, 0.22)
        z.schnecke(0.925, 0.300, 0.042, 1, 1, 2.4)
        z.blatt((0.575, 0.108), -167, 0.26, 0.046, 1, -0.10)
        z.blatt((0.615, 0.108), -12, 0.24, 0.044, 1, 0.05)
        z.schnecke(0.595, 0.100, 0.042, 1, 1, 0.0)
    ctx.restore()


# ---------------------------------------------------------------------------
# Als Familienbanner
# ---------------------------------------------------------------------------

def bannermasse(form, breite):
    """(Breite, Höhe) des Banners, wo ein Band so breit wie „breite“ wäre."""
    if eichenbaum_japan.ist(form):
        return eichenbaum_japan.bannermasse(form, breite)
    b = max(330.0, breite * 0.44)
    return b, b / seiten(form)


def _bannerzeilen(text, titel, unter, stil, schrift, breite):
    """Überschrift auf so viele Zeilen verteilt, dass sie den Schild füllt."""
    worte = titel.split()
    gross = 0.135 * breite * schrift["ft"]
    unten = [(unter, schrift["fam_unter"], "Italic", 0.085 * breite * schrift["fu"])] if unter else []
    if not worte:
        return [unten] if unten else []
    aus = []
    for n in range(1, min(4, len(worte)) + 1):
        # gleichmäßig aufteilen: die längste Zeile so kurz wie möglich
        beste = None
        for schnitt in _schnitte(len(worte), n):
            zeilen = [" ".join(worte[a:b]) for a, b in zip((0,) + schnitt, schnitt + (len(worte),))]
            lang = max(len(q) for q in zeilen)
            if beste is None or lang < beste[0]:
                beste = (lang, zeilen)
        aus.append([(q, stil.schrift_banner, "Bold Italic", gross) for q in beste[1]] + unten)
    return aus


def _schnitte(worte, teile, von=1):
    if teile == 1:
        return [()]
    return [(j,) + rest for j in range(von, worte - teile + 2) for rest in _schnitte(worte, teile - 1, j + 1)]


def bannertext(ctx, text, banner, stil, schrift, farbe):
    cx, cy, w, h = banner
    form = stil.banner_form
    _seiten, y0, y1 = _MASSE[form][:3]
    if form == "rahmen":
        y0, y1 = 0.22, 0.76
    beste = None
    for zeilen in _bannerzeilen(text, stil.banner_text or "", stil.banner_unter or "", stil, schrift, w):
        fertig = satz(text, zeilen, form, w, h, y0, y1,
                      w * (0.17 if form in SCHLICHT else 0.20 if form in ("zierraute", "turnier") else 0.11))
        if fertig:
            note = min(lay.h for lay, _x, _y in fertig) + 0.4 * fertig[0][0].h
            if beste is None or note > beste[0] * 1.12:         # im Zweifel weniger Zeilen
                beste = (note, fertig)
    ctx.set_source_rgb(*farbe)
    for lay, x, y in (beste[1] if beste else ()):
        lay.zeige(cx - w / 2 + x, cy - h / 2 + y)


def banner(ctx, text, lage, stil, schrift):
    """Das Familienbanner als Zierschild aus Pergament mit goldenem Rand."""
    if eichenbaum_japan.ist(stil.banner_form):
        eichenbaum_japan.banner(ctx, text, lage, stil, schrift)
        return
    cx, cy, w, h = lage
    form, rnd = stil.banner_form, random.Random(43)
    vorn, tinte = eichenbaum_banner.VORN, eichenbaum_banner.TINTE
    # in Schwarz-Weiß bleibt der Rand hell, sonst würde er ganz schwarz
    gold = (0.97, 0.90, 0.76) if getattr(stil, "art", "") == "schwarzweiss" else (0.82, 0.62, 0.32)
    ctx.save()
    ctx.translate(cx - w / 2, cy - h / 2)

    def feld(welcher, farben, menge):
        pfad(ctx, 0, 0, w, h, welcher)
        g = cairo.RadialGradient(w * 0.42, h * 0.38, w * 0.05, w * 0.5, h * 0.5, max(w, h) * 0.66)
        g.add_color_stop_rgb(0, *farben[0])
        g.add_color_stop_rgb(0.62, *K._mischen(farben[0], farben[1], 0.20))
        g.add_color_stop_rgb(1, *farben[1])
        ctx.set_source(g)
        ctx.fill()
        ctx.save()
        pfad(ctx, 0, 0, w, h, welcher)
        ctx.clip()
        eichenbaum_banner._lasur(ctx, rnd, 0, 0, w, h, farben[1], menge, w * 0.20)
        # am Rand sammelt sich die Farbe
        for dick, alpha in ((0.085, 0.10), (0.045, 0.14), (0.018, 0.24)):
            pfad(ctx, 0, 0, w, h, welcher)
            ctx.set_source_rgba(*K._mischen(farben[1], tinte, 0.4), alpha)
            ctx.set_line_width(w * dick)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke()
        # Schattenstriche der Feder an der rechten Seite
        if welcher != form or form != "rahmen":
            for j in range(26):
                r = 0.30 + 0.60 * j / 26
                re = _raender(form)[int(r * 100)][1] * w
                lang = w * (0.035 + 0.05 * abs(math.sin(j * 1.7)))
                K._pinsel(ctx, [(re - w * 0.012, h * r - w * 0.01), (re - lang * 0.5, h * r + lang * 0.20),
                                (re - lang, h * r + lang * 0.5)], [w * 0.0015, w * 0.0035, w * 0.0010])
                ctx.set_source_rgba(*tinte, 0.42)
                ctx.fill()
        ctx.restore()

    def rand(welcher, dick, farbe):
        pts = [(x * w, y * h) for x, y in punkte(welcher)]
        K._randlinie(ctx, pts + pts[:2], rnd, dick, farbe)

    if form == "rahmen":
        feld(form, (K._mischen(gold, (1, 1, 1), 0.35), gold), 30)
        rand(form, w * 0.0085, tinte)
        feld("innen", vorn, 26)
        rand("innen", w * 0.0075, tinte)
    else:
        feld(form, vorn, 40)
        # goldener Streifen innen am Rand
        ctx.save()
        pfad(ctx, 0, 0, w, h, form)
        ctx.clip()
        if form in SCHLICHT:
            for dick, farbe in ((0.082, tinte), (0.074, gold), (0.012, tinte)):
                pfad(ctx, 0, 0, w, h, form)
                ctx.set_line_join(cairo.LINE_JOIN_MITER)
                ctx.set_source_rgb(*farbe)
                ctx.set_line_width(w * dick)
                ctx.stroke()
        ctx.restore()
        rand(form, w * 0.0085, tinte)
    zierrat(ctx, form, w, h, gold, tinte, rnd)
    ctx.restore()
    bannertext(ctx, text, lage, stil, schrift, (0.30, 0.12, 0.05))


import eichenbaum_banner  # noqa: E402
import eichenbaum_japan  # noqa: E402
