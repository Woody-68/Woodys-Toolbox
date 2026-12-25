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
# Eichen-Stammbaum – Bambus (cairo)
#

"""Eichen-Stammbaum: die Baumart „Bambus“.

Der Stamm ist ein mit Seil gebundenes Bündel aus Bambusrohren, die Äste sind
einzelne Rohre: gerade von Knoten zu Knoten, an den Gabelungen verschnürt.
Personen und Anordnung sind dieselben wie bei der Eiche."""

import math
import random

import cairo

import eichenbaum_kunst as K
import eichenbaum_zeichnen as Z

# Rohrfarben (Mittelton): Gold, Honig, grünlich, hell
ROHR = ((0.83, 0.68, 0.38), (0.77, 0.58, 0.29), (0.68, 0.67, 0.35), (0.88, 0.76, 0.48))
# Licht quer über das Rohr: (Stelle, Helligkeit)
LICHT = ((0.0, 0.42), (0.10, 0.66), (0.24, 0.96), (0.36, 1.20), (0.46, 1.10),
         (0.62, 0.92), (0.78, 0.70), (0.90, 0.52), (1.0, 0.36))
SEIL = (0.71, 0.55, 0.35)
GRUEN = (((0.22, 0.38, 0.16), (0.33, 0.50, 0.20)), ((0.34, 0.53, 0.20), (0.47, 0.66, 0.27)),
         ((0.47, 0.65, 0.25), (0.63, 0.78, 0.36)))
HERBST = (((0.50, 0.40, 0.15), (0.62, 0.50, 0.20)), ((0.70, 0.56, 0.20), (0.82, 0.68, 0.28)),
          ((0.83, 0.70, 0.30), (0.92, 0.82, 0.45)))
VARIANTEN = 6
_BUESCHEL = {}


def _ton(f, h):
    """Farbe heller (h > 1, Richtung warmes Weiß) oder dunkler."""
    if h > 1:
        return K._mischen(f, (1.0, 0.97, 0.84), min(1.0, (h - 1) * 1.9))
    return tuple(c * (0.18 + 0.82 * h) for c in f)


def _licht(u):
    for (a, ha), (b, hb) in zip(LICHT, LICHT[1:]):
        if u <= b:
            return ha + (hb - ha) * (u - a) / (b - a)
    return LICHT[-1][1]


def _auf_weg(pts, werte):
    """Funktion: Weglänge -> (x, y, Wert) und die Gesamtlänge."""
    weg = [0.0]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        weg.append(weg[-1] + math.hypot(bx - ax, by - ay))

    def bei(d):
        d = max(0.0, min(weg[-1], d))
        for j in range(1, len(weg)):
            if d <= weg[j]:
                t = (d - weg[j - 1]) / max(1e-6, weg[j] - weg[j - 1])
                (ax, ay), (bx, by) = pts[j - 1], pts[j]
                return ax + (bx - ax) * t, ay + (by - ay) * t, werte[j - 1] + (werte[j] - werte[j - 1]) * t
        return pts[-1][0], pts[-1][1], werte[-1]
    return bei, weg[-1]


def _rohr_planen(pts, dicken, rnd, lang=(3.4, 5.2)):
    """Knoten setzen; dazwischen verläuft das Rohr gerade."""
    bei, gesamt = _auf_weg(pts, dicken)
    knoten, d = [bei(0)], 0.0
    while d < gesamt:
        w = max(4.0, bei(d)[2])
        schritt = max(20.0, min(92.0, w * rnd.uniform(*lang)))
        d = gesamt if gesamt - d < schritt * 1.4 else d + schritt
        knoten.append(bei(d))
    return knoten


