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
# Eichen-Stammbaum – japanische Banner (cairo)
#

"""Eichen-Stammbaum: japanische Formen für das Familienbanner.

Hängerolle (Kakemono), Querrolle (Emaki), Vorhang (Noren), Fächer (Ogi) und
Holztafel (Ema). Alles ist gemalt; die Schrift passt sich dem freien Feld an."""

import math
import random

import cairo

import eichenbaum_kunst as K
import eichenbaum_zeichnen as Z

NAMEN = ("jp_haengerolle", "jp_querrolle", "jp_vorhang", "jp_faecher", "jp_holztafel")
# Form: Breite (Anteil am Band), Seitenverhältnis, Schriftfeld (x0, y0, x1, y1),
# Schriftmaß im Verhältnis zur Breite
_FORM = {
    "jp_haengerolle": (0.42, 0.80, (0.17, 0.24, 0.83, 0.76), 0.86),
    "jp_querrolle": (1.00, 5.2, (0.13, 0.20, 0.87, 0.80), 0.72),
    "jp_vorhang": (0.78, 2.7, (0.09, 0.26, 0.91, 0.76), 0.80),
    "jp_faecher": (0.80, 1.72, (0.21, 0.13, 0.79, 0.56), 0.74),
    "jp_holztafel": (0.52, 1.42, (0.13, 0.33, 0.87, 0.86), 0.90),
}
TINTE = (0.16, 0.11, 0.10)
PAPIER = (0.965, 0.930, 0.840)
ZINNOBER = (0.76, 0.22, 0.17)
INDIGO = (0.155, 0.215, 0.370)
GOLD = (0.83, 0.67, 0.36)
ROSA = (0.95, 0.70, 0.77)


def ist(form):
    return form in _FORM


def bannermasse(form, breite):
    """(Breite, Höhe) des Banners, wo ein Band so breit wie „breite“ wäre."""
    anteil, seiten, _feld, _mass = _FORM[form]
    b = max(300.0, breite * anteil)
    return b, b / seiten


# ---------------------------------------------------------------------------
# Schrift
# ---------------------------------------------------------------------------

def bannertext(ctx, text, lage, stil, schrift, farbe):
    """Überschrift und Zeitraum so groß wie möglich in das freie Feld."""
    cx, cy, w, h = lage
    _anteil, _seiten, (x0, y0, x1, y1), mass = _FORM[stil.banner_form]
    b, hoch = (x1 - x0) * w, (y1 - y0) * h
    beste = None
    for zeilen in eichenbaum_kartusche._bannerzeilen(text, stil.banner_text or "", stil.banner_unter or "",
                                                     stil, schrift, w * mass):
        lagen = [text.layout([z], None) for z in zeilen]
        f = min(1.0, 0.97 * hoch / max(1.0, sum(q.h for q in lagen)), b / max(1.0, max(q.w for q in lagen)))
        if beste is None or f > beste[0] * 1.10:             # im Zweifel weniger Zeilen
            beste = (f, zeilen)
    if beste is None:
        return
    f, zeilen = beste
    lagen = [text.layout([(t, fam, art, g * f)], None) for t, fam, art, g in zeilen]
    y = cy - h / 2 + y0 * h + (hoch - sum(q.h for q in lagen)) / 2
    ctx.set_source_rgb(*farbe)
    for q in lagen:
        q.zeige(cx - w / 2 + (x0 + x1) / 2 * w, y)
        y += q.h


# ---------------------------------------------------------------------------
# Bausteine
# ---------------------------------------------------------------------------

def _eck(ctx, x, y, w, h, r=0.0):
    r = min(r, w / 2, h / 2)
    if r <= 0:
        ctx.rectangle(x, y, w, h)
        return
    ctx.new_sub_path()
    for mx, my, a in ((x + w - r, y + r, -0.5), (x + w - r, y + h - r, 0), (x + r, y + h - r, 0.5), (x + r, y + r, 1)):
        ctx.arc(mx, my, r, a * math.pi, (a + 0.5) * math.pi)
    ctx.close_path()


