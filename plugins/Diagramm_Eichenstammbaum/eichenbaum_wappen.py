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
# Eichen-Stammbaum – gezeichnete Wappenschilde (cairo)
#

"""Eichen-Stammbaum: Wappen- und Ritterschilde wie von Hand gezeichnet:
Tuschekontur, Farblasuren, ein paar Schraffurstriche im Schatten.

Ein farbiger Ritterschild heißt "wappen_<Farbe>_<Muster>_<Umriss>"; ältere
Namen ohne Muster oder Umriss gelten weiter ("frei" = ohne Balken)."""

import math
import random

import cairo

import eichenbaum_kartusche as F
import eichenbaum_kunst as K
import eichenbaum_zeichnen as Z

# Feld, zweite Farbe des Musters, ob das Feld hell ist
FARBEN = {
    "weinrot": ((0.52, 0.13, 0.15), (0.86, 0.70, 0.38), False),
    "dunkelblau": ((0.17, 0.25, 0.42), (0.84, 0.83, 0.78), False),
    "tannengruen": ((0.17, 0.33, 0.23), (0.86, 0.70, 0.38), False),
    "schwarz": ((0.19, 0.18, 0.18), (0.86, 0.70, 0.38), False),
    "purpur": ((0.36, 0.17, 0.34), (0.86, 0.70, 0.38), False),
    "rostrot": ((0.60, 0.28, 0.15), (0.95, 0.86, 0.64), False),
    "graublau": ((0.60, 0.69, 0.75), (0.96, 0.94, 0.87), True),
    "silbergrau": ((0.78, 0.78, 0.74), (0.60, 0.24, 0.24), True),
    "ocker": ((0.84, 0.66, 0.36), (0.42, 0.24, 0.14), True),
    "rot": ((0.70, 0.12, 0.10), (0.90, 0.72, 0.34), False),
}
MUSTER = ("balken", "frei", "haupt", "schraeg", "sparren", "gespalten", "geviert", "eichenlaub")
UMRISSE = ("klassisch", "spitz", "halbrund", "geschweift") + F.NAMEN
TINTE = (0.17, 0.10, 0.07)
MIT_NAMENSFELD = ("balken", "haupt")


def zerlegen(form):
    """Farbe, Muster und Umriss aus dem Namen der Schildform."""
    if form == "ritter":
        return "rot", "balken", "klassisch"
    t = form.split("_")[1:] + ["", "", ""]
    return (t[0] if t[0] in FARBEN else "weinrot", t[1] if t[1] in MUSTER else "balken",
            t[2] if t[2] in UMRISSE else "klassisch")


