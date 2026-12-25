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
# Eichen-Stammbaum – Wurzeln
#
"""Wurzeln des Baums: Entwurf und Form.

Die Wurzeln laufen wie in der Natur rundum strahlenförmig vom Stammfuß weg
(der Boden liegt leicht schräg im Bild), werden schnell dünner, gabeln sich
und tauchen spitz in den Boden. Eine Wurzel ist ein Eintrag

    {"an": Nummer der Mutterwurzel oder -1, "t": Stelle darauf (0…1),
     "p": Stützpunkte, "b": Breite am Anfang, "e": Breite an der Spitze,
     "s": Zufallszahl für die Knorren}

in Vielfachen der Breite des Stammfußes; der Nullpunkt liegt in der Mitte des
Fußes. Bei Verzweigungen zählen die Stützpunkte ab der Stelle, an der sie
abzweigen: So wandern sie mit, wenn die Mutterwurzel bewegt wird. Genau diese
Liste speichert die Ansicht, wenn der Nutzer die Wurzeln selbst bearbeitet.
"""

import math
import random

SCHRAEG = 0.30              # so stark ist die Tiefe des Bodens verkürzt
GRENZE = 0.9                # ein Zweig ist höchstens so dick wie dieser Teil der Mutterwurzel
GRUND = -0.015              # Höhe des Bodens in der Mitte des Stammes

# Anzahl, Länge, Dicke, Ansatzhöhe, Windung, Verzweigung
FORMEN = {
    "kraeftig": (1.0, 1.0, 1.0, 1.0, 1.0, 1.0),
    "gedrungen": (0.8, 0.55, 1.25, 1.1, 0.7, 0.5),
    "ausladend": (1.1, 1.55, 1.0, 1.0, 1.1, 1.4),
    "flach": (1.0, 1.25, 0.8, 0.5, 0.7, 0.9),
    "fein": (1.7, 1.0, 0.55, 0.8, 1.3, 1.6),
}


def entwerfen(form, alter, knorrig, halbe, rnd):
    """Neues Wurzelwerk. halbe(h): halbe Stammbreite in der Höhe h."""
    zahl, weit, dick, hoch, wind, gabeln = FORMEN.get(form) or FORMEN["kraeftig"]
    wind *= 0.6 + 0.4 * knorrig
    liste = []
    n = max(5, int(round((6.0 + 4.0 * alter) * zahl)))
    vorige = 1.0
    for i in range(n):
        # Winkel um den Stamm: 0 rechts, 90 vorn, 180 links
        grad = 1 + 178 * (i + 0.5 + rnd.uniform(-0.36, 0.36)) / n
        w = math.radians(grad)
        staerke = rnd.choice([q for q in (0.55, 0.75, 1.0, 1.2) if abs(q - vorige) > 0.15])
        vorige = staerke
        quer = math.hypot(math.sin(w), 0.72 * math.cos(w))
        breit = (0.11 + 0.15 * staerke) * dick * quer * (1 + 0.15 * math.sin(w) ** 2) * (0.75 + 0.25 * alter)
        lang = (0.45 + 0.55 * staerke * rnd.uniform(0.75, 1.25)) * weit * (0.7 + 0.3 * alter)
        h0 = (0.17 + 0.17 * staerke * rnd.uniform(0.7, 1.2)) * hoch
        punkte, boden = [], []
        x = math.cos(w) * halbe(h0) * 0.62
        punkte.append((x, GRUND * 0.5 - h0 + 0.05 * math.sin(w)))
        # am Stamm herab, dann flach über den Boden
        r0, lauf = 0.34, 0.0
        gx, gd = math.cos(w) * r0, math.sin(w) * r0
        # vorn mehr zur Seite als geradewegs auf den Betrachter zu
        seite = 1 if math.cos(w) < 0 else -1
        ziel = w + seite * math.radians(rnd.uniform(4, 30)) * math.sin(w)
        richtung = w + math.radians(rnd.uniform(-8, 8))
        schritte = 6
        for j in range(schritte + 1):
            hoehe = h0 * 0.50 * math.exp(-lauf / 0.13) if j < schritte else 0.0
            welle = 0.012 * math.sin(j * 2.1 + i) * wind if 1 < j < schritte else 0.0
            punkte.append((gx, GRUND + gd * SCHRAEG - hoehe - welle))
            boden.append((gx, gd, richtung))
            s = lang / schritte * (0.75 if j == 0 else 1.05)
            gx += math.cos(richtung) * s
            gd += math.sin(richtung) * s
            lauf += s
            richtung += (ziel - richtung) * 0.45 + math.radians(rnd.gauss(0, 17)) * wind
        nr = len(liste)
        liste.append(_eintrag(-1, 0.0, punkte, breit, rnd))
        # Gabelungen: abwechselnd nach beiden Seiten
        richt = rnd.choice((-1, 1))
        for j in sorted(rnd.sample(range(2, schritte), min(3, int(gabeln * staerke * 1.7 + rnd.random())))):
            _zweig(liste, nr, (j + 1) / (schritte + 1.0), boden[j][2], richt,
                   lang * (1.0 - j / (schritte + 1.0)) * rnd.uniform(0.6, 0.95), breit * 0.46, wind, rnd,
                   rnd.random() < 0.45 * gabeln)
            richt = -richt
    return liste