def _blume(ctx, x, y, r, farbe, kern, dreh=0.0):
    """Kirschblüte als Wappenzeichen: fünf gekerbte Blätter."""
    for j in range(5):
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(dreh + j * 2 * math.pi / 5)
        ctx.scale(r, r)
        ctx.move_to(0, -0.08)
        ctx.curve_to(0.34, -0.30, 0.46, -0.66, 0.20, -1.0)
        ctx.line_to(0, -0.82)
        ctx.line_to(-0.20, -1.0)
        ctx.curve_to(-0.46, -0.66, -0.34, -0.30, 0, -0.08)
        ctx.restore()
        ctx.set_source_rgb(*farbe)
        ctx.fill_preserve()
        ctx.set_source_rgba(*kern, 0.7)
        ctx.set_line_width(max(0.5, r * 0.05))
        ctx.stroke()
        w = dreh + j * 2 * math.pi / 5 - math.pi / 2
        ctx.move_to(x, y)
        ctx.line_to(x + math.cos(w) * r * 0.42, y + math.sin(w) * r * 0.42)
        ctx.stroke()
    ctx.arc(x, y, r * 0.12, 0, 2 * math.pi)
    ctx.set_source_rgb(*kern)
    ctx.fill()


def _wellen(ctx, x, y, w, h, grund, linie, r):
    """Brokat mit dem Wellenmuster Seigaiha."""
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    ctx.set_source_rgb(*grund)
    ctx.paint()
    ctx.set_line_width(r * 0.09)
    for zeile in range(int(h / (r * 0.5)) + 3):
        for spalte in range(-1, int(w / (2 * r)) + 2):
            mx, my = x + spalte * 2 * r + (r if zeile % 2 else 0), y + zeile * r * 0.5
            ctx.arc(mx, my, r, math.pi, 2 * math.pi)
            ctx.close_path()
            ctx.set_source_rgb(*grund)
            ctx.fill()
            for q in (0.96, 0.66, 0.36):
                ctx.arc(mx, my, r * q, math.pi, 2 * math.pi)
                ctx.set_source_rgb(*linie)
                ctx.stroke()
    ctx.restore()


def _papier(ctx, x, y, w, h, farbe, rnd):
    """Handgeschöpftes Papier mit feinen Fasern, zum Rand hin wärmer."""
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    g = cairo.RadialGradient(x + w / 2, y + h / 2, 0, x + w / 2, y + h / 2, math.hypot(w, h) / 2)
    g.add_color_stop_rgb(0, *K._mischen(farbe, (1, 1, 1), 0.35))
    g.add_color_stop_rgb(1, *K._mischen(farbe, (0.80, 0.66, 0.44), 0.22))
    ctx.set_source(g)
    ctx.paint()
    ctx.set_line_width(max(0.4, w * 0.0011))
    for _ in range(70):
        px, py, a, l = x + rnd.random() * w, y + rnd.random() * h, rnd.uniform(0, 6.3), rnd.uniform(0.01, 0.035) * w
        ctx.move_to(px, py)
        ctx.curve_to(px + math.cos(a) * l * 0.4, py + math.sin(a) * l * 0.4, px + math.cos(a + 0.7) * l * 0.7,
                     py + math.sin(a + 0.7) * l * 0.7, px + math.cos(a) * l, py + math.sin(a) * l)
        ctx.set_source_rgba(0.62, 0.48, 0.30, rnd.uniform(0.12, 0.30))
        ctx.stroke()
    ctx.restore()


def _stab(ctx, x, y, w, h, farbe, quer=False):
    """Runder Stab, waagrecht oder (quer) senkrecht."""
    g = cairo.LinearGradient(x, 0, x + w, 0) if quer else cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgb(0, *K._mischen(farbe, (0, 0, 0), 0.25))
    g.add_color_stop_rgb(0.30, *K._mischen(farbe, (1, 1, 1), 0.38))
    g.add_color_stop_rgb(1, *K._mischen(farbe, (0, 0, 0), 0.50))
    _eck(ctx, x, y, w, h, min(w, h) * 0.22)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgb(*TINTE)
    ctx.set_line_width(max(0.8, min(w, h) * 0.05))
    ctx.stroke()


def _kante(ctx, dick, farbe=TINTE, alpha=1.0):
    ctx.set_source_rgba(*farbe, alpha)
    ctx.set_line_width(dick)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def _bluetenzweig(ctx, x, y, lang, sg, farben, rnd):
    """Zarter Zweig mit Blüten in einer Ecke des Papiers."""
    pts = [(x + sg * lang * t, y + lang * (0.10 * math.sin(t * 5) + 0.22 * t)) for t in [j / 10 for j in range(11)]]
    K._pinsel(ctx, pts, [lang * (0.030 - 0.022 * j / 10) for j in range(11)])
    ctx.set_source_rgb(*farben[2])
    ctx.fill()
    for j, (t, dy, r) in enumerate(((3, -0.09, 0.085), (5, 0.07, 0.10), (7, -0.07, 0.085), (9, 0.03, 0.07), (10, -0.05, 0.05))):
        _blume(ctx, pts[t][0], pts[t][1] + dy * lang, r * lang, farben[0], farben[1], j * 0.8)


