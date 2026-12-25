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
# Eichen-Stammbaum – gemalte Banner (cairo)
#

"""Eichen-Stammbaum: das Banner als weich fließendes Band, wie mit
Aquarellfarben gemalt.

Das Band ist eine Oberkante (Kurve), die senkrecht nach unten gezogen wird.
Wo die Kurve umkehrt, sieht man seine Rückseite: so entstehen Falten und
Schnecken von selbst, ohne Ecken. Hängende Bahnen sind Bänder quer zu
ihrer Mittellinie."""

import math
import random

import cairo

import eichenbaum_kartusche
import eichenbaum_kunst as K
import eichenbaum_zeichnen as Z

VORN = ((0.985, 0.940, 0.815), (0.870, 0.725, 0.480))      # hell, Schatten
HINTEN = ((0.860, 0.665, 0.470), (0.600, 0.380, 0.255))
TINTE = (0.36, 0.21, 0.11)
KANTE = (0.50, 0.55, 0.33)                                  # Zierstreifen


def _bezier(p0, p1, p2, p3, n=26):
    pts = []
    for j in range(n + 1):
        t = j / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return pts


def _zug(start, *stuecke):
    """Mehrere Bögen hintereinander; jedes Stück sind drei Punkte."""
    pts = [start]
    for a, b, c in stuecke:
        pts += _bezier(pts[-1], a, b, c)[1:]
    return pts


def _schnecke(mx, my, r, windungen, start=-math.pi / 2, flach=0.40, n=90):
    """Flach gesehene Spirale nach innen, beginnt oben."""
    pts = []
    for j in range(n + 1):
        t = j / n
        w = start + t * windungen * 2 * math.pi
        q = r * (1 - 0.80 * t)
        pts.append((mx + math.cos(w) * q, my + math.sin(w) * q * flach))
    return pts