def _eintrag(an, t, punkte, breit, rnd):
    return {"an": an, "t": round(t, 4), "p": [[round(x, 4), round(y, 4)] for x, y in punkte],
            "b": round(breit, 4), "e": 0.004, "s": rnd.randrange(10000)}


def _zweig(liste, an, t, richtung, seite, lang, breit, wind, rnd, weiter):
    richtung += seite * math.radians(rnd.uniform(22, 48))
    punkte, gx, gd, richt = [(0.0, 0.0)], 0.0, 0.0, []
    for j in range(4):
        gx += math.cos(richtung) * lang / 4
        gd += math.sin(richtung) * lang / 4
        richt.append(richtung)
        punkte.append((gx, gd * SCHRAEG - 0.008 * math.sin(j * 2.4) * wind))
        richtung += math.radians(rnd.gauss(-6 * seite, 16)) * wind
    nr = len(liste)
    quer = math.hypot(math.sin(richt[1]), 0.72 * math.cos(richt[1]))
    # eine kurze Verzweigung ist auch dünn
    liste.append(_eintrag(an, t, punkte, min(lang * 0.17, breit * quer * rnd.uniform(0.85, 1.1)), rnd))
    if weiter:
        _zweig(liste, nr, 0.5, richt[2], -seite, lang * 0.5, breit * 0.55, wind, rnd, False)


def neuer_zweig(liste, an, t, seite, richtung, dick=0.0):
    """Verzweigung, die der Nutzer hinzufügt; richtung: Verlauf der
    Mutterwurzel an dieser Stelle (Bogenmaß im Bild), dick: ihre Breite dort."""
    mutter = liste[an]
    lang = sum(math.dist(a, b) for a, b in zip(mutter["p"], mutter["p"][1:])) * 0.35 * (1.3 - t)
    lang = max(lang, 0.12) + 0.8 * dick          # muss aus der Mutterwurzel herausschauen
    w = richtung + seite * 0.62
    punkte = [(math.cos(w - seite * 0.12 * j) * lang * j / 3, math.sin(w - seite * 0.12 * j) * lang * j / 3)
              for j in range(4)]
    return _eintrag(an, t, punkte, max(0.02, min(mutter["b"] * (1 - t) * 0.6, lang * 0.2)), random.Random(len(liste) * 7 + 3))


def am_stamm(x, y, halbe):
    """Nächste Stelle auf dem Stamm, an der eine Wurzel ansetzen kann."""
    y = max(-0.42, min(-0.06, y))
    rand = halbe(-y) * 0.8
    return max(-rand, min(rand, x)), y