# ---------------------------------------------------------------------------
# Die fünf Formen; gemalt im Feld 0 … w, 0 … h
# ---------------------------------------------------------------------------

def _haengerolle(ctx, w, h, f, rnd):
    stab = h * 0.040
    # Schnur
    ctx.move_to(w * 0.30, h * 0.075)
    ctx.line_to(w * 0.5, 0.004 * h)
    ctx.line_to(w * 0.70, h * 0.075)
    _kante(ctx, w * 0.012, f["akzent"])
    x, y, b, t = w * 0.06, h * 0.07, w * 0.88, h * 0.86
    _wellen(ctx, x, y, b, t, f["stoff"], f["muster"], w * 0.040)
    ctx.rectangle(x, y, b, t)
    _kante(ctx, w * 0.006)
    # zwei schmale Bänder, die oben herabhängen
    for m in (0.33, 0.67):
        ctx.rectangle(w * m - w * 0.014, y, w * 0.028, h * 0.10)
        ctx.set_source_rgb(*f["gold"])
        ctx.fill_preserve()
        _kante(ctx, w * 0.003)
    for d, farbe in ((0.022, f["gold"]), (0.0, None)):
        px, py, pb, pt = w * (0.13 - d), h * (0.19 - d), w * (0.74 + 2 * d), h * (0.62 + 2 * d)
        if farbe:
            ctx.rectangle(px, py, pb, pt)
            ctx.set_source_rgb(*farbe)
            ctx.fill()
        else:
            _papier(ctx, px, py, pb, pt, f["papier"], rnd)
        ctx.rectangle(px, py, pb, pt)
        _kante(ctx, w * 0.004)
    _stab(ctx, w * 0.045, h * 0.055, w * 0.91, stab * 0.8, f["holz"])
    _stab(ctx, w * 0.035, h * 0.925, w * 0.93, stab * 1.25, f["holz"])
    for x in (0.0, 0.955):
        _stab(ctx, w * x, h * 0.915, w * 0.045, stab * 1.75, f["akzent"])


def _querrolle(ctx, w, h, f, rnd):
    x, b = w * 0.055, w * 0.89
    _wellen(ctx, x, h * 0.05, b, h * 0.90, f["stoff"], f["muster"], h * 0.075)
    ctx.rectangle(x, h * 0.05, b, h * 0.90)
    _kante(ctx, h * 0.018)
    ctx.rectangle(x, h * 0.135, b, h * 0.73)
    ctx.set_source_rgb(*f["gold"])
    ctx.fill()
    _papier(ctx, x, h * 0.155, b, h * 0.69, f["papier"], rnd)
    ctx.rectangle(x, h * 0.155, b, h * 0.69)
    _kante(ctx, h * 0.010)
    _bluetenzweig(ctx, w * 0.075, h * 0.24, h * 0.42, 1, (f["bluete"], f["akzent"], f["holz"]), rnd)
    _bluetenzweig(ctx, w * 0.925, h * 0.60, h * 0.42, -1, (f["bluete"], f["akzent"], f["holz"]), rnd)
    for x in (0.012, 0.938):
        # aufgerolltes Papier und Stab mit Knäufen
        for y in (0.0, 0.93):
            _stab(ctx, w * (x + 0.013), h * y, w * 0.024, h * 0.07, f["akzent"], True)
        _stab(ctx, w * x, h * 0.045, w * 0.050, h * 0.91, f["stoff"], True)
        for y in (0.14, 0.835):
            ctx.rectangle(w * x, h * y, w * 0.050, h * 0.025)
            ctx.set_source_rgb(*f["gold"])
            ctx.fill()


