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

Geschwungener Stamm mit graubrauner, oben rötlicher Plattenborke und
trockenen Aststummeln, knickige, fast waagrechte Äste mit breiten, flachen
Nadelschirmen auf einem Granitfelsen, dahinter das weite Land. Borke, Nadeln,
Fels und Land sind gemalte Bilder (werkzeuge/eichenbaum_kiefer_bilder.py)."""

import math
import random

import cairo

import eichenbaum_foto as F
import eichenbaum_kirsche as Kirsche
import eichenbaum_kunst as K
import eichenbaum_zeichnen as Z

# Borke von dunkel nach hell
BORKE = ((0.20, 0.11, 0.10), (0.33, 0.18, 0.14), (0.46, 0.26, 0.18), (0.60, 0.37, 0.25), (0.76, 0.53, 0.37))
# je Ton: Helligkeit der Nadeln – hinten im Schatten, vorn im Licht
NADEL = (0.52, 0.80, 1.06)
VARIANTEN = 12
_BUESCHEL = {}


def _bueschel(nr, ton, herbst, pixel):
    """Vorbereitetes Bildchen: ein Nadelbüschel, Ansatz in der Mitte."""
    k = (nr % VARIANTEN, ton, herbst, pixel)
    s = _BUESCHEL.get(k)
    if s is not None:
        return s
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, pixel, pixel)
    c = cairo.Context(s)
    bild = Z._bild("kiefer_nadeln.png")
    if bild is not None:
        kante = bild.get_height()
        c.save()
        c.scale(pixel / kante, pixel / kante)
        c.rectangle(0, 0, kante, kante)
        c.clip()
        c.set_source_surface(bild, -kante * k[0], 0)
        c.get_source().set_filter(cairo.FILTER_BEST)
        c.paint()
        c.restore()
    c.set_operator(cairo.OPERATOR_ATOP)
    if herbst:
        c.set_source_rgba(0.52, 0.42, 0.14, 0.20)
        c.paint()
    if NADEL[ton] < 1:                       # kühler Schatten
        c.set_source_rgba(0.02, 0.05, 0.05, 1 - NADEL[ton])
    else:                                    # Licht von oben
        g = cairo.LinearGradient(0, 0, 0, pixel)
        g.add_color_stop_rgba(0, 1.0, 0.95, 0.62, 0.20)
        g.add_color_stop_rgba(0.7, 1.0, 0.95, 0.62, 0.0)
        c.set_source(g)
    c.paint()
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


def _borkenton(y, plan):
    """Unten graubraune Borke, nach oben das typische Rotorange."""
    t = (plan.y_boden - y) / max(1.0, plan.y_boden - plan.y_spitze)
    t = max(0.0, min(1.0, (t - 0.06) / 0.42))
    return K._mischen((0.40, 0.30, 0.235), (0.70, 0.395, 0.215), t)


def _holz(ctx, s, L, R, saat, plan):
    """Kiefernborke: das Borkenbild läuft das Holz entlang."""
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
    ctx.set_source_rgb(*[v * 0.85 for v in _borkenton(mitte[1], plan)])
    ctx.paint()
    borke = F.laden("kiefer_borke.jpg")
    if borke is not None and breit * m > 5:
        # schmale Äste zeigen weniger, dafür größere Platten
        anteil = max(0.22, min(1.0, breit / 210.0))
        Z._rinden_band(ctx, L, R, borke, 1 if breit > 60 else 2, 4.0, anteil)
        ys = [p[1] for p in L] + [p[1] for p in R]
        g = cairo.LinearGradient(0, max(ys), 0, min(ys) - 1)
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            y = max(ys) + (min(ys) - max(ys)) * t
            hoch = max(0.0, min(1.0, ((plan.y_boden - y) / max(1.0, plan.y_boden - plan.y_spitze) - 0.10) / 0.45))
            g.add_color_stop_rgba(t, 0.72, 0.36, 0.17, 0.05 + 0.33 * hoch)      # oben rötlich
        ctx.set_source(g)
        ctx.paint()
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


# Fels im Bild kiefer_fels.png: Standort der Kiefer (Anteil der Breite)
STAND = 0.47
_KAMM = []


def _kamm(bild):
    """Oberkante des Felsbildes: Höhe (Bildpunkte) an 101 Stellen."""
    if not _KAMM:
        d, breit = bild.get_data(), bild.get_stride()
        b, h = bild.get_width(), bild.get_height()
        for j in range(101):
            x = min(b - 1, int(j / 100.0 * b))
            _KAMM.append(next((y for y in range(h) if d[y * breit + x * 4 + 3] > 128), h))
    return _KAMM


def _anhoehe(ctx, plan, stil, herbst, s):
    """Der Granitfels, auf dem die Kiefer steht."""
    x, yb, w = plan.stamm_mitte(plan.y_boden), plan.y_boden, plan.w_unten
    bild = Z._bild("kiefer_fels.png")
    if bild is None:
        return
    kamm = _kamm(bild)
    breite = max(w * 7.5, 1250.0)
    f = breite / bild.get_width()
    links, oben = x - STAND * breite, yb - 14 - max(kamm[int(STAND * 100) - 4:int(STAND * 100) + 5]) * f
    ctx.save()
    ctx.rectangle(plan.bbox[0], plan.bbox[1], plan.bbox[2] - plan.bbox[0], plan.bbox[3] - plan.bbox[1])
    ctx.clip()
    ctx.translate(links, oben)
    ctx.scale(f, f)
    ctx.set_source_surface(bild, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint()
    # warmes Abendlicht oben, Schatten nach unten
    g = cairo.LinearGradient(0, 0, 0, bild.get_height())
    g.add_color_stop_rgba(0.0, 1.0, 0.78, 0.50, 0.20)
    g.add_color_stop_rgba(0.30, 0.10, 0.08, 0.07, 0.05)
    g.add_color_stop_rgba(1.0, 0.05, 0.05, 0.06, 0.55)
    ctx.set_source(g)
    ctx.mask_surface(bild, 0, 0)
    ctx.restore()
    if stil.gras > 0:                        # Gras in den Felsritzen neben dem Stamm
        rnd = random.Random(5)
        for t in (-1.55, -1.05, -0.72, 0.70, 1.0, 1.6):
            px = x + w * (t + rnd.uniform(-0.08, 0.08))
            py = oben + kamm[max(0, min(100, int((px - links) / breite * 100)))] * f
            _halme(ctx, s, rnd, px, max(py, yb - 40) + 8, rnd.uniform(16, 40),
                   int(rnd.uniform(24, 54) * min(2.0, stil.gras)), herbst)


def zeichne(ctx, plan, stil):
    """Fels, Holz und Nadeln; Schilde und Banner kommen danach."""
    herbst = stil.jahreszeit == "herbst"
    s = ctx.clip_extents()
    bg = max(0.4, min(2.2, float(getattr(stil, "blatt_groesse", 1.0) or 1.0)))
    polster, zweige, aeste = _planen(plan, stil, bg)
    m = math.hypot(*ctx.user_to_device_distance(1.0, 0.0)) * 60 * bg
    pixel = 16 if m < 13 else (36 if m < 32 else (80 if m < 76 else (160 if m < 170 else 300)))
    if stil.hintergrund != "keiner":         # sonst liegt das Bild schon dahinter
        x0, y0, x1, y1 = plan.bbox
        ctx.set_source_rgb(*((1, 1, 1) if stil.hintergrund == "weiss" else (0.80, 0.84, 0.86)))
        ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
        ctx.fill()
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
