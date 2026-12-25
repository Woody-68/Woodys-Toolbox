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
# Eichen-Stammbaum – Japanische Kirsche in voller Blüte (cairo)
#

"""Eichen-Stammbaum: die Baumart „Japanische Kirsche“ (Sakura).

Die Anordnung kommt von der Eiche, der Baum nicht: ein aus mehreren Strängen
gewundener Stamm mit dunkler, seidiger Rinde und Querstreifen, geschwungene
Äste und dichte Wolken aus Blüten. Verbindungsäste, Stamm und Schilder bleiben
frei. Dahinter liegt der Fuji im Dunst. Die Regler für Laub, Blattgröße und
Jahreszeit wirken auch hier."""

import math
import random

import cairo

import eichenbaum_kunst as K
import eichenbaum_zeichnen as Z

# je Tonstufe: Blütenblatt außen, innen; von hinten (Schatten) nach vorn
ROSA = (((0.76, 0.47, 0.58), (0.60, 0.29, 0.42)),
        ((0.91, 0.65, 0.74), (0.80, 0.43, 0.56)),
        ((0.97, 0.80, 0.86), (0.89, 0.55, 0.67)),
        ((1.0, 0.92, 0.945), (0.95, 0.68, 0.77)))
HERBST = (((0.55, 0.24, 0.13), (0.38, 0.14, 0.09)),
          ((0.76, 0.33, 0.14), (0.58, 0.20, 0.10)),
          ((0.90, 0.50, 0.18), (0.74, 0.30, 0.12)),
          ((0.97, 0.70, 0.30), (0.86, 0.45, 0.16)))
VARIANTEN = 7
_BUESCHEL = {}


def _bluete(c, x, y, r, dreh, quer, aussen, innen, rnd):
    """Eine Blüte mit fünf gekerbten Blättern, leicht zur Seite gekippt."""
    c.save()
    c.translate(x, y)
    c.rotate(dreh)
    c.scale(r, r * quer)
    for j in range(5):
        c.save()
        c.rotate(j * 2 * math.pi / 5 + rnd.uniform(-0.12, 0.12))
        c.move_to(0, 0)
        c.curve_to(0.20, -0.18, 0.62, -0.55, 0.36, -0.95)
        c.curve_to(0.24, -1.08, 0.08, -0.98, 0.0, -0.86)
        c.curve_to(-0.08, -0.98, -0.24, -1.08, -0.36, -0.95)
        c.curve_to(-0.62, -0.55, -0.20, -0.18, 0, 0)
        g = cairo.RadialGradient(0, 0, 0.05, 0, -0.3, 0.95)
        hell = rnd.uniform(-0.05, 0.05)
        g.add_color_stop_rgb(0.0, *innen)
        g.add_color_stop_rgb(0.38, *[min(1, max(0, (a + i) / 2 + hell)) for a, i in zip(aussen, innen)])
        g.add_color_stop_rgb(1.0, *[min(1, max(0, a + hell)) for a in aussen])
        c.set_source(g)
        c.fill_preserve()
        c.set_source_rgba(*innen, 0.35)
        c.set_line_width(0.045)
        c.stroke()
        c.restore()
    for j in range(7):
        w = j * 0.9 + rnd.random()
        q = rnd.uniform(0.18, 0.34)
        c.arc(math.cos(w) * q, math.sin(w) * q, 0.05, 0, 6.3)
        c.set_source_rgb(0.97, 0.86, 0.55)
        c.fill()
    c.restore()


def _blaettchen(c, x, y, r, dreh, aussen, innen):
    """Schmales Kirschblatt im Herbst."""
    c.save()
    c.translate(x, y)
    c.rotate(dreh)
    c.scale(r * 1.25, r * 1.25)
    c.move_to(0, 0.6)
    c.curve_to(0.42, 0.2, 0.36, -0.5, 0, -1.0)
    c.curve_to(-0.36, -0.5, -0.42, 0.2, 0, 0.6)
    g = cairo.LinearGradient(-0.4, 0, 0.4, 0)
    g.add_color_stop_rgb(0, *aussen)
    g.add_color_stop_rgb(1, *K._mischen(aussen, innen, 0.6))
    c.set_source(g)
    c.fill()
    c.move_to(0, 0.7)
    c.line_to(0, -0.85)
    c.set_source_rgba(*innen, 0.7)
    c.set_line_width(0.05)
    c.stroke()
    c.restore()