def _vorhang(ctx, w, h, f, rnd):
    teile, x0, b, oben = 1 if f.get("umriss") else 4, w * 0.04, w * 0.92, h * 0.10
    for j in range(teile):
        a, e = x0 + b * j / teile + w * 0.003, x0 + b * (j + 1) / teile - w * 0.003
        unten = h * (0.955 + 0.02 * math.sin(j * 2.1))
        schief = w * 0.006 * math.sin(j * 1.7 + 0.6)

        def bahn():
            ctx.move_to(a, oben)
            ctx.line_to(e, oben)
            ctx.curve_to(e, h * 0.4, e + schief, h * 0.7, e + schief, unten)
            ctx.curve_to(e - (e - a) * 0.3, unten + h * 0.022, a + (e - a) * 0.35, unten - h * 0.022, a + schief, unten)
            ctx.curve_to(a + schief, h * 0.7, a, h * 0.4, a, oben)
            ctx.close_path()
        bahn()
        g = cairo.LinearGradient(a, 0, e, 0)
        for t, q in ((0, 0.16), (0.18, 0.0), (0.42, 0.10), (0.65, 0.0), (0.88, 0.05), (1, 0.22)):
            g.add_color_stop_rgb(t, *K._mischen(f["tuch"], (0.03, 0.04, 0.10), q))
        ctx.set_source(g)
        ctx.fill()
        ctx.save()
        bahn()
        ctx.clip()
        ctx.set_line_width(max(0.4, h * 0.0022))
        for _ in range(60):                  # Gewebe
            y = oben + (unten - oben) * rnd.random()
            ctx.move_to(a, y)
            ctx.line_to(e, y + rnd.uniform(-1, 1))
            ctx.set_source_rgba(1, 1, 1, rnd.uniform(0.02, 0.06))
            ctx.stroke()
        ctx.rectangle(a - 9, h * 0.845, e - a + 18, h * 0.012)
        ctx.rectangle(a - 9, h * 0.868, e - a + 18, h * 0.030)
        ctx.set_source_rgb(*f["aufdruck"])
        ctx.fill()
        ctx.restore()
        bahn()
        _kante(ctx, h * 0.009)
        # Schlaufen über der Stange
        for t in (0.18, 0.82):
            m = a + (e - a) * t
            ctx.rectangle(m - w * 0.012, h * 0.018, w * 0.024, h * 0.105)
            ctx.set_source_rgb(*K._mischen(f["tuch"], (0, 0, 0), 0.10))
            ctx.fill_preserve()
            _kante(ctx, h * 0.007)
    if f.get("umriss"):                      # keine Linien quer durch die Schrift
        for j in (1, 2, 3):
            ctx.move_to(x0 + b * j / 4, h * 0.79)
            ctx.line_to(x0 + b * j / 4, h * 0.955)
            _kante(ctx, h * 0.009)
    # Bambusstange liegt vor den hinteren, unter den vorderen Hälften
    _stab(ctx, 0, h * 0.040, w, h * 0.050, f["bambus"])
    for t in (0.13, 0.37, 0.62, 0.86):
        ctx.rectangle(w * t, h * 0.034, w * 0.005, h * 0.062)
        ctx.set_source_rgb(*K._mischen(f["bambus"], (0.2, 0.1, 0), 0.5))
        ctx.fill()
    for x in (0.09, 0.91):
        _blume(ctx, w * x, h * 0.205, h * 0.062, f["bluete"], f["akzent"])


_WEIT = math.radians(61)


def _faecherblatt(ctx, w, h, innen):
    r = h * 0.965
    mx, my = w / 2, h * 0.985
    ctx.new_sub_path()
    ctx.arc(mx, my, r, -math.pi / 2 - _WEIT, -math.pi / 2 + _WEIT)
    ctx.arc_negative(mx, my, r * innen, -math.pi / 2 + _WEIT, -math.pi / 2 - _WEIT)
    ctx.close_path()
    return mx, my, r


