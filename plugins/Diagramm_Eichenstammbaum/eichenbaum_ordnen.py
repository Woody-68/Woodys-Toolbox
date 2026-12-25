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
# Eichen-Stammbaum – Schilder ordnen sich selbst an
#
"""Eichen-Stammbaum: Die Schilder ordnen sich selbst.

1. Packen: Jede Familie sucht den nächsten freien Platz neben ihren
   Geschwistern – in derselben Reihe oder einige Reihen höher, über
   schmaleren Nachbarn.
2. Abstoßen: Schilder, die eng stehen, schieben sich in freien Raum
   auseinander, Eltern rücken zur Mitte über ihren Ast.

Alles geschieht in Lagen: Lage 2r sind die Schilde der Reihe r, Lage
2r-1 ist der Zwischenraum darunter, in dem der Ast zu dieser Reihe läuft.
In jeder Lage behält jede Familie ihren eigenen Abschnitt; darum kann kein
Ast einen anderen kreuzen."""

import math

STIEL = 26.0          # halber Platz für einen Ast, der senkrecht aufsteigt
LUFT_AST = 34.0       # Abstand zweier Äste im selben Zwischenraum
HOCH = 1              # so viele Reihen darf eine Familie höchstens steigen:
                      # höher sähen die senkrechten Äste unschön aus


class Mass:
    """Maße der Zeichnung."""

    def __init__(self, sw, gap_p, gap_b, gap_f, reihe, paar=False, oben=None):
        self.sw, self.gap_p, self.gap_b, self.gap_f = sw, gap_p, gap_b, gap_f
        self.reihe = reihe        # Abstand zweier Reihen
        self.paar = paar          # Strichdiagramm: Linie beginnt zwischen den Partnern
        self.oben = oben          # Kosten je Reihe nach oben (None = nie steigen)

    def breite(self, k):
        n = len(k.schilde())
        return n * self.sw + (n - 1) * self.gap_p

    def eigen(self, k):
        """Mitte des eigenen Schildes, von der Mitte des Blocks aus."""
        return self.sw / 2 - self.breite(k) / 2

    def anker(self, k):
        """Wo der Ast zu den Kindern beginnt."""
        if self.paar and len(k.schilde()) > 1:
            return self.sw + self.gap_p / 2 - self.breite(k) / 2
        return self.eigen(k) if self.paar else 0.0

    def luft(self, lage, geschwister=False):
        if lage % 2:
            return LUFT_AST
        return self.gap_b if geschwister else self.gap_f


def formen(k, m):
    """Mögliche Formen des Teilbaums von k. Jede ist (Verschiebung der
    Eltern gegen ihre Kinder, {Lage: (links, rechts)} von k aus gemessen)."""
    w = m.breite(k)
    k.anzahl = len(k.schilde())
    k._lagen = []
    if not k.kinder:
        k._formen = [(0.0, {0: (-w / 2, w / 2)})]
        return k._formen
    for c in k.kinder:
        formen(c, m)
        k.anzahl += c.anzahl
    hin = packen(k.kinder, m, 1)
    her = packen(k.kinder, m, -1) if len(k.kinder) > 1 and m.oben is not None else None
    _kosten, k._lagen, inhalt = min([p for p in (hin, her) if p], key=lambda p: p[0])
    stiele = [x + m.eigen(c) for c, (x, _h, _f) in zip(k.kinder, k._lagen)]
    a, b = min(stiele), max(stiele)
    plaetze = [(a + b) / 2]
    if m.oben is not None and b - a > w:
        plaetze += [a, b]          # Eltern unter dem ersten oder letzten Kind
    k._formen = []
    for p in plaetze:
        x = p - m.eigen(k) if not m.paar else p - m.anker(k)
        lagen = {t + 0: (l - x, r - x) for t, (l, r) in inhalt.items()}
        an = m.anker(k)
        l, r = lagen.get(1, (0.0, 0.0))
        lagen[1] = (min(l, a - x, an) - 6, max(r, b - x, an) + 6)
        lagen[0] = (-w / 2, w / 2)
        k._formen.append((x, lagen))
    return k._formen