def _bueschel(nr, ton, herbst, pixel):
    """Vorbereitetes Bildchen eines Blütenbüschels (Halbmesser 1)."""
    k = (nr, ton, herbst, pixel)
    s = _BUESCHEL.get(k)
    if s is None:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, pixel, pixel)
        c = cairo.Context(s)
        c.scale(pixel / 2.0, pixel / 2.0)
        c.translate(1, 1)
        rnd = random.Random(nr * 101 + 7)
        satz = HERBST if herbst else ROSA
        for j in range(8 if not herbst else 9):
            w = j * 2.4 + rnd.uniform(-0.4, 0.4)
            q = 0.60 * math.sqrt((8 - j) / 8.0)
            stufe = max(0, min(3, ton + (-1 if j < 3 else 0) + (1 if j == 7 and ton else 0)))
            aussen, innen = satz[stufe]
            if herbst:
                _blaettchen(c, math.cos(w) * q, math.sin(w) * q, rnd.uniform(0.30, 0.40),
                            rnd.uniform(1.8, 4.5), aussen, innen)
            else:
                _bluete(c, math.cos(w) * q, math.sin(w) * q, rnd.uniform(0.33, 0.43),
                        rnd.uniform(0, 6.3), rnd.uniform(0.62, 1.0), aussen, innen, rnd)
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