def pfad(ctx, x, y, w, h, umriss):
    if F.ist(umriss):
        F.pfad(ctx, x, y, w, h, umriss)
        return

    def p(a, b):
        return x + w * a, y + h * b

    if umriss == "spitz":                       # Normannenschild
        ctx.move_to(*p(0, 0.05))
        ctx.curve_to(*p(0.28, -0.015), *p(0.72, -0.015), *p(1, 0.05))
        ctx.curve_to(*p(1.03, 0.42), *p(0.86, 0.72), *p(0.5, 1))
        ctx.curve_to(*p(0.14, 0.72), *p(-0.03, 0.42), *p(0, 0.05))
    elif umriss == "halbrund":                  # spanischer Schild
        ctx.move_to(*p(0, 0.015))
        ctx.curve_to(*p(0.3, 0.0), *p(0.7, 0.0), *p(1, 0.015))
        ctx.line_to(*p(1, 0.62))
        ctx.curve_to(*p(1, 0.86), *p(0.78, 1), *p(0.5, 1))
        ctx.curve_to(*p(0.22, 1), *p(0, 0.86), *p(0, 0.62))
    elif umriss == "geschweift":                # Renaissance, mit Ohren
        ctx.move_to(*p(0.0, 0.045))
        ctx.curve_to(*p(0.10, 0.005), *p(0.18, 0.06), *p(0.27, 0.045))
        ctx.curve_to(*p(0.37, 0.03), *p(0.42, 0.0), *p(0.5, 0.0))
        ctx.curve_to(*p(0.58, 0.0), *p(0.63, 0.03), *p(0.73, 0.045))
        ctx.curve_to(*p(0.82, 0.06), *p(0.90, 0.005), *p(1.0, 0.045))
        ctx.curve_to(*p(0.92, 0.14), *p(0.95, 0.24), *p(0.985, 0.36))
        ctx.curve_to(*p(1.04, 0.58), *p(0.97, 0.78), *p(0.76, 0.87))
        ctx.curve_to(*p(0.64, 0.915), *p(0.55, 0.93), *p(0.5, 1))
        ctx.curve_to(*p(0.45, 0.93), *p(0.36, 0.915), *p(0.24, 0.87))
        ctx.curve_to(*p(0.03, 0.78), *p(-0.04, 0.58), *p(0.015, 0.36))
        ctx.curve_to(*p(0.05, 0.24), *p(0.08, 0.14), *p(0.0, 0.045))
    elif umriss == "tafel":                     # der schlichte helle Schild
        ctx.move_to(x, y)
        ctx.curve_to(x + w * 0.3, y + 6, x + w * 0.7, y + 6, x + w, y)
        ctx.line_to(x + w, y + h * 0.60)
        ctx.curve_to(x + w, y + h * 0.84, x + w * 0.64, y + h * 0.90, x + w / 2, y + h)
        ctx.curve_to(x + w * 0.36, y + h * 0.90, x, y + h * 0.84, x, y + h * 0.60)
    else:                                       # klassischer Ritterschild
        ctx.move_to(x, y + 4)
        ctx.curve_to(x + w * 0.3, y - 1, x + w * 0.7, y - 1, x + w, y + 4)
        ctx.line_to(x + w, y + h * 0.40)
        ctx.curve_to(x + w, y + h * 0.74, x + w * 0.66, y + h * 0.90, x + w / 2, y + h)
        ctx.curve_to(x + w * 0.34, y + h * 0.90, x, y + h * 0.74, x, y + h * 0.40)
    ctx.close_path()


_KANTEN = {}


def _kante(w, h, umriss, rnd):
    """Umriss als dichte Punktfolge, leicht aus freier Hand."""
    k = (round(w, 1), round(h, 1), umriss)
    if k not in _KANTEN:
        c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1))
        c.set_tolerance(0.05)
        pfad(c, 0, 0, w, h, umriss)
        pts = []
        for art, p in c.copy_path_flat():
            if art not in (cairo.PATH_MOVE_TO, cairo.PATH_LINE_TO):
                continue
            if pts:
                (ax, ay), n = pts[-1], max(1, int(math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) / 4))
                for t in range(1, n + 1):
                    pts.append((ax + (p[0] - ax) * t / n, ay + (p[1] - ay) * t / n))
            else:
                pts.append(tuple(p))
        _KANTEN[k] = pts
    pts = _KANTEN[k]
    a, b, c, d = (rnd.uniform(0, 6.3) for _ in range(4))
    f = 2 * math.pi / len(pts)
    return [(px + 0.55 * math.sin(j * f * 5 + a) + 0.35 * math.sin(j * f * 11 + b),
             py + 0.55 * math.sin(j * f * 4 + c) + 0.35 * math.sin(j * f * 9 + d))
            for j, (px, py) in enumerate(pts)]


def _linie(ctx, rnd, pts, dick, farbe):
    """Federstrich mit an- und abschwellendem Druck."""
    dicht = [pts[0]]
    for q in pts[1:]:
        (ax, ay), n = dicht[-1], max(1, int(math.hypot(q[0] - dicht[-1][0], q[1] - dicht[-1][1]) / 5))
        for t in range(1, n + 1):
            dicht.append((ax + (q[0] - ax) * t / n, ay + (q[1] - ay) * t / n))
    if len(dicht) < 2:
        return
    a = rnd.uniform(0, 6.3)
    m = len(dicht)
    K._pinsel(ctx, [(x + 0.35 * math.sin(a + j * 0.5), y + 0.35 * math.cos(a + j * 0.43))
                    for j, (x, y) in enumerate(dicht)],
              [max(0.25, dick * (0.75 + 0.35 * math.sin(a + j * 0.37))) for j in range(m)])
    ctx.set_source_rgb(*farbe)
    ctx.fill()