def _rohr(ctx, knoten, farbe, saat, s, offen=False):
    """Ein Bambusrohr: runde Schattierung, wulstige Knoten, feine Fasern."""
    rnd = random.Random(saat)
    for nr, ((ax, ay, wa), (bx, by, wb)) in enumerate(zip(knoten, knoten[1:])):
        w = max(wa, wb)
        ton = _ton(farbe, rnd.uniform(0.92, 1.03))
        fleck = [(rnd.uniform(0.12, 0.8), rnd.uniform(0, 0.6), rnd.uniform(0.15, 0.4)) for _ in range(5)]
        if (max(ax, bx) + w < s[0] or min(ax, bx) - w > s[2]
                or max(ay, by) + w < s[1] or min(ay, by) - w > s[3]):
            continue
        l = math.hypot(bx - ax, by - ay)
        if l < 0.5:
            continue
        ctx.save()
        ctx.translate(ax, ay)
        ctx.rotate(math.atan2(by - ay, bx - ax))
        # Licht kommt von links oben: bei waagrechten Rohren liegt es oben
        if bx < ax - 0.3 * abs(by - ay):
            ctx.scale(1, -1)
        elif abs(by - ay) > abs(bx - ax) and by > ay:
            ctx.scale(1, -1)
        a, b = wa / 2, wb / 2
        k = min(l * 0.16, w * 0.34)          # so weit reicht die Wulst
        u = 1.13                             # Wulst am Knoten

        def form(rand):
            ctx.move_to(-0.4, -a * u - rand)
            ctx.curve_to(k * 0.4, -a * u - rand, k * 0.6, -a - rand, k * 1.3, -a - rand)
            ctx.line_to(l - k * 1.3, -b - rand)
            ctx.curve_to(l - k * 0.6, -b - rand, l - k * 0.4, -b * u - rand, l + 0.4, -b * u - rand)
            ctx.curve_to(l + b * 0.22, -b * 0.5, l + b * 0.22, b * 0.5, l + 0.4, b * u + rand)
            ctx.curve_to(l - k * 0.4, b * u + rand, l - k * 0.6, b + rand, l - k * 1.3, b + rand)
            ctx.line_to(k * 1.3, a + rand)
            ctx.curve_to(k * 0.6, a + rand, k * 0.4, a * u + rand, -0.4, a * u + rand)
            ctx.close_path()
        form(min(1.0, 0.35 + w * 0.03))
        ctx.set_source_rgb(*_ton(farbe, 0.16))
        ctx.fill()
        form(0)
        m = max(a, b) * u
        g = cairo.LinearGradient(0, -m, 0, m)
        for q in range(17):
            g.add_color_stop_rgb(q / 16.0, *_ton(ton, _licht(q / 16.0)))
        ctx.set_source(g)
        ctx.fill_preserve()
        ctx.save()
        ctx.clip()
        # vor und nach dem Knoten etwas dunkler, dazwischen heller Reif
        g = cairo.LinearGradient(0, 0, l, 0)
        g.add_color_stop_rgba(0.0, 0.30, 0.19, 0.07, 0.42)
        g.add_color_stop_rgba(min(0.3, k / l), 1.0, 0.95, 0.78, 0.20)
        g.add_color_stop_rgba(min(0.45, 3 * k / l), 1.0, 0.95, 0.78, 0.0)
        g.add_color_stop_rgba(max(0.6, 1 - 2.2 * k / l), 0.36, 0.24, 0.09, 0.0)
        g.add_color_stop_rgba(1.0, 0.30, 0.19, 0.07, 0.40)
        ctx.set_source(g)
        ctx.rectangle(-2, -m, l + 4 + b, 2 * m)
        ctx.fill()
        if w > 9:
            for q, von, wie in fleck:        # Fasern
                y = -m + 2 * m * q
                ctx.move_to(l * von, y)
                ctx.line_to(l * min(1, von + wie), y + 0.2)
                ctx.set_source_rgba(0.34, 0.22, 0.08, 0.22)
                ctx.set_line_width(min(1.0, w * 0.022))
                ctx.stroke()
        ctx.restore()
        # Ring am Ende
        if nr < len(knoten) - 2 or not offen:
            ctx.move_to(l + 0.4, -b * u)
            ctx.curve_to(l + b * 0.22, -b * 0.5, l + b * 0.22, b * 0.5, l + 0.4, b * u)
            ctx.set_source_rgba(0.25, 0.15, 0.05, 0.85)
            ctx.set_line_width(max(0.7, min(2.4, w * 0.06)))
            ctx.stroke()
        ctx.restore()