def _faecher(ctx, w, h, f, rnd):
    n = 22
    r, mx, my = h * 0.965, w / 2, h * 0.985
    # Stäbe
    for j in range(n + 1):
        a = -math.pi / 2 - _WEIT + 2 * _WEIT * j / n
        breit = r * (0.017 if j in (0, n) else 0.010)
        lang = r * (0.995 if j in (0, n) else 0.405)
        qx, qy = -math.sin(a), math.cos(a)
        ctx.move_to(mx + qx * breit * 0.8, my + qy * breit * 0.8)
        ctx.line_to(mx + math.cos(a) * lang + qx * breit, my + math.sin(a) * lang + qy * breit)
        ctx.line_to(mx + math.cos(a) * lang - qx * breit, my + math.sin(a) * lang - qy * breit)
        ctx.line_to(mx - qx * breit * 0.8, my - qy * breit * 0.8)
        ctx.close_path()
        ctx.set_source_rgb(*f["bambus"])
        ctx.fill_preserve()
        _kante(ctx, h * 0.003)
    _faecherblatt(ctx, w, h, 0.40)
    g = cairo.RadialGradient(mx, my, r * 0.40, mx, my, r)
    g.add_color_stop_rgb(0.0, *f["gold"])
    g.add_color_stop_rgb(0.10, *K._mischen(f["papier"], f["gold"], 0.35))
    g.add_color_stop_rgb(0.45, *K._mischen(f["papier"], (1, 1, 1), 0.35))
    g.add_color_stop_rgb(0.82, *f["papier"])
    g.add_color_stop_rgb(1.0, *K._mischen(f["papier"], f["bluete"], 0.75))
    ctx.set_source(g)
    ctx.fill()
    ctx.save()
    _faecherblatt(ctx, w, h, 0.40)
    ctx.clip()
    # Zweige links und rechts, die Mitte bleibt für die Schrift frei
    for sg in (-1, 1):
        _bluetenzweig(ctx, mx + sg * r * 0.80, my - r * 0.60, r * 0.26, -sg, (f["bluete"], f["akzent"], f["holz"]), rnd)
    # Falten: jede zweite Fläche liegt im Schatten
    for j in range(2 * n):
        a0 = -math.pi / 2 - _WEIT + _WEIT * j / n
        ctx.move_to(mx, my)
        ctx.arc(mx, my, r * 1.02, a0, a0 + _WEIT / n)
        ctx.close_path()
        ctx.set_source_rgba(0.35, 0.22, 0.12, 0.085 if j % 2 else 0.0)
        ctx.fill()
    ctx.restore()
    ctx.new_sub_path()
    ctx.arc(mx, my, r * 0.985, -math.pi / 2 - _WEIT, -math.pi / 2 + _WEIT)
    if not f.get("umriss"):
        _kante(ctx, h * 0.016, f["gold"])
    ctx.new_path()
    _faecherblatt(ctx, w, h, 0.40)
    _kante(ctx, h * 0.007)
    ctx.arc(mx, my - h * 0.004, h * 0.017, 0, 2 * math.pi)
    ctx.set_source_rgb(*f["akzent"])
    ctx.fill_preserve()
    _kante(ctx, h * 0.004)


def _tafelform(ctx, w, h, rand=0.0):
    r = rand
    ctx.move_to(w * 0.5, h * 0.10 + r)
    ctx.line_to(w * 0.985 - r, h * 0.27 + r * 0.6)
    ctx.line_to(w * 0.985 - r, h * 0.985 - r)
    ctx.line_to(w * 0.015 + r, h * 0.985 - r)
    ctx.line_to(w * 0.015 + r, h * 0.27 + r * 0.6)
    ctx.close_path()


def _holztafel(ctx, w, h, f, rnd):
    # geflochtene Schnur
    ctx.move_to(w * 0.44, h * 0.20)
    ctx.curve_to(w * 0.42, h * 0.06, w * 0.47, h * 0.01, w * 0.5, h * 0.01)
    ctx.curve_to(w * 0.53, h * 0.01, w * 0.58, h * 0.06, w * 0.56, h * 0.20)
    _kante(ctx, h * (0.007 if f.get("umriss") else 0.026), TINTE)
    ctx.move_to(w * 0.44, h * 0.20)
    ctx.curve_to(w * 0.42, h * 0.06, w * 0.47, h * 0.01, w * 0.5, h * 0.01)
    ctx.curve_to(w * 0.53, h * 0.01, w * 0.58, h * 0.06, w * 0.56, h * 0.20)
    if not f.get("umriss"):
        _kante(ctx, h * 0.017, f["akzent"])
    ctx.new_path()
    _tafelform(ctx, w, h)
    g = cairo.LinearGradient(0, h * 0.1, 0, h)
    g.add_color_stop_rgb(0, *K._mischen(f["zeder"], (1, 1, 1), 0.22))
    g.add_color_stop_rgb(1, *K._mischen(f["zeder"], (0.4, 0.2, 0.05), 0.14))
    ctx.set_source(g)
    ctx.fill()
    ctx.save()
    _tafelform(ctx, w, h)
    ctx.clip()
    for j in range(34):                      # Maserung
        y = h * (0.10 + 0.90 * j / 33.0) + rnd.uniform(-1, 1) * h * 0.008
        ph, hub = rnd.uniform(0, 6.3), h * rnd.uniform(0.003, 0.016)
        ctx.move_to(0, y)
        for k in range(1, 25):
            t = k / 24.0
            ctx.line_to(w * t, y + hub * math.sin(ph + t * 5.0) - h * 0.03 * math.exp(-((t - 0.72) / 0.10) ** 2) * (1 if j % 3 else 0.4))
        ctx.set_source_rgba(0.50, 0.30, 0.13, rnd.uniform(0.14, 0.38))
        ctx.set_line_width(h * rnd.uniform(0.002, 0.006))
        ctx.stroke()
    farben = (f["bluete"], f["akzent"], f["holz"])
    _bluetenzweig(ctx, w * 0.03, h * 0.86, w * 0.20, 1, farben, rnd)
    _bluetenzweig(ctx, w * 0.97, h * 0.29, w * 0.17, -1, farben, rnd)
    ctx.restore()
    # Dachleisten und Rahmen
    _tafelform(ctx, w, h)
    _kante(ctx, h * 0.010)
    ctx.move_to(-w * 0.004, h * 0.262)
    for x, y in ((0.5, 0.070), (1.004, 0.262), (1.004, 0.312), (0.5, 0.122), (-0.004, 0.312)):
        ctx.line_to(w * x, h * y)
    ctx.close_path()
    ctx.set_source_rgb(*f["akzent"])
    ctx.fill_preserve()
    _kante(ctx, h * 0.008)
    _tafelform(ctx, w, h, h * 0.035)
    _kante(ctx, h * 0.004, TINTE, 0.55)


