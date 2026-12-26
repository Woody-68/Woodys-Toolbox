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
"""Die gemalte Eiche: ein einziges großes Bild (texturen/eiche_gemalt.png) statt
gezeichneter Teile. Die Schilder verteilen sich in der Krone, sichtbare Linien
verbinden Eltern und Kinder. Das Bild wächst mit der Größe der Familie."""
import cairo

import eichenbaum_banner
import eichenbaum_kunst as K
import eichenbaum_zeichnen as Z

# Maße im Bild, als Anteil seiner Breite: Mitte des Stammes, Unterkante des
# Stammvater-Schilds, der ersten und der obersten Reihe, Ende des Bodens
MITTE = 1052 / 2048.0
UNTEN, ERSTE, OBEN, BODEN = 1700 / 2048.0, 1400 / 2048.0, 230 / 2048.0, 1965 / 2048.0
KRONE_OBEN = 60 / 2048.0
# halbe Breite der Krone in verschiedenen Höhen
_BREITE = ((180, 330), (300, 560), (450, 680), (600, 790), (800, 880), (1100, 920), (1350, 900), (1480, 760),
           (1560, 420), (1700, 330), (1950, 330))
STRECKE = 1.9             # so weit rücken die Reihen höchstens auseinander
WEIT = 2.7                # ebenso die Schilder nach außen
BREITER = 1.3             # so viel breiter als hoch darf das Bild werden
_STUFEN = {}              # fertige Bilder je Jahreszeit, jeweils halb so groß


def _halb(v):
    """Halbe Breite der Krone in der Höhe v (Anteil des Bildes)."""
    p = v * 2048.0
    if p <= _BREITE[0][0]:
        return _BREITE[0][1] / 2048.0
    for (a, b), (c, d) in zip(_BREITE, _BREITE[1:]):
        if p <= c:
            return (b + (d - b) * (p - a) / (c - a)) / 2048.0
    return _BREITE[-1][1] / 2048.0


def verteilen(plan, felder, schild_h):
    """Wählt die Größe des Bildes und verteilt die Schilder in der Krone.
    felder: (links, rechts, unten, Etage) je Block, das erste Paar steht bei 0
    in Etage 0. Liefert (Faktoren je Etage nach außen, Faktor nach oben, Hub der
    Krone). Abstände werden nur größer, nie kleiner; eine Etage rückt immer
    als Ganzes auseinander, darum kreuzen sich auch danach keine Linien."""
    oben = [f for f in felder if f[3] > 0]
    if not oben:                              # nur das erste Paar
        breit = max([1.0] + [max(-l, r) for l, r, _u, _e in felder])
        _setze(plan, max(breit / _halb(UNTEN) * 1.1, schild_h * 9.0))
        return {}, 1.0, 0.0
    hoch = max(-u for _l, _r, u, _e in oben)
    erste = min(-u for _l, _r, u, _e in oben)

    def platz(s, u, h):
        """So weit reicht die Krone in Höhe dieses Schildes nach außen."""
        return min(_halb(min(ERSTE + 0.03, UNTEN + y / s)) for y in (u, u - schild_h)) * s * q - h - 25.0

    def passt(s, fy, hub):
        return all(abs(l + r) / 2.0 <= platz(s, u * fy - hub, (r - l) / 2.0) for l, r, u, _e in oben)

    def lage(fy):
        """Bildgröße und Hub der Krone für diesen Reihenabstand."""
        s = max((hoch * fy + schild_h) / (UNTEN - OBEN), schild_h * 9.0)    # nie kleiner als ein Baum
        while True:
            # die erste Reihe soll in der Krone stehen, nicht auf dem Stamm
            hub = max(0.0, min((UNTEN - ERSTE) * s - erste * fy,
                               (UNTEN - OBEN) * s - hoch * fy - schild_h))
            if passt(s, fy, hub):
                return s, hub
            s *= 1.03
    # breite Familie: erst darf die Krone breiter werden ...
    q, fy = BREITER, 1.0
    s, hub = lage(fy)
    while q > 1.0:
        merk, q = q, max(1.0, q - 0.05)
        if lage(fy)[0] > s * 1.005:
            q = merk
            break
    # ... dann den Platz nach oben ausnutzen
    while fy < STRECKE:
        s2, hub2 = lage(fy + 0.05)
        if s2 > s * 1.005:
            break
        fy, s, hub = fy + 0.05, s2, hub2
    fx = {}
    for l, r, u, e in oben:
        m = abs(l + r) / 2.0
        if m > 1.0:
            fx[e] = min(fx.get(e, WEIT), max(1.0, platz(s, u * fy - hub, (r - l) / 2.0) * 0.96 / m))
    _setze(plan, s, q)
    return fx, fy, hub