def _oeffnung(ctx, x, y, w):
    """Schräg geschnittenes, hohles Rohrende von oben."""
    for r, f in ((1.0, _ton(ROHR[3], 1.05)), (0.66, (0.26, 0.17, 0.08))):
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(w / 2 * r, w * 0.2 * r)
        ctx.arc(0, 0, 1, 0, 6.3)
        ctx.restore()
        ctx.set_source_rgb(*f)
        ctx.fill_preserve()
        ctx.set_source_rgb(0.24, 0.15, 0.06)
        ctx.set_line_width(0.7)
        ctx.stroke()


def _seil(ctx, x, y, breite, winkel, lagen, dick):
    """Seilwicklung quer über ein Rohr oder das Bündel."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(winkel)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    b = breite / 2
    for j in range(lagen):
        yy = (j - (lagen - 1) / 2.0) * dick * 0.92
        for d, f in ((dick * 1.12, (0.24, 0.15, 0.07)), (dick * 0.86, SEIL)):
            ctx.move_to(-b, yy - dick * 0.3)
            ctx.curve_to(-b * 0.5, yy + dick * 0.5, b * 0.5, yy + dick * 0.5, b, yy - dick * 0.3)
            ctx.set_source_rgb(*f)
            ctx.set_line_width(d)
            ctx.stroke()
        n = max(3, int(breite / (dick * 0.8)))
        for i in range(n):                   # gedrehte Fasern
            t = (i + 0.5) / n
            px = -b + breite * t
            py = yy - dick * 0.3 + dick * 0.6 * 4 * t * (1 - t)
            ctx.move_to(px - dick * 0.26, py + dick * 0.30)
            ctx.line_to(px + dick * 0.26, py - dick * 0.30)
        ctx.set_source_rgba(0.35, 0.23, 0.11, 0.75)
        ctx.set_line_width(dick * 0.13)
        ctx.stroke()
    ctx.restore()


def _halm_blatt(c, l, breit, dunkel, hell):
    """Schmales Bambusblatt: spitz, leicht gebogen, helle Mittelrippe."""
    c.move_to(0, 0)
    c.curve_to(l * 0.10, -breit, l * 0.55, -breit * 0.95, l, l * 0.07)
    c.curve_to(l * 0.55, breit * 0.95, l * 0.14, breit, 0, 0)
    g = cairo.LinearGradient(0, -breit, 0, breit)
    g.add_color_stop_rgb(0, *hell)
    g.add_color_stop_rgb(0.5, *K._mischen(hell, dunkel, 0.45))
    g.add_color_stop_rgb(1, *dunkel)
    c.set_source(g)
    c.fill_preserve()
    c.set_source_rgba(*[q * 0.5 for q in dunkel], 0.55)
    c.set_line_width(0.012)
    c.stroke()
    c.move_to(l * 0.03, 0)
    c.curve_to(l * 0.3, -breit * 0.1, l * 0.6, 0, l * 0.95, l * 0.06)
    c.set_source_rgba(*K._mischen(hell, (1, 1, 0.8), 0.5), 0.6)
    c.set_line_width(0.010)
    c.stroke()


def _bueschel(nr, ton, herbst, pixel):
    """Vorbereitetes Bildchen: ein Fächer hängender Blätter (Halbmesser 1)."""
    k = (nr, ton, herbst, pixel)
    s = _BUESCHEL.get(k)
    if s is None:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, pixel, pixel)
        c = cairo.Context(s)
        c.scale(pixel / 2.0, pixel / 2.0)
        c.translate(1, 1)
        rnd = random.Random(nr * 31 + 5)
        winkel = ([0.35, 1.0, 1.55], [2.8, 2.2, 1.6], [0.6, 2.5, 1.3], [0.3, 0.75, 2.3],
                  [2.85, 2.3, 0.9], [0.9, 1.75])[nr % 6]
        for w in winkel:
            dunkel, hell = (HERBST if herbst else GRUEN)[max(0, min(2, ton + rnd.choice((-1, 0, 0, 1))))]
            c.save()
            c.rotate(w + rnd.uniform(-0.22, 0.22))
            if math.cos(w) < 0:
                c.scale(1, -1)
            _halm_blatt(c, rnd.uniform(0.66, 0.97), rnd.uniform(0.060, 0.085), dunkel, hell)
            c.restore()
        s.flush()
        _BUESCHEL[k] = s
    return s


def _setze(ctx, x, y, r, dreh, nr, ton, herbst, pixel):
    s = _bueschel(nr, ton, herbst, pixel)
    f = 2.0 * r / pixel
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(dreh)
    ctx.scale(f, f)
    ctx.set_source_surface(s, -pixel / 2.0, -pixel / 2.0)
    ctx.paint()
    ctx.restore()


def _planen(plan, bg):
    """Alle Rohre einmal festlegen; hängt nie vom Ausschnitt ab. Rund um
    die Verbindungsrohre bleibt Luft, damit man sieht, wer zu wem gehört."""
    fertig = getattr(plan, "_bambus", None)
    if fertig is not None and fertig[0] == bg:
        return fertig[1:]
    rnd = random.Random(41)
    aeste, triebe, bunde = [], [], []
    for i, a in enumerate(plan.aeste):
        if len(a["punkte"]) < 2:
            continue
        br = [b if b < 12 else 12 + (b - 12) * 0.38 for b in Z._breiten(a)]
        if a.get("zweig"):
            triebe.append((a["punkte"], [q * 0.6 for q in br]))
            continue
        br = [max(9.5, q * 1.12) for q in br]    # auch dünne Rohre gut sichtbar
        aeste.append((_rohr_planen(a["punkte"], br, rnd), ROHR[rnd.choice((0, 0, 1, 2, 3))], i))
        if not a.get("haupt"):
            (x0, y0), (x1, y1) = a["punkte"][0], a["punkte"][min(2, len(a["punkte"]) - 1)]
            if abs(x0 - plan.stamm_mitte(y0)) > plan.stammbreite(y0) / 2:
                bunde.append((x0, y0, br[0], math.atan2(y1 - y0, x1 - x0) + math.pi / 2))
    # der Stamm: ein Bündel, die mittleren Rohre vorn
    unten, oben = plan.y_boden + 34, plan.y_spitze - 6
    n = max(3, min(8, int(round(plan.w_unten / 40.0))))
    stamm = []
    for i in sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2.0) + 0.1 * (i % 2)):
        u = (i + 0.5) / n - 0.5
        ende = oben - rnd.uniform(0, 26)
        pts, dick, y = [], [], unten
        while True:
            yy = max(ende, y)
            b = min(plan.stammbreite(yy), plan.w_unten * 1.02)
            pts.append((plan.stamm_mitte(yy) + b * u * 0.92, yy))
            dick.append(max(7.0, b / n * 1.26))
            if y <= ende:
                break
            y -= 40
        stamm.append((_rohr_planen(pts, dick, rnd, (2.4, 4.0)), ROHR[(i * 3 + 1) % 4], 1000 + i))
    seile, y = [], plan.y_boden - 26
    while y > plan.y_spitze + 30:
        seile.append((plan.stamm_mitte(y), y, min(plan.stammbreite(y), plan.w_unten * 1.02) * 1.03))
        y -= rnd.uniform(300, 420)
    tafel_in, frei = K.sichtfeld(plan, [a[0] for a in aeste])
    # Triebe, die ein Verbindungsrohr kreuzen, fallen weg (der Ansatz darf es berühren)
    triebe = [t for t in triebe if all(frei(x, y, 3.0) for x, y in t[0][len(t[0]) // 3:])
              and abs(t[0][-1][0] - plan.stamm_mitte(t[0][-1][1])) > plan.stammbreite(t[0][-1][1]) / 2]
    nahe = {}
    for nr, (pts, _br) in enumerate(triebe):
        for x, y in pts:
            nahe.setdefault((int(x // 24), int(y // 24)), []).append((x, y, nr))
    blaetter, belaubt = [], set()
    for i, (x, y, l, _w, _nr, _licht) in enumerate(plan.blaetter):
        # Zufall immer gleich verbrauchen, auch wenn das Blatt wegfällt
        l, dreh, nr = l * rnd.uniform(1.3, 2.1), rnd.uniform(-0.35, 0.35), rnd.randrange(VARIANTEN)
        ton, hinten = rnd.choice((0, 1, 1, 2)), rnd.random() < 0.35
        if i % 7 in (1, 4):
            continue
        g = l * bg
        if not frei(x, y + g * 0.42, g * 0.52):  # die Blätter hängen nach unten
            continue
        halt = [q[2] for gx in (-1, 0, 1) for gy in (-1, 0, 1)
                for q in nahe.get((int(x // 24) + gx, int(y // 24) + gy), ())
                if math.hypot(q[0] - x, q[1] - y) < 16]
        if not halt and not tafel_in(x - 4, y - 4, x + 4, y + 4):
            continue                         # nichts schwebt frei in der Luft
        belaubt.update(halt)
        blaetter.append((x, y, l, dreh, nr, ton, hinten))
    triebe = [t for nr, t in enumerate(triebe) if nr in belaubt]
    plan._bambus = (bg, aeste, triebe, bunde, stamm, seile, blaetter)
    return plan._bambus[1:]


def _hain(ctx, plan, stil, herbst):
    """Bambushain im Morgendunst."""
    x0, y0, x1, y1 = plan.bbox
    b, h = x1 - x0, y1 - y0
    if stil.hintergrund == "weiss":
        ctx.set_source_rgb(1, 1, 1)
        ctx.rectangle(x0, y0, b, h)
        ctx.fill()
        return
    g = cairo.LinearGradient(0, y0, 0, y1)
    for t, f in ((0.0, (0.93, 0.95, 0.86)), (0.45, (0.97, 0.965, 0.89)), (0.8, (0.90, 0.92, 0.79)),
                 (1.0, (0.78, 0.82, 0.62))):
        g.add_color_stop_rgb(t, *f)
    ctx.set_source(g)
    ctx.rectangle(x0, y0, b, h)
    ctx.fill()
    rnd = random.Random(stil.zufall + 31)
    gr = min(b, h)
    fern = (0.74, 0.62, 0.36) if herbst else (0.52, 0.66, 0.42)
    for tiefe in range(3):                   # ferne Rohre, nach vorn deutlicher
        for _ in range(int(5 + b / (260 - 40 * tiefe))):
            x, w = rnd.uniform(x0, x1), rnd.uniform(5, 9) * (1 + tiefe * 0.8)
            neig = rnd.uniform(-0.05, 0.05)
            f = K._mischen((0.93, 0.94, 0.85), fern, 0.22 + 0.13 * tiefe)
            y, ende = plan.y_boden + 10, y0 + h * rnd.uniform(-0.1, 0.35)
            ctx.set_source_rgb(*f)
            while y > ende:
                l = w * rnd.uniform(8, 12)
                xa, xb = x + (plan.y_boden - y) * neig, x + (plan.y_boden - y + l) * neig
                ctx.move_to(xa - w / 2, y - 1.6)
                ctx.line_to(xa + w / 2, y - 1.6)
                ctx.line_to(xb + w / 2, y - l)
                ctx.line_to(xb - w / 2, y - l)
                ctx.close_path()
                ctx.fill()
                if rnd.random() < 0.45:
                    for _k in range(4):
                        ctx.save()
                        ctx.translate(xb, y - l)
                        ctx.rotate(rnd.choice((rnd.uniform(-0.2, 1.0), rnd.uniform(2.1, 3.3))))
                        c = w * rnd.uniform(3.5, 7)
                        ctx.move_to(0, 0)
                        ctx.curve_to(c * 0.2, -c * 0.1, c * 0.6, -c * 0.08, c, 0)
                        ctx.curve_to(c * 0.6, c * 0.08, c * 0.2, c * 0.1, 0, 0)
                        ctx.fill()
                        ctx.restore()
                y -= l
        for _ in range(12):                  # Dunst zwischen den Reihen
            Z._weich(ctx, rnd.uniform(x0, x1), y0 + h * rnd.uniform(0.2, 1.0), gr * rnd.uniform(0.2, 0.4),
                     0.4, 0, (0.98, 0.98, 0.93), 0.30)
    # Boden
    yb = plan.y_boden - 12
    g = cairo.LinearGradient(0, yb - 40, 0, y1)
    f = (0.72, 0.64, 0.36) if herbst else (0.58, 0.68, 0.36)
    g.add_color_stop_rgba(0, *f, 0)
    g.add_color_stop_rgba(0.35, *f, 0.75)
    g.add_color_stop_rgba(1, *_ton(f, 0.80), 1)
    ctx.set_source(g)
    ctx.rectangle(x0, yb - 40, b, y1 - yb + 40)
    ctx.fill()
    s = ctx.clip_extents()
    for _ in range(int(min(1600, b / 3))):   # gefallene Blätter
        x, y = rnd.uniform(x0, x1), yb + 22 + (y1 - yb - 22) * rnd.random()
        w, l, t = rnd.uniform(-0.5, 0.5), rnd.uniform(6, 14), rnd.random()
        if not K._im_bild(s, x, y, 16):
            continue
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(w)
        ctx.move_to(0, 0)
        ctx.curve_to(l * 0.3, -l * 0.1, l * 0.7, -l * 0.07, l, 0)
        ctx.curve_to(l * 0.7, l * 0.07, l * 0.3, l * 0.1, 0, 0)
        ctx.restore()
        ctx.set_source_rgba(*K._mischen((0.86, 0.76, 0.44), (0.42, 0.50, 0.22), t), 0.7)
        ctx.fill()


def _stein(ctx, x, y, b, h, saat):
    rnd = random.Random(saat)
    pts = [(x + math.cos(w) * b / 2 * rnd.uniform(0.88, 1.08), y + math.sin(w) * h / 2 * rnd.uniform(0.88, 1.08))
           for w in [j * math.pi / 5 for j in range(10)]]
    n = len(pts)
    m = [((pts[j][0] + pts[(j + 1) % n][0]) / 2, (pts[j][1] + pts[(j + 1) % n][1]) / 2) for j in range(n)]
    ctx.move_to(*m[-1])
    for j in range(n):
        q, a, e = pts[j], m[j - 1], m[j]
        ctx.curve_to(a[0] + (q[0] - a[0]) * 0.67, a[1] + (q[1] - a[1]) * 0.67,
                     e[0] + (q[0] - e[0]) * 0.67, e[1] + (q[1] - e[1]) * 0.67, *e)
    ctx.close_path()
    g = cairo.RadialGradient(x - b * 0.18, y - h * 0.32, 1, x, y, b * 0.62)
    g.add_color_stop_rgb(0, 0.80, 0.79, 0.74)
    g.add_color_stop_rgb(0.55, 0.58, 0.57, 0.53)
    g.add_color_stop_rgb(1, 0.33, 0.33, 0.31)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgb(0.22, 0.21, 0.18)
    ctx.set_line_width(1.0)
    ctx.stroke()


def _fuss(ctx, plan, stil, herbst, s, hinten):
    """Steine, junge Sprosse und Gras rund um das Bündel."""
    x, yb, b = plan.stamm_mitte(plan.y_boden), plan.y_boden + 26, plan.w_unten
    if not K._im_bild(s, x, yb, b * 1.6 + 120):
        return
    rnd = random.Random(19 if hinten else 23)
    if hinten:
        Z._weich(ctx, x, yb + 8, b * 1.15, 0.13, 0, (0.20, 0.22, 0.10), 0.55)
        for dx, h, w in ((-0.86, 120, 15), (-0.70, 74, 12), (0.76, 96, 13), (0.93, 150, 15)):
            xx = x + b * dx
            pts = [(xx + dx * 5 * t, yb + 4 - h * t) for t in (0, 0.5, 1)]
            _rohr(ctx, _rohr_planen(pts, [w, w * 0.85, w * 0.6], rnd, (2.0, 3.0)), (0.56, 0.66, 0.31),
                  int(h), s)
            for j in range(3 if stil.laub else 0):
                _setze(ctx, xx + dx * 5, yb + 4 - h * (1 - 0.22 * j), 30, 0, j, 1 + j % 2, herbst, 150)
        return
    for dx, dy, bb, hh in ((-0.60, 6, 0.30, 0.17), (0.57, 7, 0.34, 0.19), (-0.36, 14, 0.24, 0.12),
                           (0.27, 16, 0.22, 0.11), (-0.06, 17, 0.26, 0.10)):
        _stein(ctx, x + b * dx, yb + dy, b * bb, b * hh, int(dx * 100) + 300)
    if stil.gras <= 0:
        return
    for _ in range(int(150 * min(2.0, stil.gras))):
        px = x + rnd.gauss(0, b * 0.52)
        py, l = yb + rnd.uniform(12, 30), rnd.uniform(10, 30)
        n, t = rnd.uniform(-9, 9), rnd.random()
        ctx.move_to(px - 0.9, py)
        ctx.curve_to(px - 0.6, py - l * 0.5, px + n * 0.4, py - l * 0.8, px + n, py - l)
        ctx.curve_to(px + n * 0.5, py - l * 0.7, px + 1.2, py - l * 0.4, px + 1.1, py)
        ctx.close_path()
        ctx.set_source_rgb(*K._mischen((0.27, 0.42, 0.15), (0.60, 0.72, 0.32), t))
        ctx.fill()


def zeichne(ctx, plan, stil):
    """Hain, Rohre, Seile und Blätter; Schilde und Banner kommen danach."""
    herbst = stil.jahreszeit == "herbst"
    s = ctx.clip_extents()
    bg = max(0.4, min(2.2, float(getattr(stil, "blatt_groesse", 1.0) or 1.0)))
    aeste, triebe, bunde, stamm, seile, blaetter = _planen(plan, bg)
    m = math.hypot(*ctx.user_to_device_distance(1.0, 0.0)) * 80 * bg
    pixel = 32 if m < 32 else (72 if m < 80 else (150 if m < 170 else 300))
    if stil.hintergrund != "keiner":
        _hain(ctx, plan, stil, herbst)

    def laub(hinten):
        for x, y, l, dreh, nr, ton, h in blaetter:
            if h == hinten and K._im_bild(s, x, y, l * bg + 4):
                _setze(ctx, x, y, l * bg, dreh, nr, max(0, ton - 1) if h else ton, herbst, pixel)
    laub(True)
    _fuss(ctx, plan, stil, herbst, s, True)
    for pts, br in triebe:
        if any(K._im_bild(s, x, y, 40) for x, y in pts):
            for extra, f in ((0.8, (0.20, 0.30, 0.12)), (0.0, (0.42, 0.56, 0.24))):
                K._pinsel(ctx, pts, [max(1.0, q) + extra for q in br])
                ctx.set_source_rgb(*f)
                ctx.fill()
    laub(False)                              # die Rohre liegen immer vor dem Laub
    for knoten, farbe, saat in aeste:
        _rohr(ctx, knoten, farbe, saat, s)
    for x, y, b, winkel in bunde:
        if K._im_bild(s, x, y, 40):
            d = max(1.6, min(4.0, b * 0.24))
            _seil(ctx, x, y, b * 1.5 + 3, winkel + 0.55, 3, d)
            _seil(ctx, x, y, b * 1.5 + 3, winkel - 0.55, 3, d)
    for knoten, farbe, saat in stamm:
        _rohr(ctx, knoten, farbe, saat, s, True)
        _oeffnung(ctx, *knoten[-1])
    for x, y, b in seile:
        if K._im_bild(s, x, y, b):
            _seil(ctx, x, y, b, 0.03, 6, max(4.0, min(8.5, b * 0.032)))
    _fuss(ctx, plan, stil, herbst, s, False)


def zweig(ctx, x, y, sg, gr, herbst):
    """Bambuszweig am Banner."""
    pts = [(x + sg * gr * 1.5 * t, y - gr * 0.5 * math.sin(t * 2.2)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
    K._pinsel(ctx, pts, [gr * 0.10, gr * 0.09, gr * 0.07, gr * 0.05, 0.8])
    ctx.set_source_rgb(0.55, 0.55, 0.26)
    ctx.fill()
    for j, r in ((1, 0.62), (2, 0.78), (3, 0.72), (4, 0.55)):
        _setze(ctx, *pts[j], gr * r, -0.5 * sg if j < 3 else -0.2 * sg, j, 1 + j % 2, herbst, 150)