def _mischen(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def _lasur(ctx, rnd, x0, y0, x1, y1, ton, menge, gross):
    """Nass in nass: Farbflecken, die ineinander laufen."""
    farben = ((1.0, 0.985, 0.92), (0.93, 0.73, 0.44), (0.86, 0.60, 0.46),
              (0.74, 0.74, 0.52), (0.97, 0.87, 0.62), ton)
    for _ in range(menge):
        x, y, q = rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.random()
        Z._weich(ctx, x, y, gross * rnd.uniform(0.35, 1.1), rnd.uniform(0.35, 0.8),
                 rnd.uniform(-0.5, 0.5), farben[int(q * len(farben))], rnd.uniform(0.08, 0.24))


def _bahn(ctx, oben, unten, rnd, hinten=False, licht=None, ende=None, zier=True, saum=()):
    """Malt ein Stück Band zwischen zwei Kanten. licht: Helligkeit 0…1 je
    Stützpunkt; ende: Punkte der ausgeschnittenen Spitze; saum: welche
    Enden ("a", "e") eine senkrechte Kontur bekommen."""
    n = len(oben)
    hell, dunkel = HINTEN if hinten else VORN

    def form():
        ctx.move_to(*oben[0])
        for p in oben[1:]:
            ctx.line_to(*p)
        for p in ende or ():
            ctx.line_to(*p)
        for p in reversed(unten):
            ctx.line_to(*p)
        ctx.close_path()

    a = ((oben[0][0] + unten[0][0]) / 2, (oben[0][1] + unten[0][1]) / 2)
    b = ((oben[-1][0] + unten[-1][0]) / 2, (oben[-1][1] + unten[-1][1]) / 2)
    lx, ly = b[0] - a[0], b[1] - a[1]
    l2 = lx * lx + ly * ly or 1.0
    g = cairo.LinearGradient(*a, *b)
    licht = licht or [1.0] * n
    for j in range(0, n, max(1, n // 24)):
        mx, my = (oben[j][0] + unten[j][0]) / 2, (oben[j][1] + unten[j][1]) / 2
        t = ((mx - a[0]) * lx + (my - a[1]) * ly) / l2
        g.add_color_stop_rgb(max(0.0, min(1.0, t)), *_mischen(dunkel, hell, licht[j]))
    g.add_color_stop_rgb(1.0, *_mischen(dunkel, hell, licht[-1]))
    form()
    ctx.set_source(g)
    ctx.fill()

    xs = [p[0] for p in oben + unten]
    ys = [p[1] for p in oben + unten]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    hoch = max(math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(oben, unten))
    ctx.save()
    form()
    ctx.clip()
    _lasur(ctx, rnd, x0, y0, x1, y1, dunkel, int(5 + (x1 - x0) * (y1 - y0) / (hoch * hoch) * 7),
           hoch * 0.75)
    # lange, durchscheinende Pinselzüge in Laufrichtung
    for _ in range(9):
        u, von = rnd.uniform(0.06, 0.94), rnd.uniform(0, 0.7)
        lang, dick, alpha = rnd.uniform(0.2, 0.6), rnd.uniform(0.02, 0.09), rnd.uniform(0.05, 0.13)
        i0, i1 = int(von * (n - 1)), int(min(1.0, von + lang) * (n - 1))
        if i1 - i0 < 3:
            continue
        pts = [(oben[j][0] + (unten[j][0] - oben[j][0]) * u,
                oben[j][1] + (unten[j][1] - oben[j][1]) * u) for j in range(i0, i1 + 1)]
        m = len(pts) - 1
        K._pinsel(ctx, pts, [max(0.3, hoch * dick * math.sin(math.pi * j / m)) for j in range(m + 1)])
        ctx.set_source_rgba(*dunkel, alpha)
        ctx.fill()
    # am Rand sammelt sich die Farbe
    for dick, alpha in ((0.17, 0.10), (0.09, 0.14), (0.035, 0.26)):
        form()
        ctx.set_source_rgba(*_mischen(dunkel, TINTE, 0.35), alpha)
        ctx.set_line_width(hoch * dick)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke()
    if zier:
        for u in (0.115, 0.885):
            pts = [(p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u)
                   for p, q in zip(oben, unten)]
            ph = rnd.uniform(0, 6)
            K._pinsel(ctx, pts, [hoch * (0.022 + 0.008 * math.sin(ph + j * 0.23))
                                 for j in range(len(pts))])
            ctx.set_source_rgba(*_mischen(KANTE, dunkel, 0.45 if hinten else 0.1), 0.50)
            ctx.fill()
    ctx.restore()
    # lebendige Kontur
    dick = max(1.0, hoch * 0.021)
    for k in (oben, unten):
        K._randlinie(ctx, k, rnd, dick, TINTE)
    if ende:
        K._randlinie(ctx, [oben[-1]] + list(ende) + [unten[-1]], rnd, dick, TINTE)
    if "a" in saum:
        K._randlinie(ctx, _bezier(oben[0], oben[0], unten[0], unten[0], 8), rnd, dick, TINTE)
    if "e" in saum and not ende:
        K._randlinie(ctx, _bezier(oben[-1], oben[-1], unten[-1], unten[-1], 8), rnd, dick, TINTE)


def _spitze(o, u, tief):
    """Weich ausgeschnittenes Bandende zwischen oberer und unterer Ecke.
    tief: Vektor vom Ende zurück ins Band."""
    m = ((o[0] + u[0]) / 2 + tief[0], (o[1] + u[1]) / 2 + tief[1])

    def zu(p):
        return (p[0] + tief[0] * 0.30 + (m[0] - p[0]) * 0.10, p[1] + (m[1] - p[1]) * 0.42 + tief[1] * 0.3)

    r1 = _bezier(o, zu(o), (m[0] - tief[0] * 0.12, m[1] - (u[1] - o[1]) * 0.10), m, 12)
    r2 = _bezier(m, (m[0] - tief[0] * 0.12, m[1] + (u[1] - o[1]) * 0.10), zu(u), u, 12)
    return r1[1:] + r2[1:-1]


def _falten(pts, hoehe, seite=0):
    """Zerlegt die Oberkante an den Umkehrpunkten in Vorder- und Rückseiten."""
    teile, start, richtung = [], 0, 0
    for j in range(1, len(pts)):
        d = pts[j][0] - pts[j - 1][0]
        r = 1 if d > 1e-6 else (-1 if d < -1e-6 else richtung)
        if richtung and r != richtung:
            teile.append((start, j - 1))
            start = j - 1
        richtung = r or richtung
    teile.append((start, len(pts) - 1))
    fertig = []
    for nr, (a, b) in enumerate(teile):
        if b - a < 2:
            continue
        o = pts[a:b + 1]
        licht = []
        for j in range(len(o)):
            p, q = o[max(0, j - 1)], o[min(len(o) - 1, j + 1)]
            dx, dy = q[0] - p[0], q[1] - p[1]
            licht.append(min(1.0, (abs(dx) / (math.hypot(dx, dy) or 1.0)) ** 1.5 * 1.05))
        # die Umkehrstelle selbst liegt im weichen Schatten
        fertig.append({"o": o, "u": [(x, y + hoehe) for x, y in o], "licht": licht,
                       "hinten": (nr + seite) % 2 == 1, "a": a > 0, "e": b < len(pts) - 1,
                       "y": sum(p[1] for p in o) / len(o)})
    return fertig


def _haenger(ctx, rnd, mitte, breiten, hinten=False, schatten=0.35):
    """Herabhängende Bahn: Breite quer zur Mittellinie, Wellen als Licht."""
    li, re, licht = [], [], []
    n = len(mitte)
    for j, (x, y) in enumerate(mitte):
        p, q = mitte[max(0, j - 2)], mitte[min(n - 1, j + 2)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        d = math.hypot(dx, dy) or 1.0
        w = breiten[j] / 2
        li.append((x + dy / d * w, y - dx / d * w))
        re.append((x - dy / d * w, y + dx / d * w))
        t = j / (n - 1)
        licht.append(min(1.0, schatten + t * 2.2) * (0.72 + 0.28 * math.cos(math.atan2(dx, dy) * 2.6)))
    p, q = mitte[-4], mitte[-1]
    d = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
    tief = (-(q[0] - p[0]) / d * breiten[-1] * 0.50, -(q[1] - p[1]) / d * breiten[-1] * 0.50)
    m = ((li[-1][0] + re[-1][0]) / 2 + tief[0], (li[-1][1] + re[-1][1]) / 2 + tief[1])
    ende = (_bezier(li[-1], _mischen(li[-1], m, 0.25), _mischen2(li[-1], m, 0.8, tief), m, 10)[1:]
            + _bezier(m, _mischen2(re[-1], m, 0.8, tief), _mischen2(re[-1], m, 0.25, (0, 0)), re[-1], 10)[1:-1])
    _bahn(ctx, li, re, rnd, hinten, licht, ende)


def _mischen2(a, b, t, zug):
    return (a[0] + (b[0] - a[0]) * t + zug[0] * 0.12, a[1] + (b[1] - a[1]) * t + zug[1] * 0.12)


def _zweig(ctx, x, y, sg, gr, stil):
    """Kleiner gemalter Eichenzweig mit Eicheln an der Falte."""
    herbst = stil.jahreszeit == "herbst"
    art = getattr(stil, "art", "eiche")
    if art in K.ANDERE_BAEUME:
        K.anderer_baum(art).zweig(ctx, x, y, sg, gr, herbst)
        return
    eichenzweig(ctx, x, y, sg, gr, herbst)


def eichenzweig(ctx, x, y, sg, gr, herbst):
    """Zweig mit vier Eichenblättern und zwei Eicheln."""
    toene = (((0.84, 0.56, 0.20), (0.74, 0.36, 0.17), (0.66, 0.56, 0.24)) if herbst else
             ((0.45, 0.57, 0.27), (0.33, 0.47, 0.26), (0.58, 0.66, 0.34)))
    pts = _bezier((x, y), (x + sg * gr * 0.5, y - gr * 0.1), (x + sg * gr * 0.9, y - gr * 0.45),
                  (x + sg * gr * 1.35, y - gr * 0.50), 14)
    K._pinsel(ctx, pts, [gr * (0.075 - 0.003 * j) for j in range(len(pts))])
    ctx.set_source_rgb(0.40, 0.28, 0.18)
    ctx.fill()
    for eck, (j, w, l) in enumerate(((14, 1.42, 1.05), (9, 0.55, 0.95), (10, 2.35, 0.90),
                                     (5, 0.25, 0.80))):
        f = toene[eck % 3]
        ctx.save()
        ctx.translate(*pts[j])
        ctx.rotate(sg * w)
        ctx.scale(gr * l, gr * l)
        nr = eck * 11 + (3 if sg > 0 else 8)
        ctx.append_path(K._blatt_pfad(nr, "form"))
        g = cairo.LinearGradient(-0.25, -0.2, 0.3, -0.8)
        g.add_color_stop_rgb(0, *_mischen(f, (0.20, 0.26, 0.18), 0.30))
        g.add_color_stop_rgb(0.55, *f)
        g.add_color_stop_rgb(1, *_mischen(f, (1.0, 0.95, 0.70), 0.45))
        ctx.set_source(g)
        ctx.fill_preserve()
        ctx.set_source_rgba(*_mischen(f, TINTE, 0.55), 0.8)
        ctx.set_line_width(0.028)
        ctx.stroke()
        ctx.append_path(K._blatt_pfad(nr, "adern"))
        ctx.set_source_rgba(*_mischen(f, TINTE, 0.5), 0.6)
        ctx.set_line_width(0.022)
        ctx.stroke()
        ctx.restore()
    for dx, w in ((0.62, 0.35), (0.86, -0.12)):
        Z._eichel(ctx, x + sg * gr * dx, y - gr * 0.22, sg * w, gr * 0.12, gr / 19.0)


def _enden(form, hb):
    """Oberkanten der rechten Seite in Bandhöhen: ab dem Ende des
    Mittelstücks (0, 0) nach außen."""
    if form == "rollen":
        # läuft in eine lockere Schnecke aus
        kurz = _zug((0, 0), ((0.12, 0.0), (0.20, -0.02), (0.30, -0.04)))
        return kurz + _schnecke(0.30, 0.10, 0.36, 1.9, flach=0.39)[1:], False
    if form == "welle":
        falte = _zug((0, 0), ((0.20, 0.02), (0.36, 0.06), (0.32, 0.18)),
                     ((0.27, 0.32), (-0.10, 0.18), (-0.20, 0.26)),
                     ((-0.29, 0.34), (-0.16, 0.44), (0.06, 0.40)),
                     ((0.36, 0.34), (0.62, 0.06), (0.98, 0.10)))
        return falte + _schnecke(0.98, 0.20, 0.25, 1.7, flach=0.40)[1:], False
    if form == "bogen":
        return _zug((0, 0), ((0.17, 0.03), (0.39, 0.14), (0.31, 0.32)),
                    ((0.22, 0.50), (-0.12, 0.36), (-0.22, 0.48)),
                    ((-0.31, 0.58), (-0.16, 0.72), (0.10, 0.70)),
                    ((0.50, 0.67), (0.72, 0.30), (1.02, 0.42)),
                    ((1.18, 0.48), (1.30, 0.66), (1.50, 0.62))), True
    return _zug((0, 0), ((0.20, 0.03), (0.38, 0.08), (0.33, 0.21)),
                ((0.27, 0.36), (-0.14, 0.22), (-0.24, 0.31)),
                ((-0.33, 0.40), (-0.18, 0.52), (0.08, 0.48)),
                ((0.46, 0.42), (0.70, 0.12), (1.02, 0.20)),
                ((1.20, 0.25), (1.32, 0.42), (1.52, 0.36))), True


def _grundbogen(form, hb):
    """So weit ist die Form von sich aus gewölbt."""
    if eichenbaum_kartusche.ist_tafel(form):
        return 0.0
    return {"haengend": 12.0, "schwalbe": 18.0, "bogen": hb * 0.75, "rollen": -hb * 0.30,
            "flatternd": hb * 0.45, "welle": 0.0}.get(form, 10.0)


def bogenhoehe(stil, hw, hb):
    """Wölbung des Bandes: über 0 liegt die Mitte höher als die Enden,
    unter 0 tiefer. Zur Form kommt die eingestellte Biegung hinzu."""
    if eichenbaum_kartusche.ist_tafel(getattr(stil, "banner_form", "")):
        return 0.0                           # Schilde lassen sich nicht biegen
    biegung = max(-1.0, min(1.0, float(getattr(stil, "banner_biegung", 0.0) or 0.0)))
    grund = _grundbogen(getattr(stil, "banner_form", "haengend"), hb)
    if not biegung:
        return grund
    if getattr(stil, "art", "") == "linien":
        grund = 0.0
    return max(-0.42 * hw, min(0.42 * hw, grund + biegung * 0.40 * hw))


def mehrhoehe(stil, breite, hb):
    """So viel ragt das gebogene Band oben und unten weiter hinaus."""
    grund = _grundbogen(getattr(stil, "banner_form", "haengend"), hb)
    bogen = bogenhoehe(stil, breite / 2, hb)
    # hängt die Mitte durch, stehen die Enden samt Laub oben
    laub = hb * 0.3 if bogen < min(0.0, grund) else 0.0
    return max(0.0, abs(bogen) - abs(grund)) / 2 + laub


def mittellinie(stil, banner):
    """Funktion u (-1 links … 1 rechts) -> Höhe der Bandmitte."""
    _cx, cy, breite, hb = banner
    bogen = bogenhoehe(stil, breite / 2, hb)
    welle = getattr(stil, "banner_form", "") == "welle" and getattr(stil, "art", "") != "linien"

    def kurve(u):
        # zu den Falten hin weich auslaufend
        y = cy - bogen * (1 - u * u) + bogen * 0.5
        return y + hb * 0.17 * math.sin(u * 2.5) if welle else y
    return kurve


def zeichne(ctx, text, banner, stil, schrift):
    if eichenbaum_kartusche.ist_tafel(getattr(stil, "banner_form", "")):
        eichenbaum_kartusche.banner(ctx, text, banner, stil, schrift)
        return
    cx, cy, breite, hb = banner
    hw, hb2 = breite / 2, hb / 2
    form = getattr(stil, "banner_form", "haengend") or "haengend"
    kurve = mittellinie(stil, banner)

    n = 80
    oben = [(cx + (2 * j / n - 1) * hw, kurve(2 * j / n - 1) - hb2) for j in range(n + 1)]
    vorne = []
    for sg in (-1, 1):
        rnd = random.Random(41 + sg)
        ex, ey = (cx + sg * hw, kurve(sg) - hb2)
        steig = (kurve(1.0) - kurve(0.98)) / (0.02 * hw) if sg > 0 else \
            (kurve(-1.0) - kurve(-0.98)) / (0.02 * hw)

        if form == "rollen":                 # Rollen stehen immer fast gerade
            steig = max(-0.15, min(0.15, steig))

        def p(x, y):
            return (ex + sg * x * hb, ey + y * hb)

        haengt = form in ("haengend", "flatternd")
        if haengt:
            # Bahnen, die hinter dem Bandende weich herabfallen
            lang = 1.62 if form == "flatternd" else 1.18
            s = 1.0 if form == "flatternd" else 0.62
            innen = _zug(p(-0.10, 0.55), (p(-0.22, 0.85), p(-0.02 - 0.16 * s, 0.75 + 0.3 * s), p(-0.10, lang * 0.78)),
                         (p(-0.16, lang * 0.92), p(-0.30, lang * 0.98), p(-0.34, lang * 1.14)))
            m = len(innen) - 1
            _haenger(ctx, rnd, innen, [hb * (0.42 - 0.08 * j / m) for j in range(m + 1)], True, 0.1)
            if form == "flatternd":
                aussen = _zug(p(0.10, 0.42), (p(0.42, 0.55), p(0.72, 0.70), p(0.50, lang * 0.74)),
                              (p(0.40, lang * 0.95), p(0.62, lang * 1.05), p(0.86, lang * 1.22)))
            else:
                aussen = _zug(p(0.02, 0.36), (p(0.30, 0.42), p(0.46, 0.62), p(0.47, 0.88)),
                              (p(0.48, 1.12), p(0.56, 1.26), p(0.74, 1.40)))
            m = len(aussen) - 1
            _haenger(ctx, rnd, aussen, [hb * (0.62 - 0.14 * j / m) for j in range(m + 1)], False, 0.25)
            falte = _zug((0, 0), ((0.16, 0.02), (0.30, 0.05), (0.27, 0.13)),
                         ((0.23, 0.22), (0.05, 0.18), (-0.12, 0.20)))
            gabel = False
        else:
            falte, gabel = _enden(form, hb)
        pts = [p(x, y + steig * sg * x * max(0.0, 1 - max(0.0, x) * 1.2)) for x, y in falte]
        teile = _falten(pts, hb)
        rest = teile[1:]
        if form == "rollen":
            hinter = [t for t in rest if t["y"] < pts[0][1] + hb * 0.10]
            davor = [t for t in rest if t not in hinter]
        elif form == "welle":
            # erst die Falte, dann die Schnecke am äußeren Ende
            schnecke = rest[2:]
            hinter = sorted(schnecke, key=lambda t: t["y"])
            aus = rest[1] if len(rest) > 1 else None
            unten_ = [t for t in hinter if aus and t["y"] < aus["y"]]
            hinter = unten_ + ([aus] if aus else []) + [t for t in hinter if t not in unten_] + rest[:1]
            davor = []
        else:
            hinter, davor = list(reversed(rest)), []
        if form == "rollen":
            hinter.sort(key=lambda t: t["y"])
            davor.sort(key=lambda t: t["y"])
        for t in hinter:
            letzt = t is teile[-1]
            ende = None
            if letzt and gabel:
                ende = _spitze(t["o"][-1], t["u"][-1], (-sg * hb * 0.34, 0.0))
            # wo das Band unter dem Mittelstück hervorkommt, liegt Schatten
            licht = [l * max(0.25, min(1.0, 0.35 + abs(o[0] - ex) / hb * 0.9))
                     if sg * (o[0] - ex) < hb * 0.75 else l for l, o in zip(t["licht"], t["o"])]
            _bahn(ctx, t["o"], t["u"], rnd, t["hinten"], licht, ende, saum="ae")
        _zweig(ctx, *p(-0.02, 0.10), sg, hb * 0.40, stil)
        # das erste Stück gehört noch zur Vorderseite des Mittelteils
        if sg < 0:
            links = teile[0]["o"]
        else:
            rechts = teile[0]["o"]
        vorne += [(t, rnd) for t in davor]

    ganz = list(reversed(links)) + oben[1:-1] + rechts
    rand = hb * 0.34
    a, b = ganz[0][0], ganz[-1][0]
    licht = [min(1.0, 0.25 + 0.75 * (min(x - a, b - x) / rand) ** 0.6) if min(x - a, b - x) < rand
             else 1.0 for x, _y in ganz]
    _bahn(ctx, ganz, [(x, y + hb) for x, y in ganz], random.Random(40), False, licht, saum="ae")
    for t, rnd in vorne:
        _bahn(ctx, t["o"], t["u"], rnd, t["hinten"], t["licht"], saum="ae")

    titel, unter = stil.banner_text or "", stil.banner_unter or ""
    Z._bogentext(ctx, text, titel, stil.schrift_banner, "Bold Italic", schrift["titel"],
                 cx, hw * 0.90, kurve, schrift["dy_titel"], hw)
    if unter:
        Z._bogentext(ctx, text, unter, schrift["fam_unter"], "Italic", schrift["unter"],
                     cx, hw * 0.72, kurve, schrift["dy_unter"], hw)