def _setze(plan, s, q=1.0):
    """Lage des Bildes: links, oben, Breite, Höhe."""
    plan.bild = (-MITTE * s * q, -UNTEN * s, s * q, s)


def umfang(plan):
    """Links, oben, rechts, unten von Krone und Boden."""
    x, y, b, h = plan.bild
    return x + 0.008 * b, y + (KRONE_OBEN - 0.02) * h, x + 0.985 * b, y + BODEN * h


def stamm(plan):
    """Umriss des unteren Stammes: dort lässt sich der Baum mit der Maus anfassen."""
    x, y, breit, hoch = plan.bild
    return [(x + a / 2048.0 * breit, y + b / 2048.0 * hoch) for a, b in
            ((800, 1700), (860, 1500), (900, 1200), (1140, 1200), (1230, 1500), (1320, 1700))]


def _stufen(herbst):
    if herbst in _STUFEN:
        return _STUFEN[herbst]
    voll = Z._bild("eiche_gemalt.png")
    if voll is None:
        return []
    if herbst:
        laub = Z._bild("eiche_gemalt_herbst.png")
        if laub is not None:
            w, h = voll.get_width(), voll.get_height()
            neu = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
            c = cairo.Context(neu)
            c.set_source_surface(voll)
            c.paint()
            c.scale(w / float(laub.get_width()), h / float(laub.get_height()))
            # nur auf dem Baum färben, die Zeichnung der Blätter bleibt
            for op, a in ((cairo.OPERATOR_HSL_COLOR, 1.0), (cairo.OPERATOR_SOFT_LIGHT, 0.55)):
                c.set_operator(op)
                c.set_source_surface(laub)
                c.paint_with_alpha(a)
            c.identity_matrix()
            c.set_operator(cairo.OPERATOR_DEST_IN)
            c.set_source_surface(voll)
            c.paint()
            voll = neu
    stufen = [voll]
    while stufen[-1].get_width() > 400:
        a = stufen[-1]
        w, h = a.get_width() // 2, a.get_height() // 2
        b = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(b)
        c.scale(w / float(a.get_width()), h / float(a.get_height()))
        c.set_source_surface(a)
        c.get_source().set_filter(cairo.FILTER_BILINEAR)
        c.paint()
        stufen.append(b)
    _STUFEN[herbst] = stufen
    return stufen


def zeichne(ctx, plan, stil):
    """Bild und Verbindungslinien; Schilde und Banner kommen danach."""
    Z._hintergrund(ctx, plan, stil)
    stufen = _stufen(stil.jahreszeit == "herbst")
    x, y, breit, hoch = plan.bild
    if stufen:
        ziel = breit * max(abs(ctx.user_to_device_distance(1.0, 0.0)[0]), 1e-6)
        bild = stufen[0]
        for b in stufen:                      # das kleinste, das noch scharf ist
            if b.get_width() >= ziel * 0.95:
                bild = b

        def malen():
            ctx.save()
            ctx.translate(x, y)
            ctx.scale(breit / bild.get_width(), hoch / bild.get_height())
            ctx.set_source_surface(bild)
            ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
            ctx.paint()
            ctx.restore()
        K.angeglichen(ctx, plan, stil, malen)
    linien(ctx, plan)


def linien(ctx, plan):
    """Schwarze Linien (Wunsch des Nutzers) mit feinem hellen Rand, damit sie sich
    auch vom dunklen Holz abheben."""
    sicht = ctx.clip_extents()
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for dick, farbe in ((8.0, (0.96, 0.93, 0.84)), (5.0, (0.0, 0.0, 0.0))):
        ctx.set_line_width(dick)
        ctx.set_source_rgb(*farbe)
        for (xa, ya), (xb, yb) in plan.linien:
            if K._im_bild(sicht, (xa + xb) / 2, (ya + yb) / 2, (abs(xa - xb) + abs(ya - yb)) / 2 + 9):
                ctx.move_to(xa, ya)
                ctx.line_to(xb, yb)
        ctx.stroke()
    ctx.restore()


def zweig(ctx, x, y, sg, gr, herbst):
    """Eichenzweig am Banner."""
    eichenbaum_banner.eichenzweig(ctx, x, y, sg, gr, herbst)
