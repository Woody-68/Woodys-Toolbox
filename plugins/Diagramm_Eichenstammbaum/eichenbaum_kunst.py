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
# Eichen-Stammbaum – weitere Zeichenarten (cairo)
#

"""Eichen-Stammbaum: andere Zeichenarten des Baumes (Umrisse in
Schwarz-Weiß, nur Linien und Text, japanische Tusche, Kupferstich, Aquarell,
Scherenschnitt, alte Fotografie).

Die Anordnung kommt unverändert aus eichenbaum_zeichnen; hier wird nur
anders gemalt."""

import math
import random

import cairo

import eichenbaum_zeichnen as Z

FOTO_ARTEN = ("sepia",)
ARTEN = ("eiche", "eiche_gemalt", "kirsche", "bambus", "kiefer", "schwarzweiss", "linien", "tusche", "kupferstich",
         "aquarell", "scherenschnitt", "sepia")

# Papier, Tinte und Tafelfarben der gezeichneten Arten
PALETTE = {
    "schwarzweiss": {"papier": (1, 1, 1), "tinte": (0, 0, 0),
                     "feld": (1, 1, 1), "stamm": (0, 0, 0)},
    "linien": {"papier": (1, 1, 1), "tinte": (0, 0, 0),
               "feld": (1, 1, 1), "stamm": (0, 0, 0)},
    "tusche": {"papier": (0.965, 0.950, 0.910), "tinte": (0.045, 0.045, 0.055),
               "feld": (0.985, 0.975, 0.945), "stamm": (0.72, 0.16, 0.11)},
    "kupferstich": {"papier": (0.955, 0.925, 0.850), "tinte": (0.17, 0.11, 0.07),
                    "feld": (0.980, 0.960, 0.905), "stamm": (0.17, 0.11, 0.07)},
    "aquarell": {"papier": (0.985, 0.978, 0.955), "tinte": (0.24, 0.17, 0.13),
                 "feld": (0.990, 0.965, 0.890), "stamm": (0.62, 0.38, 0.10)},
    "scherenschnitt": {"papier": (0.970, 0.945, 0.885), "tinte": (0.06, 0.055, 0.05),
                       "feld": (0.985, 0.970, 0.930), "stamm": (0.06, 0.055, 0.05)},
}


# ---------------------------------------------------------------------------
# Umfärben fertiger Zeichnungen
# ---------------------------------------------------------------------------

def getoent(ctx, malen, saettigung=1.0, farbe=None, staerke=1.0, mal=None, kontrast=0.0,
            heller=0.0):
    """Führt malen() aus und färbt nur das Gemalte um: entsättigt es
    (saettigung = Anteil, der wegfällt), gibt ihm einen Farbton (farbe) und
    dunkelt es mit einer Farbe oder einem Verlauf ab (mal). heller hellt
    auf: Lichter stark, dunkle Furchen kaum (mehr Zeichnung im Holz)."""
    ctx.save()
    ctx.push_group()
    ctx.push_group()
    malen()
    bild = ctx.pop_group()
    ctx.set_source(bild)
    ctx.paint()
    if saettigung > 0:
        ctx.set_operator(cairo.OPERATOR_HSL_SATURATION)
        ctx.set_source_rgba(0.5, 0.5, 0.5, saettigung)
        ctx.mask(bild)
    if heller > 0:
        ctx.set_operator(cairo.OPERATOR_COLOR_DODGE)
        ctx.set_source_rgb(heller, heller, heller)
        ctx.mask(bild)
    if farbe is not None:
        ctx.set_operator(cairo.OPERATOR_HSL_COLOR)
        ctx.set_source_rgba(*farbe, staerke)
        ctx.mask(bild)
    if kontrast > 0:
        ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
        ctx.push_group()
        ctx.set_operator(cairo.OPERATOR_OVER)
        ctx.set_source(bild)
        ctx.paint()
        ctx.set_operator(cairo.OPERATOR_HSL_SATURATION)
        ctx.set_source_rgb(0.5, 0.5, 0.5)
        ctx.mask(bild)
        ctx.pop_group_to_source()
        ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
        ctx.paint_with_alpha(kontrast)
    if mal is not None:
        ctx.set_operator(cairo.OPERATOR_MULTIPLY)
        if isinstance(mal, tuple):
            ctx.set_source_rgb(*mal)
        else:
            ctx.set_source(mal)
        ctx.mask(bild)
    ctx.pop_group_to_source()
    ctx.paint()
    ctx.restore()


# Baumarten, die sich an die Farben des Hintergrundbildes angleichen lassen
# (die anderen haben mit Absicht nur ihre eigenen ein, zwei Töne)
ANGLEICHBAR = ("eiche", "eiche_gemalt", "kirsche", "bambus", "kiefer", "aquarell")


def bildfarbe(plan, malen):
    """Mittlere Farbe des Hintergrunds, den malen(ctx) zeichnet. Der untere Teil
    zählt mehr als der Himmel. Hängt nie vom sichtbaren Ausschnitt ab."""
    x0, y0, x1, y1 = plan.bbox
    b, h = 60, 60
    f = cairo.ImageSurface(cairo.FORMAT_RGB24, b, h)
    c = cairo.Context(f)
    c.scale(b / (x1 - x0), h / (y1 - y0))
    c.translate(-x0, -y0)
    malen(c)
    f.flush()
    d, breit = bytes(f.get_data()), f.get_stride()
    summe, n = [0.0, 0.0, 0.0], 0.0
    for y in range(h):
        g = 0.4 + 0.6 * y / (h - 1.0)
        zeile = d[y * breit:y * breit + 4 * b]
        for k in range(3):
            summe[k] += g * sum(zeile[2 - k::4])
        n += g * b
    return tuple(w / n / 255.0 for w in summe)


def angeglichen(ctx, plan, stil, malen):
    """Führt malen() aus und stimmt das Gemalte auf stil.umgebung ab, das ist
    (Farbe des Hintergrunds, Stärke 0 … 1). Ohne umgebung bleibt alles, wie es ist."""
    umgebung = getattr(stil, "umgebung", None)
    if not umgebung:
        malen()
        return
    farbe, stark = umgebung
    hell = 0.30 * farbe[0] + 0.59 * farbe[1] + 0.11 * farbe[2]
    x0, y0, x1, y1 = plan.bbox
    ctx.save()
    ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
    ctx.clip()
    ctx.push_group()
    ctx.save()
    malen()
    ctx.restore()
    if hell > 0.45:                          # helles Bild: Dunst liegt auch vor dem Baum
        ctx.set_operator(cairo.OPERATOR_ATOP)
        ctx.set_source_rgba(*farbe, min(0.26, (hell - 0.45) * 0.9) * stark)
        ctx.paint()
    bild = ctx.pop_group()
    # Umfärben auf schwarzem, deckendem Grund und danach zum ausgesparten
    # Hintergrund addieren: so bekommen weiche Ränder keinen hellen Saum.
    # Das geht nur, weil darunter immer ein deckendes Bild liegt.
    ctx.push_group()
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    ctx.set_source(bild)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_HSL_COLOR)   # Laub und Holz bleiben unterscheidbar
    ctx.set_source_rgba(*farbe, 0.55 * stark)
    ctx.paint()
    if hell < 0.45:                          # dunkles Bild: der Baum steht im selben Dämmerlicht
        ctx.set_operator(cairo.OPERATOR_MULTIPLY)
        ab = min(0.45, (0.45 - hell) * 1.4) * stark
        spitze = max(max(farbe), 0.01)
        ctx.set_source_rgb(*[1.0 - ab * (1.25 - 0.5 * k / spitze) for k in farbe])
        ctx.paint()
    neu = ctx.pop_group()
    ctx.set_source_rgb(0, 0, 0)
    ctx.set_operator(cairo.OPERATOR_DEST_OUT)
    ctx.mask(bild)
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.set_source(neu)
    ctx.paint()
    ctx.restore()


def silhouette(ctx, malen, farbe):
    """Alles, was malen() zeichnet, einfarbig."""
    ctx.save()
    ctx.push_group()
    malen()
    bild = ctx.pop_group()
    ctx.set_source_rgb(*farbe)
    ctx.mask(bild)
    ctx.restore()


def fotos_getoent(ctx, stil, malen):
    """Fotos passend zur Baumart (Schwarz-Weiß und Sepia auch die Fotos)."""
    art = getattr(stil, "art", "eiche")
    if art in ("schwarzweiss", "linien"):
        getoent(ctx, malen, 1.0)
    elif art == "sepia":
        getoent(ctx, malen, 1.0, (0.53, 0.44, 0.31))
    else:
        malen()


def bild_getoent(ctx, stil, malen):
    """Gewähltes Hintergrundbild passend zur Baumart färben."""
    fotos_getoent(ctx, stil, malen)


# ---------------------------------------------------------------------------
# Einstieg
# ---------------------------------------------------------------------------

# eigene Baumarten in eigenen Dateien
ANDERE_BAEUME = ("kirsche", "bambus", "kiefer", "eiche_gemalt")


def anderer_baum(art):
    """Das Modul, das diese Baumart malt."""
    return _BAUM_MODULE[art]


def zeichne(ctx, plan, stil, fotos=True):
    art = stil.art
    if art in ANDERE_BAEUME:
        if art == "eiche_gemalt":            # gleicht nur das Bild an, nicht die Linien
            anderer_baum(art).zeichne(ctx, plan, stil)
        else:
            angeglichen(ctx, plan, stil, lambda: anderer_baum(art).zeichne(ctx, plan, stil))
        Z._zeichne_tafeln(ctx, plan, stil)
    elif art in FOTO_ARTEN:
        _foto_art(ctx, plan, stil, art)
    else:
        _gezeichnet(ctx, plan, stil, art)
    if fotos:
        Z._fotos(ctx, plan, stil)
    if stil.rahmen and stil.hintergrund != "keiner":
        rahmen(ctx, plan, art)