def packen(kinder, m, seite, rand=None):
    """Setzt Geschwister nacheinander nach außen (seite 1 = nach rechts,
    -1 = nach links). Liefert (Kosten, [(x, Reihen höher, Form)], Belegung)."""
    aussen = {}                     # Lage -> äußerste belegte Stelle
    innen = {}
    weit = rand if rand is not None else None
    hoch, vorher = 0, None
    lagen = []
    folge = kinder if seite > 0 else list(reversed(kinder))
    if rand is not None:
        folge = kinder
    for c in folge:
        eig = seite * m.eigen(c)
        bestes = None
        steigen = 0 if m.oben is None or not lagen else min(HOCH, hoch // 2)
        for h in range(steigen + 1):
            for nr, (_v, kontur) in enumerate(c._formen):
                x = None if rand is None else rand + m.gap_b + m.breite(c) / 2
                neu = []
                for t, (l, r) in kontur.items():
                    if seite < 0:
                        l, r = -r, -l
                    neu.append((t + 2 + 2 * h, l, r, t == 0 and h == 0))
                if h:
                    neu += [(t, eig - STIEL, eig + STIEL, False) for t in range(1, 2 + 2 * h)]
                for t, l, _r, naechster in neu:
                    if t in aussen:
                        q = aussen[t] + m.luft(t, naechster) - l
                    elif rand is not None:
                        q = rand + m.luft(t, naechster) - l
                    else:
                        continue
                    x = q if x is None else max(x, q)
                if x is None:
                    x = 0.0
                if vorher is not None:      # Äste bleiben in der Reihenfolge
                    x = max(x, vorher + 2 * STIEL - eig)
                rechts = max(x + r for _t, _l, r, _n in neu)
                links = min(x + l for _t, l, _r, _n in neu)
                oben = max(t for t, _l, _r, _n in neu)
                breiter = max(0.0, rechts - weit) if weit is not None else rechts - links
                preis = 0.0 if m.oben is None else m.oben
                kosten = (breiter + 0.10 * x + preis * m.reihe * (max(0, oben - hoch) / 2 + 0.30 * h)
                          + (0.12 * abs(_v - c._formen[0][0]) if nr else 0.0))
                if bestes is None or kosten < bestes[0] - 1e-6:
                    bestes = (kosten, x, h, nr, neu)
        _k, x, h, nr, neu = bestes
        for t, l, r, _n in neu:
            aussen[t] = max(aussen.get(t, x + r), x + r)
            innen[t] = min(innen.get(t, x + l), x + l)
            weit = x + r if weit is None else max(weit, x + r)
            hoch = max(hoch, t)
        vorher = x + eig
        lagen.append((seite * x, h, nr))
    if seite < 0:
        inhalt = {t: (-aussen[t], -innen[t]) for t in aussen}
        if rand is None:
            lagen.reverse()
    else:
        inhalt = {t: (innen[t], aussen[t]) for t in aussen}
    if not inhalt:
        return 0.0, lagen, inhalt
    breit = max(r for _l, r in inhalt.values()) - min(l for l, _r in inhalt.values())
    return breit + (m.oben or 0.0) * m.reihe * hoch / 2, lagen, inhalt


def setzen(k, x, hub, form, m, reihe, eltern, liste):
    """Legt den Teilbaum fest: k.x, k.hub (Reihen über der üblichen Reihe)
    und k._reihe (Reihe über der untersten der Etage)."""
    k.x, k.hub, k._reihe = x, hub, reihe
    liste.append((k, eltern))
    versatz = k._formen[form][0]
    for c, (cx, h, f) in zip(k.kinder, k._lagen):
        setzen(c, x + cx - versatz, h, f, m, reihe + 1 + h, k, liste)


# ---------------------------------------------------------------------------
# Abstoßen
# ---------------------------------------------------------------------------

def _belegung(knoten, m, stamm_x=0.0):
    """{Lage: [(links, rechts, Knoten, ist Schild)]} aller Schilde und Äste."""
    lagen = {}
    for k, eltern in knoten:
        w = m.breite(k) / 2
        r = 2 * k._reihe
        lagen.setdefault(r, []).append((k.x - w, k.x + w, k, True))
        s = k.x + m.eigen(k)
        for t in range(r - 2 * k.hub, r):       # Aufstieg an anderen vorbei
            lagen.setdefault(t, []).append((s - STIEL, s + STIEL, k, False))
        if k.kinder:
            st = [c.x + m.eigen(c) for c in k.kinder] + [k.x + m.anker(k)]
            lagen.setdefault(r + 1, []).append((min(st) - 6, max(st) + 6, k, False))
    return lagen


def abstossen(knoten, m, grenzen=None, runden=5):
    """Schilder einer Etage schieben sich auseinander. grenzen = (links,
    rechts): weiter hinaus geht es nicht. Verschoben wird ein Teilbaum als
    Ganzes oder ein Elternpaar allein; nur wenn überall Platz bleibt."""
    if not knoten:
        return
    familie = {}

    def sammeln(k):
        alle = [k]
        for c in k.kinder:
            alle += sammeln(c)
        familie[id(k)] = alle
        return alle
    da = {id(k) for k, _e in knoten}
    eltern_von = {id(k): e for k, e in knoten}
    for k, e in knoten:
        if e is None or id(e) not in da:
            sammeln(k)
    ruhe = 74.0                    # ab diesem Abstand stößt sich nichts mehr ab

    def abstaende(teile, lagen):
        """Freier Raum links und rechts der Gruppe."""
        gruppe = {id(k) for k in teile}
        frei = [1e9, 1e9]          # wie weit es wirklich geht
        fuehl = [1e9, 1e9]         # Abstand zu den Nachbarschilden
        for k in teile:
            w = m.breite(k) / 2
            r = 2 * k._reihe
            s = k.x + m.eigen(k)
            stuecke = [(r, k.x - w, k.x + w, True)]
            stuecke += [(t, s - STIEL, s + STIEL, False) for t in range(r - 2 * k.hub, r)]
            if k.kinder:
                st = [c.x + m.eigen(c) for c in k.kinder] + [k.x + m.anker(k)]
                stuecke.append((r + 1, min(st) - 6, max(st) + 6, False))
            else:
                stuecke.append((r + 1, k.x - w, k.x + w, None))   # fühlt nur
            for t, l, rr, schild in stuecke:
                for l2, r2, k2, schild2 in lagen.get(t, ()):
                    if id(k2) in gruppe:
                        continue
                    e = eltern_von.get(id(k))
                    if e is k2 and t % 2:         # der Ast der eigenen Eltern
                        continue
                    if schild is None:
                        continue
                    if t % 2:
                        luft = LUFT_AST * 0.7
                    else:
                        luft = m.gap_b if schild and schild2 and eltern_von.get(id(k2)) is e else m.gap_f * 0.8
                    if l2 + r2 > l + rr:
                        frei[1] = min(frei[1], l2 - rr - luft)
                        if schild and schild2:
                            fuehl[1] = min(fuehl[1], l2 - rr)
                    else:
                        frei[0] = min(frei[0], l - r2 - luft)
                        if schild and schild2:
                            fuehl[0] = min(fuehl[0], l - r2)
                if grenzen is not None:
                    frei[0] = min(frei[0], l - grenzen[0])
                    frei[1] = min(frei[1], grenzen[1] - rr)
        return frei, fuehl

    for runde in range(runden):
        bewegt = 0.0
        lagen = _belegung(knoten, m)
        folge = knoten if runde % 2 == 0 else list(reversed(knoten))
        for k, e in folge:
            for allein in ((False, True) if k.kinder else (False,)):
                teile = [k] if allein else familie[id(k)]
                frei, fuehl = abstaende(teile, lagen)
                drang = 0.5 * (min(ruhe, fuehl[1]) - min(ruhe, fuehl[0]))
                if allein:
                    # Eltern streben zur Mitte unter ihren Kindern
                    st = [c.x + m.eigen(c) for c in k.kinder]
                    mitte = (min(st) + max(st)) / 2 - (m.anker(k) if m.paar else m.eigen(k))
                    drang = 0.75 * (mitte - k.x) + 0.25 * drang
                elif e is not None and not e.stamm:
                    # nicht weiter von den Eltern fort als nötig
                    zug = (e.x + m.anker(e)) - (k.x + m.eigen(k))
                    drang += max(-10.0, min(10.0, 0.03 * zug))
                else:
                    drang *= 0.6
                if drang > 0:
                    dx = max(0.0, min(drang, frei[1]))
                else:
                    dx = -max(0.0, min(-drang, frei[0]))
                if abs(dx) < 1.0:
                    continue
                if e is not None and id(e) in da and not _ast_frei(k, e, dx, lagen, m):
                    continue
                if allein and not _ast_frei(None, k, dx, lagen, m):
                    continue
                for q in teile:
                    q.x += dx
                bewegt = max(bewegt, abs(dx))
                lagen = _belegung_neu(lagen, teile + ([e] if e is not None and id(e) in da else []), m)
        if bewegt < 2.0:
            break
    # ein einziges Kind steht genau über seinen Eltern, statt knapp daneben
    for k, _e in knoten:
        if len(k.kinder) != 1:
            continue
        c = k.kinder[0]
        dx = k.x + m.anker(k) - c.x - m.eigen(c)
        if not m.paar or not 0.01 < abs(dx) < 40.0:
            continue
        lagen = _belegung(knoten, m)
        frei, _fuehl = abstaende(familie[id(c)], lagen)
        if -frei[0] <= dx <= frei[1] and _ast_frei(c, k, dx, lagen, m):
            for q in familie[id(c)]:
                q.x += dx


def _belegung_neu(lagen, geaendert, m):
    """Belegung nach einem Schritt: nur die bewegten Teile neu eintragen."""
    weg = {id(k) for k in geaendert}
    for t in lagen:
        if any(id(q[2]) in weg for q in lagen[t]):
            lagen[t] = [q for q in lagen[t] if id(q[2]) not in weg]
    for t, neu in _belegung([(k, None) for k in geaendert], m).items():
        lagen.setdefault(t, []).extend(neu)
    return lagen


def _ast_frei(kind, eltern, dx, lagen, m):
    """Bleibt der Ast der Eltern frei, wenn das Kind (oder ohne Kind: das
    Elternpaar selbst) um dx rückt?"""
    st = [c.x + m.eigen(c) + (dx if c is kind else 0.0) for c in eltern.kinder]
    st.append(eltern.x + m.anker(eltern) + (dx if kind is None else 0.0))
    l, r = min(st) - 6 - LUFT_AST * 0.7, max(st) + 6 + LUFT_AST * 0.7
    # Reihenfolge der Geschwister bleibt
    folge = st[:-1]
    if any(b - a < STIEL for a, b in zip(folge, folge[1:])):
        return False
    for l2, r2, k2, _s in lagen.get(2 * eltern._reihe + 1, ()):
        if k2 is eltern or any(k2 is c for c in eltern.kinder):
            continue
        if l < r2 and l2 < r:
            return False
    return True


# ---------------------------------------------------------------------------
# Etagen am Stamm
# ---------------------------------------------------------------------------

class Lage:
    """Ergebnis: Höhe jeder Reihe am Stamm und alle Knoten der Äste."""

    def __init__(self):
        self.y_reihe = [0.0]
        self.knoten = []         # (Knoten, Eltern) ohne Stammlinie
        self.weit = 0.0
        self.oben = 0.0


def _kaesten(knoten, m, seite):
    """Belegte Strecken als (von, bis, Reihe), Abstand vom Stamm."""
    aus = []
    for t, teile in _belegung(knoten, m).items():
        for l, r, _k, _s in teile:
            if seite < 0:
                l, r = -r, -l
            aus.append((l, r, (t + 1) // 2 - 1))
    return aus


def planen(stamm, m, etage, sh, row_h, ausgeglichen=True, eng=0.0):
    """Ordnet den ganzen Baum. etage: Platz für den Ast unter einer Etage."""
    erg = Lage()
    n = len(stamm) - 1
    unten = {-1: [], 1: []}
    halb = m.sw * 0.5

    def boden(kaesten, unten_, y, weit):
        for l, r, d in kaesten + ([(0.0, weit, 0)] if weit else []):
            for ul, ur, oben in unten_:
                if l - halb < ur and ul < r + halb:
                    y = min(y, oben - etage + max(0, d) * m.reihe)
        return y

    for i in range(1, n + 1):
        geordnet = list(stamm[i - 1].kinder_mit_stamm)
        geschwister = [c for c in geordnet if c is not stamm[i]]
        for s in geschwister:
            formen(s, m)
        rand = m.breite(stamm[i]) / 2
        # Geburtsreihenfolge bleibt; geteilt wird, wo es am besten passt
        moeglich = range(len(geschwister) + 1) if ausgeglichen else [geordnet.index(stamm[i])]
        best = None
        for j in moeglich:
            seiten, y = [], erg.y_reihe[-1] - row_h
            wl = []
            hoch = 0
            for sg, teil in ((-1, list(reversed(geschwister[:j]))), (1, geschwister[j:])):
                _k, lagen, inhalt = packen(teil, m, sg, rand)
                aussen = {t: (-l if sg < 0 else r) for t, (l, r) in inhalt.items()}
                kaesten = [(rand, r, (t + 1) // 2 - 1) for t, r in aussen.items()]
                stiel = max([abs(x + m.eigen(c)) for c, (x, _h, _f) in zip(teil, lagen)] or [0.0])
                y = boden(kaesten, unten[sg], y, stiel)
                seiten.append((sg, teil, lagen))
                wl.append(max(list(aussen.values()) or [0.0]))
                hoch = max([hoch] + [(t + 1) // 2 for t in aussen])
            kosten = (2.0 * max(wl[0], wl[1], erg.weit * 0.8) + 0.5 * abs(wl[0] - wl[1])
                      + (erg.y_reihe[-1] - y) + 0.5 * m.reihe * hoch)
            if best is None or kosten < best[0] - 1e-6:
                best = (kosten, seiten, max(wl))
        _k, seiten, weit = best
        erg.weit = max(erg.weit, weit)
        y = erg.y_reihe[-1] - row_h
        # auch das Paar am Stamm braucht seinen Platz
        for _l, r, oben in unten[-1] + unten[1]:
            if _l < rand + m.gap_b:
                y = min(y, oben - 34.0)
        neu = {}
        for sg, teil, lagen in seiten:
            liste = []
            for c, (x, h, f) in zip(teil, lagen):
                setzen(c, x, h, f, m, 1 + h, stamm[i - 1], liste)
            if teil:
                w = max(abs(k.x) + m.breite(k) / 2 for k, _e in liste) + 1
                abstossen(liste, m, (rand + m.gap_b * 0.9, w) if sg > 0 else (-w, -rand - m.gap_b * 0.9))
            stiel = max([abs(c.x + m.eigen(c)) for c in teil] or [0.0])
            neu[sg] = _kaesten(liste, m, sg)
            y = boden(neu[sg], unten[sg], y, stiel)
            erg.knoten += liste
        for sg in (-1, 1):
            unten[sg] += [(l, r, y - max(0, d) * m.reihe - sh) for l, r, d in neu[sg]]
        erg.y_reihe.append(y)
    top = stamm[-1]
    if top.kinder:
        formen(top, m)
        liste = []
        setzen(top, 0.0, 0, 0, m, 0, None, liste)
        liste = liste[1:]
        w = max(abs(k.x) + m.breite(k) / 2 for k, _e in liste) + 1
        abstossen(liste, m, (-w, w))
        y = erg.y_reihe[-1] - row_h
        st = [c.x + m.eigen(c) for c in top.kinder]
        for sg in (-1, 1):
            y = boden(_kaesten(liste, m, sg), unten[sg], y, max([0.0] + [sg * s for s in st]))
        reihen = max(k._reihe for k, _e in liste)
        erg.y_reihe += [y - d * m.reihe for d in range(reihen)]
        erg.knoten += liste
        erg.weit = max(erg.weit, w)
    erg.oben = min([erg.y_reihe[-1]] + [o for s in unten.values() for _l, _r, o in s])
    return erg


def tiefste(stamm):
    """Größte Zahl von Generationen, die neben dem Stamm übereinander stehen."""
    def tief(k):
        return 1 + max([tief(c) for c in k.kinder] or [0])
    aus = [tief(c) for a, b in zip(stamm, stamm[1:]) for c in a.kinder_mit_stamm if c is not b]
    return max(aus + [tief(stamm[-1]) - 1])


def bester_plan(stamm, sw, sh, gap_p, gap_b, gap_f, reihe, etage, row_h, paar, ausgeglichen):
    """Probiert, wie gern Familien nach oben ausweichen, und nimmt das
    Ergebnis, das ein Blatt am besten füllt."""
    best = None
    for oben in (None, 1.6, 0.8):
        m = Mass(sw, gap_p, gap_b, gap_f, reihe, paar, oben)
        erg = planen(stamm, m, etage, sh, row_h, ausgeglichen)
        b, h = 2 * erg.weit + 300, -erg.oben + 700
        # große Blätter sind schlecht, sehr breite oder sehr hohe auch
        form = max(b / h / 1.15, h / b / 1.7, 1.0)
        note = math.sqrt(b * h) * form ** 0.5 * {None: 1.0, 1.6: 1.14}.get(oben, 1.20)
        if best is None or note < best[0]:
            best = (note, oben, _merken(erg))
    note, oben, (erg, stand) = best
    for k, werte in stand:
        k.x, k.hub, k._reihe = werte
    erg.steigen = oben
    return erg


def _merken(erg):
    return erg, [(k, (k.x, k.hub, k._reihe)) for k, _e in erg.knoten]