def _flecken(ctx, rnd, w, h, farbe, menge, alpha):
    for _ in range(menge):
        hell = rnd.random() < 0.55
        Z._weich(ctx, w * rnd.random(), h * rnd.random(), w * rnd.uniform(0.22, 0.60),
                 rnd.uniform(0.45, 1.0), rnd.uniform(0, 3),
                 K._mischen(farbe, (1.0, 0.95, 0.85) if hell else (0.10, 0.06, 0.08), 0.55),
                 alpha * rnd.uniform(0.6, 1.2))


def _muster_flaechen(muster, w, h, streifen=(0.21, 0.42)):
    """Vielecke der zweiten Farbe und die Linien an ihren Rändern;
    streifen: Höhe des Namensstreifens beim Querbalken."""
    if muster == "balken":
        a, b = h * streifen[0], h * streifen[1]
        return [[(-3, a), (w + 3, a), (w + 3, b), (-3, b)]], [[(-3, a), (w + 3, a)], [(-3, b), (w + 3, b)]]
    if muster == "haupt":
        b = h * (0.29 if streifen[1] == 0.42 else streifen[1])
        return [[(-3, -5), (w + 3, -5), (w + 3, b), (-3, b)]], [[(-3, b), (w + 3, b)]]
    if muster == "schraeg":
        a, b, c, d = (-3, h * 0.10), (-3, h * 0.36), (w + 3, h * 0.92), (w + 3, h * 0.66)
        return [[a, d, c, b]], [[a, d], [b, c]]
    if muster == "sparren":
        s, d = h * 0.30, h * 0.20
        o = [(-3, h * 0.72), (w / 2, s), (w + 3, h * 0.72)]
        u = [(w + 3, h * 0.72 + d), (w / 2, s + d), (-3, h * 0.72 + d)]
        return [o + u], [o, u]
    if muster == "gespalten":
        return [[(w / 2, -5), (w + 3, -5), (w + 3, h + 3), (w / 2, h + 3)]], [[(w / 2, -5), (w / 2, h + 3)]]
    if muster == "geviert":
        m = h * 0.46
        return ([[(w / 2, -5), (w + 3, -5), (w + 3, m), (w / 2, m)],
                 [(-3, m), (w / 2, m), (w / 2, h + 3), (-3, h + 3)]],
                [[(w / 2, -5), (w / 2, h + 3)], [(-3, m), (w + 3, m)]])
    return [], []


def _heraldik(ctx, w, h, name, tinte):
    """Farben als Schraffur wie auf alten Stichen."""
    K._heraldik(ctx, 0, 0, w, h, {"rot": "weinrot", "rostrot": "weinrot", "purpur": "tannengruen",
                                  "graublau": "dunkelblau"}.get(name, name), tinte)


def zeichne(ctx, text, x, y, w, h, m, a, heirat, stil):
    if stil.form.endswith("_rund"):
        # ein Kreis bleibt ein Kreis; er steht unten auf, wo der Ast ankommt
        y, h = y + h - w * 1.04, w * 1.04
    ctx.save()
    ctx.translate(x, y)
    try:
        _zeichne(ctx, text, w, h, m, a, heirat, stil, random.Random(int(x * 13 + y * 7)))
    finally:
        ctx.restore()