def rahmen(ctx, plan, art):
    """Zierrahmen um das ganze Bild, passend zur Baumart."""
    x0, y0, x1, y1 = plan.bbox
    farbe, linien = {
        "eiche": ((0.42, 0.28, 0.14), ((14, 3.0), (20, 1.0))),
        "eiche_gemalt": ((0.42, 0.28, 0.14), ((14, 3.0), (20, 1.0))),
        "kirsche": ((0.99, 0.96, 0.95), ((14, 3.0), (20, 1.0))),
        "kiefer": ((0.97, 0.94, 0.85), ((14, 3.0), (20, 1.0))),
        "bambus": ((0.55, 0.42, 0.20), ((14, 3.0), (20, 1.0))),
        "schwarzweiss": ((0, 0, 0), ((14, 2.0), (20, 0.8))),
        "linien": ((0, 0, 0), ((16, 1.2),)),
        "sepia": ((0.35, 0.23, 0.12), ((14, 3.0), (20, 1.0))),
        "tusche": (PALETTE["tusche"]["tinte"], ((16, 2.2),)),
        "kupferstich": (PALETTE["kupferstich"]["tinte"], ((12, 1.0), (17, 4.0), (22, 1.0))),
        "aquarell": ((0.52, 0.42, 0.33), ((16, 1.4),)),
        "scherenschnitt": (PALETTE["scherenschnitt"]["tinte"], ((12, 12.0), (24, 1.6))),
    }[art]
    ctx.set_source_rgb(*farbe)
    for ab, dick in linien:
        ctx.set_line_width(dick)
        ctx.rectangle(x0 + ab, y0 + ab, x1 - x0 - 2 * ab, y1 - y0 - 2 * ab)
        ctx.stroke()


def _sepia_licht(ctx, plan):
    """Klares Seitenlicht auf dem Holz der alten Fotografie: tiefe Schatten
    und eine scharfe dunkle Kante."""
    s = ctx.clip_extents()
    dunkel = (0.12, 0.075, 0.035)
    lagen = ((0.50, 0.14), (0.60, 0.18), (0.70, 0.24), (0.80, 0.30), (0.90, 0.34))
    SL, SR = _stamm_kanten(plan)
    r = _raster(plan)

    def hell(L, R, saat, staerke, auslauf=None):
        # hellt nur die Rippen der Rinde auf, die Furchen bleiben dunkel
        seite = _lichtseite(L, R)
        ctx.set_operator(cairo.OPERATOR_OVERLAY)
        _schattenlagen(ctx, L, R, random.Random(saat), lambda u: seite(1.0 - u), (1.0, 0.95, 0.86),
                       [(u, a * staerke) for u, a in ((0.36, 0.30), (0.48, 0.32), (0.60, 0.34), (0.74, 0.30))], auslauf)
        ctx.set_operator(cairo.OPERATOR_OVER)

    def kante(L, R, saat, frei=None):
        breit = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(L, R))
        rnd = random.Random(saat)
        for k in (L, R):
            _randlinie(ctx, k, rnd, min(3.4, 1.3 + breit * 0.014), dunkel, frei, 0.0)
    ctx.save()                               # die Äste enden am Stamm
    ctx.rectangle(s[0] - 5, s[1] - 5, s[2] - s[0] + 10, s[3] - s[1] + 10)
    _flaeche(ctx, SL, SR)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ctx.clip()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    for art, L, R, i in _holz_teile(plan, s):
        if art != "ast":
            continue
        ctx.save()
        _flaeche(ctx, L, R)
        ctx.clip()
        hell(L, R, i + 500, 0.6)
        _schattenlagen(ctx, L, R, random.Random(i), _lichtseite(L, R), dunkel, lagen)
        ctx.restore()
        kante(L, R, i)
    ctx.restore()
    # Stamm: der Schatten läuft zum Fuß hin weich aus
    fuss = max(p[1] for p in SL)
    ctx.save()
    _flaeche(ctx, SL, SR)
    ctx.clip()
    hell(SL, SR, 79, 1.0, (fuss - 230, fuss - 40))
    ctx.restore()
    ctx.save()
    ctx.rectangle(plan.bbox[0], plan.bbox[1], plan.bbox[2] - plan.bbox[0], plan.bbox[3] - plan.bbox[1])
    ctx.clip()
    ctx.push_group()
    ctx.save()
    _flaeche(ctx, SL, SR)
    ctx.clip()
    _schattenlagen(ctx, SL, SR, random.Random(77), _lichtseite(SL, SR), dunkel, lagen)
    ctx.restore()
    kante(SL, SR, 78, lambda x, y: _verdeckt(r, x, y))
    ctx.pop_group_to_source()
    g = cairo.LinearGradient(0, fuss - 190, 0, fuss - 30)
    g.add_color_stop_rgba(0, 0, 0, 0, 1)
    g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.mask(g)
    ctx.restore()


SEPIA = (0.53, 0.44, 0.31)


def _sepia_rand(plan):
    """Zum Rand hin dunkler, wie bei alten Abzügen."""
    x0, y0, x1, y1 = plan.bbox
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = math.hypot(x1 - x0, y1 - y0) / 2
    rand = cairo.RadialGradient(cx, cy, r * 0.45, cx, cy, r)
    rand.add_color_stop_rgb(0, 1, 1, 1)
    rand.add_color_stop_rgb(1, 0.80, 0.74, 0.65)
    return rand


def _foto_art(ctx, plan, stil, art):
    x0, y0, x1, y1 = plan.bbox
    if art == "sepia":
        braun = SEPIA

        def alles():
            # Papier, Holz, Laub und Tafeln getrennt entwickeln, sonst
            # verschwimmt alles in Braun
            def grund():
                Z._hintergrund(ctx, plan, stil)
                Z._boden(ctx, plan)
            if stil.hintergrund != "keiner":
                getoent(ctx, grund, 1.0, braun, kontrast=0.25)
            def teil(**was):
                aus = {"boden": False, "holz": False, "laub": False, "eicheln": False}
                aus.update(was)
                return lambda: Z._zeichne_baum(ctx, plan, stil, **aus)
            getoent(ctx, teil(holz=True), 1.0, braun, kontrast=0.8, heller=0.36)
            _sepia_licht(ctx, plan)
            # hinten dunkle, vorn helle Blätter: jedes hebt sich ab
            getoent(ctx, teil(laub=lambda i: i % 5 < 2), 1.0, braun, kontrast=0.8, mal=(0.50, 0.48, 0.46))
            getoent(ctx, teil(laub=lambda i: i % 5 >= 2), 1.0, braun, kontrast=0.9, heller=0.56)
            getoent(ctx, teil(eicheln=True), 1.0, braun, kontrast=0.5, heller=0.15)
            getoent(ctx, lambda: Z._zeichne_tafeln(ctx, plan, stil), 1.0, braun,
                    kontrast=0.35)
        getoent(ctx, alles, 1.0, braun, mal=_sepia_rand(plan))
        return


# ---------------------------------------------------------------------------
# Gemeinsames der gezeichneten Arten
# ---------------------------------------------------------------------------

def _sicht(ctx):
    return ctx.clip_extents()


def _im_bild(s, x, y, r):
    return s[0] - r <= x <= s[2] + r and s[1] - r <= y <= s[3] + r


