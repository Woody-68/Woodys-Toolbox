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
# Eichen-Stammbaum – Kiefer auf dem Fels (cairo)
#

"""Eichen-Stammbaum: die Baumart „Kiefer auf dem Fels“.

Geschwungener Stamm mit rötlicher Schuppenborke und trockenen Aststummeln,
knickige, fast waagrechte Äste mit breiten, flachen Nadelschirmen, ein
Fels aus echtem Gestein und dahinter das weite Land im Abendlicht (Foto).
Fehlt das Foto, wird die Landschaft gemalt."""

import math
import random

import cairo

import eichenbaum_foto as F
import eichenbaum_kirsche as Kirsche
import eichenbaum_kunst as K
import eichenbaum_zeichnen as Z

# Borke von dunkel nach hell
BORKE = ((0.20, 0.11, 0.10), (0.33, 0.18, 0.14), (0.46, 0.26, 0.18), (0.60, 0.37, 0.25), (0.76, 0.53, 0.37))
# je Ton: Schatten, Mitte, Licht der Nadeln – hinten kühl, vorn im Abendlicht
NADEL = (((0.050, 0.105, 0.085), (0.085, 0.165, 0.120), (0.130, 0.225, 0.150)),
         ((0.075, 0.150, 0.100), (0.150, 0.275, 0.160), (0.270, 0.410, 0.215)),
         ((0.105, 0.200, 0.115), (0.250, 0.400, 0.195), (0.520, 0.610, 0.310)))
VARIANTEN = 8
_BUESCHEL = {}


def _bueschel(nr, ton, herbst, pixel):
    """Vorbereitetes Bildchen: ein Kiefernzweig mit drei bis fünf Trieben,
    an denen rundum lange, spitze Nadeln sitzen. Ansatz unten in der Mitte."""
    k = (nr, ton, herbst, pixel)
    s = _BUESCHEL.get(k)
    if s is not None:
        return s
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, pixel, pixel)
    c = cairo.Context(s)
    c.scale(pixel / 2.0, pixel / 2.0)
    c.translate(1, 1)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    rnd = random.Random(nr * 57 + ton)
    anzahl = 3 + nr % 3
    triebe, nadeln = [], []
    for t in range(anzahl):
        w = -math.pi / 2 + (t - (anzahl - 1) / 2.0) * (1.75 / anzahl) + rnd.uniform(-0.12, 0.12)
        l = rnd.uniform(0.50, 0.66) * (1.0 - 0.18 * abs(w + math.pi / 2))
        x0, y0 = 0.0, 0.46
        triebe.append((x0, y0, x0 + math.cos(w) * l, y0 + math.sin(w) * l))
        for _ in range(max(12, int((26 if pixel < 40 else 62) * 3.4 / anzahl))):
            q = rnd.uniform(0.18, 1.0)
            seite = rnd.choice((-1, 1))
            # an der Spitze stehen die Nadeln steiler, unten spreizen sie sich
            nw = w + seite * rnd.uniform(0.10, 1.0) * (1.15 - 0.55 * q)
            nadeln.append((x0 + math.cos(w) * l * q, y0 + math.sin(w) * l * q, nw,
                           rnd.uniform(0.34, 0.47) * (0.82 + 0.18 * q), rnd.random()))
    nadeln.sort(key=lambda n: n[4])
    dick = max(0.030, 1.5 / pixel)
    for m, (x, y, w, l, q) in enumerate(nadeln):
        if m == len(nadeln) * 2 // 5:        # die Triebe stecken mitten in den Nadeln
            c.set_source_rgb(*[v * (0.55 + 0.2 * ton) for v in (0.50, 0.32, 0.19)])
            c.set_line_width(max(0.034, 1.0 / pixel))
            for a in triebe:
                c.move_to(a[0], a[1])
                c.line_to(a[2], a[3])
                c.stroke()
        f = NADEL[ton][min(2, int(q * 2.3 + rnd.random() * 0.7))]
        if herbst:
            f = K._mischen(f, (0.52, 0.42, 0.14), 0.22)
        # der Himmel beleuchtet die Nadeln von oben links
        h = rnd.uniform(0.86, 1.14) * (1.06 - 0.16 * math.cos(w))
        nx, ny = -math.sin(w) * dick / 2, math.cos(w) * dick / 2
        krumm = rnd.uniform(-0.05, 0.05)
        mx, my = x + math.cos(w) * l * 0.5 - math.sin(w) * krumm, y + math.sin(w) * l * 0.5 + math.cos(w) * krumm
        ex, ey = x + math.cos(w) * l, y + math.sin(w) * l
        c.move_to(x + nx, y + ny)            # breit am Trieb, spitz am Ende
        c.curve_to(mx + nx, my + ny, mx + nx, my + ny, ex, ey)
        c.curve_to(mx - nx, my - ny, mx - nx, my - ny, x - nx, y - ny)
        c.close_path()
        c.set_source_rgb(*[min(1, v * h) for v in f])
        c.fill()
    s.flush()
    _BUESCHEL[k] = s
    return s