def neue_wurzel(x, y, halbe, nr, start=None):
    """Eine neue Wurzel vom Stamm zur Stelle (x, y); start: ihr Ansatz."""
    if start is None:
        seite = 1 if x >= 0 else -1
        h0 = 0.24
        start = (seite * min(abs(x), halbe(h0) * 0.7), GRUND - h0)
        fuss = (seite * min(abs(x) * 0.7, 0.42), min(y, GRUND + 0.05))
        breit = 0.17
    else:
        start = am_stamm(start[0], start[1], halbe)
        fuss = (start[0] + (x - start[0]) * 0.35, start[1] + (min(y, GRUND + 0.05) - start[1]) * 0.85)
        breit = max(0.03, min(0.17, 0.3 * math.dist(start, (x, y))))
    punkte = [start, fuss] + [(fuss[0] + (x - fuss[0]) * q, fuss[1] + (y - fuss[1]) * q)
                              for q in (0.35, 0.7, 1.0)]
    return _eintrag(-1, 0.0, punkte, breit, random.Random(nr * 13 + 5))


def zweig_bis(liste, an, t, dx, dy, dick):
    """Verzweigung, deren Spitze um (dx, dy) neben der Abzweigung liegt."""
    lang = math.hypot(dx, dy)
    bogen = 0.10 if dx * dy >= 0 else -0.10
    punkte = [(dx * q - dy * bogen * 4 * q * (1 - q), dy * q + dx * bogen * 4 * q * (1 - q))
              for q in (0.0, 1 / 3.0, 2 / 3.0, 1.0)]
    return _eintrag(an, t, punkte, max(0.015, min(dick * 0.7, lang * 0.2)), random.Random(len(liste) * 7 + 3))


def entfernen(liste, nr):
    """Liste ohne diese Wurzel und alles, was von ihr abzweigt."""
    weg = {nr}
    while True:
        dazu = {i for i, e in enumerate(liste) if e["an"] in weg} - weg
        if not dazu:
            break
        weg |= dazu
    neu = {}
    for i in range(len(liste)):
        if i not in weg:
            neu[i] = len(neu)
    return [dict(e, an=neu.get(e["an"], -1)) for i, e in enumerate(liste) if i in neu]


def _kurve(p, n):
    """Weiche Linie durch die Stützpunkte, gleichmäßig in n Schritte geteilt;
    dazu der Anteil der Strecke bei jedem Stützpunkt."""
    q = [(2 * p[0][0] - p[1][0], 2 * p[0][1] - p[1][1])] + list(p) \
        + [(2 * p[-1][0] - p[-2][0], 2 * p[-1][1] - p[-2][1])]
    fein, marken = [tuple(p[0])], [0]
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(1, 11):
            u = k / 10.0
            fein.append(tuple(0.5 * (2 * b[m] + (c[m] - a[m]) * u + (2 * a[m] - 5 * b[m] + 4 * c[m] - d[m]) * u * u
                                     + (3 * b[m] - a[m] - 3 * c[m] + d[m]) * u ** 3) for m in (0, 1)))
        marken.append(len(fein) - 1)
    lauf = [0.0]
    for a, b in zip(fein, fein[1:]):
        lauf.append(lauf[-1] + math.dist(a, b))
    ganz = lauf[-1] or 1.0
    aus, j = [], 0
    for i in range(n + 1):
        ziel = ganz * i / n
        while j < len(lauf) - 2 and lauf[j + 1] < ziel:
            j += 1
        u = (ziel - lauf[j]) / ((lauf[j + 1] - lauf[j]) or 1.0)
        aus.append((fein[j][0] + (fein[j + 1][0] - fein[j][0]) * u, fein[j][1] + (fein[j + 1][1] - fein[j][1]) * u))
    return aus, [lauf[m] / ganz for m in marken], ganz