def _zeichne(ctx, text, w, h, m, a, heirat, stil, rnd):
    art = getattr(stil, "art", "eiche")
    hell_tafel = not (stil.form == "ritter" or stil.form.startswith("wappen"))
    tinte, stamm = TINTE, a == "stamm"
    if hell_tafel:
        name, muster, umriss = "", "frei", "tafel"
        feld, zweit, hell = (0.975, 0.925, 0.775) if stamm else (0.965, 0.930, 0.835), (0.62, 0.42, 0.16), True
    else:
        name, muster, umriss = zerlegen(stil.form)
        feld, zweit, hell = FARBEN[name]
    lasur, schraffur = True, True
    pal = K.PALETTE.get(art)
    if art == "tusche":
        tinte = pal["tinte"]
        grau = 0.3 * feld[0] + 0.59 * feld[1] + 0.11 * feld[2]
        feld = pal["feld"] if hell_tafel else K._mischen(feld, (grau,) * 3, 0.45)
        zweit = pal["stamm"] if hell_tafel else pal["feld"]
    elif art in ("kupferstich", "schwarzweiss"):
        tinte, feld, hell, lasur = pal["tinte"], pal["feld"], True, False
        zweit, schraffur = pal["feld"], art == "kupferstich"
    elif art == "scherenschnitt":
        tinte, lasur, schraffur = pal["tinte"], False, False
        hell = hell_tafel or hell
        feld, zweit = (pal["feld"], tinte) if hell else (tinte, pal["feld"])
    elif art == "aquarell" and not hell_tafel:
        feld = K._mischen(feld, (1, 1, 1), 0.10 if not hell else 0.25)
    schrift = tinte if hell else (0.99, 0.96, 0.88)

    # erst den Text setzen: das Muster lässt ihm Platz
    namen, daten = Z._schild_zeilen(m, a, heirat, stil)
    breit = {"spitz": 0.76, "geschweift": 0.80, "tafel": 0.86}.get(umriss, 0.82)
    voll = {"spitz": 0.80, "halbrund": 0.92, "geschweift": 0.86, "tafel": 0.84}.get(umriss, 0.87)
    namensfeld = block = None
    streifen, frei = (0.21, 0.42), []
    if F.ist(umriss):
        # jede Zeile nutzt die Breite, die der Schild in ihrer Höhe hat
        _seiten, y0, _y1, *streifen, y1 = F._MASSE[umriss]
        if muster in MIT_NAMENSFELD:
            a0, a1 = streifen if muster == "balken" else (y0 * 0.75, streifen[1])
            frei = F.satz(text, namen[:1], umriss, w, h, a0 + 0.01, a1 - 0.01)
            namensfeld = (None, h * a0, h * a1)
            rest, oben = namen[1:] + daten, a1 + 0.02
        else:
            rest, oben = namen + daten, max(y0 * 0.8, 0.33) if muster == "eichenlaub" else y0 * 0.8
        if rest:
            zeilen = F.satz(text, rest, umriss, w, h, oben, y1, lage=0.3)
            if zeilen:
                block = (zeilen, zeilen[0][2])
        rest = []
    elif muster in MIT_NAMENSFELD:
        by0, by1 = (h * 0.21, h * 0.42) if muster == "balken" else (h * 0.055, h * 0.29)
        namensfeld = (Z._passend(text, [namen[0]], w - 11, by1 - by0 - 2), by0, by1)
        rest, oben = namen[1:] + daten, by1 + 3
    else:
        rest, oben = namen + daten, h * (0.31 if muster == "eichenlaub" else 0.10)
    if rest:
        platz = h * voll - oben
        lay = Z._passend(text, rest, w * breit, platz)
        block = (lay, oben + max(0.0, (platz - lay.h) * 0.32))

    kante = _kante(w, h, umriss, rnd)

    def form():
        ctx.move_to(*kante[0])
        for p in kante[1:]:
            ctx.line_to(*p)
        ctx.close_path()

    if art == "scherenschnitt":
        form()
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_source_rgb(*pal["papier"])
        ctx.set_line_width(7.0)
        ctx.stroke()
    form()
    ctx.set_source_rgb(*feld)
    ctx.fill()

    ctx.save()
    form()
    ctx.clip()
    if lasur:
        _flecken(ctx, rnd, w, h, feld, 9, 0.13 if hell else 0.22)
    if art == "kupferstich" and name:
        _heraldik(ctx, w, h, name, tinte)
    flaechen, linien = _muster_flaechen(muster, w, h, tuple(streifen))
    leise = muster not in MIT_NAMENSFELD        # hinter der Schrift zurückhaltend
    if art == "schwarzweiss":
        musterfarbe = feld
    elif art == "scherenschnitt":
        musterfarbe = feld if leise else zweit
    elif art == "kupferstich":
        musterfarbe = feld
    elif leise:
        musterfarbe = K._mischen(feld, (1, 1, 1) if hell else (0, 0, 0), 0.38 if hell else 0.36)
    else:
        musterfarbe = zweit
    for f in flaechen:
        ctx.save()
        ctx.move_to(*f[0])
        for p in f[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        ctx.set_source_rgb(*musterfarbe)
        ctx.fill_preserve()
        ctx.clip()
        if lasur:
            _flecken(ctx, rnd, w, h, musterfarbe, 6, 0.16)
        ctx.restore()
    if lasur:
        # Pinselzüge und der Farbrand, der beim Trocknen stehen bleibt
        for _ in range(5):
            px, py, l = w * rnd.random(), h * rnd.uniform(0, 0.8), h * rnd.uniform(0.2, 0.5)
            pts = [(px + l * 0.16 * t, py + l * t) for t in (0, 0.25, 0.5, 0.75, 1)]
            K._pinsel(ctx, pts, [0.4, 4, 6, 3, 0.4])
            ctx.set_source_rgba(1, 0.97, 0.9, 0.05 if not hell else 0.16)
            ctx.fill()
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for dick, alpha in ((13, 0.09), (7, 0.13), (3.2, 0.22)):
            form()
            ctx.set_source_rgba(*K._mischen(feld, tinte, 0.75), alpha)
            ctx.set_line_width(dick)
            ctx.stroke()
    linienfarbe = tinte
    if leise and not hell:
        linienfarbe = zweit
    ctx.save()
    if leise and block and linien:
        # die Linien setzen hinter der Schrift aus
        lay, oy = block
        lw, lh = (lay.w, lay.h) if not F.ist(umriss) else (max(q[0].w for q in lay), sum(q[0].h for q in lay))
        ctx.rectangle(-9, -9, w + 18, h + 18)
        ctx.rectangle(w / 2 + lw / 2 + 2, oy - 1, -lw - 4, lh + 2)
        ctx.clip()
    for l in linien:
        _linie(ctx, rnd, l, 1.0, linienfarbe)
    ctx.restore()
    if art == "kupferstich" and name:
        # ruhiges Feld für die Daten
        ctx.save()
        ctx.translate(w / 2, h * 0.56)
        ctx.scale(w * 0.62, h * 0.52)
        g = cairo.RadialGradient(0, 0, 0.45, 0, 0, 1)
        g.add_color_stop_rgba(0, *feld, 0.96)
        g.add_color_stop_rgba(1, *feld, 0.0)
        ctx.set_source(g)
        ctx.arc(0, 0, 1, 0, 6.3)
        ctx.fill()
        ctx.restore()
    if muster == "eichenlaub":
        _eichenlaub(ctx, w, h, zweit if not (hell and art in ("kupferstich", "schwarzweiss")) else feld,
                    tinte if hell else zweit, art)
    if umriss == "rahmen":
        _zierrahmen(ctx, w, h, feld, zweit, tinte, art, rnd)
    if schraffur:
        # Schattenstriche der Feder an der rechten Seite und unten
        for j in range(15):
            t = 0.13 + 0.055 * j
            lang = w * (0.055 + 0.06 * abs(math.sin(j * 1.9))) * (1.0 + t * 0.4)
            rx = max([p[0] for p in kante if abs(p[1] - h * t) < 5 and p[0] > w / 2] or [w])
            _linie(ctx, rnd, [(rx + 1, h * t - 2), (rx - lang, h * t + lang * 0.55)], 0.55,
                   tinte if hell else K._mischen(feld, (0, 0, 0), 0.75))
    ctx.restore()

    # Kontur: kräftiger Federzug, innen eine feine zweite Linie
    dick = {"schwarzweiss": 1.6, "scherenschnitt": 3.4, "tusche": 2.8}.get(art, 1.9)
    K._randlinie(ctx, kante + kante[:2], rnd, dick, tinte)
    innen = [(w / 2 + (px - w / 2) * (1 - 7.0 / w), h * 0.49 + (py - h * 0.49) * (1 - 7.4 / h))
             for px, py in kante]
    verziert = F.ist(umriss) and umriss not in F.SCHLICHT
    if verziert:
        metall = {"schwarzweiss": feld, "kupferstich": feld, "scherenschnitt": pal and pal["feld"],
                  "tusche": pal and pal["feld"]}.get(art) or \
            (zweit if 0.3 * zweit[0] + 0.59 * zweit[1] + 0.11 * zweit[2] > 0.45 else (0.80, 0.62, 0.34))
        if stamm and art not in ("schwarzweiss", "kupferstich", "scherenschnitt", "tusche"):
            metall = K._mischen(metall, (0.98, 0.76, 0.26), 0.6)
        F.zierrat(ctx, umriss, w, h, metall, tinte, rnd, art in ("schwarzweiss", "scherenschnitt"))
    elif stamm or art not in ("schwarzweiss", "scherenschnitt"):
        if art in ("schwarzweiss", "kupferstich"):
            f = tinte
        elif art == "scherenschnitt" and hell:
            f = tinte
        elif art == "tusche" and hell_tafel and stamm:
            f = pal["stamm"]
        elif hell:
            f = (0.62, 0.42, 0.14) if stamm else K._mischen(tinte, feld, 0.45)
        else:
            f = (0.93, 0.76, 0.40) if stamm else K._mischen(feld, zweit, 0.45)
            if art in ("tusche", "scherenschnitt"):
                f = pal["feld"]
        K._randlinie(ctx, innen + innen[:2], rnd, 1.5 if stamm else 0.7, f, None, 0.0 if stamm else 0.05)

    # Schrift
    if namensfeld:
        lay, by0, by1 = namensfeld
        if art == "scherenschnitt":
            ctx.set_source_rgb(*(pal["feld"] if hell else tinte))
        elif 0.3 * musterfarbe[0] + 0.59 * musterfarbe[1] + 0.11 * musterfarbe[2] < 0.45:
            ctx.set_source_rgb(0.99, 0.96, 0.88)
        else:
            ctx.set_source_rgb(*tinte)
        if lay is not None:
            lay.zeige(w / 2, (by0 + by1) / 2 - lay.h / 2)
        for q, x, y in frei:
            q.zeige(x, y)
    if block:
        ctx.set_source_rgb(*schrift)
        if F.ist(umriss):
            for q, x, y in block[0]:
                q.zeige(x, y)
        else:
            block[0].zeige(w / 2, block[1])


def _zierrahmen(ctx, w, h, feld, zweit, tinte, art, rnd):
    """Breiter Rahmen um den inneren Schild."""
    farbe = zweit
    if art in ("schwarzweiss", "kupferstich"):
        farbe = feld
    elif 0.3 * zweit[0] + 0.59 * zweit[1] + 0.11 * zweit[2] < 0.45 and art != "scherenschnitt":
        farbe = (0.80, 0.62, 0.34)
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ctx.rectangle(-9, -9, w + 18, h + 18)
    F.pfad(ctx, 0, 0, w, h, "innen")
    ctx.set_source_rgb(*farbe)
    ctx.fill()
    ctx.restore()
    pts = [(x * w, y * h) for x, y in F.punkte("innen")]
    K._randlinie(ctx, pts + pts[:2], rnd, 1.3, tinte)


def _eichenlaub(ctx, w, h, farbe, linie, art):
    """Zwei Eichenblätter und eine Eichel im Schildhaupt."""
    cx, cy, gr = w / 2, h * 0.225, h * 0.175
    for sg, nr in ((-1, 3), (1, 14)):
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(sg * 1.18)
        ctx.scale(gr * 1.15, gr * 1.15)
        ctx.append_path(K._blatt_pfad(nr, "form"))
        ctx.set_source_rgb(*farbe)
        ctx.fill_preserve()
        ctx.set_source_rgb(*(linie if farbe != linie else K._mischen(farbe, (0, 0, 0), 0.6)))
        ctx.set_line_width(0.045)
        ctx.stroke()
        ctx.append_path(K._blatt_pfad(nr, "adern"))
        ctx.set_line_width(0.035)
        ctx.stroke()
        ctx.restore()
    ctx.save()
    ctx.translate(cx, cy - gr * 0.55)
    for rx, ry, dy in ((0.15, 0.25, 0.10), (0.19, 0.12, -0.08)):
        ctx.save()
        ctx.translate(0, gr * dy)
        ctx.scale(gr * rx * 1.5, gr * ry * 1.5)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgb(*farbe)
        ctx.fill_preserve()
        ctx.set_source_rgb(*(linie if farbe != linie else K._mischen(farbe, (0, 0, 0), 0.6)))
        ctx.set_line_width(0.8)
        ctx.stroke()
    ctx.restore()