def _planen(plan, stil, bg):
    """Nadelpolster und ihre Zweige einmal festlegen; hängt nie vom
    Ausschnitt ab. Rund um jeden Verbindungsast bleibt Luft, damit man
    sieht, wer zu wem gehört (Wunsch des Nutzers)."""
    laub = max(0, min(3, int(getattr(stil, "laub", 2) or 0)))
    fertig = getattr(plan, "_kiefer", None)
    if fertig is not None and fertig[0] == (laub, bg):
        return fertig[1:]
    rnd = random.Random(53)
    SH = Z.SH
    aeste = [a for a in plan.aeste if not a.get("zweig")]
    tafel_in, luft = K.sichtfeld(plan, [[(x, y, w) for (x, y), w in zip(a["punkte"], Z._breiten(a))]
                                        for a in aeste])

    def frei(x, y, r):
        """Kein Verbindungsast hinter diesem Büschel?"""
        return luft(x, y - r * 0.30, r * 0.72)
    voll = (0.0, 0.42, 1.1, 1.9)[laub]
    weit, hoeher = (1.0, 0.85, 1.05, 1.4)[laub], (1.0, 0.8, 1.05, 1.5)[laub]
    eng = (1.0, 1.3, 0.9, 0.4)[laub]          # Abstand der Schirme auf den Ästen
    polster, zweige = [], []

    def schirm(x, y, breit, hoch, pruefen=True):
        """Flacher Nadelschirm: unten gerade, oben gewölbt."""
        breit, hoch = breit * weit, hoch * hoeher
        lagen = ([], [], [])
        for ton, (von, bis, dicht) in enumerate(((0.55, 1.0, 10.0), (0.25, 0.8, 11.0), (0.0, 0.55, 13.0))):
            for _ in range(max(1, int(round(2 * breit / dicht * voll * max(1.0, hoch / 48.0))))):
                t = rnd.uniform(-1, 1)
                bx = x + t * breit * (1.0 - 0.12 * ton)
                by = y - (1 - t * t) * hoch * rnd.uniform(von, bis)
                r = rnd.uniform(25, 34) * bg * (1.0, 0.95, 0.86)[ton]
                if pruefen and not frei(bx, by, r):
                    continue
                lagen[ton].append((bx, by, r, t * 0.75 + rnd.uniform(-0.2, 0.2), rnd.randrange(VARIANTEN)))
        if any(lagen):
            polster.append((y, lagen))
        return sum(len(l) for l in lagen)

    if voll:
        # breite, flache Schirme über mehreren Schilden einer Reihe
        eigene = {}
        for t in plan.schilde:
            eigene.setdefault(id(t[6]), []).append(t)
        reihen = {}
        hoechste = min(t[1] for t in plan.schilde)
        for k, _e in plan.knoten:
            if k.stamm:
                continue
            teile = eigene[id(k)]
            x0, x1 = min(t[0] for t in teile), max(t[0] + t[2] for t in teile)
            oben = min(t[1] for t in teile)
            if k.kinder or tafel_in(x0 - 10, oben - 105, x1 + 10, oben - 4):
                schirm((x0 + x1) / 2, oben + 14, (x1 - x0) / 2 + 4, 14.0)
            else:
                reihen.setdefault((k.reihe, int(round(oben / 60.0))), []).append((x0, x1, oben))
        for liste in reihen.values():
            liste.sort()
            gruppe, laenge = [], rnd.uniform(230, 430)
            for stueck in liste + [None]:
                if gruppe and (stueck is None or stueck[0] - gruppe[-1][1] > 130 or stueck[1] - gruppe[0][0] > laenge):
                    x0, x1 = gruppe[0][0] - rnd.uniform(14, 34), gruppe[-1][1] + rnd.uniform(14, 34)
                    oben = max(g[2] for g in gruppe)
                    spitz = 1.45 if oben < hoechste + 60 else 1.0     # die Krone wölbt sich höher
                    schirm((x0 + x1) / 2, oben + 14, (x1 - x0) / 2, rnd.uniform(72, 88) * spitz)
                    gruppe, laenge = [], rnd.uniform(230, 430)
                if stueck:
                    gruppe.append(stueck)
        # hinter dem äußersten Schild läuft der Ast in einen Schirm aus
        for a in aeste:
            if not a.get("haupt"):
                continue
            sg, (ex, ey) = a["sg"], a["ende"]
            ex += plan.verschiebung(ey)
            ax, ay = ex + sg * rnd.uniform(40, 54), ey - SH * rnd.uniform(0.45, 0.62)
            ax += sg * 16
            schirm(ax - sg * 6, ay + 30, rnd.uniform(62, 80), 34.0)     # tiefere, kleinere Etage
            if schirm(ax, ay - 6, rnd.uniform(74, 96), 58.0) > 3:
                zweige.append([(ex - sg * 16, ey - SH * 0.30), (ex + sg * 12, ey - SH * 0.36), (ax, ay - 4)])
            # auf freien Strecken kleine Schirme, die auf eigenem Zweig über dem Ast stehen
            pts, br = a["punkte"], Z._breiten(a)
            weg, naechste = 0.0, rnd.uniform(40, 90)
            for j in range(1, len(pts)):
                weg += math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1])
                if weg < naechste:
                    continue
                x, y = pts[j]
                if abs(x - plan.stamm_mitte(y)) < plan.stammbreite(y) * 0.6 + 40:
                    continue
                hub = br[j] / 2 + rnd.uniform(36, 50)
                zx = x + sg * rnd.uniform(4, 20)
                if tafel_in(zx - 34, y - hub - 34, zx + 34, y - 6):
                    continue
                if schirm(zx, y - hub, rnd.uniform(36, 54), rnd.uniform(22, 34)) > 4:
                    zweige.append([(x, y), (x + (zx - x) * 0.3, y - hub * 0.55), (zx, y - hub - 6)])
                    naechste = weg + rnd.uniform(75, 130) * eng
        # Spitze ohne Nachkommen und kurze Seitenäste am Stamm
        for x, y in plan.spitzen:
            schirm(x + plan.verschiebung(y), y - 2, 36, 26.0, False)
        top = plan.stamm[-1]
        if not top.kinder:
            grenze = Z.yb(top.reihe) - SH - 10
            for a in plan.aeste:
                if a.get("fuell"):
                    continue
                x, y = a["punkte"][-1]
                if y < grenze and not a.get("haupt") and abs(x - plan.stamm_mitte(y)) < 420 and not tafel_in(x - 5, y - 5, x + 5, y + 5):
                    if a.get("zweig"):
                        zweige.append(a["punkte"][::4] + [a["punkte"][-1]])
                    schirm(x, y + 4, rnd.uniform(30, 44), 26.0, False)
    # trockene Aststummel am unteren, kahlen Stamm
    ansatz = max([a["punkte"][0][1] for a in aeste if a.get("haupt")] or [plan.y_spitze])
    hoch = plan.y_boden - ansatz
    stummel = []
    for q, sg in ((0.34, 1), (0.52, -1), (0.70, 1), (0.80, -1)):
        y = plan.y_boden - hoch * q
        x = plan.stamm_mitte(y) + sg * plan.stammbreite(y) * 0.40
        l = rnd.uniform(34, 62)
        if tafel_in(x + sg * 14 - 6, y - 26, x + sg * 14 + 6, y + 10):
            continue
        pts = [(x, y), (x + sg * l * 0.45, y - l * 0.10), (x + sg * l * 0.75, y - l * 0.30), (x + sg * l, y - l * 0.34)]
        stummel.append({"punkte": Kirsche._glatt(pts, 5), "w0": rnd.uniform(11, 16), "w1": 3.5})
    aeste = aeste + stummel
    polster.sort(key=lambda e: e[0])
    plan._kiefer = ((laub, bg), [l for _y, l in polster], zweige, aeste)
    return plan._kiefer[1:]