def bauen(liste, fuss, yb, halbe):
    """Aus der Liste werden die Wurzeln des Plans (Mittellinie und Breiten)."""
    teile = []
    for nr, e in enumerate(liste):
        an = e["an"]
        if an >= nr or (an >= 0 and teile[an] is None):
            teile.append(None)                   # beschädigter Eintrag
            continue
        if an < 0:
            ox, oy = 0.0, yb
            dick = None
        else:
            mutter = teile[an]["punkte"]
            u = max(0.0, min(1.0, e["t"])) * (len(mutter) - 1)
            i = min(len(mutter) - 2, int(u))
            ox, oy = (mutter[i][m] + (mutter[i + 1][m] - mutter[i][m]) * (u - i) for m in (0, 1))
            dick = teile[an]["breiten"][i]       # so dick ist die Mutterwurzel hier
        roh = [(ox + x * fuss, oy + y * fuss) for x, y in e["p"]]
        laenge = sum(math.dist(a, b) for a, b in zip(roh, roh[1:]))
        n = max(14, min(60, int(laenge / 9)))
        pts, marken, laenge = _kurve(roh, n)
        rnd = random.Random(e["s"])
        ph = [rnd.uniform(0, 6.3) for _ in range(6)]
        b0, b1 = e["b"] * fuss, max(1.2, e["e"] * fuss)
        if dick is not None:
            b0 = min(b0, GRENZE * dick)          # nie dicker als ihre Mutterwurzel
            b1 = min(b1, b0)
        br, neu = [], []
        voll = marken[1] if an < 0 and len(marken) > 3 else 0.0   # am Stamm noch in voller Breite
        kinder = [k["t"] for k in liste if k["an"] == nr]
        for j, (x, y) in enumerate(pts):
            s = j / n
            # erst schnell, dann langsam dünner; hinter jeder Gabelung ein Stück
            q = max(0.0, s - voll) / (1 - voll)
            b = b1 + (b0 - b1) * (0.45 * (1 - q) ** 3.2 + 0.55 * (1 - q) ** 0.85)
            if s < voll:
                b *= 0.40 + 0.60 * math.sin(math.pi / 2 * s / voll)   # wächst schmal aus dem Stamm
            for t in kinder:
                b *= 1 - 0.17 / (1 + math.exp(-(s - t) * 40))
            wo = s * laenge
            b *= 1 + 0.09 * math.sin(wo / 21 + ph[0]) + 0.04 * math.sin(wo / 9.5 + ph[1])
            if dick is not None:
                # wächst schmal aus der Mutterwurzel und schwillt dann erst an
                u = min(1.0, wo / min(0.6 * dick + 2.4 * b0, 0.6 * laenge + 1))
                b0_ = min(b, 0.55 * dick)
                b = b0_ + (b - b0_) * u * u * (3 - 2 * u)
            br.append(max(1.2, b))
            # kleine Knicke, an den Enden keine
            a, c = pts[max(0, j - 1)], pts[min(n, j + 1)]
            d = math.dist(a, c) or 1.0
            q = (0.055 * b + 1.6) * math.sin(math.pi * s) ** 0.5 * (
                math.sin(wo / 23 + ph[2]) + 0.35 * math.sin(wo / 11.5 + ph[3]))
            neu.append((x - (c[1] - a[1]) / d * q, y + (c[0] - a[0]) / d * q))
        if an < 0:
            innen = next((j for j, (x, y) in enumerate(neu)
                          if abs(x) > halbe((yb - y) / fuss) * fuss - 2), n // 3)
            innen = max(3, min(innen, n // 2))
        else:
            # erst wo sie aus der Mutterwurzel herausschaut
            nah = list(zip(teile[an]["punkte"], teile[an]["breiten"]))
            innen = next((j for j, p in enumerate(neu)
                          if all(math.dist(p, q) > b * 0.42 for q, b in nah)), 3)
            innen = max(2, min(innen, n // 2))
        teile.append({"punkte": neu, "breiten": br, "w0": b0, "w1": b1, "wurzel": True, "innen": innen,
                      "nr": nr, "an": an, "marken": marken, "laenge": laenge,
                      "grenze": 0.9 if dick is None else min(0.9, GRENZE * dick / fuss)})

    # von hinten nach vorn; Verzweigungen nach ihrer Mutterwurzel
    def stamm(t):
        while t["an"] >= 0:
            t = teile[t["an"]]
        return t
    da = [t for t in teile if t is not None]
    da.sort(key=lambda t: (stamm(t)["punkte"][len(stamm(t)["punkte"]) * 2 // 3][1], stamm(t)["nr"], t["nr"]))
    return da