_MALER = {"jp_haengerolle": _haengerolle, "jp_querrolle": _querrolle, "jp_vorhang": _vorhang,
          "jp_faecher": _faecher, "jp_holztafel": _holztafel}


def umriss(ctx, form, x, y, w, h):
    """Nur die äußere Linie (Baumart „Nur Linien und Text“)."""
    ctx.save()
    ctx.translate(x, y)
    if form == "jp_faecher":
        _faecherblatt(ctx, w, h, 0.40)
    elif form == "jp_holztafel":
        _tafelform(ctx, w, h)
    elif form == "jp_haengerolle":
        ctx.rectangle(w * 0.06, h * 0.07, w * 0.88, h * 0.86)
        ctx.rectangle(w * 0.13, h * 0.19, w * 0.74, h * 0.62)
    elif form == "jp_vorhang":
        ctx.rectangle(w * 0.04, h * 0.10, w * 0.92, h * 0.86)
        for j in (1, 2, 3):                  # Schlitze nur unter der Schrift
            ctx.move_to(w * (0.04 + 0.23 * j), h * 0.80)
            ctx.line_to(w * (0.04 + 0.23 * j), h * 0.96)
        ctx.rectangle(0, h * 0.04, w, h * 0.05)
    else:
        for y in (0.05, 0.95):
            ctx.move_to(w * 0.062, h * y)
            ctx.line_to(w * 0.938, h * y)
        for q in (0.012, 0.938):
            ctx.rectangle(w * q, h * 0.02, w * 0.05, h * 0.96)
    ctx.restore()


def _farben(stil):
    if getattr(stil, "art", "") == "schwarzweiss":           # nur Umrisse, nichts Dunkles
        hell = (0.97, 0.97, 0.97)
        return dict.fromkeys(("papier", "stoff", "gold", "holz", "bambus", "zeder", "tuch", "bluete", "akzent"), hell,
                             ) | {"muster": (0.72, 0.72, 0.72), "aufdruck": hell, "schrift": (0, 0, 0), "umriss": True}
    return {"papier": PAPIER, "stoff": INDIGO, "muster": (0.48, 0.56, 0.70), "gold": GOLD, "holz": (0.30, 0.18, 0.13),
            "bambus": (0.76, 0.62, 0.34), "zeder": (0.87, 0.70, 0.47), "tuch": INDIGO, "bluete": ROSA,
            "akzent": ZINNOBER, "aufdruck": (0.95, 0.92, 0.86),
            "schrift": (0.97, 0.95, 0.90) if stil.banner_form == "jp_vorhang" else TINTE}


def banner(ctx, text, lage, stil, schrift):
    cx, cy, w, h = lage
    f = _farben(stil)
    ctx.save()
    ctx.translate(cx - w / 2, cy - h / 2)
    _MALER[stil.banner_form](ctx, w, h, f, random.Random(43))
    ctx.restore()
    bannertext(ctx, text, lage, stil, schrift, f["schrift"])


import eichenbaum_kartusche  # noqa: E402