def _eckig(ctx, x, y, a, b, winkel, rnd):
    """Kantiger Farbtupfer."""
    c, s = math.cos(winkel), math.sin(winkel)
    n = 6
    for j in range(n):
        w = j * 2 * math.pi / n + rnd.uniform(-0.35, 0.35)
        px, py = math.cos(w) * a * rnd.uniform(0.7, 1.1), math.sin(w) * b * rnd.uniform(0.7, 1.1)
        (ctx.line_to if j else ctx.move_to)(x + px * c - py * s, y + px * s + py * c)
    ctx.close_path()


def _borkenton(y, plan):
    """Unten graubraune Borke, nach oben das typische Rotorange."""
    t = (plan.y_boden - y) / max(1.0, plan.y_boden - plan.y_spitze)
    t = max(0.0, min(1.0, (t - 0.06) / 0.42))
    return K._mischen((0.40, 0.30, 0.235), (0.70, 0.395, 0.215), t)


def _holz(ctx, s, L, R, saat, plan):
    """Kiefernborke: längliche Platten, dazwischen dunkle Risse."""
    rnd = random.Random(saat)
    breit = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(L, R))
    m = math.hypot(*ctx.user_to_device_distance(1.0, 0.0))
    K._flaeche(ctx, L, R)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgb(0.12, 0.065, 0.045)
    ctx.set_line_width(1.4)
    ctx.stroke_preserve()
    ctx.save()
    ctx.clip()
    mitte = K._punkt(L, R, 0.5, (len(L) - 1) * 0.5)
    ctx.set_source_rgb(*[v * (0.50 if breit * m > 9 else 0.85) for v in _borkenton(mitte[1], plan)])
    ctx.paint()
    if breit * m > 9:
        weg = [0.0]
        for j in range(1, len(L)):
            a, b = K._punkt(L, R, 0.5, j - 1), K._punkt(L, R, 0.5, j)
            weg.append(weg[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))

        def lage(d):
            """Listenplatz zu einer Strecke entlang des Holzes."""
            lo, hi = 0, len(weg) - 1
            while hi - lo > 1:
                k = (lo + hi) // 2
                lo, hi = (k, hi) if weg[k] <= d else (lo, k)
            return lo + max(0.0, min(1.0, (d - weg[lo]) / max(1e-6, weg[hi] - weg[lo])))
        pb = max(4.0, min(25.0, breit * 0.15))
        pl = pb * 2.9
        spalten = max(2, int(round(breit / pb)))
        for sp in range(-1, spalten + 1):
            d = -pl * rnd.random()
            while d < weg[-1] + pl:
                hoch, z = pl * rnd.uniform(0.55, 1.7), [rnd.random() for _ in range(14)]
                i = lage(d + hoch / 2)
                x, y = K._punkt(L, R, min(1.0, max(0.0, (sp + 0.5) / spalten)), i)
                if K._im_bild(s, x, y, hoch + pb):
                    ecken = []
                    for e, (eu, ev) in enumerate(((-1, -0.55), (-0.45, -0.95), (0.35, -1), (0.95, -0.6), (1, 0.05),
                                                  (0.9, 0.65), (0.4, 1), (-0.35, 0.92), (-1, 0.6), (-0.86, 0.0))):
                        # kantige, unregelmäßig gebrochene Platte
                        u = (sp + 0.5 + 0.56 * eu * (0.66 + 0.52 * z[e])) / spalten
                        ecken.append(K._punkt(L, R, u, lage(d + hoch * (0.5 + 0.54 * ev * (0.74 + 0.36 * z[(e * 3 + 1) % 11])))))
                    f = [v * (0.70 + 0.52 * z[11]) for v in _borkenton(y, plan)]
                    f = K._mischen(f, (0.50, 0.46, 0.41), 0.30 * z[12])
                    for schicht, hell in ((1.0, 0.76), (0.86, 0.96), (0.62, 1.07)):
                        mx = sum(p[0] for p in ecken) / 10 - (1 - schicht) * pb * 0.22
                        my = sum(p[1] for p in ecken) / 10 - (1 - schicht) * pb * 0.22
                        pts = [(mx + (p[0] - mx) * schicht, my + (p[1] - my) * schicht) for p in ecken]
                        for e, p in enumerate(pts):
                            (ctx.line_to if e else ctx.move_to)(*p)
                        ctx.close_path()
                        ctx.set_source_rgba(*[min(1, v * hell) for v in f], 1.0 if schicht > 0.7 else 0.6)
                        ctx.fill()
                d += hoch * 0.93
    # Rundung des Holzes
    quer = (R[len(R) // 2][0] - L[len(L) // 2][0]) * 0.6 + (R[len(R) // 2][1] - L[len(L) // 2][1]) * 0.8
    a, b = (L, R) if quer > 0 else (R, L)    # a = Lichtseite
    for k in range(10):
        t = (k + 1) / 10.0
        Kirsche._streifen(ctx, a, b, 1 - 0.55 * t, 1.03)
        ctx.set_source_rgba(0.06, 0.025, 0.02, 0.085)
        ctx.fill()
        Kirsche._streifen(ctx, a, b, -0.03, 0.16 * (1 - t))
        ctx.set_source_rgba(0.06, 0.025, 0.02, 0.05)
        ctx.fill()
    ctx.restore()


def _wolke(ctx, x, y, b, rnd, blass):
    """Haufenwolke: kühler Schatten, darüber cremefarbene Kuppen."""
    kuppen = []
    for _ in range(26):
        t = rnd.uniform(-1, 1)
        hoch = (1 - abs(t) ** 1.7) * rnd.uniform(0.15, 1.0)
        kuppen.append((x + t * b, y - hoch * b * 0.62, b * rnd.uniform(0.11, 0.24) * (1.1 - 0.5 * abs(t))))
    lagen = [((0.62, 0.75, 0.79), 0.04, 0.04, 1.04, kuppen)]
    # von hinten nach vorn: jede Kuppe hat ihre eigene Licht- und Schattenseite
    for kuppe in sorted(kuppen, key=lambda k: k[1]):
        lagen += [((0.74, 0.81, 0.80), 0.012, 0.016, 1.0, [kuppe]),
                  ((0.90, 0.90, 0.83), -0.004, -0.012, 0.90, [kuppe]),
                  ((0.985, 0.955, 0.855), -0.022, -0.034, 0.74, [kuppe])]
    for f, dx, dy, gr, kuppen in lagen:
        f = K._mischen(f, (0.56, 0.78, 0.86), blass)
        for kx, ky, r in kuppen:
            ctx.new_sub_path()
            ctx.arc(kx + dx * b, ky + dy * b, r * gr, 0, 6.3)
            for j in range(5):               # krauser Rand
                w = j * 1.26 + kx
                ctx.new_sub_path()
                ctx.arc(kx + dx * b + math.cos(w) * r * gr * 0.86, ky + dy * b + math.sin(w) * r * gr * 0.86,
                        r * gr * 0.30, 0, 6.3)
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        ctx.set_source_rgb(*f)
        ctx.fill()


def _huegel(ctx, x0, x1, y, hoch, unten, rnd):
    """Weiche Hügelkette bis zur Linie „unten“."""
    ph = [rnd.uniform(0, 6.3) for _ in range(4)]
    ctx.move_to(x0, unten)
    x = x0
    while x <= x1 + 30:
        q = x / 260.0
        ctx.line_to(x, y - hoch * (0.5 + 0.28 * math.sin(q * 0.9 + ph[0]) + 0.16 * math.sin(q * 2.3 + ph[1])
                                   + 0.06 * math.sin(q * 6.1 + ph[2]) + 0.025 * math.sin(q * 17 + ph[3])))
        x += 14
    ctx.line_to(x1 + 30, unten)
    ctx.close_path()


def _horizont(plan):
    return plan.y_boden - max(110.0, (plan.bbox[3] - plan.bbox[1]) * 0.13)


def _land(ctx, plan, stil, herbst):
    """Himmel, Wolken, Berge, Felder und Dörfer."""
    x0, y0, x1, y1 = plan.bbox
    b, h = x1 - x0, y1 - y0
    if stil.hintergrund == "weiss":
        ctx.set_source_rgb(1, 1, 1)
        ctx.rectangle(x0, y0, b, h)
        ctx.fill()
        return
    if F.hintergrund(ctx, plan, "foto_burg.jpg", 0.42, ((0.475, 0.605, 0.745), (0.30, 0.44, 0.62)), 1.0, 0.38, True):
        return
    s = ctx.clip_extents()
    hz = _horizont(plan)
    g = cairo.LinearGradient(0, y0, 0, hz)
    for t, f in ((0, (0.13, 0.44, 0.61)), (0.45, (0.20, 0.57, 0.72)), (0.85, (0.42, 0.74, 0.80)),
                 (1, (0.66, 0.86, 0.86))):
        g.add_color_stop_rgb(t, *f)
    ctx.set_source(g)
    ctx.rectangle(x0, y0, b, hz - y0 + 2)
    ctx.fill()
    rnd = random.Random(stil.zufall + 61)
    hoehe = hz - y0
    for reihe, (lage, gr, anzahl, blass) in enumerate(((0.96, 0.10, 9, 0.35), (0.72, 0.20, 4, 0.12),
                                                      (0.36, 0.30, 3, 0.0))):
        n = max(2, int(anzahl * b / max(1.0, h) * 0.55))
        for j in range(n):
            br = hoehe * gr * rnd.uniform(0.6, 1.15)
            wx = x0 + b * (j + rnd.uniform(0.1, 0.9)) / n
            wy = y0 + hoehe * (lage + rnd.uniform(-0.09, 0.03))
            saat = rnd.random()
            if s[0] - br * 1.4 < wx < s[2] + br * 1.4 and s[1] - br < wy < s[3] + br * 1.3:
                _wolke(ctx, wx, wy, br, random.Random(saat), blass)
    # Land
    tief = y1 - hz
    gruen = ((0.62, 0.66, 0.30) if herbst else (0.45, 0.66, 0.33))
    g = cairo.LinearGradient(0, hz, 0, y1)
    g.add_color_stop_rgb(0, 0.42, 0.66, 0.66)
    g.add_color_stop_rgb(0.35, *K._mischen((0.38, 0.62, 0.52), gruen, 0.5))
    g.add_color_stop_rgb(1, *gruen)
    ctx.set_source(g)
    ctx.rectangle(x0, hz, b, tief)
    ctx.fill()
    for j, (f, hoch) in enumerate((((0.44, 0.68, 0.73), 78), ((0.34, 0.59, 0.64), 62), ((0.25, 0.50, 0.50), 48))):
        _huegel(ctx, x0, x1, hz + 4 + j * tief * 0.035, hoch, hz + tief * (0.10 + 0.05 * j), rnd)
        g = cairo.LinearGradient(0, hz - 20, 0, hz + tief * (0.10 + 0.05 * j))
        g.add_color_stop_rgba(0, *f, 1)
        g.add_color_stop_rgba(0.45, *f, 1)
        g.add_color_stop_rgba(1, *f, 0)
        ctx.set_source(g)
        ctx.fill()
    # Felder, Wälder und Dörfer, nach vorn größer
    felder = ((0.62, 0.78, 0.36), (0.50, 0.71, 0.33), (0.76, 0.82, 0.46), (0.36, 0.60, 0.38), (0.68, 0.74, 0.52))
    if herbst:
        felder = ((0.82, 0.74, 0.36), (0.70, 0.66, 0.32), (0.88, 0.78, 0.46), (0.52, 0.56, 0.32), (0.76, 0.58, 0.32))
    menge = int(min(4600, b * 0.80))
    for j in range(menge):
        q = (j + 0.5) / menge
        q = q ** 1.35
        y, x, art = hz + tief * (0.045 + 0.955 * q), rnd.uniform(x0, x1), rnd.random()
        l, saat = (14 + 74 * q) * rnd.uniform(0.6, 1.4), rnd.random()
        f = rnd.choice(felder)
        if not K._im_bild(s, x, y, 110):
            continue
        r2 = random.Random(saat)
        dunst = 0.55 * (1 - q) ** 1.6
        if art < 0.62:
            _eckig(ctx, x, y, l, l * 0.20, r2.uniform(-0.06, 0.06), r2)
            ctx.set_source_rgb(*K._mischen(f, (0.42, 0.66, 0.66), dunst))
            ctx.fill()
        elif art < 0.90:                     # Waldstück
            for ton, dy in ((0.20, 0.0), (0.32, -0.10)):
                for k in range(8):
                    ctx.new_sub_path()
                    ctx.arc(x + (k - 3.5) * l * 0.20, y + dy * l - r2.random() * l * 0.10,
                            l * r2.uniform(0.09, 0.17), 0, 6.3)
                ctx.set_source_rgb(*K._mischen((ton * 0.75, ton * 1.55, ton * 1.05), (0.36, 0.60, 0.62), dunst))
                ctx.fill()
        else:                                # Dorf: helle Wände, rote Dächer
            for k in range(9):
                hx, hy, g2 = x + r2.gauss(0, l * 0.5), y + r2.gauss(0, l * 0.10), 1.2 + 3.4 * q
                ctx.rectangle(hx, hy, g2 * 1.7, g2)
                ctx.set_source_rgb(*K._mischen((0.95, 0.92, 0.84), (0.60, 0.76, 0.76), dunst))
                ctx.fill()
                ctx.rectangle(hx - g2 * 0.15, hy - g2 * 0.6, g2 * 2.0, g2 * 0.7)
                ctx.set_source_rgb(*K._mischen(r2.choice(((0.75, 0.40, 0.29), (0.52, 0.50, 0.50))),
                                               (0.50, 0.68, 0.70), dunst))
                ctx.fill()


def _halme(ctx, s, rnd, x, y, breite, menge, herbst, gr=1.0):
    """Feines Gras in einer Felsritze."""
    toene = ((0.16, 0.20, 0.07), (0.30, 0.35, 0.12), (0.52, 0.50, 0.21))
    if herbst:
        toene = ((0.27, 0.20, 0.09), (0.48, 0.37, 0.16), (0.70, 0.58, 0.29))
    for ton in (0, 1, 2):
        for _ in range(menge // 3):
            t = rnd.gauss(0, 0.42)
            px, l, n = x + t * breite, rnd.uniform(12, 30) * gr * math.exp(-t * t), rnd.gauss(t * 0.5, 0.35)
            if K._im_bild(s, px, y, 40):
                K._pinsel(ctx, [(px, y + 2), (px + n * l * 0.25, y - l * 0.5), (px + n * l * 0.8, y - l)],
                          [1.7 * gr, 1.2 * gr, 0.25])
                ctx.set_source_rgb(*toene[ton])
                ctx.fill()


def _anhoehe(ctx, plan, stil, herbst, s):
    """Der Fels, auf dem die Kiefer steht: drei Stufen aus echtem Gestein."""
    x0, _y0, x1, y1 = plan.bbox
    x, yb, w = plan.stamm_mitte(plan.y_boden), plan.y_boden, plan.w_unten
    ganz = stil.hintergrund not in ("keiner", "weiss")
    halb = max(w * 2.3, 420.0)
    if not ganz:
        x0, x1, y1 = x - halb, x + halb, min(y1, yb + 215)
    rnd = random.Random(29)
    ph = [rnd.uniform(0, 6.3) for _ in range(12)]

    def kante(px, stufe):
        """Oberkante einer Felsstufe: Buckel, Absätze und kleine Zacken."""
        d = max(0.0, abs(px - x) - w * (1.25 + 0.4 * stufe)) / halb
        k = ph[stufe * 4:]
        zacken = (9 * math.sin(px / 71.0 + k[0]) + 6 * math.sin(px / 27.0 + k[1]) + 3 * math.sin(px / 9.5 + k[2])
                  + 1.4 * math.sin(px / 3.9 + k[3]))
        absatz = 26 * (math.floor(px / 210.0 + k[0]) % 3 - 1) * min(1.0, d)
        return yb + (-6, 92, 176)[stufe] + zacken * (0.5 + min(1.0, d)) + absatz + (62, 34, 18)[stufe] * d ** 1.25
    for stufe in range(3):
        oben = yb + (-6, 92, 176)[stufe]
        ctx.move_to(x0 - 4, y1 + 4)
        px = x0 - 4
        while px <= x1 + 4:
            y = kante(px, stufe)
            if not ganz:                     # frei stehender Felsblock
                y = min(y1, y + 190 * abs((px - x) / halb) ** 5)
            ctx.line_to(px, y)
            px += 4
        ctx.line_to(x1 + 4, y1 + 4)
        ctx.close_path()
        if stufe:                            # Schlagschatten auf der Stufe dahinter
            pfad = ctx.copy_path()
            for dick in (26, 16, 8):
                ctx.append_path(pfad)
                ctx.set_source_rgba(0.04, 0.03, 0.03, 0.13)
                ctx.set_line_width(dick)
                ctx.stroke()
            ctx.append_path(pfad)
        F.fels(ctx, oben - 14, max(oben + 150, y1), (0.95, 1.10, 1.30)[stufe], (0.60, 0.66, 0.74)[stufe])
        if stil.gras > 0:
            r2 = random.Random(stufe + 5)
            px = x0 + r2.uniform(20, 120)
            while px < x1:
                if abs(px - x) > w * 0.7 and (ganz or abs(px - x) < halb * 0.75):
                    _halme(ctx, s, r2, px, kante(px, stufe) + 3, r2.uniform(14, 44),
                           int(r2.uniform(24, 54) * min(2.0, stil.gras)), herbst, 0.9 + 0.2 * stufe)
                px += r2.uniform(90, 340)


def zeichne(ctx, plan, stil):
    """Land, Fels, Holz und Nadeln; Schilde und Banner kommen danach."""
    herbst = stil.jahreszeit == "herbst"
    s = ctx.clip_extents()
    bg = max(0.4, min(2.2, float(getattr(stil, "blatt_groesse", 1.0) or 1.0)))
    polster, zweige, aeste = _planen(plan, stil, bg)
    m = math.hypot(*ctx.user_to_device_distance(1.0, 0.0)) * 60 * bg
    pixel = 16 if m < 13 else (36 if m < 32 else (80 if m < 76 else (160 if m < 170 else 300)))
    if stil.hintergrund != "keiner":
        _land(ctx, plan, stil, herbst)
    if not Z.nur_baum(stil):
        _anhoehe(ctx, plan, stil, herbst, s)
    # Nadeln zuerst: das Holz liegt immer davor und bleibt zu sehen
    for lagen in polster:
        for ton, liste in enumerate(lagen):
            for x, y, r, dreh, nr in liste:
                if not K._im_bild(s, x, y, r * 1.4 + 6):
                    continue
                f = 2.0 * r / pixel
                ctx.save()
                ctx.translate(x, y)
                ctx.rotate(dreh)
                ctx.scale(f, f)
                ctx.set_source_surface(_bueschel(nr, ton, herbst, pixel), -pixel / 2.0, -pixel / 2.0)
                ctx.paint()
                ctx.restore()
    for pts in zweige:
        if K._im_bild(s, pts[0][0], pts[0][1], 160):
            K._pinsel(ctx, pts, [3.6 - 2.2 * t / (len(pts) - 1) for t in range(len(pts))])
            ctx.set_source_rgb(0.36, 0.205, 0.125)
            ctx.fill()
    dick = []
    for i, a in enumerate(aeste):
        stark = max(Z._breiten(a))
        L, R = Z._kanten(a, 1.6 if stark < 6 else 0.6)
        if not K._band_im_bild(s, L, R):
            continue
        if stark >= 6:
            dick.append((L, R, i))
            continue
        K._flaeche(ctx, L, R)                # dünner Verbindungszweig mit dunklem Rand
        ctx.set_source_rgb(0.12, 0.065, 0.045)
        ctx.set_line_width(1.6)
        ctx.stroke_preserve()
        ctx.set_source_rgb(0.62, 0.36, 0.20)
        ctx.fill()
    for L, R, i in dick:
        _holz(ctx, s, L, R, i, plan)
    L, R = K._stamm_kanten(plan)
    fuss = max(p[1] for p in L)              # der Fuß läuft in den Fels aus
    ctx.save()
    ctx.rectangle(plan.bbox[0], plan.bbox[1], plan.bbox[2] - plan.bbox[0], plan.bbox[3] - plan.bbox[1])
    ctx.clip()
    ctx.push_group()
    _holz(ctx, s, L, R, 77, plan)
    ctx.pop_group_to_source()
    g = cairo.LinearGradient(0, fuss - 46, 0, fuss - 6)
    g.add_color_stop_rgba(0, 0, 0, 0, 1)
    g.add_color_stop_rgba(1, 0, 0, 0, 0)
    if Z.nur_baum(stil):
        ctx.paint()
    else:
        ctx.mask(g)
    ctx.restore()
    for L, R, k, i in K._wurzel_teile(plan, s):
        K._aus_dem_stamm(ctx, L, R, k, lambda: _holz(ctx, s, L, R, i, plan))


def zweig(ctx, x, y, sg, gr, herbst):
    """Kiefernzweig mit Zapfen am Banner."""
    pts = [(x + sg * gr * 1.4 * t, y - gr * 0.45 * math.sin(t * 2.2)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
    K._pinsel(ctx, pts, [gr * 0.11, gr * 0.10, gr * 0.08, gr * 0.06, 0.8])
    ctx.set_source_rgb(*BORKE[2])
    ctx.fill()
    for ton, r in ((0, 0.52), (1, 0.46), (2, 0.36)):
        for j in (1, 3, 4):
            ctx.save()
            ctx.translate(pts[j][0], pts[j][1] - ton * gr * 0.09)
            ctx.scale(gr * r / 80.0, gr * r / 80.0)
            ctx.set_source_surface(_bueschel(j, ton, herbst, 160), -80, -80)
            ctx.paint()
            ctx.restore()
    zx, zy = pts[2][0], pts[2][1] + gr * 0.30
    for j in range(5):
        b = gr * (0.17, 0.21, 0.20, 0.15, 0.08)[j]
        for t in (-0.6, 0.0, 0.6):
            ctx.new_sub_path()
            ctx.arc(zx + b * t, zy - gr * 0.16 + j * gr * 0.085, b * 0.46, 0, 6.3)
            ctx.set_source_rgb(*BORKE[3 if t < 0 else 2])
            ctx.fill_preserve()
            ctx.set_source_rgb(*BORKE[0])
            ctx.set_line_width(gr * 0.012)
            ctx.stroke()