def sichtfeld(plan, linien):
    """Hilfe, um Verbindungsäste von Laub freizuhalten.

    linien: Listen von (x, y, Breite) entlang der Äste. Liefert zwei
    Funktionen: tafel_in(x0, y0, x1, y1) – liegt dort ein Schild? – und
    frei(x, y, r) – ist im Umkreis r kein sichtbares Stück Ast?"""
    raster, wege = {}, {}
    for t in plan.schilde:
        t = (t[0], t[1], t[0] + t[2], t[1] + t[3])
        for gx in range(int(t[0] // 200), int(t[2] // 200) + 1):
            for gy in range(int(t[1] // 200), int(t[3] // 200) + 1):
                raster.setdefault((gx, gy), []).append(t)

    def tafel_in(x0, y0, x1, y1):
        return any(t[0] < x1 and t[2] > x0 and t[1] < y1 and t[3] > y0
                   for gx in range(int(x0 // 200), int(x1 // 200) + 1)
                   for gy in range(int(y0 // 200), int(y1 // 200) + 1)
                   for t in raster.get((gx, gy), ()))
    dickste = 0.0
    for linie in linien:
        for (x, y, w), (xb, yb, _w) in zip(linie, linie[1:]):
            n = max(1, int(math.hypot(xb - x, yb - y) / 8))
            dickste = max(dickste, w / 2)
            for t in range(n):
                px, py = x + (xb - x) * t / n, y + (yb - y) * t / n
                if not tafel_in(px, py, px, py):
                    wege.setdefault((int(px // 60), int(py // 60)), []).append((px, py, w / 2))

    def frei(x, y, r):
        weit = r + dickste
        return not any(math.hypot(px - x, py - y) < r + hw
                       for gx in range(int((x - weit) // 60), int((x + weit) // 60) + 1)
                       for gy in range(int((y - weit) // 60), int((y + weit) // 60) + 1)
                       for px, py, hw in wege.get((gx, gy), ()))
    return tafel_in, frei


def _band_im_bild(s, L, R, rand=12):
    xs = [p[0] for p in L] + [p[0] for p in R]
    ys = [p[1] for p in L] + [p[1] for p in R]
    return (max(xs) >= s[0] - rand and min(xs) <= s[2] + rand
            and max(ys) >= s[1] - rand and min(ys) <= s[3] + rand)


def _flaeche(ctx, L, R):
    ctx.move_to(*L[0])
    for p in L[1:]:
        ctx.line_to(*p)
    for p in reversed(R):
        ctx.line_to(*p)
    ctx.close_path()


def _stamm_kanten(plan):
    poly = plan.stamm_poly
    h = len(poly) // 2
    return list(poly[:h]), list(reversed(poly[h:]))[:h]


def _punkt(L, R, u, i):
    i = max(0.0, min(len(L) - 1.001, i))
    j = int(i)
    f = i - j
    lx = L[j][0] + (L[j + 1][0] - L[j][0]) * f
    ly = L[j][1] + (L[j + 1][1] - L[j][1]) * f
    rx = R[j][0] + (R[j + 1][0] - R[j][0]) * f
    ry = R[j][1] + (R[j + 1][1] - R[j][1]) * f
    return lx + (rx - lx) * u, ly + (ry - ly) * u


def _pinsel(ctx, pts, dicken):
    """Pinselstrich mit wechselnder Dicke."""
    n = len(pts)
    if n < 2:
        return
    li, re = [], []
    for j, (x, y) in enumerate(pts):
        a, b = pts[max(0, j - 1)], pts[min(n - 1, j + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        w = dicken[j] / 2
        li.append((x - dy / d * w, y + dx / d * w))
        re.append((x + dy / d * w, y - dx / d * w))
    _flaeche(ctx, li, re)


def _lauf(L, R):
    """Mittlerer Abstand zweier Stützpunkte entlang des Bandes."""
    weg = 0.0
    for j in range(1, len(L)):
        weg += math.hypot((L[j][0] + R[j][0] - L[j - 1][0] - R[j - 1][0]) / 2,
                          (L[j][1] + R[j][1] - L[j - 1][1] - R[j - 1][1]) / 2)
    return max(0.5, weg / max(1, len(L) - 1)), weg


def _striche(ctx, s, L, R, rnd, anzahl, farbe, breite, lang, alpha, schatten=None, zittern=0.02):
    """Trockene Pinselstriche in Wuchsrichtung. schatten(u) = wie
    wahrscheinlich und wie kräftig der Strich quer über das Band ist."""
    d, _weg = _lauf(L, R)
    n = len(L)
    mitte = n // 2
    quer = math.hypot(L[mitte][0] - R[mitte][0], L[mitte][1] - R[mitte][1])
    zittern = min(zittern, 1.6 / max(20.0, quer))      # breites Holz: ruhige Züge
    for _ in range(anzahl):
        u = rnd.random()
        i = rnd.uniform(-2, n)
        m = rnd.uniform(*lang) / d
        w = rnd.uniform(*breite)
        a = rnd.uniform(*alpha)
        saat = rnd.random()
        k = schatten(u) if schatten else 1.0
        if saat > k + 0.15:
            continue
        x, y = _punkt(L, R, u, i + m / 2)
        if not _im_bild(s, x, y, m * d):
            continue
        r2 = random.Random(saat)
        teile = max(4, min(16, int(m * d / 9)))
        pts, dick = [], []
        for t in range(teile + 1):
            f = t / teile
            u = max(0.01, min(0.99, u + r2.uniform(-zittern, zittern)))
            pts.append(_punkt(L, R, u, i + m * f))
            dick.append(max(0.15, w * math.sin(math.pi * (0.06 + 0.9 * f)) ** 0.6
                            * r2.uniform(0.65, 1.1)))
        _pinsel(ctx, pts, dick)
        ctx.set_source_rgba(*farbe, a * (0.45 + 0.55 * k))
        ctx.fill()


def _raster(plan):
    """Wo Äste und Wurzeln liegen: dort bekommt der Stamm keine Randlinie."""
    r = getattr(plan, "_kunst_raster", None)
    if r is None:
        r = {}
        for a in plan.aeste + plan.wurzeln + getattr(plan, "wurzeln_vorn", []):
            if a.get("zweig"):
                continue
            for (x, y), b in zip(a["punkte"], Z._breiten(a)):
                r.setdefault((int(x // 40), int(y // 40)), []).append((x, y, b / 2 + 3))
        plan._kunst_raster = r
    return r


def _verdeckt(r, x, y):
    for gx in range(int(x // 40) - 1, int(x // 40) + 2):
        for gy in range(int(y // 40) - 1, int(y // 40) + 2):
            for ax, ay, b in r.get((gx, gy), ()):
                if (ax - x) ** 2 + (ay - y) ** 2 < b * b:
                    return True
    return False


def _randlinie(ctx, pts, rnd, dicke, farbe, frei=None, luecke=0.0):
    """Umriss als lebendige Linie; frei(x, y) = True lässt sie aussetzen."""
    zug, dick = [], []
    phase, aus = rnd.uniform(0, 6), 0
    for j, (x, y) in enumerate(pts):
        d = dicke * (0.62 + 0.30 * math.sin(phase + j * 0.31) + rnd.uniform(-0.14, 0.14))
        if aus == 0 and rnd.random() < luecke:
            aus = rnd.randint(1, 3)
        weg = aus > 0 or (frei is not None and frei(x, y))
        aus = max(0, aus - 1)
        if weg:
            if len(zug) > 1:
                dick[0] = dick[-1] = 0.3
                _pinsel(ctx, zug, dick)
            zug, dick = [], []
            continue
        zug.append((x, y))
        dick.append(max(0.3, d))
    if len(zug) > 1:
        dick[0] = dick[-1] = 0.3
        _pinsel(ctx, zug, dick)
    ctx.set_source_rgb(*farbe)
    ctx.fill()


_PFADE = {}


def _blatt_pfad(nr, was):
    """Blattformen einmal als Pfad vorbereiten (Länge 1, Spitze nach oben)."""
    k = (nr % 36, was)
    p = _PFADE.get(k)
    if p is None:
        rechts, m_r = Z._BLATT_FORMEN[nr % 6]
        links, m_l = Z._BLATT_FORMEN[(nr // 6 + 1) % 6]
        c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1))
        c.set_tolerance(0.002)
        if was == "form":
            c.move_to(0, 0.12)
            c.line_to(0.012, 0)
            for x, y in rechts:
                c.line_to(x * 0.68, y)
            for x, y in reversed(links):
                c.line_to(-x * 0.68, y)
            c.line_to(-0.012, 0)
            c.close_path()
        elif was == "adern":
            c.move_to(0, 0.10)
            c.curve_to(0.02, -0.35, -0.02, -0.65, 0, -0.93)
            for mitten, sx in ((m_r, 1), (m_l, -1)):
                for t in mitten[:-1]:
                    c.move_to(0, -max(0.0, t - 0.10))
                    c.line_to(sx * 0.15, -t - 0.06)
        else:                                   # Schraffur der Schattenseite
            for j in range(6, len(links) - 4, 9):
                x, y = links[j]
                c.move_to(-x * 0.62, y)
                c.line_to(-x * 0.10, y + 0.07)
        p = c.copy_path()
        _PFADE[k] = p
    return p


def _blaetter(ctx, plan, stil, s, malen):
    """Ruft malen(nr, ton) für jedes sichtbare Blatt auf; das Blatt liegt
    dabei im Einheitsmaß (Länge 1). ton ist je Blatt fest zwischen 0 und 1."""
    bg = max(0.3, min(2.5, float(getattr(stil, "blatt_groesse", 1.0) or 1.0)))
    for i, (x, y, l, w, _nr, _licht) in enumerate(plan.blaetter):
        l *= bg
        if not _im_bild(s, x, y, l + 6):
            continue
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(w + math.pi / 2)
        ctx.scale(l, l)
        malen(i * 7 % 36, (i * 0.6180339) % 1.0)
        ctx.restore()


def _herbst(stil):
    return stil.jahreszeit == "herbst"


def _eicheln(ctx, plan, stil, s, farbe=None):
    eg = max(0.3, min(3.0, float(getattr(stil, "eichel_groesse", 1.0) or 1.0)))
    for x, y, w, stiel, gr in plan.eicheln:
        if _im_bild(s, x, y, 50 * eg):
            Z._eichel(ctx, x, y, w, stiel * eg, gr * eg)


def _papier_grund(ctx, plan, stil, farbe):
    """Füllt den Hintergrund; False = nichts weiter auf das Papier malen."""
    x0, y0, x1, y1 = plan.bbox
    if stil.hintergrund == "keiner":
        return False
    ctx.set_source_rgb(*((1, 1, 1) if stil.hintergrund == "weiss" else farbe))
    ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
    ctx.fill()
    return stil.hintergrund != "weiss"


def _holz_teile(plan, s):
    """(Art, linke Kante, rechte Kante, Nummer) aller sichtbaren Hölzer."""
    teile = []
    for i, a in enumerate(plan.aeste):
        L, R = Z._kanten(a)
        if _band_im_bild(s, L, R):
            teile.append(("zweig" if a.get("zweig") or max(Z._breiten(a)) < 6 else "ast", L, R, i))
    return teile


def _wurzel_teile(plan, s):
    teile = []
    for i, a in enumerate(plan.wurzeln + getattr(plan, "wurzeln_vorn", [])):
        L, R = Z._kanten(a)
        k = a.get("innen", 0)
        if _band_im_bild(s, L, R):
            teile.append((L, R, k, 5000 + i))
    return teile


def _aus_dem_stamm(ctx, L, R, k, malen):
    """Malt eine Wurzel; ihr Anfang blendet weich in den Stamm über."""
    if k <= 1 or k >= len(L):
        malen()
        return
    ctx.save()
    Z._clip_auf(ctx, L + R, 14)
    ctx.push_group()
    malen()
    ctx.pop_group_to_source()
    a = ((L[0][0] + R[0][0]) / 2, (L[0][1] + R[0][1]) / 2)
    b = ((L[k][0] + R[k][0]) / 2, (L[k][1] + R[k][1]) / 2)
    m = cairo.LinearGradient(*a, *b)
    m.add_color_stop_rgba(0.10, 0, 0, 0, 0.0)
    m.add_color_stop_rgba(0.60, 0, 0, 0, 0.45)
    m.add_color_stop_rgba(1.0, 0, 0, 0, 1.0)
    ctx.mask(m)
    ctx.restore()


def _spalt_form(ctx, plan):
    sp = plan.spalt
    if not sp:
        return False
    _flaeche(ctx, sp["links"], sp["rechts"])
    return True


def _gezeichnet(ctx, plan, stil, art):
    s = _sicht(ctx)
    if art == "linien":
        _papier_grund(ctx, plan, stil, (1, 1, 1))
        _linien(ctx, plan, stil, s)
        return
    text = Z._Text(ctx)
    pal = PALETTE[art]
    if _papier_grund(ctx, plan, stil, pal["papier"]):
        {"tusche": _washi, "kupferstich": _buetten, "aquarell": _aquarellpapier,
         "scherenschnitt": lambda *_a: None, "schwarzweiss": lambda *_a: None}[art](ctx, plan, stil)
    malen = {"tusche": _tusche, "kupferstich": _stich, "aquarell": _aquarell,
             "scherenschnitt": _schnitt, "schwarzweiss": _umrisse}[art]
    angeglichen(ctx, plan, stil, lambda: malen(ctx, plan, stil, s, pal))
    _tafeln(ctx, text, plan, stil, s, art, pal)
    if art == "tusche":
        _siegel(ctx, text, plan, stil)


# ---------------------------------------------------------------------------
# Japanische Tuschezeichnung
# ---------------------------------------------------------------------------

def _washi(ctx, plan, stil):
    x0, y0, x1, y1 = plan.bbox
    b, h = x1 - x0, y1 - y0
    s = _sicht(ctx)
    rnd = random.Random(stil.zufall + 21)
    # blasse rote Sonne
    r = min(b, h) * 0.13
    sx, sy = x0 + b * 0.79, y0 + h * 0.20
    g = cairo.LinearGradient(0, sy - r, 0, sy + r)
    g.add_color_stop_rgba(0, 0.80, 0.23, 0.15, 0.62)
    g.add_color_stop_rgba(0.6, 0.83, 0.32, 0.22, 0.44)
    g.add_color_stop_rgba(1, 0.86, 0.45, 0.33, 0.10)
    ctx.set_source(g)
    ctx.arc(sx, sy, r, 0, 2 * math.pi)
    ctx.fill()
    # ferne Berge, nach unten im Nebel verschwindend
    for ebene, (basis, hoch, alpha) in enumerate(((0.60, 0.22, 0.13), (0.70, 0.17, 0.17),
                                                  (0.80, 0.11, 0.20))):
        yb = y0 + h * basis
        n = 90
        ph = [rnd.uniform(0, 6.3) for _ in range(5)]
        kamm = []
        for j in range(n + 1):
            t = j / n
            q = (0.50 * math.sin(t * 5.1 + ph[0]) + 0.28 * math.sin(t * 11.3 + ph[1])
                 + 0.14 * math.sin(t * 23 + ph[2]) + 0.06 * math.sin(t * 57 + ph[3]))
            kamm.append((x0 + b * t, yb - h * hoch * max(0.0, 0.45 + q * 0.75)))
        ctx.move_to(x0, yb)
        for p in kamm:
            ctx.line_to(*p)
        ctx.line_to(x1, yb)
        ctx.close_path()
        g = cairo.LinearGradient(0, yb - h * hoch, 0, yb)
        g.add_color_stop_rgba(0, 0.30, 0.34, 0.38, alpha)
        g.add_color_stop_rgba(0.55, 0.36, 0.40, 0.44, alpha * 0.55)
        g.add_color_stop_rgba(0.93, 0.4, 0.44, 0.48, 0)
        g.add_color_stop_rgba(1, 0.4, 0.44, 0.48, 0)
        ctx.set_source(g)
        ctx.fill()
    # Papierfasern
    ctx.set_line_width(0.7)
    for _ in range(int(min(2600, b * h / 9000))):
        x, y, w = rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(0, 6.3)
        l, k, a = rnd.uniform(8, 34), rnd.uniform(-9, 9), rnd.uniform(0.05, 0.16)
        hell = rnd.random() < 0.6
        if not _im_bild(s, x, y, 40):
            continue
        ctx.move_to(x, y)
        ctx.curve_to(x + math.cos(w) * l * 0.3 + k, y + math.sin(w) * l * 0.3,
                     x + math.cos(w) * l * 0.7, y + math.sin(w) * l * 0.7 + k,
                     x + math.cos(w) * l, y + math.sin(w) * l)
        ctx.set_source_rgba(*((1, 1, 1) if hell else (0.55, 0.47, 0.34)), a * (3 if hell else 1))
        ctx.stroke()


def _lichtseite(L, R):
    """Funktion u -> Lage quer über das Holz: 0 = Lichtseite, 1 = Schatten.
    Der Schatten liegt rechts, bei waagrechten Ästen unten."""
    dx, dy = L[-1][0] - L[0][0], L[-1][1] - L[0][1]
    mitte = len(L) // 2
    k = 1 if abs(dx) > abs(dy) else 0
    if L[mitte][k] > R[mitte][k]:
        return lambda u: 1.0 - u
    return lambda u: u


def _schattenlagen(ctx, L, R, rnd, seite, farbe, lagen, auslauf=None):
    """Übereinander gemalte Schatten; lagen = (ab wo quer, Deckkraft).
    auslauf = (y0, y1): dazwischen verlieren sie sich nach unten."""
    ph = [rnd.uniform(0, 6.3) for _ in range(3)]
    for lage, (ab_u, alpha) in enumerate(lagen):
        innen, aussen = [], []
        for q in range(len(L)):
            u = ab_u + 0.055 * math.sin(q * 0.31 + ph[lage % 3]) + 0.03 * math.sin(q * 0.83 + ph[lage % 3 - 1])
            for ziel, uu in ((innen, u), (aussen, 1.0)):
                t = seite(uu)
                ziel.append((L[q][0] + (R[q][0] - L[q][0]) * t, L[q][1] + (R[q][1] - L[q][1]) * t))
        _flaeche(ctx, innen, aussen)
        if auslauf:
            g = cairo.LinearGradient(0, auslauf[0], 0, auslauf[1])
            g.add_color_stop_rgba(0, *farbe, alpha)
            g.add_color_stop_rgba(1, *farbe, 0)
            ctx.set_source(g)
        else:
            ctx.set_source_rgba(*farbe, alpha)
        ctx.fill()


def _tusche_holz(ctx, s, L, R, rnd, pal, frei=None, ab=0):
    """Holz aus verdünnter Tusche mit trockenen, schwarzen Pinselzügen."""
    tinte = pal["tinte"]
    breit = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(L, R))
    _d, weg = _lauf(L, R)
    ctx.save()
    _flaeche(ctx, L, R)
    ctx.clip()
    seite = _lichtseite(L, R)
    # breites Holz bleibt im Licht fast papierhell, dünnes ist satte Tusche
    grau = rnd.uniform(0.86, 0.92) * min(1.0, 0.42 + breit / 75.0)
    ctx.set_source_rgb(grau, grau * 0.99, grau * 0.965)
    ctx.paint()
    zahl = int(weg * breit / (260 + 7.0 * breit))
    _striche(ctx, s, L, R, rnd, int(zahl * 0.7), (0.30, 0.30, 0.31),
             (breit * 0.03 + 1, breit * 0.10 + 2), (50, 220), (0.10, 0.34),
             lambda u: 0.10 + max(0.0, seite(u) - 0.30) * 1.6)
    # Schatten in drei nassen Lagen, zum Rand hin tiefschwarz
    _schattenlagen(ctx, L, R, rnd, seite, tinte, ((0.52, 0.30), (0.67, 0.42), (0.81, 0.62)))
    # trockene Pinselzüge: weiß im Licht, schwarz als Borkenrisse
    _striche(ctx, s, L, R, rnd, int(zahl * 0.4), (0.98, 0.97, 0.935),
             (breit * 0.02 + 0.8, breit * 0.07 + 1.6), (40, 190), (0.45, 0.9),
             lambda u: math.exp(-((seite(u) - 0.28) / 0.17) ** 2))
    _striche(ctx, s, L, R, rnd, int(zahl * 1.5), tinte,
             (0.9, 1.8 + breit * 0.028), (18, 130), (0.75, 1.0),
             lambda u: 0.12 + abs(seite(u) - 0.27) ** 1.3 * 1.8, 0.035)
    ctx.restore()
    dick = min(10.5, 2.0 + breit * 0.055)
    for k in (L, R):
        _randlinie(ctx, k[ab:], rnd, dick, tinte, frei, 0.03)


def _tusche(ctx, plan, stil, s, pal):
    tinte = pal["tinte"]
    # Boden: ein paar breite, nasse Züge
    rnd = random.Random(5)
    for _ in range(9):
        x = rnd.gauss(0, plan.w_unten * 0.7)
        if Z.nur_baum(stil):
            break
        Z._weich(ctx, x, plan.y_boden + rnd.uniform(8, 46), plan.w_unten * rnd.uniform(0.5, 1.2),
                 rnd.uniform(0.05, 0.11), rnd.uniform(-0.03, 0.03), (0.16, 0.17, 0.18),
                 rnd.uniform(0.10, 0.24))
    teile = _holz_teile(plan, s)
    for art, L, R, i in teile:
        if art == "zweig":
            _flaeche(ctx, L, R)
            ctx.set_source_rgba(*tinte, 0.86)
            ctx.fill()
    for art, L, R, i in teile:
        if art == "ast":
            _tusche_holz(ctx, s, L, R, random.Random(i), pal)
    r = _raster(plan)
    L, R = _stamm_kanten(plan)
    _tusche_holz(ctx, s, L, R, random.Random(77), pal, lambda x, y: _verdeckt(r, x, y))
    if _spalt_form(ctx, plan):
        ctx.set_source_rgba(*tinte, 0.94)
        ctx.fill()
    for L, R, k, i in _wurzel_teile(plan, s):
        _aus_dem_stamm(ctx, L, R, k, lambda: _tusche_holz(ctx, s, L, R, random.Random(i), pal, None, k))
    # Moospunkte, wie sie in Tuschbildern auf altem Holz sitzen
    rnd = random.Random(31)
    L, R = _stamm_kanten(plan)
    for _ in range(int(len(L) * 0.5)):
        i, seite = rnd.uniform(0, len(L) - 2), rnd.choice((0.02, 0.98))
        gruppe = rnd.randint(2, 6)
        x, y = _punkt(L, R, seite, i)
        for _k in range(gruppe):
            px, py = x + rnd.gauss(0, 7), y + rnd.gauss(0, 16)
            rr, saat = rnd.uniform(1.6, 5.0), rnd.random()
            if _im_bild(s, px, py, 10):
                Z._klecks(ctx, px, py, rr, random.Random(saat), 7)
                ctx.set_source_rgba(*tinte, 0.55 + 0.4 * saat)
                ctx.fill()
    getoent(ctx, lambda: Z._erdreich(ctx, plan, stil), 1.0, mal=(0.45, 0.45, 0.46))
    herbst = _herbst(stil)

    def blatt(nr, ton):
        ctx.append_path(_blatt_pfad(nr, "form"))
        if herbst and ton > 0.35:
            f = ((0.72, 0.19, 0.12), (0.80, 0.38, 0.16), (0.62, 0.30, 0.16))[nr % 3]
            ctx.set_source_rgba(*f, 0.55 + 0.35 * ton)
        else:
            g = (0.03, 0.06, 0.12, 0.27, 0.50)[int(ton * 4.99)]
            ctx.set_source_rgba(g, g * 1.01, g * 1.01, 0.96)
        ctx.fill()
        ctx.append_path(_blatt_pfad(nr, "adern"))
        ctx.set_source_rgba(0.96, 0.95, 0.91, 0.55)
        ctx.set_line_width(0.026)
        ctx.stroke()
    _blaetter(ctx, plan, stil, s, blatt)
    getoent(ctx, lambda: _eicheln(ctx, plan, stil, s), 0.0 if herbst else 1.0, mal=(0.52, 0.51, 0.51), kontrast=0.4)


def _siegel(ctx, text, plan, stil):
    """Rotes Namenssiegel mit dem Anfangsbuchstaben der Familie."""
    x0, y0, x1, y1 = plan.bbox
    a = 62.0
    x, y = x1 - 60 - a, y1 - 60 - a
    name = (stil.familienname or "").strip()
    if not name:
        return
    rnd = random.Random(9)
    pts = []
    for ex, ey, fx, fy in ((0, 0, 1, 0), (1, 0, 0, 1), (1, 1, -1, 0), (0, 1, 0, -1)):
        for j in range(8):
            pts.append((x + a * (ex + fx * j / 8) + rnd.uniform(-1.3, 1.3),
                        y + a * (ey + fy * j / 8) + rnd.uniform(-1.3, 1.3)))
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    ctx.set_source_rgba(0.74, 0.14, 0.10, 0.92)
    ctx.fill()
    ctx.rectangle(x + 5, y + 5, a - 10, a - 10)
    ctx.set_source_rgb(0.97, 0.94, 0.89)
    ctx.set_line_width(1.8)
    ctx.stroke()
    lay = text.layout([(name[0].upper(), stil.schrift_banner, "Bold", 40.0)], None)
    lay.zeige(x + a / 2, y + a / 2 - lay.h / 2)


# ---------------------------------------------------------------------------
# Kupferstich
# ---------------------------------------------------------------------------

def _buetten(ctx, plan, stil):
    x0, y0, x1, y1 = plan.bbox
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, math.hypot(x1 - x0, y1 - y0) / 2
    g = cairo.RadialGradient(cx, cy, r * 0.3, cx, cy, r)
    g.add_color_stop_rgba(0, 0.60, 0.45, 0.25, 0.0)
    g.add_color_stop_rgba(1, 0.60, 0.45, 0.25, 0.22)
    ctx.set_source(g)
    ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
    ctx.fill()


def _stich_holz(ctx, s, L, R, saat, pal, massstab, frei=None, ab=0, unruhe=1.0):
    """Holz aus gebogenen Querlinien, die im Schatten dicker werden."""
    tinte = pal["tinte"]
    _flaeche(ctx, L, R)
    ctx.set_source_rgb(*pal["feld"])
    ctx.fill()
    rnd = random.Random(saat)
    breit = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(L, R))
    d, weg = _lauf(L, R)
    abstand = max(2.7, 1.15 / max(0.02, massstab))
    faktor = abstand / 3.0
    ph = [rnd.uniform(0, 6.3) for _ in range(6)]
    ctx.save()
    _flaeche(ctx, L, R)
    ctx.clip()
    zeilen = int(weg / abstand)
    for z in range(zeilen + 1):
        i = z * abstand / d
        mx, my = _punkt(L, R, 0.5, i)
        if not _im_bild(s, mx, my, breit / 2 + 20):
            continue
        lx, ly = _punkt(L, R, 0.0, i)
        rx, ry = _punkt(L, R, 1.0, i)
        br = math.hypot(rx - lx, ry - ly)
        teile = max(4, min(26, int(br / 9)))
        tx, ty = (ry - ly) / (br or 1), -(rx - lx) / (br or 1)
        bogen = min(br * 0.16, 26.0)
        v = z * abstand
        pts, dick = [], []
        for t in range(teile + 1):
            u = t / teile
            w = bogen * (1 - (2 * u - 1) ** 2) - bogen * 0.5
            # Borke: wandernde Furchen
            f = (math.sin(u * 23 + ph[0] + 1.7 * math.sin(v * 0.021 + ph[1]) + 0.6 * math.sin(v * 0.07))
                 + 0.6 * math.sin(u * 41 + ph[2] + 2.0 * math.sin(v * 0.033 + ph[3])))
            schatten = 0.30 + 1.55 * abs(u - 0.33) ** 1.35 * 1.5
            if br > 40:
                schatten += 0.42 * unruhe * max(-0.6, f)
                w += 1.6 * math.sin(u * 17 + v * 0.05 + ph[4])
            pts.append((lx + (rx - lx) * u + tx * w, ly + (ry - ly) * u + ty * w))
            dick.append(max(0.10, min(2.15, schatten * 1.25)) * faktor)
        _pinsel(ctx, pts, dick)
    ctx.set_source_rgb(*tinte)
    ctx.fill()
    # Furchen in Wuchsrichtung
    if breit > 26:
        _striche(ctx, s, L, R, rnd, int(weg * breit / 1500 * unruhe), tinte, (0.8, 1.2 + breit * 0.012),
                 (30, 130), (0.75, 1.0), lambda u: 0.25 + abs(u - 0.33) * 1.3, 0.03)
    ctx.restore()
    for k in (L, R):
        _randlinie(ctx, k[ab:], rnd, min(3.4, 1.2 + breit * 0.02) * max(1.0, faktor * 0.8), tinte, frei)


def _stich(ctx, plan, stil, s, pal):
    tinte = pal["tinte"]
    m = math.hypot(*ctx.user_to_device_distance(1.0, 0.0))
    # Boden: waagrechte Linien, nach außen auslaufend
    rnd = random.Random(8)
    for z in range(16):
        y = plan.y_boden + 2 + z * 4.2
        for _ in range(5):
            x = rnd.gauss(0, plan.w_unten * 0.75)
            l = plan.w_unten * rnd.uniform(0.15, 0.55)
            dick = [0.2, 1.1, 1.3, 0.9, 0.2]
            _pinsel(ctx, [(x + l * (t / 4 - 0.5), y + rnd.uniform(-1, 1)) for t in range(5)], dick)
    ctx.set_source_rgba(*tinte, 0.75)
    ctx.fill()
    teile = _holz_teile(plan, s)
    for art, L, R, i in teile:
        if art == "zweig":
            _flaeche(ctx, L, R)
    ctx.set_source_rgb(*tinte)
    ctx.fill()
    for art, L, R, i in teile:
        if art == "ast":
            _stich_holz(ctx, s, L, R, i, pal, m)
    r = _raster(plan)
    L, R = _stamm_kanten(plan)
    _stich_holz(ctx, s, L, R, 77, pal, m, lambda x, y: _verdeckt(r, x, y))
    if _spalt_form(ctx, plan):
        ctx.set_source_rgb(*tinte)
        ctx.fill()
    for L, R, k, i in _wurzel_teile(plan, s):
        _aus_dem_stamm(ctx, L, R, k, lambda: _stich_holz(ctx, s, L, R, i, pal, m, None, k))
    getoent(ctx, lambda: Z._erdreich(ctx, plan, stil), 1.0, (0.40, 0.26, 0.15), mal=(0.5, 0.45, 0.4))
    herbst = _herbst(stil)
    fein = max(0.028, 0.035 / max(0.35, min(1.0, m)))

    def blatt(nr, ton):
        ctx.append_path(_blatt_pfad(nr, "form"))
        if herbst:
            g = 0.62 + 0.36 * ton
            ctx.set_source_rgb(0.98 * g, 0.93 * g, 0.80 * g)
        else:
            g = 0.86 + 0.13 * ton
            ctx.set_source_rgb(0.98 * g, 0.96 * g, 0.90 * g)
        ctx.fill_preserve()
        ctx.set_source_rgb(*tinte)
        ctx.set_line_width(fein)
        ctx.stroke()
        ctx.append_path(_blatt_pfad(nr, "schraffur"))
        if ton < 0.45:
            ctx.append_path(_blatt_pfad(nr + 6, "schraffur"))
        ctx.append_path(_blatt_pfad(nr, "adern"))
        ctx.set_line_width(fein * 0.75)
        ctx.stroke()
    _blaetter(ctx, plan, stil, s, blatt)
    getoent(ctx, lambda: _eicheln(ctx, plan, stil, s), 1.0, (0.45, 0.31, 0.18), 0.7)


# ---------------------------------------------------------------------------
# Aquarell
# ---------------------------------------------------------------------------

def _aquarellpapier(ctx, plan, stil):
    x0, y0, x1, y1 = plan.bbox
    b, h = x1 - x0, y1 - y0
    s = _sicht(ctx)
    rnd = random.Random(stil.zufall + 4)
    # nass in nass: Himmel und Laubschimmer hinter dem Baum
    toene = ((0.55, 0.72, 0.84), (0.66, 0.80, 0.86), (0.93, 0.83, 0.58), (0.72, 0.80, 0.58))
    if _herbst(stil):
        toene = ((0.66, 0.76, 0.84), (0.95, 0.80, 0.55), (0.93, 0.70, 0.50), (0.90, 0.84, 0.62))
    for _ in range(46):
        x = x0 + b * (0.5 + rnd.gauss(0, 0.24))
        y = y0 + h * (0.36 + rnd.gauss(0, 0.20))
        Z._weich(ctx, x, y, min(b, h) * rnd.uniform(0.10, 0.30), rnd.uniform(0.45, 0.9),
                 rnd.uniform(-0.5, 0.5), rnd.choice(toene), rnd.uniform(0.07, 0.17))
    # Papierkorn
    for _ in range(int(min(5000, b * h / 5000))):
        x, y, r = rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(0.6, 1.8)
        a = rnd.uniform(0.04, 0.11)
        if _im_bild(s, x, y, 3):
            ctx.arc(x, y, r, 0, 6.3)
            ctx.set_source_rgba(0.45, 0.40, 0.35, a)
            ctx.fill()


def _aquarell_holz(ctx, s, L, R, saat, frei=None, ab=0):
    rnd = random.Random(saat)
    breit = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(L, R))
    d, weg = _lauf(L, R)
    ctx.save()
    _flaeche(ctx, L, R)
    ctx.clip()
    seite = _lichtseite(L, R)
    # dünne Äste kräftiger als breites Holz, sonst verlieren sie sich im Papier
    f = min(1.0, 0.58 + breit / 110.0)
    ctx.set_source_rgb(0.86 * f, 0.71 * f, 0.52 * f)
    ctx.paint()
    # verlaufende Farbflecken, kühl im Schatten, warm im Licht
    for _ in range(int(6 + weg / max(14.0, breit * 0.22))):
        u, i, q = rnd.random(), rnd.uniform(0, len(L) - 1), rnd.random()
        a, rr = rnd.uniform(0.18, 0.42), rnd.uniform(0.25, 0.65)
        x, y = _punkt(L, R, u, i)
        if not _im_bild(s, x, y, breit * 1.6 + 30):
            continue
        if seite(u) > 0.52:
            f = ((0.24, 0.17, 0.26), (0.30, 0.17, 0.10), (0.18, 0.20, 0.28))[int(q * 3)]
        else:
            f = ((0.96, 0.80, 0.50), (0.68, 0.45, 0.24), (0.66, 0.68, 0.40))[int(q * 3)]
        p, n = _punkt(L, R, u, i - 1), _punkt(L, R, u, i + 1)
        Z._weich(ctx, x, y, breit * rr * 1.7 + 8, 0.45, math.atan2(n[1] - p[1], n[0] - p[0]), f, a)
    # durchscheinende Schatten, viele schwache Lagen: weicher Übergang
    _schattenlagen(ctx, L, R, rnd, seite, (0.15, 0.08, 0.09),
                   ((0.46, 0.13), (0.56, 0.17), (0.65, 0.20), (0.74, 0.24), (0.83, 0.28), (0.91, 0.32)))
    zahl = int(weg * breit / 600)
    _striche(ctx, s, L, R, rnd, zahl, (0.17, 0.09, 0.06), (1.2, 2.5 + breit * 0.045), (30, 160),
             (0.30, 0.65), lambda u: 0.2 + abs(seite(u) - 0.28) * 1.4, 0.03)
    _striche(ctx, s, L, R, rnd, int(zahl * 0.4), (0.98, 0.87, 0.66), (1.0, 2 + breit * 0.04),
             (25, 110), (0.28, 0.60), lambda u: math.exp(-((seite(u) - 0.25) / 0.17) ** 2), 0.03)
    ctx.restore()
    # getrockneter Farbrand
    for k in (L, R):
        _randlinie(ctx, k[ab:], rnd, min(5.0, 1.8 + breit * 0.022), (0.17, 0.10, 0.08), frei, 0.02)


def _aquarell(ctx, plan, stil, s, pal):
    rnd = random.Random(6)
    for _ in range(16):
        x = rnd.gauss(0, plan.w_unten * 0.8)
        f = rnd.choice(((0.55, 0.62, 0.34), (0.62, 0.52, 0.34), (0.42, 0.50, 0.42)))
        if Z.nur_baum(stil):
            break
        Z._weich(ctx, x, plan.y_boden + rnd.uniform(6, 44), plan.w_unten * rnd.uniform(0.35, 0.95),
                 rnd.uniform(0.06, 0.14), 0, f, rnd.uniform(0.16, 0.34))
    teile = _holz_teile(plan, s)
    for art, L, R, i in teile:
        if art == "zweig":
            _flaeche(ctx, L, R)
            ctx.set_source_rgba(0.27, 0.17, 0.12, 0.95)
            ctx.fill()
    for art, L, R, i in teile:
        if art == "ast":
            _aquarell_holz(ctx, s, L, R, i)
    r = _raster(plan)
    L, R = _stamm_kanten(plan)
    _aquarell_holz(ctx, s, L, R, 77, lambda x, y: _verdeckt(r, x, y))
    if _spalt_form(ctx, plan):
        ctx.set_source_rgba(0.11, 0.06, 0.06, 0.95)
        ctx.fill()
    for L, R, k, i in _wurzel_teile(plan, s):
        _aus_dem_stamm(ctx, L, R, k, lambda: _aquarell_holz(ctx, s, L, R, i, None, k))
    Z._erdreich(ctx, plan, stil)
    if _herbst(stil):
        toene = ((0.88, 0.52, 0.08), (0.74, 0.26, 0.08), (0.95, 0.72, 0.18), (0.48, 0.17, 0.09),
                 (0.62, 0.48, 0.12))
    else:
        toene = ((0.30, 0.50, 0.13), (0.15, 0.34, 0.13), (0.50, 0.66, 0.18), (0.09, 0.27, 0.19),
                 (0.70, 0.77, 0.28))
    # Farbwolken unter dem Laub
    for i, (x, y, l, _w, _n, _li) in enumerate(plan.blaetter):
        if i % 6 == 0 and _im_bild(s, x, y, 60):
            r2 = random.Random(i)
            Z._klecks(ctx, x + r2.uniform(-9, 9), y + r2.uniform(-9, 9), r2.uniform(13, 27), r2, 9)
            ctx.set_source_rgba(*toene[i // 6 % len(toene)], 0.16)
            ctx.fill()

    def blatt(nr, ton):
        f = toene[int(ton * 4.99)]
        ctx.append_path(_blatt_pfad(nr, "form"))
        ctx.set_source_rgba(*f, 0.80 + 0.12 * ton)
        ctx.fill_preserve()
        ctx.set_source_rgba(f[0] * 0.40, f[1] * 0.40, f[2] * 0.40, 0.75)
        ctx.set_line_width(0.04)
        ctx.stroke()
        ctx.append_path(_blatt_pfad(nr, "adern"))
        ctx.set_source_rgba(f[0] * 0.45, f[1] * 0.45, f[2] * 0.45, 0.55)
        ctx.set_line_width(0.028)
        ctx.stroke()
    _blaetter(ctx, plan, stil, s, blatt)
    _eicheln(ctx, plan, stil, s)
    # Farbspritzer
    x0, y0, x1, y1 = plan.bbox
    if stil.hintergrund != "keiner":
        rnd = random.Random(15)
        for _ in range(130):
            x = rnd.uniform(x0 + 60, x1 - 60)
            y = y0 + (y1 - y0) * rnd.uniform(0.06, 0.94)
            rr, f = rnd.uniform(0.8, 3.6), rnd.choice(toene)
            if _im_bild(s, x, y, 6):
                ctx.arc(x, y, rr, 0, 6.3)
                ctx.set_source_rgba(*f, 0.38)
                ctx.fill()


# ---------------------------------------------------------------------------
# Scherenschnitt
# ---------------------------------------------------------------------------

def _schnitt(ctx, plan, stil, s, pal):
    schwarz, papier = pal["tinte"], pal["papier"]
    ctx.set_source_rgb(*schwarz)
    # Bodenstreifen
    w = plan.w_unten
    ctx.save()
    ctx.translate(0, plan.y_boden + 22)
    ctx.scale(w * 1.35, 13)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    ctx.fill()
    for _art, L, R, _i in _holz_teile(plan, s):
        _flaeche(ctx, L, R)
        ctx.fill()
    L, R = _stamm_kanten(plan)
    _flaeche(ctx, L, R)
    ctx.fill()
    for A, B, _k, _i in _wurzel_teile(plan, s):
        _flaeche(ctx, A, B)
        ctx.fill()
    silhouette(ctx, lambda: Z._erdreich(ctx, plan, stil), schwarz)
    # feine Schnitte im Holz
    def schnitte(L, R, saat, dichte):
        breit = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(L, R))
        if breit < 16 or len(L) < 4:
            return
        _d, weg = _lauf(L, R)
        ctx.save()
        _striche(ctx, s, L, R, random.Random(saat), int(weg * breit / dichte), papier,
                 (0.8, 1.4 + breit * 0.012), (24, 110), (0.92, 1.0),
                 lambda u: 1.0 if 0.12 < u < 0.88 else -1.0, 0.022)
        ctx.restore()
    # nicht um den runden Fuß herum schneiden
    k = next((j for j, (a, b) in enumerate(zip(L, R)) if max(a[1], b[1]) < plan.y_boden - 12), 0)
    schnitte(L[k:], R[k:], 77, 1700.0)
    for art, A, B, i in _holz_teile(plan, s):
        if art == "ast":
            schnitte(A, B, i, 900.0)
    for A, B, k, i in _wurzel_teile(plan, s):
        schnitte(A[k:], B[k:], i, 900.0)
    if _spalt_form(ctx, plan):           # gedämpft: Papierweiß sticht vor dem Gemälde heraus
        ctx.set_source_rgb(*(0.62 * a + 0.38 * b for a, b in zip(schwarz, papier)))
        ctx.fill()

    def blatt(nr, _ton):
        ctx.append_path(_blatt_pfad(nr, "form"))
        ctx.set_source_rgb(*schwarz)
        ctx.fill_preserve()
        ctx.set_source_rgb(*papier)
        ctx.set_line_width(0.035)
        ctx.stroke()
        ctx.append_path(_blatt_pfad(nr, "adern"))
        ctx.set_line_width(0.042)
        ctx.stroke()
    _blaetter(ctx, plan, stil, s, blatt)
    silhouette(ctx, lambda: _eicheln(ctx, plan, stil, s), schwarz)


# ---------------------------------------------------------------------------
# Schwarz-Weiß: nur Umrisse
# ---------------------------------------------------------------------------

class _Umriss(cairo.Context):
    """Zeichenfläche, die alles Gemalte auf Umrisse zurückführt: helle
    Flächen werden weiß mit schwarzem Rand, dunkle (Schrift) schwarz;
    Schatten, Flecken und Bildoberflächen fallen weg."""

    def _ton(self):
        q = self.get_source()
        if isinstance(q, cairo.SolidPattern):
            r, g, b, a = q.get_rgba()
            return None if a < 0.55 else 0.3 * r + 0.59 * g + 0.11 * b
        if isinstance(q, cairo.LinearGradient):
            farben = q.get_color_stops_rgba()
            if farben and min(f[4] for f in farben) > 0.95:
                return 0.9
        return None

    def set_source_rgb(self, r, g, b):
        dunkel = 0.3 * r + 0.59 * g + 0.11 * b < 0.5
        cairo.Context.set_source_rgb(self, *((0, 0, 0) if dunkel else (r, g, b)))

    def fill_preserve(self):
        ton = self._ton()
        if ton is None:
            return
        self.save()
        if ton < 0.25:
            cairo.Context.set_source_rgb(self, 0, 0, 0)
            cairo.Context.fill_preserve(self)
        else:
            cairo.Context.set_source_rgb(self, 1, 1, 1)
            cairo.Context.fill_preserve(self)
            cairo.Context.set_source_rgb(self, 0, 0, 0)
            # auch in vergrößerten Zeichnungen (Blätter) eine feine Linie
            self.set_line_width(1.0 / max(1e-6, math.hypot(*self.user_to_device_distance(1.0, 0.0))))
            cairo.Context.stroke_preserve(self)
        self.restore()

    def fill(self):
        self.fill_preserve()
        self.new_path()

    def stroke(self):
        if self._ton() is not None:
            self.save()
            cairo.Context.set_source_rgb(self, 0, 0, 0)
            cairo.Context.stroke_preserve(self)
            self.restore()
        self.new_path()

    def paint(self):
        pass

    def paint_with_alpha(self, _alpha):
        pass

    def mask(self, _muster):
        pass


def _als_umriss(ctx, s, malen):
    """malen(ctx, text) auf eine _Umriss-Fläche statt direkt."""
    x0, y0, x1, y1 = s
    if x1 <= x0 or y1 <= y0:
        return
    flaeche = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA,
                                     cairo.Rectangle(x0, y0, x1 - x0, y1 - y0))
    u = _Umriss(flaeche)
    malen(u, Z._Text(u))
    ctx.save()
    ctx.set_source_surface(flaeche, 0, 0)
    ctx.paint()
    ctx.restore()


def _umriss_wurzeln(ctx, plan, s):
    """Wurzeln mit einzelnen Konturen, die weich am Stamm auslaufen."""
    SL, SR = _stamm_kanten(plan)
    unten = max(SL[0][1], SL[-1][1])

    def beginn(kante, k):
        """Ab hier tritt die Wurzel seitlich aus dem Stamm hervor."""
        for j in range(min(k, len(kante))):
            x, y = kante[j]
            if y > unten - 2:
                break
            a = min(SL, key=lambda p: abs(p[1] - y))[0]
            b = min(SR, key=lambda p: abs(p[1] - y))[0]
            if x < min(a, b) - 0.5 or x > max(a, b) + 0.5:
                return max(0, j - 1)
        return k

    for L, R, k, i in _wurzel_teile(plan, s):
        ctx.save()
        _flaeche(ctx, L, R)
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()
        ctx.restore()
        breit = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(L, R))
        rnd = random.Random(i)
        for kante in (L, R):
            j = beginn(kante, k)
            zug = list(kante[j:])
            # der Übergang aus dem Stamm soll fließen, nicht zacken
            bis = min(len(zug) - 1, k - j + 3)
            for _ in range(12 if j < k else 0):
                zug[1:bis] = [((zug[n - 1][0] + 2 * zug[n][0] + zug[n + 1][0]) / 4,
                               (zug[n - 1][1] + 2 * zug[n][1] + zug[n + 1][1]) / 4)
                              for n in range(1, bis)]
            _randlinie(ctx, zug, rnd, min(4.2, 1.7 + breit * 0.016), (0, 0, 0))


def _umrisse(ctx, plan, stil, s, _pal):
    # Stamm und Äste als ein Körper: erst alle Ränder schwarz, dann alle
    # Flächen weiß darüber - so bleibt nur der gemeinsame Umriss stehen
    teile = [(L, R) for _a, L, R, _i in _holz_teile(plan, s)] + [_stamm_kanten(plan)]
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgb(0, 0, 0)
    for L, R in teile:
        breit = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(L, R))
        _flaeche(ctx, L, R)
        ctx.set_line_width(2 * min(2.6, 1.0 + breit * 0.012))
        ctx.stroke()
    ctx.set_source_rgb(1, 1, 1)
    for L, R in teile:
        _flaeche(ctx, L, R)
        ctx.fill()
    if _spalt_form(ctx, plan):
        ctx.set_source_rgb(0, 0, 0)
        ctx.set_line_width(2.0)
        ctx.stroke()
    # untere Stammkante verschwindet zwischen den Wurzeln
    L, R = _stamm_kanten(plan)
    u = max((L[0], L[-1]), key=lambda p: p[1]), max((R[0], R[-1]), key=lambda p: p[1])
    ctx.move_to(u[0][0] + 6, u[0][1])
    ctx.line_to(u[1][0] - 6, u[1][1])
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(9)
    ctx.stroke()
    _umriss_wurzeln(ctx, plan, s)
    silhouette(ctx, lambda: Z._erdreich(ctx, plan, stil), (0, 0, 0))

    def blatt(nr, _ton):
        ctx.append_path(_blatt_pfad(nr, "form"))
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill_preserve()
        ctx.set_source_rgb(0, 0, 0)
        ctx.set_line_width(0.045)
        ctx.stroke()
    _blaetter(ctx, plan, stil, s, blatt)
    _als_umriss(ctx, s, lambda c, _t: _eicheln(c, plan, stil, s))


# ---------------------------------------------------------------------------
# Nur Linien und Text
# ---------------------------------------------------------------------------

def _linien(ctx, plan, stil, s):
    """Schlichtes Strichdiagramm: gerade Verbindungslinien und Text, kein Baum."""
    text = Z._Text(ctx)
    texte = []                       # (Textblock, Mitte, oben, Neigung, Drehpunkt)
    for x, y, w, h, m, a, k, heirat in plan.schilde:
        if x + w < s[0] - 40 or x > s[2] + 40 or y + h < s[1] - 40 or y > s[3] + 40:
            continue
        name, daten = Z._schild_zeilen(m, a, None if k.stamm and stil.heirat_band else heirat, stil)
        lay = Z._passend(text, name + daten, w - 10, h - 6)   # Platz für die Linie zwischen Partnern
        texte.append((lay, x + w / 2, y + max(2.0, (h - lay.h) * 0.55),
                      getattr(k, "neigung", 0.0), (x + w / 2, y + h / 2)))
    bf = max(0.4, min(3.0, float(getattr(stil, "band_groesse", 1.0) or 1.0)))
    for x, y, t in plan.baender:
        if _im_bild(s, x, y, 150 * bf):
            lay = text.layout([(t.replace("⚭", "").strip(), stil.schrift, "Italic", 9.5 * bf)], None)
            texte.append((lay, x + 6 * bf, y - lay.h / 2, 0.0, (x, y)))
            texte[-1] += (4.0 * bf,)

    def drehen(eintrag):
        ctx.translate(*eintrag[4])
        ctx.rotate(eintrag[3])
        ctx.translate(-eintrag[4][0], -eintrag[4][1])

    ctx.push_group()
    ctx.set_source_rgb(0, 0, 0)
    ctx.set_line_cap(cairo.LINE_CAP_SQUARE)
    ctx.set_line_width(1.6)
    for (xa, ya), (xb, yb) in plan.linien:
        if max(xa, xb) > s[0] - 9 and min(xa, xb) < s[2] + 9 and max(ya, yb) > s[1] - 9 and min(ya, yb) < s[3] + 9:
            ctx.move_to(xa, ya)
            ctx.line_to(xb, yb)
    ctx.stroke()
    # Text freistellen, damit keine Linie durch die Schrift läuft
    ctx.set_operator(cairo.OPERATOR_CLEAR)
    for e in texte:
        ctx.save()
        drehen(e)
        lay = e[0]
        extra = 2.6 * e[5] if len(e) > 5 else 0.0
        ctx.rectangle(e[1] - lay.w / 2 - 3 - extra, e[2] - 1, lay.w + 6 + extra, lay.h + 2)
        ctx.restore()
        ctx.fill()
    ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.pop_group_to_source()
    ctx.paint()
    for e in texte:
        ctx.save()
        drehen(e)
        ctx.set_source_rgb(0, 0, 0)
        e[0].zeige(e[1], e[2])
        if len(e) > 5:
            silhouette(ctx, lambda: Z._ringe(ctx, e[1] - e[0].w / 2 - 2 * e[5],
                                             e[4][1], e[5] * 0.85), (0, 0, 0))
        ctx.restore()
    if plan.banner:
        _linien_banner(ctx, text, plan, stil)


def _linien_banner(ctx, text, plan, stil):
    cx, cy, breite, hb = plan.banner
    titel, unter = stil.banner_text or "", stil.banner_unter or ""
    m = plan.banner_schrift
    if F.eichenbaum_japan.ist(stil.banner_form):
        F.eichenbaum_japan.umriss(ctx, stil.banner_form, cx - breite / 2, cy - hb / 2, breite, hb)
        ctx.set_source_rgb(0, 0, 0)
        ctx.set_line_width(1.2)
        ctx.stroke()
        F.eichenbaum_japan.bannertext(ctx, text, plan.banner, stil, m, (0, 0, 0))
        return
    if F.ist(stil.banner_form):                 # Zierschild: nur sein Umriss
        F.pfad(ctx, cx - breite / 2, cy - hb / 2, breite, hb, "innen" if stil.banner_form == "rahmen" else stil.banner_form)
        ctx.set_source_rgb(0, 0, 0)
        ctx.set_line_width(1.2)
        ctx.stroke()
        F.bannertext(ctx, text, plan.banner, stil, m, (0, 0, 0))
        return
    zeilen = []
    for t, fam, art, g, faktor in (
            (titel, stil.schrift_banner, "Bold Italic", m["hb0"] * 0.42, m["ft"]),
            (unter, m["fam_unter"], "Italic", m["hb0"] * 0.22, m["fu"])):
        if t:
            w = max(1.0, Z._wortbreite(text, (t, fam, art, g)))
            zeilen.append((t, fam, art, g * min(1.0, (m["breite0"] * 0.96 - 1.0) / w) * faktor))
    if zeilen:
        lay = text.layout(zeilen, None)
        ctx.set_source_rgb(0, 0, 0)
        b = min(breite, lay.w + 60) / 2
        oben, unten = -lay.h / 2 - 7, lay.h / 2 + 7
        if getattr(stil, "banner_biegung", 0.0):
            dy = -lay.h / 2
            for t, fam, art, g in zeilen:
                h = text.layout([(t, fam, art, g)], None).h
                Z._bogentext(ctx, text, t, fam, art, g, cx, breite, plan.banner_linie, dy + h / 2,
                             breite / 2, (0, 0, 0))
                dy += h
        else:
            lay.zeige(cx, cy - lay.h / 2)
        ctx.set_line_width(1.2)
        for dy in (oben, unten):
            for j in range(41):
                q = b * (j / 20.0 - 1)
                y = plan.banner_linie(q / (breite / 2)) if getattr(stil, "banner_biegung", 0.0) else cy
                (ctx.line_to if j else ctx.move_to)(cx + q, y + dy)
        ctx.stroke()


# ---------------------------------------------------------------------------
# Tafeln, Hochzeitsbänder und Banner
# ---------------------------------------------------------------------------

def _tafel_farbe(ctx, s, art, malen):
    """Bänder, Rollen und Banner in den Farben der gezeichneten Baumarten."""
    if art == "tusche":
        getoent(ctx, malen, 0.80, kontrast=0.45)
    elif art == "schwarzweiss":
        _als_umriss(ctx, s, malen)
    elif art == "kupferstich":
        getoent(ctx, malen, 1.0, (0.50, 0.44, 0.32), 0.8, kontrast=0.35)
    elif art == "scherenschnitt":
        getoent(ctx, malen, 1.0, (0.60, 0.54, 0.44), 0.35, kontrast=0.6)
    else:
        malen()


def male_banner(ctx, plan, stil):
    """Nur das Banner der Überschrift, in den Farben der Baumart. Die Ansicht
    zeichnet es für sich, damit es sich mit der Maus verschieben lässt."""
    art = getattr(stil, "art", "eiche") or "eiche"
    text = Z._Text(ctx)

    def malen(c=ctx, t=text):
        Z._banner(c, t, plan, stil)
    if art == "linien":
        _linien_banner(ctx, text, plan, stil)
    elif art == "sepia":
        getoent(ctx, lambda: getoent(ctx, malen, 1.0, SEPIA, kontrast=0.35), 1.0, SEPIA,
                mal=_sepia_rand(plan))
    elif art in PALETTE:
        _tafel_farbe(ctx, _sicht(ctx), art, malen)
    else:
        malen()


def _tafeln(ctx, text, plan, stil, s, art, pal):
    def sicht(x, y, w, h):
        return x + w + 30 >= s[0] and x - 30 <= s[2] and y + h + 30 >= s[1] and y - 30 <= s[3]

    def baender(ctx=ctx, text=text):
        for x, y, t in plan.baender:
            bf = float(getattr(stil, "band_groesse", 1.0) or 1.0)
            if sicht(x - 120 * bf, y - 40 * bf, 240 * bf, 80 * bf):
                Z._band(ctx, text, x, y, t, stil)

    def banner(ctx=ctx, text=text):
        if plan.banner:
            Z._banner(ctx, text, plan, stil)

    def farbig(malen):
        _tafel_farbe(ctx, s, art, malen)

    farbig(baender)
    gerollt = stil.form in ("rolle", "pergament") and art != "schwarzweiss"

    def schilde(ctx=ctx, text=text):
        for x, y, w, h, m, a, k, heirat in plan.schilde:
            if not sicht(x, y, w, h):
                continue
            band = k.stamm and stil.heirat_band
            hz = None if band else heirat
            ctx.save()
            winkel = getattr(k, "neigung", 0.0)
            if winkel:
                ctx.translate(x + w / 2, y + h / 2)
                ctx.rotate(winkel)
                ctx.translate(-(x + w / 2), -(y + h / 2))
            if gerollt:
                Z._schild(ctx, text, x, y, w, h, m, a, hz, stil)
            else:
                _schild(ctx, text, x, y, w, h, m, a, hz, stil, art, pal)
            ctx.restore()
    if gerollt:
        farbig(schilde)
    else:
        schilde()
    farbig(banner)


def _mischen(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def _heraldik(ctx, x, y, w, h, name, tinte):
    """Schildfarben als Schraffur, wie auf alten Stichen: Rot senkrecht,
    Blau waagrecht, Grün schräg, Schwarz gekreuzt, Gold gepunktet."""
    ctx.set_line_width(0.45)
    ctx.set_source_rgba(*tinte, 0.50)
    a = 2.7
    if name in ("weinrot", "schwarz", "ritter"):
        t = x + a / 2
        while t < x + w:
            ctx.move_to(t, y)
            ctx.line_to(t, y + h)
            t += a
    if name in ("dunkelblau", "schwarz"):
        t = y + a / 2
        while t < y + h:
            ctx.move_to(x, t)
            ctx.line_to(x + w, t)
            t += a
    if name == "tannengruen":
        t = -h
        while t < w:
            ctx.move_to(x + t, y)
            ctx.line_to(x + t + h, y + h)
            t += a * 1.4
    ctx.stroke()
    if name == "ocker":
        for r in range(int(h / 5)):
            for c in range(int(w / 5) + 1):
                ctx.arc(x + c * 5 + (r % 2) * 2.5, y + r * 5 + 2, 0.5, 0, 6.3)
                ctx.fill()


def _schild(ctx, text, x, y, w, h, m, a, heirat, stil, art, pal):
    if abs(h - Z.SCHILD_H) > 0.01:
        Z.in_schildmass(ctx, x, y, w, h, lambda *q: _schild(ctx, text, *q, m, a, heirat, stil, art, pal))
        return
    if stil.form in ("schild", "ritter") or stil.form.startswith("wappen"):
        Z._schild(ctx, text, x, y, w, h, m, a, heirat, stil)
        return
    form = "pergament" if stil.form == "rolle" else stil.form
    tinte = pal["tinte"]
    feld = pal["feld"]
    rnd = random.Random(int(x * 13 + y * 7))
    if art == "scherenschnitt":
        Z._schildpfad(ctx, x, y, w, h, form)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_source_rgb(*pal["papier"])
        ctx.set_line_width(7.0)
        ctx.stroke()
    Z._schildpfad(ctx, x, y, w, h, form)
    ctx.set_source_rgb(*feld)
    ctx.fill_preserve()
    ctx.save()
    ctx.clip()
    if art in ("tusche", "aquarell"):
        # Lasur: ungleichmäßig, am Rand dunkler
        for _ in range(7):
            f = _mischen(feld, (1, 1, 1) if rnd.random() < 0.5 else tinte, 0.5)
            Z._weich(ctx, x + w * rnd.random(), y + h * rnd.random(), w * rnd.uniform(0.25, 0.6),
                     rnd.uniform(0.5, 1), rnd.uniform(0, 3), f, 0.10)
        Z._schildpfad(ctx, x, y, w, h, form)
        ctx.set_source_rgba(*_mischen(feld, tinte, 0.6), 0.30)
        ctx.set_line_width(9)
        ctx.stroke()
    ctx.restore()
    # Rand: Pinselzug, Doppellinie oder kräftiger Schnitt
    Z._schildpfad(ctx, x, y, w, h, form)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if art == "tusche":
        kante = [p for _t, p in ctx.copy_path_flat() if p]
        ctx.new_path()
        punkte = []
        for q in kante:
            if punkte:
                ax, ay = punkte[-1]
                n = max(1, int(math.hypot(q[0] - ax, q[1] - ay) / 6))
                for t in range(1, n + 1):
                    punkte.append((ax + (q[0] - ax) * t / n, ay + (q[1] - ay) * t / n))
            else:
                punkte.append(tuple(q))
        punkte.append(punkte[0])
        _randlinie(ctx, punkte, rnd, 3.0, tinte)
    else:
        ctx.set_source_rgb(*tinte)
        ctx.set_line_width({"kupferstich": 1.5, "schwarzweiss": 1.4, "aquarell": 1.3, "scherenschnitt": 3.4}[art])
        ctx.stroke()
    if a == "stamm" or art == "kupferstich":
        Z._schildpfad(ctx, x + 3.4, y + 3.6, w - 6.8, h - 7.2, form)
        ctx.set_source_rgb(*pal["stamm"])
        ctx.set_line_width(1.2 if a == "stamm" else 0.5)
        ctx.stroke()
    if form == "pergament":
        # die beiden Rollen oben und unten
        r = Z.ROLLE / 2
        for ry in (y, y + h - 2 * r):
            ctx.new_sub_path()
            ctx.arc(x + w - r + 2, ry + r, r, -math.pi / 2, math.pi / 2)
            ctx.arc(x + r - 2, ry + r, r, math.pi / 2, 1.5 * math.pi)
            ctx.close_path()
            ctx.set_source_rgb(*feld)
            ctx.fill_preserve()
            ctx.set_source_rgb(*tinte)
            ctx.set_line_width(1.2)
            ctx.stroke()
    # Text
    zeilen_name, daten = Z._schild_zeilen(m, a, heirat, stil)
    unten = zeilen_name + daten
    if not unten:
        return
    rolle = Z.ROLLE if form == "pergament" else 0.0
    platz = h * 0.88 - 10 - rolle
    lay = Z._passend(text, unten, w - 12, platz)
    oy = y + 9 + rolle * 0.6 + max(0.0, (platz - lay.h) * 0.42)
    ctx.set_source_rgb(*tinte)
    lay.zeige(x + w / 2, oy)


# Die Dateien der Baumarten. Ganz unten, weil sie dieses Modul selbst benutzen;
# schon beim Laden, weil Gramps den Plugin-Ordner später nicht mehr kennt.
import eichenbaum_kartusche as F  # noqa: E402
import eichenbaum_bambus  # noqa: E402
import eichenbaum_eiche_gemalt  # noqa: E402
import eichenbaum_kiefer  # noqa: E402
import eichenbaum_kirsche  # noqa: E402

_BAUM_MODULE = {
    "kirsche": eichenbaum_kirsche,
    "bambus": eichenbaum_bambus,
    "kiefer": eichenbaum_kiefer,
    "eiche_gemalt": eichenbaum_eiche_gemalt,
}