def _glatt(pts, runden):
    for _ in range(runden):
        pts = [pts[0]] + [((p[0] + 2 * q[0] + r[0]) / 4, (p[1] + 2 * q[1] + r[1]) / 4)
                          for p, q, r in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
    return pts


def _schwung(p):
    """Sanfte Bögen für alle Äste; Gabelungen bleiben dabei verbunden."""
    x, y = p
    return x, y + 8.0 * math.sin(x / 105.0 + y / 260.0) + 5.0 * math.sin(x / 47.0 - y / 190.0)


def _straenge(links, rechts):
    """Der Stamm ist aus Strängen gewunden, wie bei alten Kirschen: ein
    schmaler Kern und drei Stränge, die sich langsam umeinander drehen."""
    n = len(links)
    weg = [0.0]
    for j in range(1, n):
        weg.append(weg[-1] + math.hypot(links[j][0] - links[j - 1][0], links[j][1] - links[j - 1][1]))
    mitte = sum(math.hypot(r[0] - l[0], r[1] - l[1]) for l, r in zip(links, rechts)) / n
    welle = max(420.0, mitte * 5.5)
    aus = []
    for phase, weit, halb in ((0, 0.0, 0.84), (2.2, 0.36, 0.60), (4.6, 0.46, 0.50), (0.3, 0.62, 0.34)):
        li, re = [], []
        for l, r, w in zip(links, rechts, weg):
            q = weit * math.sin(phase + 2 * math.pi * w / welle + 0.5 * math.sin(w / welle * 3.7))
            for t, liste in ((q - halb, li), (q + halb, re)):
                t = 0.5 + 0.5 * max(-1.0, min(1.0, t))
                liste.append((l[0] + (r[0] - l[0]) * t, l[1] + (r[1] - l[1]) * t))
        aus.append(_kanten_teil(li, re, 0.5 + phase))
    return aus


def _planen(plan, stil):
    """Holz und Blüten einmal festlegen; hängt nie vom Ausschnitt ab."""
    fertig = getattr(plan, "_kirsche", None)
    if fertig is not None:
        return fertig
    rnd = random.Random(77)
    holz, reiser = [], []
    for a in plan.aeste:
        zweig = a.get("zweig")
        pts = [_schwung(p) for p in _glatt(a["punkte"], 12 if zweig else 8)]
        if a.get("trieb"):
            reiser.append(pts)
            continue
        br = [max(1.0, w * (0.55 if zweig else 0.88)) for w in Z._glatt(Z._breiten(a), 6)]
        holz.append(_teil(pts, br, rnd.random()))
    # Blütenbüschel sitzen, wo bei der Eiche Blätter säßen; oben in jeder
    # Wolke hell, unten und innen im Schatten
    bueschel = []
    dichte = {}
    for x, y, l, w, _nr, _licht in plan.blaetter:
        k = (int(x // 46), int(y // 46))
        dichte[k] = dichte.get(k, 0) + 1
    for x, y, l, w, _nr, licht in plan.blaetter:
        x, y = _schwung((x + math.cos(w) * l * 0.5, y + math.sin(w) * l * 0.5))
        gx, gy = int(x // 46), int(y // 46)
        darueber = dichte.get((gx, gy - 1), 0)
        darunter = dichte.get((gx, gy + 1), 0)
        hell = 0.25 + 0.55 * licht + 0.20 * (darunter - darueber) / max(3.0, darunter + darueber) + rnd.uniform(-0.12, 0.12)
        ton = 0 if hell < 0.36 else 1 if hell < 0.54 else 2 if hell < 0.74 else 3
        bueschel.append((x, y, l * rnd.uniform(0.40, 0.56), rnd.uniform(0, 6.3), rnd.randrange(VARIANTEN), ton))
    bueschel.sort(key=lambda b: b[5] + 0.9 * ((b[0] * 7.3 + b[1] * 3.1) % 1.0))
    h = len(plan.stamm_poly) // 2
    links = _glatt(plan.stamm_poly[:h], 10)
    rechts = _glatt(list(reversed(plan.stamm_poly[h:])), 10)
    stamm = _straenge(links, rechts)
    wurzeln = []
    for a in plan.wurzeln + getattr(plan, "wurzeln_vorn", []):
        br = [max(1.2, w * 0.72) for w in Z._breiten(a)]
        teil = _teil(_glatt(a["punkte"], 5), br, rnd.random())
        wurzeln.append(tuple(teil) + (a.get("innen", 3),))
    plan._kirsche = (holz, stamm, wurzeln, reiser, bueschel)
    return plan._kirsche


def _teil(pts, br, saat):
    li, re = Z._kanten({"punkte": pts, "breiten": br})
    return _kanten_teil(li, re, saat)


def _kanten_teil(li, re, saat):
    xs, ys = [p[0] for p in li + re], [p[1] for p in li + re]
    return (min(xs) - 4, min(ys) - 4, max(xs) + 4, max(ys) + 4, li, re, saat)


def _streifen(ctx, li, re, a, b):
    """Längsstreifen des Holzes zwischen den Breitenanteilen a und b."""
    def bei(t):
        return [(l[0] + (r[0] - l[0]) * t, l[1] + (r[1] - l[1]) * t) for l, r in zip(li, re)]
    ctx.move_to(*bei(a)[0])
    for p in bei(a)[1:]:
        ctx.line_to(*p)
    for p in reversed(bei(b)):
        ctx.line_to(*p)
    ctx.close_path()


def _umriss(ctx, li, re, extra):
    _streifen(ctx, li, re, 0.0, 1.0)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgb(0.13, 0.065, 0.055)
    ctx.set_line_width(extra)
    ctx.stroke_preserve()
    ctx.fill()


def _holz(ctx, teil, m, stamm=False):
    """Glatte Kirschrinde: rotbraun, seidig glänzend, mit Querstreifen."""
    li, re, saat = teil[4:7]
    n = len(li)
    # Licht von links oben: quer liegende Äste oben hell, Stamm links hell
    mj = n // 2
    qx, qy = re[mj][0] - li[mj][0], re[mj][1] - li[mj][1]
    if qx * 0.6 + qy * 0.8 < 0:
        li, re = re, li
    breite = max(math.hypot(r[0] - l[0], r[1] - l[1]) for l, r in zip(li, re))
    _streifen(ctx, li, re, 0, 1)
    ctx.set_source_rgb(0.305, 0.205, 0.190)
    ctx.fill()
    if breite * m < 2.0:
        return
    ctx.save()
    _streifen(ctx, li, re, 0, 1)
    ctx.clip()
    # Rundung aus vielen dünnen Lagen, damit keine Kanten zu sehen sind
    lagen = 14 if breite * m > 40 else 6
    for k in range(lagen):
        t = (k + 1) / lagen
        _streifen(ctx, li, re, 1 - 0.62 * t, 1.02)
        ctx.set_source_rgba(0.09, 0.035, 0.045, 0.95 / lagen)
        ctx.fill()
        _streifen(ctx, li, re, -0.02, 0.13 * (1 - t))
        ctx.set_source_rgba(0.10, 0.04, 0.05, 0.55 / lagen)
        ctx.fill()
        _streifen(ctx, li, re, 0.27 - 0.17 * t, 0.27 + 0.22 * t)
        ctx.set_source_rgba(0.76, 0.62, 0.58, 0.46 / lagen)
        ctx.fill()
    rnd = random.Random(saat)
    if stamm and breite * m > 14:
        # sanfte Mulden, die vom Fuß in die Äste hinaufziehen
        for _ in range(9):
            t0, dt, ph = rnd.uniform(0.10, 0.92), rnd.uniform(-0.10, 0.10), rnd.uniform(0, 6.3)
            j0, j1 = sorted((rnd.randrange(0, n), rnd.randrange(0, n)))
            if j1 - j0 < n // 5:
                j0, j1 = max(0, j0 - n // 6), min(n - 1, j1 + n // 6)
            zug = []
            for j in range(j0, j1 + 1):
                q = (j - j0) / (j1 - j0)
                t = t0 + dt * q + 0.018 * math.sin(ph + q * 7)
                zug.append((li[j][0] + (re[j][0] - li[j][0]) * t, li[j][1] + (re[j][1] - li[j][1]) * t))
            for versatz, dick, farbe in ((0, 15, (0.08, 0.03, 0.03, 0.10)), (0, 9, (0.08, 0.03, 0.03, 0.14)),
                                         (0, 4, (0.07, 0.025, 0.03, 0.22)), (5.5, 5, (0.85, 0.64, 0.55, 0.10))):
                k = len(zug)
                K._pinsel(ctx, [(x + versatz, y) for x, y in zug],
                          [max(0.4, dick * math.sin(math.pi * (i + 0.5) / k) ** 0.7) for i in range(k)])
                ctx.set_source_rgba(*farbe)
                ctx.fill()
    # Lentizellen: kurze Querstreifen, dem runden Holz folgend
    if breite * m > 7:
        weg, ziel = 0.0, 3.0
        for j in range(1, n):
            (ax, ay), (bx, by) = li[j - 1], li[j]
            stueck = (math.hypot(bx - ax, by - ay) + math.hypot(re[j][0] - re[j - 1][0], re[j][1] - re[j - 1][1])) / 2
            while ziel < weg + stueck:
                q = (ziel - weg) / stueck
                l = (ax + (bx - ax) * q, ay + (by - ay) * q)
                r = tuple(re[j - 1][c] + (re[j][c] - re[j - 1][c]) * q for c in (0, 1))
                w = math.hypot(r[0] - l[0], r[1] - l[1])
                tx, ty = (bx - ax) / (stueck or 1), (by - ay) / (stueck or 1)
                for _ in range(1 + int(w / 60)):
                    a = rnd.uniform(-0.05, 0.92)
                    b = a + rnd.uniform(5, 26) / max(24.0, w)
                    bauch = min(7.0, w * 0.07)
                    dick = rnd.uniform(0.7, 1.9) * min(1.0, 0.45 + w / 90)
                    zug = []
                    for i in range(6):
                        u = a + (b - a) * i / 5
                        v = bauch * (1 - (2 * u - 1) ** 2)
                        zug.append((l[0] + (r[0] - l[0]) * u + tx * v, l[1] + (r[1] - l[1]) * u + ty * v))
                    form = [dick * f for f in (0.25, 0.8, 1.0, 1.0, 0.8, 0.25)]
                    K._pinsel(ctx, [(x, y + dick * 0.7) for x, y in zug], form)
                    ctx.set_source_rgba(0.08, 0.03, 0.03, 0.55)
                    ctx.fill()
                    K._pinsel(ctx, zug, form)
                    ctx.set_source_rgba(0.74, 0.54, 0.43, rnd.uniform(0.35, 0.75) * (1.0 if u < 0.6 else 0.55))
                    ctx.fill()
                ziel += rnd.uniform(3.5, 11.0)
            weg += stueck
    ctx.restore()


def _sichtbar(s, t):
    return not (t[2] < s[0] or t[0] > s[2] or t[3] < s[1] or t[1] > s[3])


def _baum(ctx, s, holz, stamm, wurzeln, m):
    """Äste, Stamm und Wurzeln; der Stamm verschmilzt mit den Ansätzen."""
    aeste = [t for t in holz if _sichtbar(s, t)]
    for t in aeste:
        _umriss(ctx, t[4], t[5], 1.8)
    for t in aeste:
        _holz(ctx, t, m)
    if _sichtbar(s, stamm[0]):
        # der Fuß läuft weich in die Wiese aus
        fuss = max(p[1] for p in stamm[0][4])
        x0, x1 = min(t[0] for t in stamm), max(t[2] for t in stamm)
        ctx.save()
        ctx.rectangle(x0, stamm[0][1], x1 - x0, stamm[0][3] - stamm[0][1])
        ctx.clip()
        ctx.push_group()
        for t in stamm:
            _umriss(ctx, t[4], t[5], 2.0)
            _holz(ctx, t, m, True)
        ctx.pop_group_to_source()
        g = cairo.LinearGradient(0, fuss - 34, 0, fuss)
        g.add_color_stop_rgba(0, 0, 0, 0, 1)
        g.add_color_stop_rgba(1, 0, 0, 0, 0)
        ctx.mask(g)
        ctx.restore()
    for t in wurzeln:
        if not _sichtbar(s, t):
            continue
        # zum Stamm hin weich auslaufend
        li, re = t[4], t[5]
        k = max(2, min(len(li) - 1, t[-1]))
        a, b = li[0], li[k]
        c = re[0], re[k]
        ctx.save()
        ctx.rectangle(t[0], t[1], t[2] - t[0], t[3] - t[1])
        ctx.clip()
        ctx.push_group()
        _umriss(ctx, li, re, 1.6)
        _holz(ctx, t, m)
        ctx.pop_group_to_source()
        g = cairo.LinearGradient((a[0] + c[0][0]) / 2, (a[1] + c[0][1]) / 2, (b[0] + c[1][0]) / 2, (b[1] + c[1][1]) / 2)
        g.add_color_stop_rgba(0.10, 0, 0, 0, 0)
        g.add_color_stop_rgba(1.0, 0, 0, 0, 1)
        ctx.mask(g)
        ctx.restore()


def _berg(ctx, mx, fuss, breit, hoch, herbst):
    """Der Fuji: geschwungene Hänge, Schneekappe, unten im Dunst."""
    def hang(t):                             # 0 am Gipfelrand … 1 am Fuß
        return 0.055 + 0.945 * (0.30 * t + 0.70 * t ** 2.1)
    n = 40
    rechts = [(mx + breit * hang(j / n), fuss - hoch * (1 - j / n)) for j in range(n + 1)]
    links = [(mx - breit * 1.04 * hang(j / n), fuss - hoch * (1 - j / n)) for j in range(n + 1)]
    gipfel = [(mx - breit * 0.02, fuss - hoch * 0.985), (mx + breit * 0.015, fuss - hoch * 1.006)]

    def bergform():
        ctx.move_to(*links[-1])
        for p in links[::-1][1:] + gipfel + rechts:
            ctx.line_to(*p)
        ctx.close_path()
    bergform()
    g = cairo.LinearGradient(0, fuss - hoch, 0, fuss)
    g.add_color_stop_rgba(0.0, 0.46, 0.54, 0.70, 1)
    g.add_color_stop_rgba(0.55, 0.60, 0.68, 0.80, 0.95)
    g.add_color_stop_rgba(1.0, 0.86, 0.85, 0.87, 0.0)
    ctx.set_source(g)
    ctx.fill()
    # Schnee mit Zungen, die in die Rinnen hinunterlaufen
    rnd = random.Random(5)
    ctx.save()
    bergform()
    ctx.clip()
    grenze = []
    ph = [rnd.uniform(0, 6.3) for _ in range(4)]
    for j in range(121):                     # feine und grobe Rinnen, unregelmäßig
        t = j / 60.0 - 1
        rinne = abs(math.sin(t * 9 + ph[0])) * 0.10 + abs(math.sin(t * 23 + ph[1])) * 0.055 + abs(math.sin(t * 51 + ph[2])) * 0.03
        grenze.append((mx + breit * 0.55 * t, fuss - hoch * (1 - 0.27 - rinne)))
    ctx.move_to(mx - breit, fuss - hoch * 1.1)
    ctx.line_to(mx - breit, grenze[0][1])
    for p in grenze:
        ctx.line_to(*p)
    ctx.line_to(mx + breit, grenze[-1][1])
    ctx.line_to(mx + breit, fuss - hoch * 1.1)
    ctx.close_path()
    g = cairo.LinearGradient(0, fuss - hoch, 0, fuss - hoch * 0.54)
    g.add_color_stop_rgba(0, 0.99, 0.985, 0.99, 0.96)
    g.add_color_stop_rgba(0.45, 0.98, 0.975, 0.985, 0.90)
    g.add_color_stop_rgba(1, 0.96, 0.96, 0.98, 0.25)
    ctx.set_source(g)
    ctx.fill()
    # Schattenseite
    g = cairo.LinearGradient(mx - breit * 0.05, 0, mx + breit * 0.55, 0)
    g.add_color_stop_rgba(0, 0.40, 0.48, 0.68, 0.0)
    g.add_color_stop_rgba(0.35, 0.40, 0.48, 0.68, 0.24)
    g.add_color_stop_rgba(1, 0.40, 0.48, 0.68, 0.05)
    unten = cairo.LinearGradient(0, fuss - hoch * 0.8, 0, fuss - hoch * 0.1)
    unten.add_color_stop_rgba(0, 0, 0, 0, 1)
    unten.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g)
    ctx.mask(unten)
    ctx.restore()


def _torii(ctx, x, y, h):
    """Rotes Tor am Ufer."""
    rot, dunkel = (0.80, 0.27, 0.20), (0.52, 0.17, 0.15)

    def balken(pts, farbe):
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        ctx.set_source_rgb(*farbe)
        ctx.fill()
    for sg in (-1, 1):
        a, b = x + sg * h * 0.40, x + sg * h * 0.34
        balken([(a - h * 0.045, y), (b - h * 0.038, y - h * 0.86), (b + h * 0.038, y - h * 0.86), (a + h * 0.045, y)], rot)
        balken([(a + h * 0.012, y), (b + h * 0.012, y - h * 0.86), (b + h * 0.038, y - h * 0.86), (a + h * 0.045, y)], dunkel)
        balken([(a - h * 0.055, y), (a - h * 0.055, y - h * 0.07), (a + h * 0.055, y - h * 0.07), (a + h * 0.055, y)], (0.25, 0.20, 0.21))
    balken([(x - h * 0.50, y - h * 0.68), (x - h * 0.50, y - h * 0.61), (x + h * 0.50, y - h * 0.61), (x + h * 0.50, y - h * 0.68)], rot)
    balken([(x - h * 0.04, y - h * 0.84), (x - h * 0.04, y - h * 0.68), (x + h * 0.04, y - h * 0.68), (x + h * 0.04, y - h * 0.84)], dunkel)
    for dy, dick, farbe in ((0.0, 0.07, rot), (-0.055, 0.05, (0.23, 0.18, 0.20))):
        ctx.move_to(x - h * 0.64, y + h * (dy - 0.97))
        ctx.curve_to(x - h * 0.30, y + h * (dy - 0.88), x + h * 0.30, y + h * (dy - 0.88), x + h * 0.64, y + h * (dy - 0.97))
        ctx.line_to(x + h * 0.60, y + h * (dy + dick - 0.95))
        ctx.curve_to(x + h * 0.30, y + h * (dy + dick - 0.88), x - h * 0.30, y + h * (dy + dick - 0.88), x - h * 0.60, y + h * (dy + dick - 0.95))
        ctx.close_path()
        ctx.set_source_rgb(*farbe)
        ctx.fill()


def _park(ctx, plan, stil, herbst):
    """Zarte japanische Landschaft: Fuji im Dunst, See, blühendes Ufer, Wiese."""
    x0, y0, x1, y1 = plan.bbox
    b, h = x1 - x0, y1 - y0
    if stil.hintergrund == "weiss":
        ctx.set_source_rgb(1, 1, 1)
        ctx.rectangle(x0, y0, b, h)
        ctx.fill()
        return
    horizont = plan.y_boden - min(120.0, h * 0.07)
    gr = min(b, h)
    ufer = horizont - gr * 0.055              # hier beginnt der See
    g = cairo.LinearGradient(0, y0, 0, ufer)
    g.add_color_stop_rgb(0.0, 0.66, 0.79, 0.90)
    g.add_color_stop_rgb(0.40, 0.83, 0.89, 0.93)
    g.add_color_stop_rgb(0.72, 0.965, 0.915, 0.895)
    g.add_color_stop_rgb(1.0, 0.98, 0.87, 0.85)
    ctx.set_source(g)
    ctx.rectangle(x0, y0, b, h)
    ctx.fill()
    rnd = random.Random(stil.zufall + 12)
    # lange, flache Wolkenbänder
    for _ in range(9):
        cx, cy = rnd.uniform(x0, x1), y0 + h * rnd.uniform(0.04, 0.50)
        for _k in range(8):
            Z._weich(ctx, cx + rnd.gauss(0, gr * 0.13), cy + rnd.gauss(0, gr * 0.008),
                     gr * rnd.uniform(0.06, 0.13), 0.16, 0, (1, 0.985, 0.98), 0.30)
    _berg(ctx, x0 + b * 0.24, ufer, gr * 0.52, min(h * 0.34, gr * 0.36), herbst)
    # ferne Hügel, Schicht um Schicht näher
    for nr, (hoch, farbe) in enumerate(((0.075, (0.72, 0.77, 0.84)), (0.052, (0.63, 0.72, 0.74)), (0.030, (0.52, 0.64, 0.58)))):
        ph = rnd.uniform(0, 6.3)
        ctx.move_to(x0, ufer + 2)
        for j in range(61):
            t = j / 60.0
            q = 0.55 + 0.30 * math.sin(ph + t * 7.0) + 0.15 * math.sin(ph * 2 + t * 17.0)
            ctx.line_to(x0 + b * t, ufer - gr * hoch * (q + 0.5 * abs(t - 0.45)))
        ctx.line_to(x1, ufer + 2)
        ctx.close_path()
        g = cairo.LinearGradient(0, ufer - gr * hoch * 1.3, 0, ufer)
        g.add_color_stop_rgba(0, *farbe, 0.85)
        g.add_color_stop_rgba(1, *K._mischen(farbe, (0.97, 0.90, 0.88), 0.55), 0.9)
        ctx.set_source(g)
        ctx.fill()
    # See
    g = cairo.LinearGradient(0, ufer, 0, horizont + 20)
    g.add_color_stop_rgb(0, 0.90, 0.87, 0.89)
    g.add_color_stop_rgb(0.4, 0.74, 0.83, 0.89)
    g.add_color_stop_rgb(1, 0.60, 0.75, 0.82)
    ctx.set_source(g)
    ctx.rectangle(x0, ufer, b, horizont + 30 - ufer)
    ctx.fill()
    for _ in range(90):
        y = ufer + (horizont - ufer) * rnd.random()
        Z._weich(ctx, rnd.uniform(x0, x1), y, gr * rnd.uniform(0.015, 0.06), 0.04, 0, (1, 0.97, 0.96), 0.40)
    # blühendes Ufer in der Ferne, an den Seiten höher
    satz = HERBST if herbst else ROSA
    for _ in range(260):
        t = rnd.random()
        rand = abs(t - 0.5) * 2
        hoch = gr * (0.012 + 0.075 * rand ** 2.4)
        Z._weich(ctx, x0 + b * t, horizont + 4 - hoch * rnd.random(), gr * rnd.uniform(0.010, 0.024), rnd.uniform(0.7, 1.0),
                 rnd.uniform(0, 3), K._mischen(satz[rnd.randrange(1, 4)][0], (0.97, 0.90, 0.90), 0.30), 0.50)
    _torii(ctx, x0 + b * 0.86, horizont + 6, gr * 0.075)
    # Wiese
    g = cairo.LinearGradient(0, horizont - 26, 0, y1)
    g.add_color_stop_rgba(0.0, 0.62, 0.76, 0.34, 0.0)
    g.add_color_stop_rgba(0.10, 0.62, 0.76, 0.34, 1.0)
    g.add_color_stop_rgba(0.45, 0.50, 0.68, 0.27, 1.0)
    g.add_color_stop_rgba(1.0, 0.33, 0.52, 0.19, 1.0)
    ctx.set_source(g)
    ctx.rectangle(x0, horizont - 26, b, y1 - horizont + 26)
    ctx.fill()
    for _ in range(70):
        y = horizont + (y1 - horizont) * rnd.random()
        Z._weich(ctx, rnd.uniform(x0, x1), y, gr * rnd.uniform(0.05, 0.16), 0.13, 0,
                 rnd.choice(((0.80, 0.86, 0.45), (0.36, 0.54, 0.20), (0.70, 0.80, 0.36))), 0.28)
    # Grashalme und abgefallene Blütenblätter
    s = ctx.clip_extents()
    menge = int(min(9000, b * (y1 - horizont) / 190)) if stil.gras > 0 else 0
    for t in range(menge):
        x, q = rnd.uniform(x0, x1), rnd.random()
        y = horizont + 8 + (y1 - horizont - 8) * q
        l, neig, ton = (4 + 11 * q) * rnd.uniform(0.6, 1.3), rnd.uniform(-4, 4), rnd.random()
        if not K._im_bild(s, x, y, 22):
            continue
        ctx.move_to(x, y)
        ctx.curve_to(x, y - l * 0.5, x + neig * 0.4, y - l * 0.8, x + neig, y - l)
        ctx.set_source_rgba(0.30 + 0.40 * ton, 0.50 + 0.28 * ton, 0.16 + 0.14 * ton, 0.65)
        ctx.set_line_width(0.8 + 0.7 * q)
        ctx.stroke()
    blass = HERBST[2][0] if herbst else (0.985, 0.80, 0.86)
    for _ in range(int(min(2600, b / 1.6)) if stil.laub else 0):
        x = rnd.gauss(0, max(plan.w_unten * 1.8, b * 0.24))
        y = plan.y_boden + rnd.uniform(-20, 1) + (y1 - plan.y_boden) * rnd.random() ** 1.6
        w, r = rnd.uniform(0, 3), rnd.uniform(1.6, 3.6)
        if not (x0 < x < x1 and y < y1 and K._im_bild(s, x, y, 6)):
            continue
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(w)
        ctx.scale(r, r * 0.55)
        ctx.arc(0, 0, 1, 0, 6.3)
        ctx.restore()
        ctx.set_source_rgba(*blass, 0.85)
        ctx.fill()


def _wehende(ctx, plan, s, herbst):
    """Einzelne Blütenblätter, die der Wind davonträgt."""
    x0, y0, x1, y1 = plan.bbox
    rnd = random.Random(31)
    for _ in range(int(min(260, (x1 - x0) * (y1 - y0) / 42000))):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0 + (y1 - y0) * 0.15, plan.y_boden)
        r, w, quer = rnd.uniform(3.0, 5.2), rnd.uniform(0, 6.3), rnd.uniform(0.45, 0.8)
        aussen, innen = (HERBST if herbst else ROSA)[rnd.randrange(1, 4)]
        if not K._im_bild(s, x, y, 8):
            continue
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(w)
        ctx.scale(r, r * quer)
        ctx.move_to(0, 1)
        ctx.curve_to(0.9, 0.3, 0.7, -0.8, 0.18, -1.0)
        ctx.line_to(0, -0.78)
        ctx.line_to(-0.18, -1.0)
        ctx.curve_to(-0.7, -0.8, -0.9, 0.3, 0, 1)
        ctx.restore()
        ctx.set_source_rgba(*K._mischen(aussen, innen, 0.25), 0.92)
        ctx.fill()


def zeichne(ctx, plan, stil):
    """Landschaft, Holz und Blüten; Schilde und Banner kommen danach."""
    herbst = stil.jahreszeit == "herbst"
    holz, stamm, wurzeln, reiser, bueschel = _planen(plan, stil)
    s = ctx.clip_extents()
    bg = max(0.4, min(2.2, float(getattr(stil, "blatt_groesse", 1.0) or 1.0))) ** 0.7
    massstab = math.hypot(*ctx.user_to_device_distance(1.0, 0.0))
    m = massstab * 24 * bg
    pixel = 14 if m < 12 else (32 if m < 32 else (72 if m < 80 else 150))
    if stil.hintergrund != "keiner":
        _park(ctx, plan, stil, herbst)
    ctx.set_source_rgb(0.29, 0.19, 0.18)
    for zug in reiser:
        if any(K._im_bild(s, x, y, 6) for x, y in (zug[0], zug[len(zug) // 2], zug[-1])):
            n = len(zug)
            K._pinsel(ctx, zug, [2.6 - 1.5 * j / n for j in range(n)])
            ctx.fill()
    _baum(ctx, s, holz, stamm, wurzeln, massstab)
    for x, y, r, dreh, nr, ton in bueschel:
        if K._im_bild(s, x, y, r * bg + 2):
            _setze(ctx, x, y, r * bg, dreh, nr, ton, herbst, pixel)
    if stil.laub and stil.hintergrund != "keiner":
        _wehende(ctx, plan, s, herbst)


def zweig(ctx, x, y, sg, gr, herbst):
    """Blütenzweig am Banner."""
    pts = [(x + sg * gr * 1.5 * t, y - gr * 0.55 * math.sin(t * 2.2)) for t in
           (0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0)]
    K._pinsel(ctx, pts, [gr * 0.08, gr * 0.075, gr * 0.07, gr * 0.06, gr * 0.05, gr * 0.045, gr * 0.035, 0.6])
    ctx.set_source_rgb(0.36, 0.23, 0.19)
    ctx.fill()
    for j, (t, dx, dy, r, ton) in enumerate(((2, 0, -0.18, 0.34, 1), (4, 0.05, 0.16, 0.36, 2), (3, 0, -0.30, 0.30, 3),
                                             (6, 0, -0.06, 0.32, 2), (7, 0.05, 0.02, 0.22, 3),
                                             (5, 0, -0.26, 0.26, 2))):
        _setze(ctx, pts[t][0] + sg * dx * gr, pts[t][1] + dy * gr, r * gr, j * 1.1, j % VARIANTEN, ton, herbst, 150)
