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
# Co-authored-by: Claude Opus 5.5 <noreply@anthropic.com>
#
# Stammbaum – Anordnen und Zeichnen (cairo)
#
# Jede Generation ist eine waagrechte Reihe. Der Stamm steht in der Mitte,
# die Geschwister wachsen als Äste nach links und rechts. Die Personen
# sitzen als Wappenschilde auf den Astenden. Verbindungen sind nur Äste.
# Alle Maße in Punkt (1/72 Zoll); das PDF hat genau diese Größe.
#

import copy
import math
import os
import re
import random

try:
    import cairo
except ImportError:  # nur für Tests ohne cairo
    cairo = None

try:
    from gramps.gen.const import GRAMPS_LOCALE as glocale
    try:
        _trans = glocale.get_addon_translator(__file__)
    except ValueError:  # Sprache ohne Übersetzung: Englisch
        _trans = glocale.translation
    _ = _trans.gettext
except ImportError:  # Tests ohne Gramps
    def _(text, _context=""):
        return text

try:
    import gi
    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Pango, PangoCairo
except Exception:
    Pango = PangoCairo = None

# Grundmaße
SCHILD_B, SCHILD_H = 80.0, 104.0    # übliches Schild; in diesem Maß wird es gemalt
SW, SH = SCHILD_B, SCHILD_H  # Schild Breite / Höhe, setzt anordnen() nach der gewählten Größe
GAP_P = 2.0                 # zwischen Person und Partner
GAP_B = 22.0                # zwischen Geschwistern
GAP_F = 54.0                # zwischen Familien (Vettern)
ROW_H = SH + 78.0           # Abstand der Generationen
STAMM_STELLEN = (0.10, 0.52, 0.95)   # Griffe zwischen Boden und ersten Ästen
WURZEL_H = 120.0            # Stamm unterhalb des Stammvaters


class Stil:
    """Aussehen des Bildes."""

    def __init__(self, **werte):
        self.art = "eiche"              # Zeichenart, siehe eichenbaum_kunst.ARTEN
        self.form = "schild"            # "schild", "pergament", "rolle", "karte" oder "ritter"
        self.laub = 2                   # 0 = kein Laub … 3 = dicht
        self.jahreszeit = "sommer"      # "sommer" oder "herbst"
        self.hintergrund = "pergament"  # "pergament", "weiss", "keiner", "bild" oder ein Foto
        self.hintergrund_bild = ""      # Dateipfad, wenn hintergrund = "bild"
        self.hintergrund_hell = 0.0     # 0 = wie das Bild, 0.9 = fast weiß
        self.blatt_x = 0.0              # Platz des Baums auf dem Blatt: -1 links … 1 rechts
        self.blatt_y = 0.0              # -1 unten … 1 oben
        self.blatt_rand = 0.0           # zusätzlicher freier Rand ringsum (0 … 1)
        self.hintergrund_lage = 0.5     # Ausschnitt: 0 = links/oben, 1 = rechts/unten
        self.hintergrund_hoch = None    # Höhe: 0 = oben … 1 = unten; None = wie hintergrund_lage
        self.hintergrund_groesse = 1.0  # 1 = das Bild füllt das ganze Blatt
        self.angleichen = 0.0           # 0 = eigene Farben … 1 = ganz im Licht des Hintergrundbildes
        self.rahmen = True
        self.geburtsort = True          # Geburtsort unter dem Geburtsdatum
        self.banner_pos = "unten"       # "unten" oder "oben"
        self.banner_form = "haengend"   # haengend, schwalbe, bogen, rollen, flatternd, welle
        self.banner_groesse = 1.0       # Faktor für das ganze Banner samt Schrift
        self.stamm_dicke = []           # vom Nutzer: Faktoren für den unteren Stamm, von unten nach oben
        self.schild_groesse = 1.0       # Größe der Personenschilder
        self.ast_start = 1.0            # so hoch beginnen die ersten Äste (0 = tief … 12 = sehr hoch)
        self.wurzeln = []               # vom Nutzer bearbeitete Wurzeln, siehe eichenbaum_wurzel
        self.wurzel_form = "kraeftig"   # kraeftig, gedrungen, ausladend, flach, fein
        self.neigung = 0.0              # Grad, negativ = nach links
        self.neigen = "baum"            # "baum" (ganzer Baum) oder "stamm" (nur der Stamm)
        self.spalt = 0.0                # 0 = kein Spalt, 1 = tief gespalten
        self.gras = 1.0                 # 0 = kein Gras, 2 = üppig
        self.eicheln = 1.0              # 0 = keine Eicheln, 3 = sehr viele
        self.blatt_groesse = 1.0        # Faktor für die Blätter
        self.eichel_groesse = 1.0       # Faktor für die Eicheln
        self.band_groesse = 1.0         # Faktor für das Band mit dem Hochzeitsdatum
        self.krone_form = "rund"        # rund, hoch, breit, licht
        self.krone_hoehe = 1.0          # Länge der Leittriebe in der Spitze
        self.fotos = []                 # Dateipfade: Foto 1, 2, 3 …
        self.foto_rahmen = "gold"         # gold, holz, silber, schwarz, oval, keiner
        self.foto_blende = 0.5           # 0 = scharfe Kanten, 2 = breiter weicher Rand
        self.foto_info = {}              # pfad → {"dx", "dy", "titel"}
        self.banner_text = ""
        self.banner_unter = ""
        self.schrift = "Palatino Linotype"
        self.schrift_banner = "Palatino Linotype"   # Überschrift im Banner
        self.schrift_banner_unter = ""  # Zeitraum im Banner; leer = wie die Überschrift
        self.banner_x = 0.0             # Verschiebung vom üblichen Platz auf dem Blatt
        self.banner_y = 0.0
        self.banner_biegung = 0.0       # -1 = Mitte hängt durch, 1 = Mitte hoch gewölbt
        self.banner_titel_groesse = 1.0     # Faktoren für die beiden Zeilen
        self.banner_unter_groesse = 1.0
        self.familienname = ""          # Nachnamen, die nicht wiederholt werden
        self.ausgeglichen = True        # Geschwister links/rechts gleich verteilen
        self.knorrig = 1.0              # 0 = gleichmäßig, 1 = knorrig, 2 = sehr knorrig
        self.heirat_band = True         # kleines Band mit Heiratsdatum am Stamm
        self.zufall = 1749
        for k, v in werte.items():
            setattr(self, k, v)


# ---------------------------------------------------------------------------
# Anordnung
# ---------------------------------------------------------------------------

def block_breite(k):
    n = len(k.schilde())
    return n * SW + (n - 1) * GAP_P


def _paar_x(k):
    """Strichdiagramm: Ausgang der Linie zu den Kindern, vom Block aus
    gemessen – zwischen den Partnern, ohne Partner in der Mitte."""
    return (SW + GAP_P / 2 if len(k.schilde()) > 1 else SW / 2) - block_breite(k) / 2


# Abstand einer Etage vom höchsten Schild darunter: Platz für den Ast
ETAGE = 146.0               # Luft zwischen den obersten Schilden und dem Ast darüber
# Reihen innerhalb einer Etage: Enkel dicht über ihren Eltern
NAH_ENG = SH + 50.0
NAH = NAH_ENG


class Plan:
    """Fertig angeordneter Baum mit allem, was gezeichnet wird."""

    def __init__(self):
        self.stamm = []
        self.knoten = []       # (Knoten, Eltern-Knoten oder None)
        self.aeste = []        # dicts: punkte, w0, w1
        self.blaetter = []     # (x, y, laenge, winkel, bildnummer, licht); x, y = Stielansatz
        self.eicheln = []      # (x, y, winkel)
        self.wurzeln = []
        self.stamm_poly = None
        self.schilde = []      # (x, y, w, h, mensch, art, knoten)
        self.baender = []      # (x, y, text)
        self.banner = None     # (cx, cy, breite, höhe)
        self.banner_linie = None    # Mittellinie des gebogenen Bandes
        self.bbox = (0, 0, 1, 1)
        self.spalt = None
        self.fotos = []        # dicts: x, y, w, h, pfad, titel, bx, by
        self.verschiebung = lambda y: 0.0
        self.alter = 1.0


# Höhe jeder Reihe, wenn die Reihen automatisch Platz für Enkel machen
_REIHEN_Y = []


def yb(reihe):
    """Unterkante der Schilde einer Reihe."""
    if _REIHEN_Y:
        if reihe < len(_REIHEN_Y):
            return _REIHEN_Y[int(reihe)]
        return _REIHEN_Y[-1] - (reihe - len(_REIHEN_Y) + 1) * ROW_H
    return -reihe * ROW_H


def anordnen(stamm, stil=None):
    global ROW_H, _REIHEN_Y, NAH, SW, SH
    stil = stil or Stil()
    # Größe der Schilder: der ganze Aufbau richtet sich nach ihr
    f = max(0.5, min(2.0, float(getattr(stil, "schild_groesse", 1.0) or 1.0)))
    SW, SH = SCHILD_B * f, SCHILD_H * f
    ROW_H = SH + 78.0
    del _REIHEN_Y[:]
    rnd = random.Random(stil.zufall)
    plan = Plan()
    plan.stamm = stamm
    n = len(stamm) - 1
    for i, k in enumerate(stamm):
        k.reihe = i
        k.rel = 0.0
    top = stamm[-1]
    gemalt = getattr(stil, "art", "") == "eiche_gemalt"    # ein Bild als Baum, Linien davor
    striche = gemalt or getattr(stil, "art", "") == "linien"   # schlichtes Strichdiagramm
    # Die Schilder ordnen sich selbst: jede Familie sucht den nächsten freien
    # Platz, dicht stehende Schilder stoßen sich ab (siehe eichenbaum_ordnen)
    # Viele Generationen übereinander brauchen mehr Luft, damit man sieht,
    # welches Kind zu welchen Eltern gehört
    tiefe = eichenbaum_ordnen.tiefste(stamm)
    plan.voll = max(0.0, min(1.0, (tiefe - 1) / 2.0))
    NAH = SH + 50.0 + 26.0 * plan.voll
    lage = eichenbaum_ordnen.bester_plan(stamm, SW, SH, GAP_P, GAP_B, GAP_F + 20.0 * plan.voll, NAH, ETAGE, ROW_H,
                                         striche, stil.ausgeglichen)
    _REIHEN_Y.extend(lage.y_reihe)
    if not striche:
        # die ersten Äste setzen weiter oben am Stamm an
        hub = 90.0 * max(0.0, min(12.0, float(stil.ast_start)))
        _REIHEN_Y[1:] = [y - hub for y in _REIHEN_Y[1:]]
    alle = []
    for i, k in enumerate(stamm):
        k.x, k.reihe, k.hub = 0.0, i, 0
        alle.append((k, stamm[i - 1] if i else None))
    for k, eltern in lage.knoten:
        k.reihe = eltern.reihe + 1
        alle.append((k, eltern))
    plan.steigen = lage.steigen
    plan.knoten = alle
    # Alter der Eiche nach Generationen im Mannesstamm:
    # bis 2 Generationen junge Eiche, ab 10 Generationen uralte Eiche
    alter = max(0.0, min(1.0, (len(stamm) - 2) / 8.0))
    plan.alter = alter
    kn = float(stil.knorrig) * (0.35 + 0.65 * alter)
    if getattr(stil, "art", "") == "kirsche":
        kn *= 0.30          # Kirschen wachsen geschwungen, nicht knorrig
    elif getattr(stil, "art", "") == "kiefer":
        kn *= 0.45          # gerader Stamm, fast waagrechte Äste
    elif striche:
        kn = 0.0            # alles gerade ausgerichtet
    ruhe = min(1.0, kn)
    fam_dy = {}
    hoehe_von = {}
    for k, eltern in alle:
        if k.stamm:
            k.dy, k.neigung = 0.0, 0.0
            continue
        if eltern.stamm:
            hoehe_von[id(k)] = yb(k.reihe) - k.hub * NAH
        else:
            hoehe_von[id(k)] = hoehe_von[id(eltern)] - NAH * (1 + k.hub)
        key = id(eltern)
        if key not in fam_dy:
            fam_dy[key] = rnd.uniform(-1, 1) * 6 * ruhe
        # nur leicht unruhig; Enkel nie zu den Eltern hinab
        unruhe = fam_dy[key] + rnd.uniform(-1, 1) * 4 * ruhe
        k.dy = hoehe_von[id(k)] - yb(k.reihe) + (unruhe if eltern.stamm else -abs(unruhe))
        k.neigung = rnd.uniform(-1, 1) * 0.045 * kn

    if gemalt:
        # die Schilder verteilen sich in der Krone des Bildes
        lagen, etage = [], {}
        for k, eltern in alle:
            etage[id(k)] = k.reihe if k.stamm else eltern.reihe + 1 if eltern.stamm else etage[id(eltern)]
            lagen.append((k, yb(k.reihe) + k.dy))
        fx, fy, heben = eichenbaum_kunst.anderer_baum("eiche_gemalt").verteilen(
            plan, [(k.x - block_breite(k) / 2, k.x + block_breite(k) / 2, u, etage[id(k)]) for k, u in lagen], SH)
        _REIHEN_Y[:] = [y * fy - (heben if i else 0.0) for i, y in enumerate(_REIHEN_Y)]
        for k, u in lagen:
            k.x *= fx.get(etage[id(k)], 1.0)
            k.dy = u * fy - (heben if k.reihe else 0.0) - yb(k.reihe)
        NAH *= fy

    def ky(k):
        return yb(k.reihe) + getattr(k, "dy", 0.0)

    def grund(k):
        """Höhe der Reihe, unter der der Ast zu k läuft (auch wenn k selbst
        höher steht)."""
        return ky(k) + k.hub * NAH

    def kx(k):
        """Mitte des eigenen Schildes (nicht des Blocks mit den Partnern)."""
        return k.x - block_breite(k) / 2 + SW / 2

    # Stammdicke
    # junge Eiche: schlanker Stamm; alte Eiche: mächtig
    w_unten = 95.0 + 225.0 * alter
    w_oben = (40.0 + 40.0 * alter) if n else w_unten * 0.6
    # nach oben deutlich schlanker; hinter dem obersten Paar gabelt sich der
    # Stamm in die Äste der letzten Generation
    gewachsen_ = not striche and getattr(stil, "art", "") != "bambus"
    if gewachsen_ and n:
        w_oben = 26.0 + 16.0 * alter
    ausstellen = 0.15 + 0.45 * alter
    y_boden = yb(0) + WURZEL_H
    y_spitze = yb(n) - SH * 0.6
    if stamm[n].kinder:
        # der Stamm reicht bis zum Ast der Krone hinauf
        y_spitze = yb(n) - SH * 0.5 if gewachsen_ else min(y_spitze, yb(n + 1) + 72)

    # bis hier kann der Nutzer die Dicke des Stammes selbst ziehen
    y_ast = min(y_boden - 60.0, yb(1) + 40.0) if n else y_boden - 0.8 * (y_boden - y_spitze)
    dicke = [max(0.3, min(3.0, float(f))) for f in (getattr(stil, "stamm_dicke", None) or ())][:3]
    plan.stamm_griffe = [y_boden + (y_ast - y_boden) * q for q in STAMM_STELLEN]

    def faktor(y, dicke):
        """Vom Nutzer gezogene Dicke, weich zwischen den Griffen; über den
        ersten Ästen läuft sie aus."""
        if len(dicke) < 3:
            return 1.0
        stuetzen = list(zip(plan.stamm_griffe, dicke)) + [(y_ast - 0.9 * (y_boden - y_ast) - 150.0, 1.0)]
        if y >= stuetzen[0][0]:
            return dicke[0]
        for (ya, a), (yb_, b) in zip(stuetzen, stuetzen[1:]):
            if y >= yb_:
                u = (ya - y) / (ya - yb_)
                return a + (b - a) * u * u * (3 - 2 * u)
        return 1.0

    def stammbreite(y, dick=None):
        """Breite in der Höhe y; dick: andere selbst gezogene Dicke (Vorschau)."""
        dick = dicke if dick is None else dick
        return gewachsen(y, max(1.0, dick[0]) if len(dick) == 3 else 1.0) * faktor(y, dick)

    def gewachsen(y, fuss=1.0):
        if y_boden == y_spitze:
            return w_unten
        t = (y_boden - y) / (y_boden - y_spitze)
        t = max(0.0, min(1.0, t))
        w = w_oben + (w_unten - w_oben) * (1 - t) ** 1.15
        # Fuß verbreitert sich zu den Wurzeln
        w += w_unten * ausstellen * math.exp(-(y_boden - y) / (70.0 * fuss ** 1.8))
        return w

    plan.stammbreite = stammbreite
    plan.y_boden = y_boden
    plan.y_spitze = y_spitze
    plan.w_unten = w_unten

    # Stammumriss: gewunden, mit Beulen
    links, rechts = [], []
    schritte = 160
    ph = [rnd.uniform(0, 6.3) for _ in range(6)]
    hoehe = max(1.0, y_boden - y_spitze)
    zyklen = hoehe / 260.0

    def stamm_mitte(t):
        return kn * (9 * math.sin(t * zyklen * 2.2 + ph[0])
                     + 5 * math.sin(t * zyklen * 3.1 + ph[1]))

    # Beulen: knollige Auswüchse an beiden Seiten, unten kräftiger
    beulen = {-1: [], 1: []}
    for seite in (-1, 1):
        for _ in range(int(kn * (1.2 + hoehe / 600))):
            tc = rnd.uniform(0.05, 0.8)
            beulen[seite].append((tc, kn * rnd.uniform(5, 12) * (1.3 - tc),
                                  rnd.uniform(70, 140) / hoehe))

    # nicht dicht beieinander: Abstand auf derselben Seite und zur anderen
    fest = []
    for stelle, seite, b in sorted((b[0], seite, b) for seite in (-1, 1) for b in beulen[seite]):
        if all((stelle - q) * hoehe > (560.0 if seite == s else 270.0) for q, s in fest):
            fest.append((stelle, seite))
        else:
            beulen[seite].remove(b)

    def beule(seite, t):
        return sum(a * math.exp(-((t - tc) / bw) ** 2) for tc, a, bw in beulen[seite])

    for j in range(schritte + 1):
        t = j / schritte
        y = y_boden + 14 + (y_spitze - y_boden - 14) * t
        # sanfte, langgezogene Wellen; unten am Fuß ruhiger
        ruhig = 0.45 + 0.55 * min(1.0, t * 4)
        w = stammbreite(y) * (1 + kn * ruhig * (0.040 * math.sin(t * zyklen * 2.3 + ph[2])
                                                + 0.010 * math.sin(t * zyklen * 11 + ph[3])))
        mitte = stamm_mitte(t)
        bl = kn * ruhig * 2.5 * math.sin(t * zyklen * 2.9 + ph[4]) - beule(-1, t)
        br = kn * ruhig * 2.5 * math.sin(t * zyklen * 2.6 + ph[5]) + beule(1, t)
        links.append((mitte - w / 2 + bl, y))
        rechts.append((mitte + w / 2 + br, y))
    # der Fuß endet unten rund wie eine Säule, die man leicht von oben sieht
    rund = 0.085 * stammbreite(y_boden)
    (lx, ly), (rx, ry) = links[0], rechts[0]
    fuss_l, fuss_r = [], []
    for j in range(8):
        q = math.sin(math.pi / 2 * (8 - j) / 8)
        enge = (1 - q * q) ** 0.5 if j else 0.02
        m_ = (lx + rx) / 2
        fuss_l.append((m_ + (lx - m_) * enge, ly + rund * q))
        fuss_r.append((m_ + (rx - m_) * enge, ry + rund * q))
    links, rechts = fuss_l + links, fuss_r + rechts
    plan.stamm_poly = links + list(reversed(rechts))
    plan.stamm_mitte = lambda y: stamm_mitte(
        (y_boden + 14 - y) / max(1.0, y_boden + 14 - y_spitze))
    # Astlöcher
    plan.astloecher = []
    for _ in range(int(1 + n * 0.6 * kn * alter)):
        t = rnd.uniform(0.08, 0.9)
        y = y_boden + (y_spitze - y_boden) * t
        w = stammbreite(y)
        plan.astloecher.append((stamm_mitte(t) + rnd.uniform(-0.3, 0.3) * w, y,
                                rnd.uniform(5, 11), rnd.uniform(9, 17)))

    # Wurzelwerk: eigener Zufall, damit Änderungen daran nie die Äste verändern
    fuss = stammbreite(y_boden)

    def halbe(h):
        """Halbe Stammbreite in der Höhe h über dem Boden, in Fußbreiten."""
        if h < 0:
            return 0.5 * max(0.0, 1 - (h / (0.085 + 14 / fuss)) ** 2) ** 0.5
        return stammbreite(y_boden - h * fuss) / 2 / fuss
    plan.wurzel_fuss, plan.wurzel_halbe = fuss, halbe
    plan.wurzel_liste = getattr(stil, "wurzeln", None) or eichenbaum_wurzel.entwerfen(
        getattr(stil, "wurzel_form", "kraeftig"), alter, kn, halbe, random.Random(stil.zufall + 31))
    plan.wurzeln = eichenbaum_wurzel.bauen(plan.wurzel_liste, fuss, y_boden, halbe)
    plan.wurzeln_vorn = []

    # Äste: je Elternteil und Seite ein Hauptast zum äußersten Kind;
    # die übrigen Kinder sitzen mit kurzen Zweigen darauf.
    kinder_von = {}
    for k, eltern in alle:
        if eltern is None or (k.stamm and eltern.stamm):
            continue
        kinder_von.setdefault(id(eltern), (eltern, []))[1].append(k)
    belegt = set()
    for eltern, kinder in kinder_von.values():
        if eltern.stamm:
            for c in kinder:
                belegt.add((eltern.reihe, 1 if c.x > eltern.x else -1))
    plan.spitzen = []
    plan.zweigspitzen = []
    for r in range(n + 1):
        if r == n and not stamm[n].kinder:
            continue
        for sg in (-1, 1):
            if (r, sg) in belegt or rnd.random() < 0.15:
                continue
            # kahle Stelle am Stamm: kurzer, belaubter Seitenast
            halb = block_breite(stamm[r]) / 2
            y0 = yb(r) - SH - 12
            x1 = sg * (halb + rnd.uniform(35, 95))
            y1 = y0 - rnd.uniform(25, 50)
            pts = _bezier((0, y0 + 8), (sg * halb * 0.5, y0 - 2),
                          (x1 - sg * 40, y1 + 10), (x1, y1), 24)
            pts = _knorren(pts, rnd, kn * 0.6)
            w0 = min(24.0, stammbreite(y0) * 0.3)
            # nur, wo keine Familie steht
            if any(abs(k_.x - x1) < block_breite(k_) / 2 + 45 and ky(k_) - SH - 30 < y0 and ky(k_) + 60 > y1
                   for k_, _e in alle if not k_.stamm):
                continue
            plan.aeste.append({"punkte": pts, "w0": w0, "w1": 3.0})
            plan.spitzen.append(pts[-1])
    # Familien von unten nach oben: so ist bekannt, wie dick der Ast ist,
    # der bei einer Person ankommt – ihre eigenen Äste dürfen nicht dicker sein
    ankunft = {}
    for eltern, kinder in sorted(kinder_von.values(), key=lambda v: -ky(v[0])):
        max_w = ankunft.get(id(eltern), 60.0)
        if eltern.stamm:
            max_w = stammbreite(yb(eltern.reihe + 1)) * 0.62
        gabel = gewachsen_ and eltern is stamm[n]
        if gabel:                            # der Stamm teilt sich ganz in diese Äste auf
            seiten = len({(kx(c) > eltern.x) - (kx(c) < eltern.x) if abs(kx(c) - eltern.x) > 40 else 0
                          for c in kinder})
            max_w = stammbreite(y_spitze) * (1.0, 0.80, 0.66)[min(3, seiten) - 1]
        for sg in (-1, 1):
            # Seite nach dem eigenen Schild des Kindes, nicht nach der Mitte
            # von Kind und Partner – sonst läuft ein Ast zur falschen Seite
            seite = [c for c in kinder if sg * (kx(c) - eltern.x) > 40]
            seite.sort(key=lambda c: abs(kx(c) - eltern.x))
            if not seite:
                continue
            fern = seite[-1]
            tief = max(grund(c) for c in seite)
            pts = _astpfad(eltern.x, ky(eltern), kx(fern), grund(fern), rnd,
                           eltern.stamm, kn, tief, gabel)
            if fern.hub:
                pts = pts[:-1] + _aufstieg(pts[-2], (kx(fern), ky(fern) - SH * 0.45), rnd, kn)
            # linker und rechter Ast aus demselben Elternschild laufen von
            # Anfang an auseinander, statt sich im Aufstieg zu verdrehen
            px, y_st = pts[0][0], pts[0][1]
            ende_dx = abs(kx(fern) - px)
            gerade = []
            for x, y in pts:
                mindest = min(6.0 + 0.14 * max(0.0, y_st - y), ende_dx * 0.8)
                if sg * (x - px) < mindest:
                    x = px + sg * mindest
                gerade.append((x, y))
            pts = gerade
            breiten = []
            phb = rnd.uniform(0, 6)
            # jeder Ast wächst anders aus dem Stamm: mal kräftig, mal schlank
            kr_st = rnd.uniform(0.62, 0.95)
            if gabel:
                kr_st = 1.0
            kr_lang = rnd.uniform(200.0, 430.0)
            for j, (x, y) in enumerate(pts):
                d = abs(x - eltern.x)
                rest = sum(c.anzahl for c in seite
                           if abs(kx(c) - eltern.x) >= d - SW * 0.3)
                # nach außen deutlich dünner werdend
                wb = min(astdicke(max(rest, fern.anzahl)), max_w) * (0.62 + 0.38 * math.exp(-d / 450.0))
                if eltern.stamm:
                    # Astkragen: der Ast wächst kräftig aus dem Stamm heraus
                    wb = max(wb, max_w * kr_st * math.exp(-d / kr_lang))
                else:
                    wb = max(wb, max_w * 0.8 * math.exp(-d / 160.0))
                # zur Spitze hin auslaufend
                wb *= 1.0 - 0.40 * (j / max(1, len(pts) - 1)) ** 2.5
                wb *= 1 + kn * 0.10 * math.sin(j * 0.45 + phb)
                breiten.append(wb)
            breiten = _glatt(breiten)
            ankunft[id(fern)] = breiten[-1]
            plan.aeste.append({"punkte": pts, "breiten": breiten,
                               "haupt": True, "sg": sg, "familie": not eltern.stamm,
                               "ende": (fern.x + sg * block_breite(fern) / 2, ky(fern))})
            for c in seite[:-1]:
                # Gabelung: der Ast zweigt etwas innen vom Kind schräg nach
                # oben-außen ab (Y-Form statt rechtem Winkel)
                # Zweig zum eigenen Schild des Kindes, nicht zur Mitte von
                # Kind und Partner; er zweigt deutlich unter dem Schild ab,
                # damit er sichtbar bleibt
                innen = kx(c) - sg * rnd.uniform(22, 46)
                # Abzweig direkt innen neben dem Kind (nicht weiter innen,
                # sonst kreuzt der Zweig den ansteigenden Ast)
                # nur im waagrechten Lauf knapp unter dem Kind, nicht im
                # steilen Aufstieg aus der Elternreihe
                kand = [i for i in range(len(pts)) if sg * (pts[i][0] - eltern.x) > 30
                        and grund(c) + 2 < pts[i][1] < grund(c) + 170]
                if not kand:
                    kand = [i for i in range(len(pts)) if sg * (pts[i][0] - eltern.x) > 30]
                if not kand:
                    kand = list(range(len(pts)))
                j = min(kand, key=lambda i: abs(pts[i][0] - innen) + 0.5 * max(0.0, pts[i][1] - grund(c) - 90))
                if pts[j][1] > grund(c) + 50:
                    # Kind dicht am Elternschild: Abzweig erst oben am Ende
                    # des Aufstiegs, sonst läuft der Zweig neben dem Ast her
                    oben = [i for i in range(len(pts)) if pts[i][1] <= grund(c) + 45
                            and sg * (pts[i][0] - eltern.x) > 30
                            and abs(pts[i][0] - innen) < 150]
                    if oben:
                        j = min(oben, key=lambda i: abs(pts[i][0] - innen))
                ab_x, streu = rnd.uniform(-4, 4) * kn, rnd.random()
                for _versuch in range(4):
                    bx, by = pts[j]
                    a = pts[max(0, j - 1)]
                    b = pts[min(len(pts) - 1, j + 1)]
                    tl = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
                    tx, ty = (b[0] - a[0]) / tl, (b[1] - a[1]) / tl
                    # Seitenast nie dicker als der Ast, aus dem er wächst
                    wz = min(astdicke(c.anzahl) * 0.8, breiten[j] * 0.7)
                    ziel = (kx(c) + ab_x, ky(c) - SH * 0.35)
                    hub = max(12.0, by - ky(c))
                    # verlässt den Ast gleich deutlich nach oben, nicht entlang
                    # des Astes – sonst verdrehen sich Zweig und Ast
                    zw = _bezier((bx - tx * 6, by - ty * 6),
                                 (bx + tx * hub * 0.12, by - hub * 0.6),
                                 (ziel[0] - sg * hub * 0.15, ky(c) + hub * 0.2),
                                 ziel, 18)
                    zw = _knorren(zw, random.Random(streu), kn * 0.2)
                    if c.hub:
                        zw = _aufstieg((bx - tx * 6, by - ty * 6), ziel, random.Random(streu), kn)
                    # schneidet der Zweig den Ast noch einmal, dann besser dort beginnen
                    schnitt = _letzter_schnitt(zw[2:], pts)
                    if schnitt is None or abs(schnitt - j) < 2:
                        break
                    j = schnitt
                plan.aeste.append({"punkte": zw, "w0": wz * 1.1, "w1": max(3.0, wz * 0.45)})
                ankunft[id(c)] = max(3.0, wz * 0.7)
        for c in kinder:
            if abs(kx(c) - eltern.x) <= 40:
                w0 = min(astdicke(c.anzahl), max_w)
                pts = _astpfad(eltern.x, ky(eltern), kx(c), ky(c), rnd,
                               eltern.stamm, kn)
                # bleibt in der Mitte zwischen linkem und rechtem Ast
                y_st = pts[0][1]
                pts = [(eltern.x + max(-5.0, min(5.0, x - eltern.x)) * (1 - min(1.0, (y_st - y) / max(1.0, y_st - pts[-1][1])))
                        + (kx(c) - eltern.x) * min(1.0, (y_st - y) / max(1.0, y_st - pts[-1][1])) ** 3, y)
                       for x, y in pts]
                plan.aeste.append({"punkte": pts, "w0": w0, "w1": max(3.0, w0 * 0.5)})
                ankunft[id(c)] = max(3.0, w0 * 0.7)

    # Schilde
    for k, eltern in alle:
        w = block_breite(k)
        x = k.x - w / 2
        y = ky(k) - SH
        for j, (m, heirat, ist_partner) in enumerate(k.schilde()):
            art = "stamm" if (k.stamm and not ist_partner) else (
                "partner" if ist_partner else "ast")
            sx = x + j * (SW + GAP_P)
            # Paare kippen gemeinsam um die Mitte des Blocks
            sy = y + math.sin(k.neigung) * (sx + SW / 2 - k.x)
            plan.schilde.append((sx, sy, SW, SH, m, art, k, heirat))
        if k.stamm and stil.heirat_band:
            texte = [p.heirat for p in k.partner if p.heirat]
            if texte:
                plan.baender.append((k.x, yb(k.reihe) + 15, texte[0]))

    # Alles, was feststeht: Zweige und Triebe halten davon Abstand
    if not striche:
        plan.freiraum = _Freiraum()
        for a in plan.aeste:
            plan.freiraum.ast(a["punkte"], _breiten(a))
        for sx, sy, sw, sh, *_rest in plan.schilde:
            plan.freiraum.schild(sx, sy, sw, sh)

    # Kronenspitze: der Stamm teilt sich in mehrere Leittriebe
    # (vor den Seitentrieben, damit diese ihnen ausweichen)
    if not stamm[n].kinder and not striche:
        _krone(plan, stil, rnd, kn, y_spitze, stammbreite)

    # Seitentriebe: kantige, belaubte Zweige wie bei alten Eichen
    for ast in [a for a in plan.aeste if a.get("haupt")
                and not (plan.voll and a.get("familie"))]:     # zwischen vielen Familien würden sie verwirren
        pts = ast["punkte"]
        br = _breiten(ast)
        lauf, naechst = 0.0, rnd.uniform(70, 140)
        for j in range(1, len(pts)):
            (xa, ya), (xb, yb_) = pts[j - 1], pts[j]
            seg = math.hypot(xb - xa, yb_ - ya)
            lauf += seg
            if lauf < naechst or seg == 0 or abs(xb) < stammbreite(yb_) / 2 + 40:
                continue
            naechst = lauf + rnd.uniform(100, 180)
            richt = math.atan2(yb_ - ya, xb - xa)
            if rnd.random() < 0.6:     # nach oben
                w = richt - ast["sg"] * rnd.uniform(0.6, 1.1)
                w = -math.pi / 2 + (w + math.pi / 2) * 0.6
                lang = rnd.uniform(55, 110)
            else:                      # hängend, wie bei alten Eichen
                w = richt + ast["sg"] * rnd.uniform(0.5, 1.0)
                lang = rnd.uniform(50, 95)
            _zweig(plan, xb, yb_, w, lang, min(12.0, br[j] * 0.5), rnd, kn, 3)
        # über das äußerste Schild hinaus
        ex, ey = ast["ende"]
        _zweig(plan, ex - ast["sg"] * 20, ey - SH * 0.25,
               (0 if ast["sg"] > 0 else math.pi) - ast["sg"] * rnd.uniform(0.2, 0.6),
               rnd.uniform(60, 120), 7.0, rnd, kn)
    if striche:
        # kein Baum: nur gerade Verbindungslinien
        plan.linien = _verbinder(alle, kx, ky)
        plan.aeste, plan.wurzeln, plan.wurzeln_vorn = [], [], []
        plan.astloecher, plan.spitzen, plan.zweigspitzen = [], [], []
        plan.blaetter, plan.eicheln = [], []
        w_unten = 0.0
        plan.stamm_poly = [(0.0, yb(0)), (0.0, yb(n) - SH)]
        y_boden = yb(0) + 20
        if gemalt:
            plan.stamm_poly = eichenbaum_kunst.anderer_baum("eiche_gemalt").stamm(plan)
            y_boden = eichenbaum_kunst.anderer_baum("eiche_gemalt").umfang(plan)[3] - 40

    if not striche:
        _laub(plan, stil, rnd)
        _aeste_freistellen(plan)
        _eicheln_planen(plan, stil, rnd)
        _spalt_planen(plan, stil, rnd)
        _wurzeln_anlegen(plan)
        _neigen(plan, stil)

    # Ausdehnung
    xs = [k.x - block_breite(k) / 2 for k, _e in alle] + [-w_unten - 200]
    xe = [k.x + block_breite(k) / 2 for k, _e in alle] + [w_unten + 200]
    oben = min(ky(k) - SH for k, _e in alle)
    for a in plan.aeste:
        for x, y in a["punkte"][::4]:
            xs.append(x - 20)
            xe.append(x + 20)
            oben = min(oben, y - 20)
    for a in plan.wurzeln + getattr(plan, "wurzeln_vorn", []):
        for x, y in a["punkte"][::4]:
            xs.append(x - 30)
            xe.append(x + 30)
    for x, y, l, *_rest in plan.blaetter:
        xs.append(x - l)
        xe.append(x + l)
        oben = min(oben, y - l)
    # die Nadelschirme der Kiefer ragen weiter über die Schilde hinaus
    seitlich, darueber = (185, 135) if getattr(stil, "art", "") == "kiefer" and stil.laub else (30, 30)
    for sx, sy, sw, sh, *_rest in plan.schilde:
        xs.append(sx - seitlich)
        xe.append(sx + sw + seitlich)
        oben = min(oben, sy - darueber)
    for x, y in plan.stamm_poly:
        xs.append(x - 20)
        xe.append(x + 20)
    if gemalt:
        b_l, b_o, b_r, _u = eichenbaum_kunst.anderer_baum("eiche_gemalt").umfang(plan)
        xs.append(b_l)
        xe.append(b_r)
        oben = min(oben, b_o + 30)
    x0, x1 = min(xs) - 60, max(xe) + 60
    links, rechts = x0, x1
    # tiefster Punkt der nach vorn laufenden Wurzeln: Banner darunter
    tief = y_boden
    for a in plan.wurzeln + getattr(plan, "wurzeln_vorn", []):
        for (x, y), b in zip(a["punkte"], _breiten(a)):
            tief = max(tief, y + b / 2)
    y0, y1 = oben - 70, max(y_boden + 60, tief + 40)
    plan.baum_box = (links, y0, rechts, y1)  # der Baum allein, ohne Banner und Fotos
    bg = max(0.3, min(3.0, float(getattr(stil, "banner_groesse", 1.0) or 1.0)))
    breite_banner = max(520.0, min((x1 - x0) * 0.55, 1400.0)) * bg
    hb = (96.0 if stil.banner_unter else 76.0) * bg
    plan.banner_schrift = _banner_schrift(stil, breite_banner, hb)
    # größere Schrift: das Band wächst mit, damit alles hineinpasst
    bg *= plan.banner_schrift["hb"] / hb
    breite_banner, hb = plan.banner_schrift["breite"], plan.banner_schrift["hb"]
    tafel = eichenbaum_kartusche.ist_tafel(stil.banner_form)      # Zierschild statt Band
    if tafel:
        breite_banner, hb = eichenbaum_kartusche.bannermasse(
            stil.banner_form, max(520.0, min((x1 - x0) * 0.55, 1400.0)) * max(0.3, min(3.0, float(stil.banner_groesse or 1.0))))
        bg = 1.0
    # so weit ragt der Bogen (oder das Laub) über die Oberkante hinaus
    ueber = 40.0 if tafel else hb * {"bogen": 0.80, "flatternd": 0.50, "welle": 0.50}.get(stil.banner_form, 0.40)
    biegung = eichenbaum_banner.mehrhoehe(stil, breite_banner, hb)
    if stil.banner_pos == "oben":
        frei = max(60.0, ueber + 25.0) + biegung
        y0 -= (hb + 40.0 if tafel else hb * 1.5) + frei - 10 + biegung
        plan.banner = (plan.verschiebung(y0 + frei), y0 + frei + hb / 2, breite_banner, hb)
    else:
        oben_b = max(y_boden + 82, tief + 28) + ueber * max(0.0, 1 - 1 / bg) + biegung
        plan.banner = (0.0, oben_b + hb / 2, breite_banner, hb)
        y1 = oben_b + 30 + (hb if tafel else hb * 1.6) + 30 + biegung
        if getattr(stil, "banner_form", "") in ("bogen", "flatternd"):
            y1 += hb * 1.7
    x0 = min(x0, plan.banner[0] - breite_banner / 2 - 160 * max(1.0, bg))
    x1 = max(x1, plan.banner[0] + breite_banner / 2 + 160 * max(1.0, bg))
    x0, x1 = _fotos_planen(plan, stil, x0, x1, y0, y_boden)
    # Platz auf dem Blatt: freier Rand ringsum; rückt der Baum, bleiben Blatt,
    # Fotos und Banner stehen
    plan.blatt_unten = y1                    # unterer Rand ohne den freien Platz
    plan.heim = (x0, y0, x1, y1)
    cx, cy = plan.banner[:2]
    seite = breite_banner / 2 + 160 * max(1.0, bg)
    mehr = biegung + (hb * 1.7 if stil.banner_form in ("bogen", "flatternd") else 0.0)
    plan.banner_heim = (cx, cy)
    plan.banner_mass = (max(x0 - cx, -seite), max(y0 - cy, -hb / 2 - ueber - 25 - biegung),
                        min(x1 - cx, seite), min(y1 - cy, hb * (0.5 if tafel else 1.1) + 60 + mehr))
    plan.blatt_rand = max(0.0, min(1.0, float(stil.blatt_rand))) * 0.2 * ((x1 - x0) + (y1 - y0)) / 2
    plan.blatt_q = (max(-1.0, min(1.0, float(stil.blatt_x))) * blatt_weg(plan)[0],
                    max(-1.0, min(1.0, float(stil.blatt_y))) * -blatt_weg(plan)[1])
    qx, qy = plan.blatt_q
    for f in plan.fotos:
        f["x"], f["bx"], f["y"], f["by"] = f["x"] - qx, f["bx"] - qx, f["y"] - qy, f["by"] - qy
    banner_setzen(plan, stil, cx + float(stil.banner_x) - qx, cy + float(stil.banner_y) - qy)
    plan.bbox = blatt(plan, qx, qy)
    return plan


def blatt_weg(plan):
    """So weit lässt sich der Baum höchstens zur Seite und in der Höhe rücken."""
    x0, y0, x1, y1 = plan.heim
    return 0.6 * (x1 - x0), 0.4 * (y1 - y0)


def blatt(plan, qx, qy):
    """Das Blatt (x0, y0, x1, y1), wenn der Baum um qx nach rechts und qy
    nach unten rückt. Nur der Baum bewegt sich; das Blatt, die Fotos und das
    Banner bleiben stehen (sie rücken also im Plan entgegengesetzt). Ragt der
    Baum über das Blatt hinaus, wächst es."""
    h, t, r = plan.heim, plan.baum_box, plan.blatt_rand
    x0, y0 = min(h[0] - qx - r, t[0]), min(h[1] - qy - r, t[1])
    x1, y1 = max(h[2] - qx + r, t[2]), max(h[3] - qy + r, t[3])
    dx, dy = plan.blatt_q[0] - qx, plan.blatt_q[1] - qy
    for f in plan.fotos:
        x0 = min(x0, f["x"] + dx - 60)
        x1 = max(x1, f["x"] + dx + f["w"] + 60)
        y0 = min(y0, f["y"] + dy - 60)
        y1 = max(y1, f["y"] + dy + f["h"] + FOTO_TITEL_H + 30)
    a = banner_feld(plan)
    return min(x0, a[0] + dx), min(y0, a[1] + dy), max(x1, a[2] + dx), max(y1, a[3] + dy)


def banner_feld(plan):
    """Die Fläche (x0, y0, x1, y1), die das Banner mit Enden und Laub braucht."""
    cx, cy = plan.banner[:2]
    a, b, c, d = plan.banner_mass
    return cx + a, cy + b, cx + c, cy + d


def banner_setzen(plan, stil, cx, cy):
    """Rückt das Banner an eine andere Stelle; liefert die Verschiebung
    gegenüber seinem üblichen Platz auf dem Blatt."""
    plan.banner = (cx, cy) + tuple(plan.banner[2:])
    plan.banner_linie = eichenbaum_banner.mittellinie(stil, plan.banner)
    return cx + plan.blatt_q[0] - plan.banner_heim[0], cy + plan.blatt_q[1] - plan.banner_heim[1]


def treffer_stamm(plan, x, y):
    """Liegt die Stelle auf dem Stamm oder einer Wurzel?"""
    innen = False
    p = plan.stamm_poly
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            innen = not innen
    return innen or treffer_wurzel(plan, x, y)


def treffer_wurzel(plan, x, y):
    return any(math.hypot(px - x, py - y) < b / 2 + 8
               for a in plan.wurzeln + getattr(plan, "wurzeln_vorn", [])
               for (px, py), b in zip(a["punkte"], _breiten(a)))


def _banner_schrift(stil, breite, hb):
    """Maße der beiden Bannerzeilen und des Bandes, das sie brauchen."""
    text = _Text(cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1)))
    unter = stil.banner_unter or ""
    ft = max(0.4, min(2.0, float(stil.banner_titel_groesse or 1.0)))
    fu = max(0.4, min(2.5, float(stil.banner_unter_groesse or 1.0))) if unter else 0.0
    fam_u = stil.schrift_banner_unter or stil.schrift_banner
    grund = hb * (0.40 if unter else 0.52)

    def passend(s, fam, art, gross, platz):
        for _ in range(10):
            w = sum(text.layout([(ch, fam, art, gross)], None).w for ch in s)
            if w <= platz:
                break
            gross *= 0.9
        return gross, w
    gt, wt = passend(stil.banner_text or "", stil.schrift_banner, "Bold Italic", grund, breite * 0.88)
    gu, wu = passend(unter, fam_u, "Italic", hb * 0.20, breite * 0.7)
    return {"titel": gt * ft, "unter": gu * fu, "fam_unter": fam_u, "ft": ft, "fu": fu,
            "dy_titel": -hb * 0.13 * fu, "dy_unter": hb * 0.23 * ft,
            "hb0": hb, "breite0": breite,
            "breite": max(breite, wt * ft / 0.88, wu * fu / 0.7),
            "hb": max(hb, 1.5 * (grund * ft + hb * 0.20 * fu))}


def astdicke(anzahl):
    return min(6.0 + 4.6 * math.sqrt(anzahl), 52.0)


def _glatt(werte, runden=3):
    for _ in range(runden):
        werte = [werte[0]] + [(werte[i - 1] + 2 * werte[i] + werte[i + 1]) / 4
                              for i in range(1, len(werte) - 1)] + [werte[-1]]
    return werte


def _breiten(t):
    if "breiten" in t:
        return t["breiten"]
    n = len(t["punkte"])
    w0, w1 = t["w0"], t["w1"]
    if t.get("wurzel"):
        return [w1 + (w0 - w1) * (1 - j / (n - 1)) ** 0.85 for j in range(n)]
    return [w0 + (w1 - w0) * (j / (n - 1)) ** 0.6 for j in range(n)]


def _bezier(p0, p1, p2, p3, n):
    pts = []
    for j in range(n + 1):
        t = j / n
        a = (1 - t) ** 3
        b = 3 * (1 - t) ** 2 * t
        c = 3 * (1 - t) * t ** 2
        d = t ** 3
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return pts


def _ellbogen(stuetz, n, rnd, kn, quer=12.0):
    """Ast mit Ellbogen wie bei der Eiche: gerade Stücke zwischen den
    Stützpunkten (jeweils etwas seitlich versetzt), die Knicke nur leicht
    gerundet. Anfang und Ende bleiben fest."""
    st = [stuetz[0]]
    for i in range(1, len(stuetz) - 1):
        (ax, ay), (bx, by) = stuetz[i - 1], stuetz[i + 1]
        d = math.hypot(bx - ax, by - ay) or 1.0
        nx, ny = -(by - ay) / d, (bx - ax) / d
        v = rnd.uniform(-1, 1) * quer * kn
        st.append((stuetz[i][0] + nx * v, stuetz[i][1] + ny * v))
    st.append(stuetz[-1])
    laengen = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(st, st[1:])]
    gesamt = sum(laengen) or 1.0
    pts = [st[0]]
    for (a, b), l in zip(zip(st, st[1:]), laengen):
        k = max(2, int(round(n * l / gesamt)))
        for s in range(1, k + 1):
            t = s / k
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    # leicht runden: Knicke bleiben sichtbar, wirken aber gewachsen
    for _ in range(2):
        pts = [pts[0]] + [((pts[i - 1][0] + 2 * pts[i][0] + pts[i + 1][0]) / 4,
                           (pts[i - 1][1] + 2 * pts[i][1] + pts[i + 1][1]) / 4)
                          for i in range(1, len(pts) - 1)] + [pts[-1]]
    return pts


def _catmull(stuetz, n):
    """Glatte Kurve durch alle Stützpunkte (Catmull-Rom), etwa n Punkte."""
    p = [stuetz[0]] + list(stuetz) + [stuetz[-1]]
    teile = len(stuetz) - 1
    je = max(2, n // teile)
    pts = []
    for i in range(teile):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        for s in range(je):
            t = s / je
            t2, t3 = t * t, t * t * t
            pts.append(tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t
                                    + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                             for k in (0, 1)))
    pts.append(stuetz[-1])
    return pts


def _letzter_schnitt(zweig, ast):
    """Nummer des Punktes, an dem der Zweig den Ast zuletzt kreuzt."""
    def lage(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    for c, d in reversed(list(zip(zweig, zweig[1:]))):
        for i, (a, b) in enumerate(zip(ast, ast[1:])):
            if max(a[0], b[0]) < min(c[0], d[0]) or max(c[0], d[0]) < min(a[0], b[0]):
                continue
            if lage(c, d, a) * lage(c, d, b) < 0 and lage(a, b, c) * lage(a, b, d) < 0:
                return i + 1 if abs(b[1] - d[1]) < abs(a[1] - d[1]) else i
    return None


def _aufstieg(von, nach, rnd, kn):
    """Ast, der neben anderen Familien vorbei weit nach oben steigt."""
    (x0, y0), (x1, y1) = von, nach
    hoch = y0 - y1
    st = [von, (x0 + (x1 - x0) * 0.8, y0 - min(46.0, hoch * 0.3))]
    n = max(2, int(hoch / 110))
    st += [(x1 + (0 if i == n else rnd.uniform(-8, 8) * min(1.2, kn)), st[1][1] + (y1 - st[1][1]) * i / n)
           for i in range(1, n + 1)]
    return _catmull(st, max(18, int(hoch / 8)))


def _verbinder(alle, kx, ky):
    """Strichdiagramm: Linien als Punktlisten. Ein kurzer Strich verbindet die
    Partner; von dort führt eine senkrechte Linie zur waagrechten
    Geschwisterlinie und von dieser je eine senkrechte zu jedem Kind."""
    linien, familien = [], {}
    for k, eltern in alle:
        anzahl = len(k.schilde())
        if anzahl > 1:
            y = ky(k) - SH * 0.5
            linien.append([(kx(k), y), (kx(k) + (anzahl - 1) * (SW + GAP_P), y)])
        if eltern is not None:
            familien.setdefault(id(eltern), (eltern, []))[1].append(k)
    for eltern, kinder in familien.values():
        px = eltern.x + _paar_x(eltern)
        # Kinder der Stammlinie haben viel Platz unter sich, Enkel wenig
        quer = max(ky(c) + c.hub * NAH for c in kinder) + (52.0 if eltern.stamm else 25.0)
        lagen = [kx(c) for c in kinder]
        if len(lagen) == 1 and abs(lagen[0] - px) < 1.0:
            linien.append([(px, ky(eltern) - SH * 0.5), (px, ky(kinder[0]) - SH * 0.5)])
            continue
        linien.append([(px, ky(eltern) - SH * 0.5), (px, quer)])
        linien.append([(min(lagen + [px]), quer), (max(lagen + [px]), quer)])
        for c in kinder:
            linien.append([(kx(c), quer), (kx(c), ky(c) - SH * 0.5)])
    return linien


def _astpfad(px, yb_e, cx, yb_k, rnd, vom_stamm, kn=1.0, tief=None, gabel=False):
    """Ast vom Elternschild (oder Stamm) zum Kindschild. gabel: Der Stamm
    endet hier und teilt sich hinter dem Schild in seine letzten Äste."""
    y0 = yb_e - SH * 0.55
    ye = yb_k - SH * 0.45
    dx = cx - px
    sg = 1 if dx >= 0 else -1
    if abs(dx) < 50:
        pts = _bezier((px, y0), (px, (y0 + ye) / 2), (cx, (y0 + ye) / 2),
                      (cx, ye), 30)
    else:
        # Natürlicher Hauptast: steigt steil aus Stamm oder Elternast,
        # biegt sich in unregelmäßigem Bogen nach außen und läuft, leicht
        # ansteigend, tief unter den Kindern hindurch bis ins äußerste Schild.
        if vom_stamm:
            # Astansatz mal höher, mal tiefer am Stamm
            y0 = yb_e - SH * rnd.uniform(-0.05, 0.40)
        unter = max(yb_k, tief if tief is not None else yb_k)
        if vom_stamm:
            # der Ast wächst erst kurz unter seiner Etage aus dem Stamm,
            # auch wenn der Vater viel tiefer steht
            y0 = min(y0, unter + rnd.uniform(70, 105))
        if gabel:
            y0 = yb_e - SH * 0.40
        # Der Ast muss die Reihe der Eltern rasch nach oben verlassen: dort
        # stehen links und rechts die Schilde anderer Familien (Vettern,
        # Enkel der Töchter); erst darüber läuft er waagrecht nach außen
        ueber_eltern = yb_e - SH - 10
        ad = abs(dx)
        # jeder Ast mit etwas anderer Neigung: mal steil aufsteigend,
        # mal fast waagrecht, mal erst leicht durchhängend
        art = rnd.random()
        if art < 0.35:          # steil
            h1 = unter + rnd.uniform(58, 80)
            steil = rnd.uniform(0.06, 0.13)
        elif art < 0.75:        # mittel
            h1 = unter + rnd.uniform(40, 58)
            steil = rnd.uniform(0.13, 0.24)
        else:                   # flach
            h1 = unter + rnd.uniform(22, 40)
            steil = rnd.uniform(0.24, 0.38)
        h1 = min(h1, ueber_eltern)
        h2 = min(unter + rnd.uniform(18, 42), ueber_eltern)
        h3 = unter + rnd.uniform(6, 18)
        aufstieg = min(ad * 0.3, max(26.0, ad * steil), rnd.uniform(75.0, 125.0))
        stuetz = [(px, y0),
                  (px + sg * aufstieg * (1.35 if gabel else 1.0), h1 + rnd.uniform(-6, 0)),
                  (px + dx * rnd.uniform(0.42, 0.58), h2),
                  (cx - sg * min(34.0, ad * 0.16), h3),
                  (cx, ye)]
        # lange Äste bekommen zusätzliche Knickpunkte
        dicht = [stuetz[0]]
        for a, b in zip(stuetz, stuetz[1:]):
            l = math.hypot(b[0] - a[0], b[1] - a[1])
            for s in range(1, int(l / 95)):
                t = s / int(l / 95)
                dicht.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            dicht.append(b)
        pts = _ellbogen(dicht, max(40, int(ad / 6)), rnd, kn, 11.0)
        pts = _knorren(pts, rnd, kn * 0.5)
        # Im waagrechten Lauf darf der Ast nicht nach unten in die Reihe der
        # vorigen Generation ausschlagen – sonst kreuzt er deren Äste
        x_lauf = abs(stuetz[1][0] - px)
        grenze = min(unter + 64.0, ueber_eltern)
        aus = []
        for x, y in pts:
            if abs(x - px) >= x_lauf and y > grenze:
                y = grenze + (y - grenze) * 0.15
            aus.append((x, y))
        return aus
    # kurzer, steiler Ast: nur leicht gekrümmt, sonst verdreht er sich mit
    # seinem Nachbarn aus demselben Elternschild
    return _knorren(pts, rnd, kn * 0.25)



KRONEN = {
    # Winkel der Leittriebe (−π/2 = senkrecht), Längenfaktor, Seitentriebe
    "rund": ((-2.45, -2.0, -1.62, -1.25, -0.75), 1.0, 2),
    "hoch": ((-1.95, -1.72, -1.47, -1.22), 1.35, 1),
    "breit": ((-2.85, -2.45, -1.75, -1.35, -0.7, -0.3), 0.85, 2),
    "licht": ((-2.2, -1.5, -0.95), 0.9, 1),
}


def _krone(plan, stil, rnd, kn, y_spitze, stammbreite):
    """Spitze des Baums: der Stamm verjüngt sich und teilt sich in
    Leittriebe, die als echte Äste aus ihm herauswachsen."""
    form = getattr(stil, "krone_form", "rund")
    winkel, lf, seiten = KRONEN.get(form, KRONEN["rund"])
    hoehe = max(0.4, min(2.5, float(getattr(stil, "krone_hoehe", 1.0) or 1.0)))
    y_ansatz = y_spitze + 70
    wt = stammbreite(y_ansatz)
    mitte = plan.stamm_mitte(y_ansatz)
    n = len(winkel)
    # Was schon steht: Verbindungsäste und Schilder. Nur das Schild der
    # obersten Person zählt nicht, dahinter kommen die Triebe hervor.
    fest = _Freiraum()
    for a in plan.aeste:
        fest.ast(a["punkte"], _breiten(a))
    for t in plan.schilde:
        if t[6] is not plan.stamm[-1]:
            fest.schild(*t[:4])
    triebe = []
    gewachsen = []                           # Punkte der schon gesetzten Leittriebe

    def freies_stueck(pts, w0):
        """Wie viele Punkte des Triebs liegen frei?"""
        for nr, (x, y) in enumerate(pts):
            dick = w0 * (1 - 0.84 * nr / len(pts)) / 2
            weg = math.dist((x, y), (mitte, y_ansatz))
            if weg > wt * 0.6 + 16 and fest.stoesst(x, y, min(38.0, dick + 14.0)):
                return nr
            if weg > wt * 0.9 + 60 and any((x - a) ** 2 + (y - b) ** 2 < (dick + r + 6.0) ** 2
                                           for a, b, r in gewachsen):
                return nr
        return len(pts)

    # von der Mitte nach außen: die mittleren Triebe bekommen zuerst Platz
    for i in sorted(range(n), key=lambda i: abs((i + 0.5) / n - 0.5)):
        anteil = (i + 0.5) / n - 0.5
        x0 = mitte + anteil * wt * 0.55
        w0 = wt * (0.62 if abs(anteil) < 0.3 else 0.48)
        ziel = winkel[i] + rnd.uniform(-0.10, 0.10)
        voll = rnd.uniform(200, 280) * lf * hoehe * (1.0 - 0.25 * abs(anteil))
        bester = None
        for steil in (0.0, 0.3, 0.55, 0.8, 1.0, 1.25):       # immer weiter aufgerichtet
            for kurz in (1.0, 0.75, 0.55):
                w = ziel + (-math.pi / 2 - ziel) * steil
                laenge = voll * kurz
                # gebogener Leittrieb: erst steiler, dann zur Seite
                w_start = -math.pi / 2 + (w + math.pi / 2) * 0.45
                stuetz = [(x0, y_ansatz + 30)]
                for t, ww in ((0.35, w_start), (0.35, (w_start + w) / 2), (0.3, w)):
                    px, py = stuetz[-1]
                    stuetz.append((px + math.cos(ww) * laenge * t, py + math.sin(ww) * laenge * t))
                pts = _knorren(_ellbogen(stuetz, 36, rnd, kn * 0.7, 8.0), rnd, kn * 0.4)
                gut = freies_stueck(pts, w0)
                note = kurz * gut / len(pts) - 0.12 * steil - (0.35 if gut < len(pts) else 0.0)
                if bester is None or note > bester[0]:
                    bester = (note, pts, gut, w, kurz)
        _note, pts, gut, w, kurz = bester
        if gut < len(pts):                   # kein Platz: vor dem Hindernis aufhören
            pts = pts[:max(0, gut - 2)]
            if len(pts) < 9 or math.dist(pts[0], pts[-1]) < wt * 0.5 + 60:
                continue
            kurz = 0.5
        w1 = max(5.0, w0 * 0.16)
        plan.aeste.append({"punkte": pts, "w0": w0, "w1": w1, "krone": True})
        br = _breiten(plan.aeste[-1])
        gewachsen += [(x, y, b / 2) for (x, y), b in zip(pts, br)]
        plan.freiraum.ast(pts, br)
        triebe.append((plan.aeste[-1], w, kurz))
    # erst wenn alle Leittriebe stehen, wachsen ihre Zweige und weichen ihnen aus
    for trieb, w, kurz in triebe:
        pts, w0, w1 = trieb["punkte"], trieb["w0"], trieb["w1"]
        ex, ey = pts[-1]
        vorher = len(plan.aeste)
        _zweig(plan, ex, ey, w + rnd.uniform(-0.3, 0.3), rnd.uniform(70, 120) * hoehe * kurz, w1, rnd, kn, 3)
        if len(plan.aeste) == vorher:        # kein Zweig am Ende: spitz auslaufen, mit Blättern
            trieb["w1"] = 2.5
            plan.zweigspitzen.append((ex, ey, w))
        for _ in range(seiten):
            j = rnd.randrange(len(pts) // 3, len(pts) - 4)
            sg = rnd.choice((-1, 1))
            _zweig(plan, pts[j][0], pts[j][1], w + sg * rnd.uniform(0.5, 0.95),
                   rnd.uniform(70, 130) * hoehe, max(4.0, w0 * 0.22), rnd, kn, 3)

class _Freiraum:
    """Weiß, wo Äste, Schilder und Zweige sind: Zweige stoßen sich davon ab."""
    ZELLE = 40.0

    def __init__(self):
        self.punkte = {}          # Zelle -> [(x, y, Radius)]
        self.schilde = {}         # Zelle -> [(x0, y0, x1, y1)]
        self.stuecke = {}         # Zelle -> [(Punkt, Punkt)] der Astmitten

    def _punkt(self, x, y, r):
        self.punkte.setdefault((int(x // self.ZELLE), int(y // self.ZELLE)), []).append((x, y, r))

    def ast(self, pts, breiten):
        for (p, q), w in zip(zip(pts, pts[1:]), breiten):
            for i in range(int(min(p[0], q[0]) // self.ZELLE), int(max(p[0], q[0]) // self.ZELLE) + 1):
                for j in range(int(min(p[1], q[1]) // self.ZELLE), int(max(p[1], q[1]) // self.ZELLE) + 1):
                    self.stuecke.setdefault((i, j), []).append((p, q))
            n = max(1, int(math.dist(p, q) / 8.0))
            for i in range(n):
                self._punkt(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, w / 2)
        self._punkt(*pts[-1], breiten[-1] / 2)

    def schild(self, x, y, w, h):
        r = (x, y, x + w, y + h)
        for i in range(int((x - 30) // self.ZELLE), int((x + w + 30) // self.ZELLE) + 1):
            for j in range(int((y - 30) // self.ZELLE), int((y + h + 30) // self.ZELLE) + 1):
                self.schilde.setdefault((i, j), []).append(r)

    def stoesst(self, x, y, luft):
        i, j = int(x // self.ZELLE), int(y // self.ZELLE)
        rand = min(luft, 12.0)
        for x0, y0, x1, y1 in self.schilde.get((i, j), ()):
            # unten läuft das Schild spitz zu
            if y0 - rand < y < y1 + rand * 0.5 and x0 - rand < x < x1 + rand:
                eng = max(0.0, (y - (y0 + 0.62 * (y1 - y0))) / (0.38 * (y1 - y0))) * (x1 - x0) * 0.42
                if x0 - rand + eng < x < x1 + rand - eng:
                    return True
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for px, py, r in self.punkte.get((i + di, j + dj), ()):
                    if (px - x) ** 2 + (py - y) ** 2 < (r + luft) ** 2:
                        return True
        return False

    def _kreuzt(self, a, b):
        """Schneidet die kurze Strecke a–b die Mitte eines Astes?"""
        def seite(o, p, q):
            return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
        for zelle in {(int(x // self.ZELLE), int(y // self.ZELLE)) for x, y in (a, b)}:
            for c, d in self.stuecke.get(zelle, ()):
                if seite(c, d, a) * seite(c, d, b) < 0 and seite(a, b, c) * seite(a, b, d) < 0:
                    return True
        return False

    def passt(self, pts, spitze):
        """Darf ein Zweig hier wachsen? Am Anfang steckt er in dem Ast oder
        hinter dem Schild, aus dem er kommt; danach muss alles frei sein."""
        weg, drin = 0.0, True
        fein = [pts[0]]                      # eng abtasten, sonst springt er über dünne Äste
        for (xa, ya), (xb, yb_) in zip(pts, pts[1:]):
            teile = max(1, int(math.dist((xa, ya), (xb, yb_)) / 8.0))
            fein += [(xa + (xb - xa) * i / teile, ya + (yb_ - ya) * i / teile) for i in range(1, teile + 1)]
        pts = fein
        for n, (x, y) in enumerate(pts):
            if n:
                weg += math.dist(pts[n - 1], (x, y))
                # auch auf dem ersten Stück nicht quer über einen Nachbarast
                if drin and weg > 14.0 and self._kreuzt(pts[n - 1], (x, y)):
                    return False
            rest = n / (len(pts) - 1.0)
            stoss = self.stoesst(x, y, 9.0 + (spitze - 9.0) * max(0.0, rest - 0.5) * 2)
            if drin and not stoss:
                drin = False
            elif stoss and (not drin or weg > 62.0):
                return False
        return not drin


def _zweig(plan, x, y, winkel, laenge, w0, rnd, kn, ebenen=3):
    """Kantiger Eichenzweig; er sucht sich eine Richtung, in der er weder
    Äste noch Schilder oder andere Zweige berührt. Ohne Platz wächst keiner."""
    frei = getattr(plan, "freiraum", None)
    for dreh, kurz, ebene in ((0.0, 1.0, ebenen), (0.45, 0.9, ebenen), (-0.45, 0.9, ebenen), (0.0, 0.7, 2),
                              (0.9, 0.75, 2), (-0.9, 0.75, 2), (0.3, 0.5, 1), (-0.3, 0.5, 1), (1.3, 0.5, 1),
                              (-1.3, 0.5, 1)):
        teile, spitzen = [], []
        _zweig_bauen(teile, spitzen, x, y, winkel + dreh, laenge * kurz, w0, rnd, kn, min(ebene, ebenen))
        if frei is None:
            break
        if frei.passt(teile[0]["punkte"], 36.0):
            # Gabelungen, die anstoßen, fallen weg
            gut = [0] + [i for i in range(1, len(teile)) if teile[i]["von"] == 0
                         and frei.passt(teile[i]["punkte"], 28.0)]
            gut += [i for i in range(1, len(teile)) if teile[i]["von"] in gut[1:]
                    and frei.passt(teile[i]["punkte"], 28.0)]
            teile, spitzen = [teile[i] for i in gut], [spitzen[i] for i in gut]
            break
    else:
        return
    plan.aeste += teile
    plan.zweigspitzen += spitzen
    if frei is not None:
        for t in teile:
            frei.ast(t["punkte"], [3.0] * len(t["punkte"]))
            frei._punkt(*t["punkte"][-1], 9.0)


def _zweig_bauen(aeste, spitzen, x, y, winkel, laenge, w0, rnd, kn, ebenen, von=None):
    """Kurze gerade Stücke mit Knicken; der Zweig gabelt sich und trägt am
    Ende ein Blattbüschel."""
    teile = rnd.randint(3, 4)
    pts = [(x, y)]
    w = winkel
    for i in range(teile):
        w += rnd.uniform(-0.55, 0.55) * (0.5 + 0.5 * kn)
        # leichte Neigung nach oben
        w = w + 0.12 * (-math.pi / 2 - w) * (1 if -math.pi * 1.5 < w < math.pi / 2 else 0)
        l = laenge / teile * rnd.uniform(0.75, 1.25)
        x0, y0 = pts[-1]
        for s in range(1, 5):
            pts.append((x0 + math.cos(w) * l * s / 4, y0 + math.sin(w) * l * s / 4))
    nr = len(aeste)
    aeste.append({"punkte": pts, "w0": max(2.5, w0), "w1": max(1.4, w0 * 0.25),
                  "zweig": True, "von": von})
    spitzen.append((pts[-1][0], pts[-1][1], w))
    if ebenen > 1 and w0 > 3:
        # Gabelung an einem der Knickpunkte
        for _ in range(rnd.randint(1, 2)):
            j = rnd.randrange(4, len(pts) - 2)
            seite = rnd.choice((-1, 1))
            _zweig_bauen(aeste, spitzen, pts[j][0], pts[j][1], w + seite * rnd.uniform(0.5, 0.9),
                         laenge * rnd.uniform(0.4, 0.65), w0 * 0.55, rnd, kn, ebenen - 1, nr)


def _knorren(pts, rnd, kn):
    """Krümmt einen Ast unregelmäßig wie altes Eichenholz: mehrere
    Wellen und ein paar Knicke quer zur Wuchsrichtung."""
    if kn <= 0 or len(pts) < 3:
        return pts
    laenge = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
    amp1 = min(16.0, 2.0 + laenge / 45.0) * kn
    amp2 = amp1 * 0.35
    f1 = max(1.0, laenge / 320.0) * 2 * math.pi
    f2 = max(2.0, laenge / 90.0) * 2 * math.pi
    p1, p2 = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
    knicke = [(rnd.uniform(0.2, 0.85), rnd.uniform(-1, 1) * 7 * kn, rnd.uniform(0.04, 0.09))
              for _ in range(int(laenge / 200) + 1)]
    n = len(pts)
    aus = []
    for j, (x, y) in enumerate(pts):
        t = j / (n - 1)
        a = pts[max(0, j - 1)]
        b = pts[min(n - 1, j + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d, dx / d
        huelle = math.sin(math.pi * t) ** 0.7
        f = amp1 * math.sin(t * f1 + p1) + amp2 * math.sin(t * f2 + p2)
        for tk, hk, bk in knicke:
            f += hk * max(0.0, 1 - abs(t - tk) / bk)
        f *= huelle
        aus.append((x + nx * f, y + ny * f))
    return aus


def _rosette(plan, x, y, winkel, rnd, anzahl, gross=1.0):
    """Blattrosette wie bei der Eiche: mehrere Blätter, deren Stiele alle
    an der Triebspitze ansetzen und fächerförmig auseinanderstehen."""
    for i in range(anzahl):
        streu = (i / max(1, anzahl - 1) - 0.5) * 3.2 if anzahl > 1 else 0.0
        w = winkel + streu + rnd.uniform(-0.35, 0.35)
        l = rnd.uniform(19, 29) * gross
        oben = -math.sin(w)                     # 1 = zeigt nach oben
        licht = max(0.0, min(1.0, 0.55 + 0.3 * oben + rnd.uniform(-0.3, 0.3)))
        plan.blaetter.append((x + math.cos(w) * 1.5, y + math.sin(w) * 1.5, l, w,
                              rnd.randrange(8), licht))


def _trieb(plan, x, y, winkel, laenge, rnd, dichte, gross=1.0):
    """Junger Trieb: dünn, mit einem Knick, an der Spitze eine Rosette,
    unterwegs vereinzelte Blätter. Weicht wie die Zweige allem aus."""
    frei = getattr(plan, "freiraum", None)
    for dreh, kurz in ((0.0, 1.0), (0.5, 0.9), (-0.5, 0.9), (0.0, 0.7), (1.0, 0.8), (-1.0, 0.8)):
        pts = [(x, y)]
        w = winkel + dreh
        for _ in range(2):
            w += rnd.uniform(-0.4, 0.4)
            l = laenge * kurz / 2 * rnd.uniform(0.8, 1.2)
            x0, y0 = pts[-1]
            for s in range(1, 4):
                pts.append((x0 + math.cos(w) * l * s / 3, y0 + math.sin(w) * l * s / 3))
        if frei is None or frei.passt(pts, 20.0):
            break
    else:
        return
    if frei is not None:
        frei.ast(pts, [2.0] * len(pts))
    plan.aeste.append({"punkte": pts, "w0": 2.4, "w1": 1.2, "zweig": True, "trieb": True})
    ex, ey = pts[-1]
    _rosette(plan, ex, ey, w, rnd, max(3, int(round(rnd.uniform(4, 7) * min(1.3, dichte)))),
             gross)
    if rnd.random() < 0.6 * dichte:
        mx, my = pts[3]
        s = rnd.choice((-1, 1))
        _rosette(plan, mx, my, w + s * rnd.uniform(0.7, 1.2), rnd, 1, gross * 0.85)


def _nach_oben(winkel, staerke):
    """Dreht eine Richtung ein Stück zur Senkrechten nach oben."""
    ziel = -math.pi / 2
    d = (ziel - winkel + math.pi) % (2 * math.pi) - math.pi
    return winkel + d * staerke


def _aeste_freistellen(plan):
    """Blätter, die die verbindenden Äste verdecken würden, fallen weg:
    Die Äste zeigen ja, wer zu wem gehört. Zweige und Triebe bleiben belaubt."""
    raster = {}
    zelle = 40.0
    for a in plan.aeste:
        if a.get("zweig"):
            continue
        br = _breiten(a)
        if a.get("krone"):                   # Leittriebe der Spitze sind am Ende belaubt
            br = br[:len(br) * 2 // 3]
        for (x, y), w in zip(a["punkte"], br):
            schluessel = (int(x // zelle), int(y // zelle))
            raster.setdefault(schluessel, []).append((x, y, w / 2))
    if not raster:
        return
    luft = 9.0 * getattr(plan, "voll", 0.0)      # volle Bäume: Äste deutlicher frei
    frei = []
    for blatt in plan.blaetter:
        x, y, l, w = blatt[:4]
        # Blattmitte und Blattspitze dürfen nicht auf dem Ast liegen
        punkte = ((x + math.cos(w) * l * 0.5, y + math.sin(w) * l * 0.5),
                  (x + math.cos(w) * l * 0.9, y + math.sin(w) * l * 0.9))
        weg = False
        for bx, by in punkte:
            gx, gy = int(bx // zelle), int(by // zelle)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for ax, ay, r in raster.get((gx + dx, gy + dy), ()):
                        if (bx - ax) ** 2 + (by - ay) ** 2 < (r + luft + l * 0.32) ** 2:
                            weg = True
                            break
                    if weg:
                        break
                if weg:
                    break
            if weg:
                break
        if not weg:
            frei.append(blatt)
    plan.blaetter = frei


def _belauben(plan, stufe, runden=None):
    """Dichtes Laub: Aus jeder Spitze wachsen weitere kurze Triebe, bis die
    Lücken gefüllt sind. Sie dürfen sich untereinander überdecken, kreuzen
    aber nie einen Verbindungsast und wachsen nicht vor den Stamm."""
    rnd = random.Random(4711)
    zelle = 40.0
    wege, tafeln = {}, {}
    for a in plan.aeste:
        if a.get("zweig"):
            continue
        for (x, y), w in zip(a["punkte"], _breiten(a)):
            wege.setdefault((int(x // zelle), int(y // zelle)), []).append((x, y, w / 2))
    for t in plan.schilde:
        for gx in range(int(t[0] // 200), int((t[0] + t[2]) // 200) + 1):
            for gy in range(int(t[1] // 200), int((t[1] + t[3]) // 200) + 1):
                tafeln.setdefault((gx, gy), []).append(t)

    def geht(x, y):
        if y > plan.y_spitze and abs(x - plan.stamm_mitte(y)) < plan.stammbreite(y) / 2 + 24:
            return False
        gx, gy = int(x // zelle), int(y // zelle)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for ax, ay, r in wege.get((gx + dx, gy + dy), ()):
                    if (x - ax) ** 2 + (y - ay) ** 2 < (r + 11.0) ** 2:
                        return False
        # tief hinter einem Schild sähe man das Laub nicht
        return not any(abs(x - t[0] - t[2] / 2) / t[2] + abs(y - t[1] - t[3] / 2) / t[3] < 0.38
                       for t in tafeln.get((int(x // 200), int(y // 200)), ()))

    enden = []
    for a in plan.aeste:
        if a.get("zweig"):
            (x0, y0), (x1, y1) = a["punkte"][-2:]
            enden.append((x1, y1, math.atan2(y1 - y0, x1 - x0)))
    belegt = {}                              # höchstens so viele Büschel je Fleck
    hoechstens, fleck = (1, 26.0) if stufe == 2 else (1, 25.0)
    runden, triebe = (1, 1) if stufe == 2 else (runden or 2, 4)
    alt = len(plan.blaetter)
    for runde in range(runden):
        neu = []
        for x, y, w in enden:
            for j in range(triebe):
                r = w + ((j + 0.5) / triebe - 0.5) * 3.0 + rnd.uniform(-0.4, 0.4)
                lang = rnd.uniform(24, 42)
                knick = r + rnd.uniform(-0.4, 0.4)
                mx, my = x + math.cos(r) * lang * 0.5, y + math.sin(r) * lang * 0.5
                ex, ey = mx + math.cos(knick) * lang * 0.5, my + math.sin(knick) * lang * 0.5
                platz = (int(ex // fleck), int(ey // fleck))
                if belegt.get(platz, 0) >= hoechstens or not (geht(mx, my) and geht(ex, ey)):
                    continue
                belegt[platz] = belegt.get(platz, 0) + 1
                plan.aeste.append({"punkte": [(x, y), ((x + mx) / 2, (y + my) / 2), (mx, my),
                                              ((mx + ex) / 2, (my + ey) / 2), (ex, ey)],
                                   "w0": 2.2, "w1": 1.1, "zweig": True, "trieb": True, "fuell": True})
                _rosette(plan, ex, ey, knick, rnd, rnd.randint(4, 6))
                if stufe > 2:
                    _rosette(plan, mx, my, r + rnd.choice((-1, 1)) * 1.0, rnd, 2, 0.9)
                neu.append((ex, ey, knick))
        enden = neu
    if stufe > 2:
        # hellere und dunklere Partien, sonst wirkt die Krone wie eine Fläche
        for i in range(alt, len(plan.blaetter)):
            x, y, l, w, nr, licht = plan.blaetter[i]
            partie = math.sin(x / 47.0 + 1.3 * math.sin(y / 61.0)) + math.sin(y / 39.0 + x / 83.0)
            plan.blaetter[i] = (x, y, l, w, nr, max(0.0, min(1.0, licht + 0.22 * partie)))


def _laub(plan, stil, rnd):
    """Laub sitzt immer an Trieben und Zweigen, nie frei in der Luft."""
    stufe = max(0, min(3, int(stil.laub)))
    dichte = (0.0, 0.4, 1.2, 1.7)[stufe]
    if dichte <= 0:
        return
    kn = float(stil.knorrig)

    # 1. Über jedem Schild ohne Kinder wächst der Ast weiter nach oben
    for k, _e in plan.knoten:
        w = block_breite(k)
        top = yb(k.reihe) + getattr(k, "dy", 0.0) - SH
        if not k.kinder and not (k.stamm and getattr(k, "nachfolger", None)):
            for j in range(1 + int(w > SW * 1.5)):
                x = k.x + (j - 0.5 * int(w > SW * 1.5)) * w * 0.45 + rnd.uniform(-8, 8)
                _zweig(plan, x, top + 14, -math.pi / 2 + rnd.uniform(-0.6, 0.6),
                       rnd.uniform(32, 58), 5.0, rnd, kn, 2)
        # Triebe, die seitlich hinter den Schilden hervorkommen
        if not k.stamm:
            for seite in (-1, 1):
                if rnd.random() < 0.8:
                    _trieb(plan, k.x + seite * w * 0.35, top + SH * 0.55,
                           _nach_oben(0 if seite > 0 else math.pi, rnd.uniform(0.15, 0.45)),
                           w * 0.15 + rnd.uniform(26, 40), rnd, dichte, 0.9)

    # 2. Entlang der Äste: Triebe, meist nach oben-außen
    for ast in [a for a in plan.aeste if not a.get("trieb")]:
        pts = ast["punkte"]
        br = _breiten(ast)
        lauf = 0.0
        karg = 1.0 + 2.2 * getattr(plan, "voll", 0.0) * bool(ast.get("familie"))
        naechst = rnd.uniform(25, 60) * karg
        for j in range(1, len(pts)):
            (x0, y0), (x1, y1) = pts[j - 1], pts[j]
            seg = math.hypot(x1 - x0, y1 - y0)
            lauf += seg
            if seg == 0 or lauf < naechst:
                continue
            if abs(x1) < plan.stammbreite(y1) / 2 + 20 and y1 > plan.y_spitze:
                continue   # nicht aus dem Stamm
            naechst = lauf + rnd.uniform(38, 75) * karg / dichte
            tx, ty = (x1 - x0) / seg, (y1 - y0) / seg
            nx, ny = -ty, tx
            if ny > 0:          # Normale nach oben drehen
                nx, ny = -nx, -ny
            if rnd.random() < 0.25:
                nx, ny = -nx, -ny     # gelegentlich nach unten hängend
            off = br[j] * 0.45
            # schräg nach vorn: Normale und Wuchsrichtung gemischt
            w = math.atan2(ny + 0.7 * ty, nx + 0.7 * tx)
            _trieb(plan, x1 + nx * off, y1 + ny * off, w,
                   rnd.uniform(16, 34) + br[j] * 0.4, rnd, dichte)

    # 3. Zweigspitzen tragen Rosetten, oft mit ein, zwei Seitentrieben
    for x, y, w in list(plan.zweigspitzen):
        _rosette(plan, x, y, w, rnd, max(3, int(round(rnd.uniform(4, 7) * min(1.3, dichte)))))
        for _ in range(rnd.randint(1, 2) if dichte > 0.6 else 0):
            _trieb(plan, x, y, w + rnd.uniform(-1.0, 1.0), rnd.uniform(14, 26), rnd, dichte)
    # 4. Enden der kurzen Seitenäste
    for x, y in getattr(plan, "spitzen", []):
        for _ in range(int(2 + 2 * dichte)):
            _trieb(plan, x, y, _nach_oben(rnd.uniform(-math.pi, 0), 0.3),
                   rnd.uniform(18, 36), rnd, dichte)
    if stil.art == "kirsche":
        _belauben(plan, 3, stufe)            # Blütenwolken, je Stufe größer
    elif stufe > 1 and stil.art != "kiefer":     # die hat eigene Nadeln
        _belauben(plan, stufe)
    rnd.shuffle(plan.blaetter)


# ---------------------------------------------------------------------------
# Zeichnen
# ---------------------------------------------------------------------------

RINDE_DUNKEL = (0.23, 0.15, 0.08)
RINDE = (0.50, 0.45, 0.37)
RINDE_HELL = (0.66, 0.50, 0.32)
TINTE = (0.24, 0.14, 0.06)

SOMMER = [(0.40, 0.53, 0.19), (0.32, 0.45, 0.15), (0.50, 0.60, 0.24),
          (0.27, 0.39, 0.14), (0.56, 0.64, 0.30)]
HERBST = [(0.76, 0.56, 0.16), (0.66, 0.36, 0.11), (0.82, 0.67, 0.26),
          (0.54, 0.34, 0.12), (0.62, 0.52, 0.17)]


def _blatthaelfte(zufall):
    """Halber Umriss eines Stieleichenblatts (nach Fotos): am breitesten im
    oberen Drittel, 4–6 runde Lappen mit tiefen, runden Buchten, kleine
    Öhrchen am Grund. Einheit: Blattlänge 1, Spitze bei y = -1."""
    rnd = random.Random(zufall)
    lappen = rnd.choice((4, 5, 5, 6))
    mitten = []
    for j in range(lappen):
        mitten.append(0.10 + (0.86 - 0.10) * j / (lappen - 1) + rnd.uniform(-0.03, 0.03))
    tiefe = rnd.uniform(0.38, 0.55)          # Breite in der Bucht (Anteil)
    pts = []
    n = 64
    for j in range(n + 1):
        t = j / n
        # Hülle: schmaler Grund, breit bei ~0,65, runde Spitze
        e = 0.42 * math.sin(math.pi * min(1.0, t / 1.0) ** 0.75) ** 0.8
        e *= 0.55 + 0.45 * min(1.0, t / 0.6)
        if t < 0.08:                         # Öhrchen
            e = max(e, 0.09 * math.sin(math.pi * t / 0.08))
        # Lappenprofil: breite Lappen, schmale runde Buchten
        nah = min(abs(t - m) for m in mitten)
        abst = (mitten[-1] - mitten[0]) / (lappen - 1)
        q = max(0.0, 1.0 - (nah / (abst * 0.5)) ** 2)
        prof = tiefe + (1 - tiefe) * q ** 0.45
        if t > 0.93:                         # Endlappen
            prof = 1.0
        w = e * prof
        pts.append((w, -(t + 0.10 * w)))     # Lappen zeigen nach vorn
    return pts, mitten


_BLATT_FORMEN = [_blatthaelfte(z) for z in range(6)]

# Bildvorlagen aus echten Fotos (erzeugt von werkzeuge/eichenbaum_texturen.py)
_ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "texturen")
_BILDER = {}


def _bild(name):
    """Lädt eine PNG-Vorlage einmal; None, wenn sie fehlt."""
    if name not in _BILDER:
        s = None
        if cairo is not None:
            try:
                s = cairo.ImageSurface.create_from_png(os.path.join(_ORDNER, name))
            except Exception:
                s = None
        _BILDER[name] = s
    return _BILDER[name]


def _kanten(t, extra=0.0):
    """Linke und rechte Kante eines Astes (Listen gleicher Länge)."""
    pts = t["punkte"]
    br = _breiten(t)
    links, rechts = [], []
    n = len(pts)
    for j, (x, y) in enumerate(pts):
        a = pts[max(0, j - 1)]
        b = pts[min(n - 1, j + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d, dx / d
        w = (br[j] + extra) / 2
        links.append((x + nx * w, y + ny * w))
        rechts.append((x - nx * w, y - ny * w))
    return links, rechts


def _rinden_band(ctx, links, rechts, tex, schritt=2, rand=4.0, anteil=1.0):
    """Legt das Rindenfoto entlang eines Bandes (Stamm oder Ast): quer
    über die ganze Breite, in Wuchsrichtung fortlaufend gekachelt.
    Vorher muss auf die Form zugeschnitten (clip) sein."""
    tw = tex.get_width() * anteil      # so viel Fotobreite quer über das Band
    u0 = tex.get_width() * (1 - anteil) / 2
    v = 0.0
    n = len(links)
    for j in range(0, n - 1, schritt):
        j2 = min(n - 1, j + schritt)
        (l0x, l0y), (r0x, r0y) = links[j], rechts[j]
        (l1x, l1y), (r1x, r1y) = links[j2], rechts[j2]
        ux, uy = r0x - l0x, r0y - l0y
        breite = math.hypot(ux, uy)
        if breite < 0.5:
            continue
        m0x, m0y = (l0x + r0x) / 2, (l0y + r0y) / 2
        m1x, m1y = (l1x + r1x) / 2, (l1y + r1y) / 2
        seg = math.hypot(m1x - m0x, m1y - m0y)
        if seg < 1e-6:
            continue
        tx, ty = (m1x - m0x) / seg, (m1y - m0y) / seg
        s = tw / breite                     # Bildpunkte je Einheit
        # Bild -> Zeichnung: u quer (0..tw), v längs
        m = cairo.Matrix(ux / tw, uy / tw, tx / s, ty / s,
                         l0x - v / s * tx - u0 * ux / tw, l0y - v / s * ty - u0 * uy / tw)
        m.invert()
        pat = cairo.SurfacePattern(tex)
        pat.set_extend(cairo.EXTEND_REPEAT)
        pat.set_matrix(m)
        ex, ey = ux / breite * rand, uy / breite * rand
        ctx.move_to(l0x - ex - tx, l0y - ey - ty)
        ctx.line_to(r0x + ex - tx, r0y + ey - ty)
        ctx.line_to(r1x + ex + tx, r1y + ey + ty)
        ctx.line_to(l1x - ex + tx, l1y - ey + ty)
        ctx.close_path()
        ctx.set_source(pat)
        ctx.fill()
        v += seg * s


def _blatt_foto(ctx, s, x, y, l, winkel, licht, nr):
    """Echtes Eichenblatt (freigestelltes Foto), Stielansatz bei (x, y)."""
    h = s.get_height()
    w = s.get_width()
    f = l / h
    quer = 0.60 + 0.40 * ((nr * 7919) % 101) / 100.0   # schräg gesehen
    seite = -1 if (nr * 31) % 3 == 0 else 1
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(winkel + math.pi / 2)
    ctx.scale(f * quer * seite, f)
    ctx.set_source_surface(s, -w / 2, -h)
    ctx.paint()
    dunkel = (1.0 - licht) * 0.55
    if dunkel > 0.02:
        ctx.set_source_rgba(0.02, 0.06, 0.01, dunkel)
        ctx.mask_surface(s, -w / 2, -h)
    ctx.restore()


def _blatt_schatten(ctx, s, x, y, l, winkel, nr):
    h = s.get_height()
    w = s.get_width()
    f = l / h
    quer = 0.60 + 0.40 * ((nr * 7919) % 101) / 100.0
    seite = -1 if (nr * 31) % 3 == 0 else 1
    ctx.save()
    ctx.translate(x + 2.5, y + 3.5)
    ctx.rotate(winkel + math.pi / 2)
    ctx.scale(f * quer * seite, f)
    ctx.set_source_rgba(0.08, 0.06, 0.02, 0.22)
    ctx.mask_surface(s, -w / 2, -h)
    ctx.restore()


def zeichne(ctx, plan, stil=None, fotos=True):
    """Zeichnet den ganzen Baum. Der Ursprung des Plans liegt in der
    Mitte des Stammvaters; vorher ggf. ctx.translate(-x0, -y0)."""
    stil = stil or Stil()
    if eichenbaum_foto.gewechselt(stil):
        _zeichne_vor_bild(ctx, plan, stil, fotos)
        return
    if getattr(stil, "art", "eiche") != "eiche":
        if stil.art in eichenbaum_kunst.ARTEN:
            eichenbaum_kunst.zeichne(ctx, plan, stil, fotos)
            return
    _hintergrund(ctx, plan, stil)
    eichenbaum_kunst.angeglichen(ctx, plan, stil, lambda: _zeichne_baum(ctx, plan, stil))
    _zeichne_tafeln(ctx, plan, stil)
    # Fotos obenauf (lassen sich mit der Maus auch über den Baum schieben)
    if fotos:
        _fotos(ctx, plan, stil)
    if stil.rahmen and stil.hintergrund != "keiner":
        eichenbaum_kunst.rahmen(ctx, plan, "eiche")


def nur_baum(stil):
    """„kein Hintergrund“: auch Fels, Moosboden und Farne bleiben weg.
    Vor einem gewählten Hintergrundbild steht der Baum weiter auf seinem Boden."""
    return stil.hintergrund == "keiner" and getattr(stil, "durchblick", None) is None


def _angleichen(stil):
    """Wie stark sich der Baum an die Farben des Hintergrundbildes angleicht."""
    if (getattr(stil, "art", "eiche") or "eiche") not in eichenbaum_kunst.ANGLEICHBAR:
        return 0.0
    return max(0.0, min(1.0, float(getattr(stil, "angleichen", 0.0) or 0.0)))


def _zeichne_vor_bild(ctx, plan, stil, fotos):
    """Der Baum vor einem gewählten Hintergrundbild: zuerst das Bild, dann
    der Baum wie bei durchsichtigem Hintergrund."""
    def bild(c=None):
        ziel = c or ctx
        if eichenbaum_foto.vorlage(stil):    # hat schon die Farben der Baumart
            eichenbaum_foto.male_gewechselt(ziel, plan, stil)
            return
        eichenbaum_kunst.bild_getoent(ziel, stil, lambda: eichenbaum_foto.male_gewechselt(ziel, plan, stil))
    bild()
    innen = copy.copy(stil)
    innen.hintergrund = "keiner"
    innen.durchblick = bild                  # was man durch den Stammspalt sieht
    innen.auf_kuppe = eichenbaum_foto.auf_kuppe(stil)
    if innen.auf_kuppe:
        eichenbaum_foto.schatten(ctx, plan)
    stark = _angleichen(stil)
    if stark:
        kennung = [stark] + [getattr(stil, k, None) for k in (
            "art", "jahreszeit", "hintergrund", "hintergrund_bild", "hintergrund_hell", "hintergrund_lage",
            "hintergrund_hoch", "hintergrund_groesse")] + [plan.bbox, eichenbaum_foto.stand()]
        alt = getattr(plan, "_umgebung", None)
        if alt is None or alt[0] != kennung:
            alt = plan._umgebung = (kennung, (eichenbaum_kunst.bildfarbe(plan, bild), stark))
        innen.umgebung = alt[1]
    zeichne(ctx, plan, innen, fotos)
    if stil.rahmen:
        eichenbaum_kunst.rahmen(ctx, plan, getattr(stil, "art", "eiche"))


def _zeichne_holz(ctx, plan, stil, aeste):
    """Äste, Stamm und Wurzeln mit Rinde, Moos und Erdreich."""
    # Holz: zuerst alle dunklen Umrisse, dann alle Füllungen – so
    # verschmelzen Äste, die sich überlagern, ohne Striche.
    teile = [("a", a) for a in aeste] + [("p", plan.stamm_poly)]
    tex = _bild("rinde.png")
    for art, t in teile:
        extra = 1.2 if (art == "a" and t.get("zweig")) else 2.6
        _holzform(ctx, art, t, extra)
        ctx.set_source_rgba(*RINDE_DUNKEL, 0.85 if extra < 2 else 1.0)
        ctx.fill()
    for art, t in teile:
        if art == "p":
            if tex is not None:
                # Rindenfoto auf alle kräftigen Äste und Wurzeln
                for a in aeste:
                    if max(_breiten(a)) < 5:
                        continue
                    ctx.save()
                    _holzform(ctx, "a", a, 0.0)
                    ctx.clip()
                    li, re = _kanten(a)
                    _rinden_band(ctx, li, re, tex, 2 if a.get("haupt") else 3, 4.0, 0.42)
                    ctx.restore()
            _rinde_aeste(ctx, plan, stil, tex is not None)   # Astansätze verschwinden im Stamm
        _holzform(ctx, art, t, 0.0)
        if art == "p":
            ctx.set_source_rgb(0.45, 0.41, 0.34)
            ctx.fill()
            _stamm_licht(ctx, plan)
            _holzform(ctx, art, t, 0.0)
            ctx.set_source_rgba(0, 0, 0, 0)
        elif t.get("zweig"):
            ctx.set_source_rgb(0.36, 0.31, 0.25)
        else:
            ctx.set_source_rgb(*RINDE)
        ctx.fill()
        if art == "p" and tex is not None:
            ctx.save()
            _holzform(ctx, "p", plan.stamm_poly, 0)
            ctx.clip()
            h = len(plan.stamm_poly) // 2
            links = plan.stamm_poly[:h]
            rechts = list(reversed(plan.stamm_poly[h:]))
            _rinden_band(ctx, links, rechts, tex, 1, 30.0)
            ctx.restore()
    _rinde(ctx, plan, stil, tex is not None)
    _jung(ctx, plan)
    _astansaetze(ctx, plan, stil, tex, aeste)
    _spalt(ctx, plan, stil)
    _wurzeln(ctx, plan, stil, tex)
    _moos(ctx, plan, stil)
    _erdreich(ctx, plan, stil)


def _zeichne_baum(ctx, plan, stil, boden=True, holz=True, laub=True, eicheln=True):
    """Boden, Holz, Laub und Eicheln. laub darf eine Funktion sein, die
    für jede Blattnummer sagt, ob das Blatt gemalt wird."""
    # nur zeichnen, was im sichtbaren Ausschnitt liegt (schnelleres Zoomen)
    sx0, sy0, sx1, sy1 = ctx.clip_extents()

    def sichtbar(bx0, by0, bx1, by1):
        return bx1 >= sx0 and bx0 <= sx1 and by1 >= sy0 and by0 <= sy1

    def ast_sichtbar(a):
        bb = a.get("_bb")
        if bb is None or bb[0] is not a["punkte"]:
            xs = [x for x, _y in a["punkte"]]
            ys = [y for _x, y in a["punkte"]]
            r = max(_breiten(a)) + 12
            bb = (a["punkte"], min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)
            a["_bb"] = bb
        return sichtbar(*bb[1:])

    if not nur_baum(stil) and boden and not getattr(stil, "auf_kuppe", False):
        _boden(ctx, plan)
    if holz:
        _zeichne_holz(ctx, plan, stil, [a for a in plan.aeste if ast_sichtbar(a)])
    if not laub and not eicheln:
        return
    # Laub (echte Blätter aus Fotos) und Eicheln
    saison = "herbst" if stil.jahreszeit == "herbst" else "sommer"
    farben = HERBST if stil.jahreszeit == "herbst" else SOMMER
    massstab = math.hypot(*ctx.user_to_device_distance(1.0, 0.0))
    blaetter = []
    bg = max(0.3, min(2.5, float(getattr(stil, "blatt_groesse", 1.0) or 1.0)))
    for i, (x, y, l, w, nr, licht) in enumerate(plan.blaetter):
        l *= bg
        if not laub or (laub is not True and not laub(i)):
            continue
        if not sichtbar(x - l - 8, y - l - 8, x + l + 8, y + l + 8):
            continue
        groesse = "g" if l * massstab > 48 else "k"
        blaetter.append((_bild("blatt_%s_%d_%s.png" % (saison, nr, groesse)),
                         x, y, l, w, nr, licht, i))
    # (kein Schlagschatten hinter den Blättern – Wunsch des Nutzers)
    for s, x, y, l, w, nr, licht, i in blaetter:
        if s is None:
            _blatt(ctx, x + math.cos(w) * l * 0.5, y + math.sin(w) * l * 0.5,
                   l, w + math.pi / 2, farben[nr % len(farben)])
        else:
            _blatt_foto(ctx, s, x, y, l, w, licht, i)
    eg = max(0.3, min(3.0, float(getattr(stil, "eichel_groesse", 1.0) or 1.0)))
    for x, y, w, stiel, gr in plan.eicheln if eicheln else ():
        if sichtbar(x - 40 * eg, y - 30 * eg, x + 40 * eg, y + 50 * eg):
            _eichel(ctx, x, y, w, stiel * eg, gr * eg)


def _zeichne_tafeln(ctx, plan, stil):
    """Hochzeitsbänder, Schilde und Banner."""
    text = _Text(ctx)
    sx0, sy0, sx1, sy1 = ctx.clip_extents()

    def sichtbar(bx0, by0, bx1, by1):
        return bx1 >= sx0 and bx0 <= sx1 and by1 >= sy0 and by0 <= sy1

    # Heiratsbänder am Stamm
    for x, y, t in plan.baender:
        bf = float(getattr(stil, "band_groesse", 1.0) or 1.0)
        if sichtbar(x - 120 * bf, y - 40 * bf, x + 120 * bf, y + 40 * bf):
            _band(ctx, text, x, y, t, stil)
    # Schilde
    for x, y, w, h, m, art, k, heirat in plan.schilde:
        if not sichtbar(x - 30, y - 30, x + w + 30, y + h + 30):
            continue
        band = k.stamm and stil.heirat_band
        ctx.save()
        winkel = getattr(k, "neigung", 0.0)
        if winkel:
            ctx.translate(x + w / 2, y + h / 2)
            ctx.rotate(winkel)
            ctx.translate(-(x + w / 2), -(y + h / 2))
        _schild(ctx, text, x, y, w, h, m, art, None if band else heirat, stil)
        ctx.restore()
    # Banner
    if plan.banner:
        _banner(ctx, text, plan, stil)


def _hintergrund(ctx, plan, stil):
    x0, y0, x1, y1 = plan.bbox
    if stil.hintergrund == "keiner":
        return
    if stil.hintergrund == "weiss":
        ctx.set_source_rgb(1, 1, 1)
        ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
        ctx.fill()
        return
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = math.hypot(x1 - x0, y1 - y0) / 2
    g = cairo.RadialGradient(cx, cy, r * 0.1, cx, cy, r)
    g.add_color_stop_rgb(0.0, 0.97, 0.93, 0.82)
    g.add_color_stop_rgb(0.6, 0.93, 0.87, 0.71)
    g.add_color_stop_rgb(1.0, 0.82, 0.72, 0.52)
    ctx.set_source(g)
    ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
    ctx.fill()
    # Altersflecken
    rnd = random.Random(stil.zufall + 7)
    fl = int((x1 - x0) * (y1 - y0) / 60000) + 8
    for _ in range(min(fl, 400)):
        x = rnd.uniform(x0, x1)
        y = rnd.uniform(y0, y1)
        rr = rnd.uniform(8, 60)
        g = cairo.RadialGradient(x, y, 0, x, y, rr)
        g.add_color_stop_rgba(0, 0.55, 0.42, 0.2, rnd.uniform(0.03, 0.08))
        g.add_color_stop_rgba(1, 0.55, 0.42, 0.2, 0)
        ctx.set_source(g)
        ctx.arc(x, y, rr, 0, 2 * math.pi)
        ctx.fill()


def _boden(ctx, plan):
    yb_ = plan.y_boden
    w = plan.w_unten
    # flacher Erdhügel, auf dem die Wurzeln liegen
    for breite, hoehe, farbe, alpha in ((2.6, 0.075, (0.55, 0.45, 0.28), 0.55),
                                        (1.9, 0.065, (0.45, 0.36, 0.20), 0.65),
                                        (1.2, 0.055, (0.36, 0.28, 0.16), 0.6)):
        ctx.save()
        ctx.translate(0, yb_ + 20)
        ctx.scale(1.0, hoehe * 3.2)
        g = cairo.RadialGradient(0, 0, 0, 0, 0, w * breite / 2)
        g.add_color_stop_rgba(0.0, *farbe, alpha)
        g.add_color_stop_rgba(0.75, *farbe, alpha * 0.6)
        g.add_color_stop_rgba(1.0, *farbe, 0.0)
        ctx.set_source(g)
        ctx.arc(0, 0, w * breite / 2, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()
    g = cairo.RadialGradient(0, yb_ + 10, 10, 0, yb_ + 10, w * 1.8)
    g.add_color_stop_rgba(0, 0.30, 0.36, 0.14, 0.45)
    g.add_color_stop_rgba(1, 0.30, 0.36, 0.14, 0)
    ctx.save()
    ctx.translate(0, yb_ + 12)
    ctx.scale(1.0, 0.22)
    ctx.translate(0, -(yb_ + 12))
    ctx.set_source(g)
    ctx.arc(0, yb_ + 12, w * 1.8, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()
    # (Gras wächst nur zwischen den Wurzeln, siehe _erdreich)


def _clip_auf(ctx, pts, rand):
    """Begrenzt Gruppen und Masken auf den Bereich der Punkte (spart Zeit)."""
    xs = [x for x, _y in pts]
    ys = [y for _x, y in pts]
    ctx.rectangle(min(xs) - rand, min(ys) - rand, max(xs) - min(xs) + 2 * rand,
                  max(ys) - min(ys) + 2 * rand)
    ctx.clip()


def wurzel_schatten(ctx, liste):
    """Weicher Schatten unter den Wurzeln: sie liegen auf dem Boden auf."""
    for a in liste:
        pts, br, k = a["punkte"], _breiten(a), a.get("innen", 0)
        if len(pts) - k < 4:
            continue
        # dicht genug, dass auch dünne Wurzeln einen durchgehenden Schatten haben
        fein = []
        for (p, b), (q, c) in zip(zip(pts[k:], br[k:]), zip(pts[k + 1:], br[k + 1:])):
            m = max(1, int(math.dist(p, q) / (0.25 * b + 1.2)))
            fein += [((p[0] + (q[0] - p[0]) * i / m, p[1] + (q[1] - p[1]) * i / m), b + (c - b) * i / m)
                     for i in range(m)]
        n = len(fein)
        for weit, alpha in ((0.72, 0.07), (0.60, 0.08), (0.48, 0.10), (0.36, 0.12)):
            # viele flache Ellipsen als eine Fläche: weiche Ränder ohne Ecken
            for j, ((x, y), b) in enumerate(fein):
                r = b * weit * min(1.0, 0.3 + 3.0 * j / n) + 2.5
                ctx.save()
                ctx.translate(x + 2, y + b * 0.36 + 1)
                ctx.scale(r * 1.25, r * 0.62)
                ctx.new_sub_path()
                ctx.arc(0, 0, 1, 0, 2 * math.pi)
                ctx.close_path()
                ctx.restore()
            ctx.set_source_rgba(0.10, 0.07, 0.03, alpha)
            ctx.fill()


def _wurzeln(ctx, plan, stil, tex):
    """Wurzeln über dem Stammfuß: Umriss erst außerhalb des Stammes, die
    Füllung blendet zum Stamm hin weich aus – so wachsen sie aus ihm heraus."""
    liste = plan.wurzeln + getattr(plan, "wurzeln_vorn", [])
    if not nur_baum(stil):
        wurzel_schatten(ctx, liste)
    nach_nr = {a.get("nr"): a for a in liste}

    def ausserhalb(a):
        """Beschränkt das Zeichnen auf die Fläche neben der Mutterwurzel."""
        x0, y0, x1, y1 = plan.bbox
        ctx.rectangle(x0 - 999, y0 - 999, x1 - x0 + 1998, y1 - y0 + 1998)
        li, re = _kanten(nach_nr[a["an"]])
        ctx.move_to(*li[0])
        for p in li[1:] + re[::-1]:
            ctx.line_to(*p)
        ctx.close_path()
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        ctx.clip()
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING)

    for a in liste:
        pts = a["punkte"]
        k = a.get("innen", 0)
        zweig = a.get("an", -1) in nach_nr and a.get("an", -1) >= 0
        # jede Wurzel mit eigenem dunklen Umriss: einzeln erkennbar,
        # nicht zu einer Masse verschmolzen
        br = _breiten(a)
        ab = 0 if zweig else k
        teil = {"punkte": a["punkte"][ab:], "breiten": br[ab:]}
        if len(teil["punkte"]) >= 3:
            ctx.save()
            if zweig:
                ausserhalb(a)
            _holzform(ctx, "a", teil, 2.2)
            spitze = cairo.LinearGradient(*teil["punkte"][-max(2, len(teil["punkte"]) // 4)], *pts[-1])
            spitze.add_color_stop_rgba(0, *RINDE_DUNKEL, 0.95)
            spitze.add_color_stop_rgba(1, *RINDE_DUNKEL, 0.25)
            ctx.set_source(spitze)
            ctx.fill()
            ctx.restore()
        ctx.save()
        _clip_auf(ctx, pts, max(_breiten(a)) + 8)
        ctx.push_group()
        _holzform(ctx, "a", a, 0.0)
        ctx.set_source_rgb(*RINDE)
        ctx.fill()
        if tex is not None:
            ctx.save()
            _holzform(ctx, "a", a, 0.0)
            ctx.clip()
            li, re = _kanten(a)
            _rinden_band(ctx, li, re, tex, 2, 4.0, 0.42)
            ctx.restore()
        _rinde_aeste(ctx, plan, stil, tex is not None, [a])
        holz = ctx.pop_group()
        ctx.set_source(holz)
        if k > 0 and zweig:
            # Verzweigung: in der Mutterwurzel blendet sie weich über, daneben
            # ist sie massiv
            ctx.save()
            ausserhalb(a)
            ctx.paint()
            ctx.restore()
            ctx.set_source(holz)
            m = cairo.LinearGradient(*pts[0], *pts[k])
            m.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
            m.add_color_stop_rgba(0.45, 0, 0, 0, 0.5)
            m.add_color_stop_rgba(0.9, 0, 0, 0, 1.0)
            ctx.mask(m)
        elif k > 0:
            # was neben dem Stamm zu sehen ist, ist massives Holz, kein Schleier
            ctx.save()
            ctx.rectangle(plan.bbox[0] - 999, plan.bbox[1] - 999, plan.bbox[2] - plan.bbox[0] + 1998,
                          plan.bbox[3] - plan.bbox[1] + 1998)
            ctx.move_to(*plan.stamm_poly[0])
            for p in plan.stamm_poly[1:]:
                ctx.line_to(*p)
            ctx.close_path()
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            ctx.clip()
            ctx.paint()
            ctx.restore()
            ctx.set_source(holz)
            (ax, ay), (bx, by) = pts[0], pts[k]
            m = cairo.LinearGradient(ax, ay, bx, by)
            m.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
            m.add_color_stop_rgba(0.55, 0, 0, 0, 0.55)
            m.add_color_stop_rgba(1.0, 0, 0, 0, 1.0)
            ctx.mask(m)
        else:
            ctx.paint()
        ctx.restore()



def _moos(ctx, plan, stil):
    """Moos auf der rechten (feuchten, schattigen) Stammseite, unten am
    dichtesten. Nur oberhalb der Wurzeln, damit es das Gras nicht verdeckt."""
    mrnd = random.Random(stil.zufall + 77)
    mi = getattr(plan, "stamm_mitte", lambda y: 0.0)
    alt = 0.45 + 0.55 * getattr(plan, "alter", 1.0)
    # Untergrenze: über den Wurzelansätzen
    y_a, y_e = plan.y_boden - 45, plan.y_spitze
    hoehe = max(1.0, y_a - y_e)
    farben = ((0.30, 0.42, 0.12), (0.38, 0.50, 0.16), (0.24, 0.34, 0.10), (0.46, 0.55, 0.20))

    def polster(x, y, groesse, dichte, hoch=0.9):
        for _k in range(mrnd.randint(4, 11)):
            px = x + mrnd.gauss(0, groesse * 0.6)
            py = y + mrnd.gauss(0, groesse * hoch)
            r = groesse * mrnd.uniform(0.3, 0.7)
            f = mrnd.choice(farben)
            g = cairo.RadialGradient(px, py, 0, px, py, r)
            g.add_color_stop_rgba(0, *f, mrnd.uniform(0.25, 0.5) * (0.5 + 0.5 * dichte) * alt)
            g.add_color_stop_rgba(0.7, *f, 0.12 * alt)
            g.add_color_stop_rgba(1, *f, 0)
            ctx.set_source(g)
            ctx.arc(px, py, r, 0, 2 * math.pi)
            ctx.fill()
            for _p in range(4):
                qx, qy = px + mrnd.uniform(-r, r) * 0.6, py + mrnd.uniform(-r, r) * 0.6
                ctx.arc(qx, qy, mrnd.uniform(0.5, 1.4), 0, 2 * math.pi)
                hell = mrnd.random() < 0.5
                ctx.set_source_rgba(*((0.60, 0.68, 0.28) if hell else (0.16, 0.24, 0.06)),
                                    mrnd.uniform(0.25, 0.55) * (0.5 + 0.5 * dichte) * alt)
                ctx.fill()

    # 1. am Stamm: vom Fuß aufwärts, unten breit, oben nur an der Kante
    ctx.save()
    _holzform(ctx, "p", plan.stamm_poly, 0)
    ctx.clip()
    ctx.push_group()
    for _ in range(int(hoehe / 18) + 10):
        t = mrnd.random() ** 2.0 * 0.85
        dichte = max(0.0, 1.0 - t / 0.85)
        y = y_a - t * hoehe
        u0 = 0.5 - mrnd.random() ** 1.3 * (0.06 + 0.34 * dichte)
        x = mi(y) + u0 * plan.stammbreite(y)
        polster(x, y, mrnd.uniform(8, 26) * (0.5 + 0.8 * dichte), dichte)
    ctx.pop_group_to_source()
    # weicher unterer Rand statt harter Kante
    maske = cairo.LinearGradient(0, y_a + 10, 0, y_a - 35)
    maske.add_color_stop_rgba(0, 0, 0, 0, 0)
    maske.add_color_stop_rgba(1, 0, 0, 0, 1)
    ctx.mask(maske)
    ctx.restore()


def _astansaetze(ctx, plan, stil, tex, aeste=None):
    """Natürlicher Übergang vom Stamm in den Ast: an der Stammkante ein
    verdickter Astkragen, der nach innen weich in die Stammrinde übergeht
    (statt dass der Ast mit harter Kante hinter dem Stamm verschwindet)."""
    mi = getattr(plan, "stamm_mitte", lambda y: 0.0)
    yb_, ys = plan.y_boden, plan.y_spitze
    jung = 1.0 - getattr(plan, "alter", 1.0)
    for a in (aeste if aeste is not None else plan.aeste):
        if a.get("zweig") or a.get("wurzel"):
            continue
        pts = a["punkte"]
        br = _breiten(a)
        if len(pts) < 6 or br[0] < 8:
            continue

        def innen(x, y):
            yy = min(max(y, ys), yb_)
            return abs(x - mi(yy)) < plan.stammbreite(yy) / 2 and ys - 40 <= y <= yb_

        if not innen(*pts[0]):
            continue
        ke = next((j for j, (x, y) in enumerate(pts) if not innen(x, y)), None)
        if ke is None or ke < 1 or ke > len(pts) - 4:
            continue
        b_aus = br[ke]
        # jeder Ansatz anders: Stärke, Länge, Form und eine einseitige Achsel
        v = random.Random(int(pts[ke][0] * 13 + pts[ke][1] * 5))
        falten = int(pts[ke][0] * 7 + pts[ke][1] * 3)
        breit = plan.stammbreite(min(max(pts[ke][1], ys), yb_))
        # am schlanken oberen Stamm fällt der Kragen schwächer aus
        staerke = v.uniform(0.12, 0.62) * min(1.0, breit / 120.0)
        # genau an der Stammkante beginnen, sonst klafft dort eine Stufe
        (ax, ay), (bx, by) = pts[ke - 1], pts[ke]
        lo, hi = 0.0, 1.0
        for _ in range(8):
            q = (lo + hi) / 2
            if innen(ax + (bx - ax) * q, ay + (by - ay) * q):
                lo = q
            else:
                hi = q
        if 0.05 < lo < 0.95:
            pts = pts[:ke] + [(ax + (bx - ax) * lo, ay + (by - ay) * lo)] + pts[ke:]
            br = list(br[:ke]) + [br[ke - 1] + (br[ke] - br[ke - 1]) * lo] + list(br[ke:])
        lang_f = v.uniform(0.55, 1.7)
        form = v.choice(("kragen", "kehle", "wulst", "kragen"))
        achsel = v.uniform(-1.0, 1.0)          # Verdickung oben (−) oder unten (+)
        if abs(achsel) < 0.3:
            achsel = 0.0
        # nach innen: ein Stück in den Stamm hinein (dort verblasst der Kragen)
        ks, weg = ke, 0.0
        while ks > 0 and weg < b_aus * 1.1 + 10:
            weg += math.hypot(pts[ks][0] - pts[ks - 1][0], pts[ks][1] - pts[ks - 1][1])
            ks -= 1
        # nach außen: bis der Kragen in die normale Astbreite übergegangen ist
        laenge_aussen = (b_aus * 1.2 + 45) * lang_f
        ka, weg = ke, 0.0
        while ka < len(pts) - 1 and weg < laenge_aussen:
            weg += math.hypot(pts[ka + 1][0] - pts[ka][0], pts[ka + 1][1] - pts[ka][1])
            ka += 1
        # Breiten: an der Kante kräftig verdickt, außen sanft auf Astbreite
        abst = [0.0]
        for j in range(ks + 1, ka + 1):
            abst.append(abst[-1] + math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1]))
        s_kante = abst[ke - ks]
        breiten, fs = [], []
        for j, sj in zip(range(ks, ka + 1), abst):
            d = sj - s_kante
            if d <= 0:
                f = staerke
            else:
                t = min(1.0, d / laenge_aussen)
                if form == "kehle":        # weit ausladend, langsam schlanker
                    f = staerke * (1 - t) ** 2
                elif form == "wulst":      # kurz hinter der Kante ein Ring
                    f = staerke * (1 - t * t * (3 - 2 * t)) * (1 + 0.6 * math.sin(math.pi * min(1.0, t * 2.2)))
                else:                      # Kragen
                    f = staerke * (1 - t * t * (3 - 2 * t))
            fs.append(f)
            breiten.append(br[j] * (1.0 + f))
        # einseitige Achsel: die Mittellinie wandert zur verdickten Seite
        nor0 = _normalen(pts[ks:ka + 1])
        kpts = [(px + nx * achsel * b * f * 0.35, py + ny * achsel * b * f * 0.35)
                for (px, py), (nx, ny), b, f in zip(pts[ks:ka + 1], nor0, br[ks:ka + 1], fs)]
        teil = {"punkte": kpts, "breiten": breiten}
        aussen = {"punkte": kpts[ke - ks:], "breiten": breiten[ke - ks:]}
        # dunkler Umriss nur außerhalb des Stammes
        _holzform(ctx, "a", aussen, 2.6)
        ctx.set_source_rgb(*RINDE_DUNKEL)
        ctx.fill()
        ctx.save()
        _clip_auf(ctx, kpts, max(breiten) + 8)
        ctx.push_group()
        _holzform(ctx, "a", teil, 0.0)
        ctx.set_source_rgb(*RINDE)
        ctx.fill()
        if tex is not None:
            ctx.save()
            _holzform(ctx, "a", teil, 0.0)
            ctx.clip()
            li, re = _kanten(teil)
            _rinden_band(ctx, li, re, tex, 2, 4.0, 0.42)
            ctx.restore()
        _rinde_aeste(ctx, plan, stil, tex is not None, [teil])
        if jung > 0.02:
            _holzform(ctx, "a", teil, 0.0)
            ctx.set_source_rgba(0.58, 0.56, 0.50, 0.45 * jung)
            ctx.fill()
        # Falten der Rinde, die sich um den Ansatz legen
        rnd = random.Random(falten)
        nor = _normalen(teil["punkte"])
        k = ke - ks
        for seite in (-1, 1):
            for _ in range(2):
                o = seite * breiten[k] * rnd.uniform(0.30, 0.48)
                j0 = max(0, k - rnd.randint(2, 4))
                j1 = min(len(teil["punkte"]) - 1, k + rnd.randint(2, 5))
                mp = [(teil["punkte"][j][0] + nor[j][0] * o * (0.7 + 0.3 * math.sin(math.pi * (j - j0) / max(1, j1 - j0))),
                       teil["punkte"][j][1] + nor[j][1] * o * (0.7 + 0.3 * math.sin(math.pi * (j - j0) / max(1, j1 - j0))))
                      for j in range(j0, j1 + 1)]
                if len(mp) >= 3:
                    _furche(ctx, mp, [0.6 + 0.5 * math.sin(math.pi * q / (len(mp) - 1)) for q in range(len(mp))],
                            FURCHE, 0.45)
        ctx.pop_group_to_source()
        (ax, ay), (bx, by) = pts[ks], pts[ke]
        m = cairo.LinearGradient(ax, ay, bx, by)
        m.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
        m.add_color_stop_rgba(0.6, 0, 0, 0, 0.7)
        m.add_color_stop_rgba(1.0, 0, 0, 0, 1.0)
        ctx.mask(m)
        ctx.restore()

def _holzform(ctx, art, t, extra):
    if art == "p":
        poly = t
        if extra:
            # etwas breiter: aus der Mitte heraus aufblasen
            poly = [(x + (extra if x > 0 else -extra) * 0.5, y) for x, y in poly]
        ctx.move_to(*poly[0])
        for p in poly[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        return
    pts = t["punkte"]
    br = _breiten(t)
    links, rechts = [], []
    n = len(pts)
    for j, (x, y) in enumerate(pts):
        a = pts[max(0, j - 1)]
        b = pts[min(n - 1, j + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d, dx / d
        w = (br[j] + extra) / 2
        links.append((x + nx * w, y + ny * w))
        rechts.append((x - nx * w, y - ny * w))
    ctx.move_to(*links[0])
    for p in links[1:]:
        ctx.line_to(*p)
    for p in reversed(rechts):
        ctx.line_to(*p)
    ctx.close_path()


def _klecks(ctx, x, y, r, rnd, ecken=9):
    """Unregelmäßiger, rundlicher Fleck (für Licht, Schatten, Moos)."""
    w0 = rnd.uniform(0, 6.3)
    pts = []
    for j in range(ecken):
        w = w0 + 2 * math.pi * j / ecken
        rr = r * rnd.uniform(0.6, 1.15)
        pts.append((x + math.cos(w) * rr, y + math.sin(w) * rr * rnd.uniform(0.7, 1.0)))
    # weich über die Kantenmitten
    ctx.move_to((pts[-1][0] + pts[0][0]) / 2, (pts[-1][1] + pts[0][1]) / 2)
    for j in range(ecken):
        a, b = pts[j], pts[(j + 1) % ecken]
        ctx.curve_to(a[0], a[1], a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    ctx.close_path()


def _weich(ctx, x, y, r, quer, winkel, farbe, alpha):
    """Weicher, länglicher Farbfleck ohne harte Kante."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(winkel)
    ctx.scale(r, r * quer)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1.0)
    g.add_color_stop_rgba(0.0, *farbe, alpha)
    g.add_color_stop_rgba(0.55, *farbe, alpha * 0.7)
    g.add_color_stop_rgba(1.0, *farbe, 0)
    ctx.set_source(g)
    ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def _erdreich(ctx, plan, stil=None):
    """Gras am Stammfuß. Es wächst nur in den Lücken zwischen den Wurzeln;
    kein Halm steht auf einer Wurzel oder dem Stamm oder ragt darüber.
    `stil.gras` 0 (kein Gras) … 2 (üppig) bestimmt die Grasmenge."""
    w = plan.w_unten
    rnd = random.Random(11)
    gras = max(0.0, min(2.0, float(getattr(stil, "gras", 1.0))))
    wurzeln = plan.wurzeln + getattr(plan, "wurzeln_vorn", [])
    if gras <= 0 or not wurzeln:
        return
    feld = 20.0
    raster = {}                       # Feld -> Wurzelstücke, die es berühren
    for r in wurzeln:
        br = _breiten(r)
        for (p, b), (q, c) in zip(zip(r["punkte"], br), zip(r["punkte"][1:], br[1:])):
            m = max(1, int(math.dist(p, q) / 6.0))
            for i in range(m):
                x, y, rr = p[0] + (q[0] - p[0]) * i / m, p[1] + (q[1] - p[1]) * i / m, max(b, c) / 2 + 2.5
                for gx in range(int((x - rr) // feld), int((x + rr) // feld) + 1):
                    for gy in range(int((y - rr) // feld), int((y + rr) // feld) + 1):
                        raster.setdefault((gx, gy), []).append((x, y, rr * rr))
    zeilen = {}                       # Stammfuß: je Zeile von … bis
    poly = plan.stamm_poly

    def im_stamm(x, y):
        z = int(y // 4)
        if z not in zeilen:
            yy = z * 4 + 2.0
            xs = [p[0] + (q[0] - p[0]) * (yy - p[1]) / (q[1] - p[1])
                  for p, q in zip(poly, poly[1:] + poly[:1]) if (p[1] > yy) != (q[1] > yy)]
            zeilen[z] = (min(xs) - 3, max(xs) + 3) if xs else (1.0, 0.0)
        return zeilen[z][0] < x < zeilen[z][1]

    def belegt(x, y):
        return im_stamm(x, y) or any((x - rx) ** 2 + (y - ry) ** 2 < rr
                                     for rx, ry, rr in raster.get((int(x // feld), int(y // feld)), ()))

    def zwischen(x, y):
        """Auf zwei gegenüberliegenden Seiten liegt nah eine Wurzel."""
        def trifft(dx, dy, weit):
            return any(belegt(x + dx * d, y + dy * d) for d in range(5, weit, 6))
        return (trifft(0, -1, 60) and trifft(0, 1, 60)) or (trifft(-1, 0, 72) and trifft(1, 0, 72))

    pts = [pt for r in wurzeln for pt in r["punkte"][r.get("innen", 0):]]
    oben, unten = min(y for _x, y in pts), max(y for _x, y in pts)
    halb = max(abs(x) for x, _y in pts)
    breite = min(halb, w * (0.75 + 0.45 * gras))
    stellen = []
    for _ in range(int((unten - oben) * breite / 14 * min(1.0, 0.45 + 0.3 * gras))):
        x, y = rnd.uniform(-1.6, 1.6) * breite, rnd.uniform(oben, unten)
        # zum Rand hin lichter
        if abs(x) < halb and rnd.random() < 1.15 - 0.7 * abs(x) / (1.6 * breite) \
                and not belegt(x, y) and zwischen(x, y):
            stellen.append((y, x))
    # von hinten nach vorn, hinten dunkler
    for y, x in sorted(stellen):
        hell = 0.75 + 0.45 * (y - oben) / max(1.0, unten - oben)
        for _k in range(rnd.randint(4, 7)):
            h = rnd.uniform(7, 19) * (0.7 + 0.35 * gras)
            kipp = rnd.uniform(-0.45, 0.45)
            bw = rnd.uniform(0.25, 0.55)             # haarfeine Halme
            farbe = (min(1, rnd.uniform(0.20, 0.34) * hell), min(1, rnd.uniform(0.34, 0.50) * hell),
                     min(1, 0.12 * hell), rnd.uniform(0.7, 0.95))
            fx = x + rnd.uniform(-3, 3)
            # so kurz, dass er in der Lücke bleibt
            while h >= 4 and any(belegt(fx + kipp * h * q ** 2, y - h * q) for q in (0.0, 0.35, 0.7, 1.0)):
                h *= 0.75
            if h < 4:
                continue
            kipp *= h
            ctx.set_source_rgba(*farbe)
            # Halm als spitz zulaufendes, gebogenes Blatt
            ctx.move_to(fx - bw / 2, y)
            ctx.curve_to(fx - bw / 2, y - h * 0.5, fx + kipp * 0.5, y - h * 0.8, fx + kipp, y - h)
            ctx.curve_to(fx + kipp * 0.5 + bw * 0.3, y - h * 0.8, fx + bw / 2, y - h * 0.5, fx + bw / 2, y)
            ctx.close_path()
            ctx.fill()


def _band_flaeche(ctx, mitte, normalen, links, rechts):
    """Füllfläche zwischen zwei seitlichen Abständen einer Mittellinie.
    links/rechts: Listen mit Abstand je Punkt (in Normalenrichtung)."""
    a = [(x + nx * o, y + ny * o) for (x, y), (nx, ny), o in zip(mitte, normalen, links)]
    b = [(x + nx * o, y + ny * o) for (x, y), (nx, ny), o in zip(mitte, normalen, rechts)]
    ctx.move_to(*a[0])
    for p in a[1:]:
        ctx.line_to(*p)
    for p in reversed(b):
        ctx.line_to(*p)
    ctx.close_path()


def _normalen(pts, nach_unten=True):
    n = len(pts)
    out = []
    for j in range(n):
        a = pts[max(0, j - 1)]
        b = pts[min(n - 1, j + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        out.append((-dy / d, dx / d))
    if nach_unten and sum(ny for _nx, ny in out) < 0:
        out = [(-nx, -ny) for nx, ny in out]
    return out


def _furche(ctx, pts, halb, farbe, alpha):
    """Rindenfurche als Fläche mit wechselnder Breite."""
    if len(pts) < 2:
        return
    nor = _normalen(pts, False)
    _band_flaeche(ctx, pts, nor, [h for h in halb], [-h for h in halb])
    ctx.set_source_rgba(*farbe, alpha)
    ctx.fill()


FURCHE = (0.11, 0.08, 0.05)
LICHT = (0.93, 0.88, 0.76)
MOOS = (0.40, 0.47, 0.20)


def _rinde(ctx, plan, stil, foto=False):
    """Stammrinde nach dem Vorbild alter Eichen: tiefe, gewundene Furchen,
    Borkenplatten, Wülste, um die sich die Maserung legt, Licht- und
    Schattenflecken unter dem Laub."""
    rnd = random.Random(stil.zufall + 1)
    kn = max(0.0, float(getattr(stil, "knorrig", 1.0)))
    mi = getattr(plan, "stamm_mitte", lambda y: 0.0)
    y_a, y_e = plan.y_boden + 14, plan.y_spitze
    hoehe = max(1.0, y_a - y_e)
    wm = plan.w_unten * 0.75

    def punkt(u, t):
        y = y_a - t * hoehe
        return mi(y) + u * plan.stammbreite(y), y

    ctx.save()
    _holzform(ctx, "p", plan.stamm_poly, 0)
    ctx.clip()

    # 1. Farbwolken: grau, braun, ocker – wie gemalt (nur ohne Rindenfoto)
    if foto:
        # Foto etwas wärmer und dunkler tönen, wie alte Eichenborke
        ctx.set_source_rgba(0.30, 0.20, 0.09, 0.20)
        ctx.paint()
    for _ in range(0 if foto else int(wm * hoehe / 9000) + 6):
        u, t = rnd.uniform(-0.6, 0.6), rnd.uniform(-0.05, 1.0)
        x, y = punkt(u, t)
        r = rnd.uniform(25, 90)
        f = rnd.choice(((0.42, 0.36, 0.30), (0.60, 0.52, 0.40), (0.45, 0.31, 0.18),
                        (0.70, 0.64, 0.54), (0.35, 0.27, 0.19)))
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, *f, rnd.uniform(0.18, 0.35))
        g.add_color_stop_rgba(1, *f, 0)
        ctx.set_source(g)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()

    # 2. Wülste und Astlöcher: Hindernisse, um die die Fasern laufen
    wuelste = []
    for _ in range(int(kn * (1 + hoehe / 420))):
        t = rnd.uniform(0.04, 0.85)
        x, y = punkt(rnd.uniform(-0.30, 0.30), t)
        rx = plan.stammbreite(y) * rnd.uniform(0.10, 0.20) * (0.7 + 0.3 * kn)
        wuelste.append((x, y, rx, rx * rnd.uniform(1.1, 1.8)))
    hindernisse = wuelste + [(x, y, rx * 1.8, ry * 1.6)
                             for x, y, rx, ry in getattr(plan, "astloecher", [])]

    def umlenken(x, y):
        for bx, by, rx, ry in hindernisse:
            ex, ey = (x - bx) / (rx * 1.35), (y - by) / (ry * 1.35)
            d = ex * ex + ey * ey
            if d < 1.0:
                # weich zur Seite: ein harter Seitenwechsel in der Mitte des
                # Wulstes ließ Furchen als Querstriche über den Stamm springen
                s = math.tanh((x - bx) / (rx * 0.35))
                x += s * (1.0 - d) ** 0.8 * rx * 0.9
        return x

    # Wülste: Wölbung mit Licht oben links, Schatten unten rechts
    for x, y, rx, ry in wuelste:
        if foto:
            _weich(ctx, x + rx * 0.25, y + ry * 0.3, rx * 1.2, ry / rx, 0.3,
                   (0.08, 0.05, 0.02), 0.45)
            _weich(ctx, x - rx * 0.3, y - ry * 0.3, rx * 0.8, ry / rx, 0.3,
                   LICHT, 0.22)
            continue
        ctx.save()
        ctx.translate(x + rx * 0.18, y + ry * 0.2)
        ctx.scale(rx * 1.15, ry * 1.1)
        ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(0.12, 0.08, 0.05, 0.22)
        ctx.fill()
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(rx, ry)
        g = cairo.RadialGradient(-0.35, -0.4, 0.05, 0, 0, 1.0)
        g.add_color_stop_rgb(0.0, 0.74, 0.67, 0.55)
        g.add_color_stop_rgb(0.55, 0.52, 0.43, 0.32)
        g.add_color_stop_rgb(1.0, 0.30, 0.23, 0.16)
        ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source(g)
        ctx.fill()
        # Jahresringe der Maserung um den Wulst
        for j in range(rnd.randint(1, 3)):
            f = 0.55 + 0.25 * j
            a0 = rnd.uniform(0, 6.3)
            ctx.save()
            ctx.translate(x, y)
            ctx.scale(rx * f, ry * f)
            ctx.arc(0, 0, 1.0, a0, a0 + rnd.uniform(2.0, 4.5))
            ctx.restore()
            ctx.set_source_rgba(*FURCHE, 0.45)
            ctx.set_line_width(rnd.uniform(1.0, 2.2))
            ctx.stroke()

    # 3. Längsfurchen: gewunden, mal tief, mal flach, laufen auseinander
    #    und wieder zusammen; rechts daneben die beleuchtete Plattenkante
    drall = 0.16 * kn * rnd.choice((-1, 1))
    # auch über dem Rindenfoto: erst die Furchen machen die Borke zur Eiche
    for _ in range(int((wm * hoehe / 380) * (0.75 if foto else 1.0)) + 10):
        u = rnd.uniform(-0.58, 0.58)
        t = rnd.uniform(-0.04, 1.0)
        # Eichenborke: lange, tiefe Längsfurchen zwischen kräftigen Rippen
        laenge = rnd.uniform(35, 170) * (1.4 if t < 0.15 else 1.0)
        schritte = max(4, int(laenge / 7))
        tiefe = rnd.uniform(1.0, 3.6) * (1.0 + 0.8 * max(0.0, 0.3 - t))
        eigen = rnd.gauss(0, 0.004)
        pts, halb = [], []
        for s in range(schritte + 1):
            q = s / schritte
            tt = t + q * laenge / hoehe
            uu = u + drall * tt + eigen * s + 0.02 * math.sin(tt * 34 + u * 9)
            u += rnd.gauss(0, 0.0035)
            x, y = punkt(uu, tt)
            pts.append((umlenken(x, y), y))
            halb.append(tiefe * (math.sin(math.pi * q) ** 0.6) * rnd.uniform(0.75, 1.2) + 0.15)
        _furche(ctx, pts, halb, FURCHE, rnd.uniform(0.45, 0.85))
        # Lichtkante der Borkenplatte
        if rnd.random() < 0.75:
            ctx.move_to(pts[0][0] + halb[0] + 1.2, pts[0][1])
            for (x, y), h in zip(pts[1:], halb[1:]):
                ctx.line_to(x + h + 1.4, y)
            ctx.set_source_rgba(*LICHT, rnd.uniform(0.15, 0.35))
            ctx.set_line_width(rnd.uniform(0.8, 1.8))
            ctx.stroke()

    # 4. Querrisse: zerteilen die Rippen in Borkenplatten
    for _ in range(int(wm * hoehe / 650)):
        u, t = rnd.uniform(-0.5, 0.5), rnd.uniform(0.0, 1.0)
        x, y = punkt(u, t)
        x = umlenken(x, y)
        lg = rnd.uniform(5, 16)
        ne = rnd.uniform(-0.35, 0.35)
        ctx.move_to(x - lg / 2, y - ne * lg / 2)
        ctx.curve_to(x - lg / 6, y + rnd.uniform(-2, 2), x + lg / 6,
                     y + rnd.uniform(-2, 2), x + lg / 2, y + ne * lg / 2)
        ctx.set_source_rgba(*FURCHE, rnd.uniform(0.35, 0.7))
        ctx.set_line_width(rnd.uniform(0.9, 2.0))
        ctx.stroke()

    # 5. Astlöcher mit aufgewulstetem Rand
    for i, (x, y, rx, ry) in enumerate(getattr(plan, "astloecher", [])):
        if i % 2 == 0:
            _ueberwallung(ctx, x, y, rx * 1.5, ry * 1.1, rnd)
            continue
        form = _lochform(random.Random(int(x * 7 + y * 13)))
        # aufgewulsteter, heller Rand
        ctx.save()
        ctx.translate(x, y)
        g = cairo.RadialGradient(-rx * 0.4, -ry * 0.45, 0.5, 0, 0, max(rx, ry) * 1.9)
        g.add_color_stop_rgba(0.0, 0.80, 0.73, 0.60, 0.9)
        g.add_color_stop_rgba(0.6, 0.50, 0.41, 0.30, 0.9)
        g.add_color_stop_rgba(1.0, 0.30, 0.22, 0.15, 0.0)
        _lochpfad(ctx, form, rx * 1.75, ry * 1.5, 0.6)
        ctx.set_source(g)
        ctx.fill()
        # dunkle Höhlung, zerklüftet
        _lochpfad(ctx, form, rx, ry, 1.0)
        ctx.set_source_rgb(0.14, 0.09, 0.05)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.06, 0.04, 0.02, 0.8)
        ctx.set_line_width(1.0)
        ctx.stroke()
        # tiefster Teil, etwas nach unten versetzt
        ctx.translate(rx * 0.12, ry * 0.15)
        _lochpfad(ctx, form, rx * 0.62, ry * 0.66, 1.2)
        ctx.set_source_rgb(0.05, 0.03, 0.02)
        ctx.fill()
        ctx.restore()

    # 6. Moos am Fuß und in Furchen
    for _ in range(int(wm / 6)):
        t = abs(rnd.gauss(0, 0.12))
        x, y = punkt(rnd.uniform(-0.55, 0.3), t)
        _klecks(ctx, x, y, rnd.uniform(3, 11), rnd)
        ctx.set_source_rgba(*MOOS, rnd.uniform(0.12, 0.3))
        ctx.fill()

    seite = rnd.choice((-1, 1))
    for _ in range(int(hoehe / 14)):
        t = rnd.uniform(0.0, 0.7) ** 1.3
        u = seite * rnd.uniform(0.30, 0.50)
        x, y = punkt(u, t)
        _weich(ctx, x, y, rnd.uniform(6, 18), rnd.uniform(1.5, 3.0), math.pi / 2,
               MOOS, rnd.uniform(0.10, 0.22) * (1 - t))

    # 7. Runde Form: Schatten an den Rändern, rechts kräftiger
    for seite, breite, alpha in ((-1, 0.16, 0.30), (1, 0.30, 0.50)):
        pts = [punkt(seite * 0.5, s / 60) for s in range(61)]
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.set_source_rgba(0.10, 0.07, 0.04, alpha * 0.5)
        ctx.set_line_width(wm * breite * 1.6)
        ctx.stroke_preserve()
        ctx.set_source_rgba(0.10, 0.07, 0.04, alpha * 0.6)
        ctx.set_line_width(wm * breite * 0.7)
        ctx.stroke()

    # 8. Sonnenflecken und Laubschatten
    for _ in range(int(wm * hoehe / 5000) + 5):
        u = rnd.uniform(-0.48, 0.4)
        t = rnd.uniform(0.0, 1.0)
        x, y = punkt(u, t)
        r = rnd.uniform(5, 16)
        hell = u < 0.0 and rnd.random() < 0.6
        f = LICHT if hell else (0.12, 0.10, 0.06)
        for k in range(rnd.randint(2, 5)):
            _weich(ctx, x + rnd.uniform(-r, r) * 1.4, y + rnd.uniform(-r, r),
                   r * rnd.uniform(0.4, 1.0), rnd.uniform(0.5, 1.0),
                   rnd.uniform(-0.6, 0.6), f,
                   rnd.uniform(0.15, 0.32) if hell else rnd.uniform(0.15, 0.3))
    # unter der Krone liegt der Stamm im Schatten
    g = cairo.LinearGradient(0, y_e, 0, y_e + hoehe * 0.35)
    g.add_color_stop_rgba(0, 0.10, 0.08, 0.05, 0.45)
    g.add_color_stop_rgba(1, 0.10, 0.08, 0.05, 0.0)
    ctx.set_source(g)
    ctx.paint()
    ctx.restore()


def _ueberwallung(ctx, x, y, rx, ry, rnd):
    """Abgesägter Ast, den die Rinde mit einem unregelmäßigen Wulst überwachsen hat."""
    form = _lochform(random.Random(int(x * 11 + y * 5)))
    # Wulst
    ctx.save()
    ctx.translate(x, y)
    g = cairo.RadialGradient(-rx * 0.35, -ry * 0.4, 0.5, 0, 0, max(rx, ry) * 1.2)
    g.add_color_stop_rgb(0.0, 0.74, 0.70, 0.60)
    g.add_color_stop_rgb(0.7, 0.52, 0.47, 0.38)
    g.add_color_stop_rgb(1.0, 0.27, 0.23, 0.18)
    _lochpfad(ctx, form, rx, ry, 0.55)
    ctx.set_source(g)
    ctx.fill()
    # Schnittfläche, etwas versenkt und zerfasert
    ctx.translate(rx * 0.06, ry * 0.05)
    _lochpfad(ctx, form, rx * 0.62, ry * 0.62, 0.8)
    ctx.set_source_rgb(0.22, 0.18, 0.13)
    ctx.set_line_width(2.2)
    ctx.stroke_preserve()
    ctx.set_source_rgb(0.47, 0.43, 0.35)
    ctx.fill()
    # Jahresringe im alten Holz
    for f in (0.42, 0.25):
        _lochpfad(ctx, form, rx * f, ry * f, 0.5)
        ctx.set_source_rgba(0.25, 0.20, 0.14, 0.45)
        ctx.set_line_width(0.9)
        ctx.stroke()
    ctx.restore()
    for _ in range(3):
        w = rnd.uniform(0, 6.3)
        ctx.move_to(x, y)
        ctx.line_to(x + math.cos(w) * rx * 0.55, y + math.sin(w) * ry * 0.55)
        ctx.set_source_rgba(0.18, 0.14, 0.10, 0.5)
        ctx.set_line_width(0.8)
        ctx.stroke()


def _rinde_aeste(ctx, plan, stil=None, foto=False, teile=None):
    """Äste und Wurzeln: runde Schattierung, Längsfurchen, Lichtflecken."""
    rnd = random.Random((getattr(stil, "zufall", 0) or 0) + 5)
    if teile is None:
        teile = plan.aeste
    for a in teile:
        pts = a["punkte"]
        br = _breiten(a)
        if br[0] < 4 or len(pts) < 3:
            continue
        nor = _normalen(pts)          # zeigt zur Schattenseite (unten)
        hw = [b / 2 for b in br]
        if foto:
            _holzform(ctx, "a", a, 0.0)
            ctx.set_source_rgba(0.24, 0.16, 0.07, 0.42)
            ctx.fill()
        # Schattenseite
        _band_flaeche(ctx, pts, nor, [h * 0.05 for h in hw], [h * 1.0 for h in hw])
        ctx.set_source_rgba(0.12, 0.08, 0.05, 0.22)
        ctx.fill()
        _band_flaeche(ctx, pts, nor, [h * 0.45 for h in hw], [h * 1.0 for h in hw])
        ctx.set_source_rgba(0.12, 0.08, 0.05, 0.25)
        ctx.fill()
        # Lichtseite
        licht = 0.45 if foto else 1.0
        _band_flaeche(ctx, pts, nor, [-h * 0.25 for h in hw], [-h * 0.80 for h in hw])
        ctx.set_source_rgba(*LICHT, 0.22 * licht)
        ctx.fill()
        _band_flaeche(ctx, pts, nor, [-h * 0.42 for h in hw], [-h * 0.68 for h in hw])
        ctx.set_source_rgba(*LICHT, 0.18 * licht)
        ctx.fill()
        n = len(pts)
        # Längsfurchen (das Rindenfoto bringt eigene mit)
        # Längsfurchen der Eichenborke, auch über dem Rindenfoto
        # kurze, oft unterbrochene Furchen, gegeneinander versetzt (nicht
        # auf einer Linie) – die Anzahl richtet sich nach der Astlänge
        lauf = [0.0]
        for j in range(1, n):
            lauf.append(lauf[-1] + math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1]))
        gesamt = lauf[-1] or 1.0
        anzahl = int(gesamt / 26.0 * min(1.6, br[0] / 14.0)) if (br[0] >= 7 or not foto) else 0
        for _ in range(anzahl):
            off = rnd.uniform(-0.75, 0.75)
            s_a = rnd.uniform(0, gesamt)
            s_e = s_a + rnd.uniform(14, 48) * (0.6 + 0.4 * min(5.0, br[0] / 20.0))
            j0 = next((j for j in range(n) if lauf[j] >= s_a), n - 1)
            j1 = next((j for j in range(n) if lauf[j] >= s_e), n - 1)
            if j1 - j0 < 2:
                continue
            ph = rnd.uniform(0, 6.3)
            mp, halb = [], []
            for j in range(j0, j1 + 1):
                q = (j - j0) / (j1 - j0)
                o = (off + 0.12 * math.sin(q * 7 + ph)) * hw[j]
                mp.append((pts[j][0] + nor[j][0] * o, pts[j][1] + nor[j][1] * o))
                halb.append((0.4 + 0.07 * min(30.0, br[j])) * math.sin(math.pi * q) ** 0.6 + 0.1)
            _furche(ctx, mp, halb, FURCHE, rnd.uniform(0.4, 0.75))
        # Sonnenflecken auf der Oberseite
        for _ in range(int(n / 6)):
            j = rnd.randrange(n)
            if br[j] < 6:
                continue
            o = -rnd.uniform(0.1, 0.6) * hw[j]
            _weich(ctx, pts[j][0] + nor[j][0] * o, pts[j][1] + nor[j][1] * o,
                   hw[j] * rnd.uniform(0.3, 0.6), rnd.uniform(0.5, 0.9),
                   rnd.uniform(-0.5, 0.5), LICHT, rnd.uniform(0.2, 0.4))


def _blatt(ctx, x, y, l, winkel, farbe):
    # zwei verschiedene Hälften: echte Blätter sind nie ganz symmetrisch
    h = int(abs(x) * 7 + abs(y) * 13)
    rechts, m_r = _BLATT_FORMEN[h % 6]
    links, m_l = _BLATT_FORMEN[(h // 6 + 1) % 6]
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(winkel)
    ctx.scale(l, l)
    # Stiel
    ctx.move_to(0, 0.10)
    ctx.line_to(0, 0)
    ctx.set_source_rgba(0.45, 0.48, 0.20, 0.9)
    ctx.set_line_width(0.035)
    ctx.stroke()
    ctx.move_to(0, 0)
    for px, py in rechts:
        ctx.line_to(px, py)
    for px, py in reversed(links):
        ctx.line_to(-px, py)
    ctx.close_path()
    ctx.set_source_rgb(*farbe)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.10, 0.16, 0.04, 0.7)
    ctx.set_line_width(0.035)
    ctx.stroke()
    # linke Hälfte etwas dunkler, zur Mitte hin heller
    ctx.move_to(0, 0)
    for px, py in links:
        ctx.line_to(-px, py)
    ctx.close_path()
    ctx.set_source_rgba(0, 0, 0, 0.13)
    ctx.fill()
    # Mittelrippe und Seitenadern zu den Lappen
    ctx.set_source_rgba(0.82, 0.86, 0.55, 0.6)
    ctx.set_line_width(0.028)
    ctx.move_to(0, 0.02)
    ctx.curve_to(0.02, -0.35, -0.02, -0.65, 0, -0.96)
    for mitten, sx in ((m_r, 1), (m_l, -1)):
        for t in mitten[:-1]:
            t0 = max(0.0, t - 0.10)
            ctx.move_to(0, -t0)
            ctx.line_to(sx * 0.26, -t - 0.06)
    ctx.stroke()
    ctx.restore()


def _eichel(ctx, x, y, w, stiel=2.5, groesse=1.0):
    """Eichel; (x, y) ist der Ansatz des Stiels, w die Hängerichtung
    (0 = senkrecht nach unten)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(w)
    # Stiel vom Ansatzpunkt zum Hütchen
    ctx.move_to(0, 0)
    ctx.curve_to(0.8, stiel * 0.4, -0.6, stiel * 0.7, 0, stiel + 1)
    ctx.set_source_rgb(*RINDE_DUNKEL)
    ctx.set_line_width(1.1)
    ctx.stroke()
    ctx.translate(0, stiel + 5.0 * groesse)
    ctx.scale(groesse, groesse)
    # Frucht
    ctx.save()
    ctx.scale(4.6, 6.8)
    ctx.arc(0, 0.35, 1, 0, 2 * math.pi)
    ctx.restore()
    g = cairo.LinearGradient(-4, 0, 4, 0)
    g.add_color_stop_rgb(0, 0.70, 0.62, 0.30)
    g.add_color_stop_rgb(1, 0.45, 0.38, 0.16)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgb(*RINDE_DUNKEL)
    ctx.set_line_width(0.6)
    ctx.stroke()
    # Hütchen
    ctx.save()
    ctx.scale(5.4, 3.6)
    ctx.arc(0, -0.15, 1, math.pi, 2 * math.pi)
    ctx.restore()
    ctx.close_path()
    ctx.set_source_rgb(0.42, 0.30, 0.15)
    ctx.fill_preserve()
    ctx.set_source_rgb(*RINDE_DUNKEL)
    ctx.stroke()
    ctx.set_source_rgba(0.2, 0.12, 0.05, 0.6)
    for px in (-3, -1, 1, 3):
        ctx.arc(px, -1.8, 0.5, 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()


# --- Schrift ---------------------------------------------------------------

class _Text:
    """Text mit Pango (schön, Umbruch) oder einfachem cairo-Text."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.pctx = None
        if PangoCairo is not None:
            try:
                self.pctx = PangoCairo.create_context(ctx)
                fo = cairo.FontOptions()
                fo.set_hint_metrics(cairo.HINT_METRICS_OFF)
                fo.set_hint_style(cairo.HINT_STYLE_NONE)
                PangoCairo.context_set_font_options(self.pctx, fo)
            except Exception:
                self.pctx = None

    def layout(self, zeilen, breite):
        """zeilen: Liste (text, familie, stil, größe). Liefert ein Objekt
        mit .w, .h und .zeige(x, y) (x = Mitte, y = oben)."""
        if self.pctx is not None:
            return _PLayout(self, zeilen, breite)
        return _CLayout(self, zeilen, breite)


def _esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


_SCHRIFT_PFADE = {}


class _PLayout:
    def __init__(self, t, zeilen, breite):
        self.t = t
        self.lays = []
        self.groessen = []
        self.w = 0.0
        self.h = 0.0
        self.schluessel = []
        for text, fam, stil, gr in zeilen:
            self.groessen.append(gr)
            self.schluessel.append((text, fam, stil, round(gr, 3), breite))
            lay = Pango.Layout.new(t.pctx)
            fd = Pango.FontDescription.from_string("%s %s" % (fam, stil))
            fd.set_absolute_size(gr * Pango.SCALE)
            lay.set_font_description(fd)
            lay.set_alignment(Pango.Alignment.CENTER)
            if breite:
                lay.set_width(int(breite * Pango.SCALE))
                lay.set_wrap(Pango.WrapMode.WORD_CHAR)
            lay.set_text(text, -1)
            _ink, log = lay.get_extents()
            w = log.width / Pango.SCALE
            h = log.height / Pango.SCALE
            self.lays.append((lay, w, h, breite))
            self.w = max(self.w, w)
            self.h += h

    def zeige(self, x, y):
        ctx = self.t.ctx
        # Schrift nur neu vermessen, wenn sich der Maßstab geändert hat
        m = ctx.get_matrix()
        schluessel = round(math.hypot(m.xx, m.yx), 4)
        # winzige Schrift (kleiner als etwa 3 Bildpunkte) ist ohnehin nicht
        # lesbar: dann nur angedeutete Zeilen – das spart viel Zeit
        if self.lays and min(self.groessen) * schluessel < 3.0:
            for lay, w, h, breite in self.lays:
                b = w * 0.78
                ctx.rectangle(x - b / 2, y + h * 0.32, b, h * 0.36)
                y += h
            src = ctx.get_source()
            if isinstance(src, cairo.SolidPattern):
                r_, g_, b_, a_ = src.get_rgba()
                ctx.set_source_rgba(r_, g_, b_, a_ * 0.45)
                ctx.fill()
                ctx.set_source(src)
            else:
                ctx.fill()
            return
        # Schrift als Umriss: einmal erzeugt, danach in jeder Zoomstufe nur
        # noch gefüllt (das Rastern der Zeichen war der größte Zeitfresser)
        for (lay, w, h, breite), sl in zip(self.lays, self.schluessel):
            pfad = _SCHRIFT_PFADE.get(sl)
            if pfad is None:
                hilf = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1))
                hilf.move_to(0, 0)
                PangoCairo.layout_path(hilf, lay)
                pfad = hilf.copy_path()
                if len(_SCHRIFT_PFADE) > 6000:
                    _SCHRIFT_PFADE.clear()
                _SCHRIFT_PFADE[sl] = pfad
            ctx.save()
            ctx.translate(x - (breite / 2 if breite else w / 2), y)
            ctx.new_path()
            ctx.append_path(pfad)
            ctx.restore()
            ctx.fill()
            y += h


class _CLayout:
    def __init__(self, t, zeilen, breite):
        self.t = t
        self.items = []
        self.w = self.h = 0.0
        ctx = t.ctx
        for text, fam, stil, gr in zeilen:
            slant = cairo.FONT_SLANT_ITALIC if "Italic" in stil else cairo.FONT_SLANT_NORMAL
            weight = cairo.FONT_WEIGHT_BOLD if "Bold" in stil else cairo.FONT_WEIGHT_NORMAL
            ctx.select_font_face(fam, slant, weight)
            ctx.set_font_size(gr)
            ext = ctx.text_extents(text)
            self.items.append((text, fam, slant, weight, gr, ext.x_advance))
            self.w = max(self.w, ext.x_advance)
            self.h += gr * 1.25

    def zeige(self, x, y):
        ctx = self.t.ctx
        for text, fam, slant, weight, gr, w in self.items:
            ctx.select_font_face(fam, slant, weight)
            ctx.set_font_size(gr)
            ctx.move_to(x - w / 2, y + gr)
            ctx.show_text(text)
            y += gr * 1.25


# --- Schilde ---------------------------------------------------------------

ROLLE = 11.0   # Durchmesser der Pergamentrollen


def _schildpfad(ctx, x, y, w, h, form):
    if form == "pergament":
        # Blatt zwischen den beiden Rollen, Seiten ausgefranst wie altes
        # Pergament (gleiches Blatt ergibt immer denselben Rand)
        r = ROLLE / 2
        rnd = random.Random(int(x * 31 + y * 17))
        ctx.move_to(x + 3, y + r)
        ctx.line_to(x + w - 3, y + r)
        n = 16
        for j in range(1, n):
            t = j / n
            ctx.line_to(x + w - 3 + 2.2 * math.sin(t * 5.5) + rnd.uniform(-1.6, 1.0),
                        y + r + (h - 2 * r) * t)
        ctx.line_to(x + w - 2, y + h - r)
        ctx.line_to(x + 2, y + h - r)
        for j in range(n - 1, 0, -1):
            t = j / n
            ctx.line_to(x + 3 + 2.2 * math.sin(t * 4.7 + 1) + rnd.uniform(-1.0, 1.6),
                        y + r + (h - 2 * r) * t)
        ctx.close_path()
        return
    if form == "karte":
        r = 5.0
        ctx.new_sub_path()
        ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        ctx.close_path()
        return
    eichenbaum_wappen.pfad(ctx, x, y, w, h,
                           "tafel" if form == "schild" else eichenbaum_wappen.zerlegen(form)[2])


def _schild_zeilen(m, art, heirat, stil):
    """Namens- und Datenzeilen eines Schildes."""
    zeilen_name = []
    vn = m.vorname or "?"
    zeilen_name.append((vn, stil.schrift, "Bold Italic", 12.5))
    nn = m.nachname
    familie = (stil.familienname or "").strip().lower()
    if nn and (art == "partner" or nn.strip().lower() != familie):
        zeilen_name.append((nn, stil.schrift, "Italic", 10.5))
    daten = []
    if m.geburt:
        daten.append((m.geburt, stil.schrift, "", 9.0))
    ort = (getattr(m, "geburtsort", "") or "").strip()
    if ort and getattr(stil, "geburtsort", True):
        daten.append(((_("in %s", "place of birth") % ort if m.geburt else "* " + ort), stil.schrift, "Italic", 8.3))
    if m.tod:
        daten.append((m.tod, stil.schrift, "", 9.0))
    if heirat and art == "partner":
        daten.append((heirat.replace("⚭", "oo"), stil.schrift, "", 9.0))
    return zeilen_name, daten


_WORTBREITEN = {}


def _wortbreite(text, zeile):
    """Breite des längsten Wortes einer Zeile."""
    t, f, s, g = zeile
    wort = max(t.split() or [""], key=len)
    k = (wort, f, s, g)
    if k not in _WORTBREITEN:
        if len(_WORTBREITEN) > 5000:
            _WORTBREITEN.clear()
        _WORTBREITEN[k] = text.layout([(wort, f, s, g)], None).w
    return _WORTBREITEN[k]


def _passend(text, zeilen, breite, platz):
    # lange Namen kleiner schreiben statt mitten im Wort zu trennen
    zeilen = [(t, f, s, g * min(1.0, (breite - 1.0) / max(1.0, _wortbreite(text, (t, f, s, g)))))
              for t, f, s, g in zeilen]
    faktor = 1.0
    for _ in range(14):
        lay = text.layout([(t, f, s, g * faktor) for t, f, s, g in zeilen], breite)
        if lay.h <= platz:
            break
        faktor *= 0.9
    return lay


def in_schildmass(ctx, x, y, w, h, malen):
    """Ruft malen(x, y, w, h) im üblichen Schildmaß auf; größere und kleinere
    Schilder entstehen durch den Maßstab, samt Schrift und Linien."""
    f = h / SCHILD_H
    ctx.save()
    ctx.scale(f, f)
    malen(x / f, y / f, w / f, SCHILD_H)
    ctx.restore()


def _schild(ctx, text, x, y, w, h, m, art, heirat, stil):
    if abs(h - SCHILD_H) > 0.01:
        in_schildmass(ctx, x, y, w, h, lambda *q: _schild(ctx, text, *q, m, art, heirat, stil))
        return
    form = stil.form
    if form in ("schild", "ritter") or form.startswith("wappen"):
        eichenbaum_wappen.zeichne(ctx, text, x, y, w, h, m, art, heirat, stil)
        return
    if form == "rolle":
        _schriftrolle(ctx, x, y, w, h, art)
    else:
        # kein Schlagschatten hinter den Tafeln (Wunsch des Nutzers)
        for dx, dy, breite, alpha in ():
            ctx.save()
            ctx.translate(dx, dy)
            _schildpfad(ctx, x, y, w, h, form)
            ctx.set_source_rgba(0.12, 0.07, 0.02, alpha)
            if breite:
                ctx.set_line_width(breite)
                ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                ctx.stroke_preserve()
            ctx.fill()
            ctx.restore()
        _schildpfad(ctx, x, y, w, h, form)
        g = cairo.RadialGradient(x + w * 0.45, y + h * 0.42, 4,
                                 x + w / 2, y + h / 2, max(w, h) * 0.62)
        if art == "stamm":
            g.add_color_stop_rgb(0, 1.0, 0.96, 0.82)
            g.add_color_stop_rgb(0.7, 0.96, 0.88, 0.66)
            g.add_color_stop_rgb(1, 0.86, 0.72, 0.46)
        else:
            g.add_color_stop_rgb(0, 0.99, 0.96, 0.87)
            g.add_color_stop_rgb(0.7, 0.95, 0.89, 0.73)
            g.add_color_stop_rgb(1, 0.84, 0.73, 0.52)
        ctx.set_source(g)
        ctx.fill_preserve()
        _papier(ctx, x, y, w, h)
        if form == "pergament":
            _woelbung(ctx, x, y, w, h)
        _altern(ctx, x, y, w, h)
        if art == "stamm":
            ctx.set_source_rgba(0.58, 0.40, 0.10, 0.9)
            ctx.set_line_width(1.8)
        else:
            ctx.set_source_rgba(0.40, 0.26, 0.11, 0.75)
            ctx.set_line_width(0.9)
        ctx.stroke()
        if form == "pergament":
            _rollen(ctx, x, y, w, h, art)
        else:
            _schildpfad(ctx, x + 3.5, y + 4, w - 7, h - 8, form)
            ctx.set_source_rgba(0.45, 0.30, 0.12, 0.55)
            ctx.set_line_width(0.6)
            ctx.stroke()
    # Text
    zeilen_name, daten = _schild_zeilen(m, art, heirat, stil)
    innen = w - 12
    platz = h * {"schild": 0.80, "pergament": 0.80}.get(form, 0.88) - 10
    if form == "rolle":
        platz = h - 2 * _rollhoehe(h) - 8
    faktor = 1.0
    for _ in range(12):
        zl = [(t, f, s, g * faktor) for t, f, s, g in zeilen_name + daten]
        lay = text.layout(zl, innen)
        if lay.h <= platz:
            break
        faktor *= 0.9
    oben = y + (ROLLE + 5 if form == "pergament" else 9)
    if form == "rolle":
        oben = y + _rollhoehe(h) + 4
    oy = oben + max(0.0, (platz - lay.h) * (0.5 if form in ("pergament", "rolle") else 0.42))
    ctx.set_source_rgb(*TINTE)
    lay.zeige(x + w / 2, oy)


def _rollhoehe(h):
    return max(10.0, min(18.0, h * 0.15))


def _riss_rand(rnd, n, tiefe):
    """Ausgefranster, eingerissener Rand: viele kleine Zacken, ab und zu
    ein tieferer Riss."""
    werte = []
    for _ in range(n):
        v = rnd.uniform(0, tiefe * 0.45)
        if rnd.random() < 0.12:
            v = rnd.uniform(tiefe * 0.6, tiefe)
        werte.append(v)
    return werte


def _schriftrolle(ctx, x, y, w, h, art):
    """Alte Schriftrolle: flache Rollen oben und unten, Blatt mit
    eingerissenen, angesengten Rändern, Knickfalte und feinen Rissen."""
    rnd = random.Random(int(x * 13 + y * 7))
    rh = _rollhoehe(h)
    neig = rnd.uniform(-1.6, 1.6)            # Rollen leicht schräg
    yo, yu = y + rh * 0.75, y + h - rh * 0.75
    n = max(14, int((yu - yo) / 3))
    rl = _riss_rand(rnd, n + 1, 3.2)
    rr = _riss_rand(rnd, n + 1, 3.2)

    def blatt():
        ctx.move_to(x + 2.5 + rl[0], yo)
        ctx.line_to(x + w - 2.5 - rr[0], yo)
        for j in range(1, n + 1):
            ctx.line_to(x + w - 2.5 - rr[j], yo + (yu - yo) * j / n)
        for j in range(n, -1, -1):
            ctx.line_to(x + 2.5 + rl[j], yo + (yu - yo) * j / n)
        ctx.close_path()

    def rolle(y0, oben):
        """flach gedrückte Rolle mit eingerissenen, dunklen Enden"""
        d = neig if oben else -neig
        ctx.new_path()
        ctx.move_to(x + 1, y0 + 1.5 - d)
        ctx.line_to(x + w - 1, y0 + 1.5 + d)
        for k in range(5):     # rechtes Ende ausgefranst
            ctx.line_to(x + w + rnd.uniform(-1.5, 1.5), y0 + rh * (k + 0.5) / 5 + d)
        ctx.line_to(x + w - 1, y0 + rh - 1 + d)
        ctx.line_to(x + 1, y0 + rh - 1 - d)
        for k in range(4, -1, -1):
            ctx.line_to(x + rnd.uniform(-1.5, 1.5), y0 + rh * (k + 0.5) / 5 - d)
        ctx.close_path()

    # ohne Schlagschatten (Wunsch des Nutzers)
    for dx, dy, breite, alpha in ():
        ctx.save()
        ctx.translate(dx, dy)
        blatt()
        rolle(y, True)
        rolle(y + h - rh, False)
        ctx.set_source_rgba(0.12, 0.07, 0.02, alpha)
        if breite:
            ctx.set_line_width(breite)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke_preserve()
        ctx.fill()
        ctx.restore()
    # Blatt
    blatt()
    g = cairo.RadialGradient(x + w * 0.48, y + h * 0.45, 3,
                             x + w / 2, y + h / 2, max(w, h) * 0.6)
    hell = 1.0 if art == "stamm" else 0.97
    g.add_color_stop_rgb(0.0, 0.95 * hell, 0.86 * hell, 0.66 * hell)
    g.add_color_stop_rgb(0.6, 0.88, 0.75, 0.52)
    g.add_color_stop_rgb(1.0, 0.70, 0.52, 0.29)
    ctx.set_source(g)
    ctx.fill_preserve()
    _papier(ctx, x, y, w, h, 1.2)
    ctx.save()
    ctx.clip_preserve()
    # angesengter Rand: von außen nach innen dunkler werdend
    for breite, alpha in ((9.0, 0.10), (5.0, 0.16), (2.4, 0.30)):
        ctx.set_source_rgba(0.38, 0.20, 0.06, alpha)
        ctx.set_line_width(breite)
        ctx.stroke_preserve()
    ctx.new_path()
    # Knickfalte etwas unter der Mitte
    yf = y + h * rnd.uniform(0.50, 0.56)
    pts = [(x + w * t, yf + rnd.uniform(-0.8, 0.8)) for t in (0, 0.2, 0.45, 0.7, 1.0)]
    for farbe, off, lw in (((0.40, 0.25, 0.10, 0.07), 0.0, 0.6),
                           ((1.0, 0.95, 0.82, 0.10), 1.0, 0.5)):
        ctx.move_to(pts[0][0], pts[0][1] + off)
        for px, py in pts[1:]:
            ctx.line_to(px, py + off)
        ctx.set_source_rgba(*farbe)
        ctx.set_line_width(lw)
        ctx.stroke()
    gg = cairo.LinearGradient(0, yf - 6, 0, yf + 6)
    gg.add_color_stop_rgba(0, 0.45, 0.30, 0.12, 0.0)
    gg.add_color_stop_rgba(0.45, 0.45, 0.30, 0.12, 0.03)
    gg.add_color_stop_rgba(0.55, 1.0, 0.95, 0.80, 0.03)
    gg.add_color_stop_rgba(1, 1.0, 0.95, 0.80, 0.0)
    ctx.set_source(gg)
    ctx.rectangle(x, yf - 6, w, 12)
    ctx.fill()
    # feine Risse und Knitterspuren, meist senkrecht
    for _ in range(rnd.randint(4, 7)):
        cx_ = x + rnd.uniform(0.08, 0.92) * w
        cy_ = y + rh + rnd.uniform(0, h - 2 * rh)
        ctx.move_to(cx_, cy_)
        for _k in range(rnd.randint(3, 6)):
            cx_ += rnd.uniform(-2.0, 2.0)
            cy_ += rnd.uniform(3, 7)
            ctx.line_to(cx_, cy_)
        ctx.set_source_rgba(0.42, 0.27, 0.10, rnd.uniform(0.12, 0.25))
        ctx.set_line_width(0.5)
        ctx.stroke()
    ctx.restore()
    blatt()
    ctx.set_source_rgba(0.30, 0.16, 0.05, 0.75 if art == "stamm" else 0.6)
    ctx.set_line_width(0.7)
    ctx.stroke()
    # Rollen: Schatten aufs Blatt, dann die Rolle selbst
    for y0, oben in ((y, True), (y + h - rh, False)):
        ys = y0 + rh if oben else y0
        sg_ = cairo.LinearGradient(0, ys - (0 if oben else 6), 0, ys + (6 if oben else 0))
        a0, a1 = (0.30, 0.0) if oben else (0.0, 0.30)
        sg_.add_color_stop_rgba(0, 0.20, 0.10, 0.02, a0)
        sg_.add_color_stop_rgba(1, 0.20, 0.10, 0.02, a1)
        ctx.save()
        blatt()
        ctx.clip()
        ctx.set_source(sg_)
        ctx.rectangle(x - 2, ys - 6, w + 4, 12)
        ctx.fill()
        ctx.restore()
        rolle(y0, oben)
        rg = cairo.LinearGradient(0, y0, 0, y0 + rh)
        rg.add_color_stop_rgb(0.00, 0.70, 0.52, 0.30)
        rg.add_color_stop_rgb(0.30, 0.94, 0.84, 0.62)
        rg.add_color_stop_rgb(0.55, 0.86, 0.72, 0.48)
        rg.add_color_stop_rgb(1.00, 0.52, 0.34, 0.15)
        ctx.set_source(rg)
        ctx.fill_preserve()
        _papier(ctx, x, y0, w, rh, 1.0)
        ctx.save()
        ctx.clip_preserve()
        # dunkle, angesengte Enden
        for ex, richt in ((x, 1), (x + w, -1)):
            eg = cairo.LinearGradient(ex, 0, ex + richt * 12, 0)
            eg.add_color_stop_rgba(0, 0.28, 0.14, 0.04, 0.75)
            eg.add_color_stop_rgba(1, 0.28, 0.14, 0.04, 0.0)
            ctx.set_source(eg)
            ctx.rectangle(min(ex, ex + richt * 12), y0 - 2, 12, rh + 4)
            ctx.fill()
        ctx.restore()
        ctx.set_source_rgba(0.28, 0.15, 0.05, 0.8)
        ctx.set_line_width(0.8)
        ctx.stroke()
        # Kante der äußersten Lage
        kante = y0 + rh * (0.72 if oben else 0.28)
        ctx.move_to(x + 4, kante - neig * (1 if oben else -1) * 0.3)
        ctx.line_to(x + w - 4, kante + neig * (1 if oben else -1) * 0.3)
        ctx.set_source_rgba(0.35, 0.20, 0.06, 0.45)
        ctx.set_line_width(0.7)
        ctx.stroke()


def _altern(ctx, x, y, w, h):
    """Flecken und angedunkelter Rand; erwartet den Umriss als Pfad."""
    rnd = random.Random(int(x * 13 + y * 7))
    ctx.save()
    ctx.clip_preserve()
    ctx.set_source_rgba(0.55, 0.36, 0.12, 0.35)
    ctx.set_line_width(7)
    ctx.stroke_preserve()
    ctx.set_source_rgba(0.45, 0.28, 0.08, 0.25)
    ctx.set_line_width(2.5)
    ctx.stroke_preserve()
    # Wasser- und Stockflecken: unregelmäßig, mit etwas dunklerem Rand
    for _ in range(rnd.randint(0, 2)):
        fx, fy = x + rnd.uniform(0.15, 0.85) * w, y + rnd.uniform(0.15, 0.85) * h
        r = rnd.uniform(6, 15)
        for k in range(3):
            _weich(ctx, fx + rnd.uniform(-r, r) * 0.4, fy + rnd.uniform(-r, r) * 0.4,
                   r * rnd.uniform(0.5, 0.9), rnd.uniform(0.5, 1.0), rnd.uniform(0, 3.1),
                   (0.60, 0.42, 0.16), rnd.uniform(0.04, 0.09))
    # Ecken und Ränder abgegriffen
    for _ in range(rnd.randint(2, 4)):
        ex = x + rnd.choice((0.0, 1.0)) * w
        ey = y + rnd.uniform(0.1, 0.9) * h
        _weich(ctx, ex, ey, rnd.uniform(8, 18), rnd.uniform(0.6, 1.4), rnd.uniform(0, 3.1),
               (0.45, 0.30, 0.10), rnd.uniform(0.08, 0.16))
    ctx.restore()


def _papier(ctx, x, y, w, h, staerke=1.0):
    """Papier-/Pergamentstruktur (Fasern, Wolken, Stockflecken) auf die
    aktuelle Form multiplizieren. Erwartet den Umriss als Pfad."""
    pap = _bild("papier.png")
    if pap is None:
        return
    rnd = random.Random(int(x * 11 + y * 3))
    ctx.save()
    ctx.clip_preserve()
    pat = cairo.SurfacePattern(pap)
    pat.set_extend(cairo.EXTEND_REPEAT)
    s = 2.8
    pat.set_matrix(cairo.Matrix(s, 0, 0, s, rnd.uniform(0, 512), rnd.uniform(0, 512)))
    ctx.set_source(pat)
    if hasattr(cairo, "OPERATOR_MULTIPLY"):
        ctx.set_operator(cairo.OPERATOR_MULTIPLY)
        ctx.paint_with_alpha(min(1.0, staerke))
    else:
        ctx.paint_with_alpha(0.45 * staerke)
    ctx.restore()


def _woelbung(ctx, x, y, w, h):
    """Das Blatt biegt sich zu den Rollen hin: dort dunkler, dazu eine
    weiche Falte. Erwartet den Umriss als Pfad."""
    r = ROLLE
    rnd = random.Random(int(x * 5 + y * 19))
    ctx.save()
    ctx.clip_preserve()
    g = cairo.LinearGradient(0, y + r * 0.5, 0, y + h - r * 0.5)
    g.add_color_stop_rgba(0.00, 0.30, 0.18, 0.05, 0.34)
    g.add_color_stop_rgba(0.13, 0.30, 0.18, 0.05, 0.0)
    g.add_color_stop_rgba(0.45, 1.00, 0.98, 0.90, 0.10)
    g.add_color_stop_rgba(0.84, 0.30, 0.18, 0.05, 0.0)
    g.add_color_stop_rgba(1.00, 0.30, 0.18, 0.05, 0.38)
    ctx.set_source(g)
    ctx.paint()
    # seitlich leicht gewellt: Licht und Schatten quer
    g = cairo.LinearGradient(x, 0, x + w, 0)
    p = rnd.uniform(0.3, 0.7)
    g.add_color_stop_rgba(0.0, 0.25, 0.15, 0.04, 0.12)
    g.add_color_stop_rgba(max(0.05, p - 0.18), 1, 1, 1, 0.0)
    g.add_color_stop_rgba(p, 1.0, 0.98, 0.92, 0.14)
    g.add_color_stop_rgba(min(0.95, p + 0.08), 0.25, 0.15, 0.04, 0.07)
    g.add_color_stop_rgba(1.0, 0.25, 0.15, 0.04, 0.16)
    ctx.set_source(g)
    ctx.paint()
    ctx.restore()


def _ringe(ctx, x, y, r):
    ctx.set_line_width(r * 0.32)
    ctx.set_source_rgb(0.55, 0.38, 0.08)
    for dx in (-r * 0.45, r * 0.45):
        ctx.new_sub_path()
        ctx.arc(x + dx, y, r, 0, 2 * math.pi)
    ctx.stroke()


def _rollen(ctx, x, y, w, h, art):
    """Oben und unten eingerollte Enden des Pergaments."""
    d = ROLLE
    rand = (0.62, 0.42, 0.10) if art == "stamm" else (0.36, 0.22, 0.10)
    for ry, gross in ((y, 1.0), (y + h - d * 1.15, 1.15)):
        hh = d * gross
        x0, x1 = x - 2, x + w + 2
        r = hh / 2
        oben = ry == y
        # Schatten der Rolle auf dem Blatt
        sy = ry + hh if oben else ry
        g = cairo.LinearGradient(0, sy, 0, sy + (7 if oben else -5))
        g.add_color_stop_rgba(0, 0.20, 0.12, 0.03, 0.30)
        g.add_color_stop_rgba(1, 0.20, 0.12, 0.03, 0.0)
        ctx.set_source(g)
        ctx.rectangle(x + 2, min(sy, sy + (7 if oben else -5)), w - 4, 7)
        ctx.fill()
        g = cairo.LinearGradient(0, ry, 0, ry + hh)
        g.add_color_stop_rgb(0.00, 0.46, 0.34, 0.17)
        g.add_color_stop_rgb(0.16, 0.76, 0.63, 0.41)
        g.add_color_stop_rgb(0.36, 0.99, 0.95, 0.82)
        g.add_color_stop_rgb(0.48, 0.95, 0.88, 0.70)
        g.add_color_stop_rgb(0.78, 0.74, 0.60, 0.37)
        g.add_color_stop_rgb(1.00, 0.40, 0.28, 0.12)
        ctx.new_sub_path()
        ctx.arc(x1 - r * 0.6, ry + r, r, -math.pi / 2, math.pi / 2)
        ctx.arc(x0 + r * 0.6, ry + r, r, math.pi / 2, 1.5 * math.pi)
        ctx.close_path()
        ctx.set_source(g)
        ctx.fill_preserve()
        _papier(ctx, x0, ry, x1 - x0, hh, 0.8)
        ctx.set_source_rgba(*rand, 0.8)
        ctx.set_line_width(0.9)
        ctx.stroke()
        # Kante der äußersten Papierlage
        ctx.move_to(x0 + r * 0.6, ry + hh * (0.82 if oben else 0.2))
        ctx.curve_to(x0 + (x1 - x0) * 0.35, ry + hh * (0.88 if oben else 0.12),
                     x0 + (x1 - x0) * 0.7, ry + hh * (0.80 if oben else 0.22),
                     x1 - r * 0.6, ry + hh * (0.85 if oben else 0.16))
        ctx.set_source_rgba(0.35, 0.22, 0.08, 0.45)
        ctx.set_line_width(0.6)
        ctx.stroke()
        # Spiralen an den Stirnseiten
        for ex in (x0 + r * 0.6, x1 - r * 0.6):
            ctx.save()
            ctx.translate(ex, ry + r)
            ctx.scale(0.55, 1.0)
            ctx.arc(0, 0, r * 0.95, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgb(0.90, 0.81, 0.60)
            ctx.fill_preserve()
            ctx.set_source_rgb(*rand)
            ctx.set_line_width(0.8)
            ctx.stroke()
            ctx.move_to(ex, ry + r)
            for j in range(1, 30):
                a = j * 0.45
                rr = r * 0.85 * j / 30
                ctx.line_to(ex + math.cos(a) * rr * 0.55, ry + r + math.sin(a) * rr)
            ctx.set_line_width(0.5)
            ctx.stroke()


def _band(ctx, text, x, y, t, stil):
    f = max(0.4, min(3.0, float(getattr(stil, "band_groesse", 1.0) or 1.0)))
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(f, f)
    ctx.translate(-x, -y)
    _band_zeichnen(ctx, text, x, y, t, stil)
    ctx.restore()


def _band_zeichnen(ctx, text, x, y, t, stil):
    t = t.replace("⚭", "").strip()
    lay = text.layout([(t, stil.schrift, "Italic", 9.5)], None)
    w = lay.w + 34
    h = 15.0
    # Band gleichmäßig nach unten gebogen: Mitte oben, beide Enden gleich tief
    bogen = 5.0

    def ab(u):                      # u = -1 (links) … 1 (rechts)
        return bogen * u * u

    steig = math.atan2(2 * bogen, w / 2)
    # Enden, der Biegung folgend gedreht
    for sg in (-1, 1):
        ex = x + sg * (w / 2)
        ctx.save()
        ctx.translate(ex, y + ab(1))
        ctx.rotate(sg * steig)
        ctx.move_to(-sg * 4, -h / 2 + 4)
        ctx.line_to(sg * 10, -h / 2 + 4)
        ctx.line_to(sg * 5, 2)
        ctx.line_to(sg * 10, h / 2 + 4)
        ctx.line_to(-sg * 4, h / 2 + 4)
        ctx.close_path()
        ctx.restore()
        ctx.set_source_rgb(0.84, 0.74, 0.52)
        ctx.fill_preserve()
        ctx.set_source_rgb(0.36, 0.22, 0.10)
        ctx.set_line_width(0.8)
        ctx.stroke()
    us = [k / 20.0 * 2 - 1 for k in range(21)]
    ctx.move_to(x - w / 2, y - h / 2 + ab(-1))
    for u in us[1:]:
        ctx.line_to(x + u * w / 2, y - h / 2 + ab(u))
    for u in reversed(us):
        ctx.line_to(x + u * w / 2, y + h / 2 + ab(u))
    ctx.close_path()
    ctx.set_source_rgb(0.97, 0.92, 0.78)
    ctx.fill_preserve()
    ctx.set_source_rgb(0.36, 0.22, 0.10)
    ctx.set_line_width(0.9)
    ctx.stroke()
    # Ringe und Schrift folgen der Biegung des Bandes
    def steig(u):
        return math.atan(2 * bogen * u / (w / 2))

    ur = (-lay.w / 2 - 3) / (w / 2)
    ctx.save()
    ctx.translate(x - lay.w / 2 - 3, y + ab(ur))
    ctx.rotate(steig(ur))
    _ringe(ctx, 0, 0, 3.4)
    ctx.restore()
    zeichen = [(ch, text.layout([(ch, stil.schrift, "Italic", 9.5)], None)) for ch in t]
    gesamt = sum(lz.w for _ch, lz in zeichen)
    xs = x + 6 - gesamt / 2
    ctx.set_source_rgb(*TINTE)
    for ch, lz in zeichen:
        mx = xs + lz.w / 2
        u = (mx - x) / (w / 2)
        ctx.save()
        ctx.translate(mx, y + ab(u))
        ctx.rotate(steig(u))
        lz.zeige(0, -lay.h / 2)
        ctx.restore()
        xs += lz.w


# --- Banner ----------------------------------------------------------------

def _banner(ctx, text, plan, stil):
    """Das gemalte Spruchband, siehe eichenbaum_banner."""
    eichenbaum_banner.zeichne(ctx, text, plan.banner, stil, plan.banner_schrift)


def _bogentext(ctx, text, s, fam, art, gross, cx, maxhalb, kurve, dy, hw, farbe=(0.30, 0.12, 0.05)):
    if not s:
        return
    for _ in range(10):
        zeichen = []
        gesamt = 0.0
        for ch in s:
            lay = text.layout([(ch, fam, art, gross)], None)
            zeichen.append((ch, lay))
            gesamt += lay.w
        if gesamt <= maxhalb * 2:
            break
        gross *= 0.9
    def steigung(px):
        u, eps = (px - cx) / hw, 0.01
        return (kurve(u + eps) - kurve(u - eps)) / (2 * eps * hw)

    def schritt(px, w):
        # auf der Schräge rücken die Buchstaben waagrecht enger zusammen
        return w / math.hypot(1.0, steigung(px + w / 2))
    x = cx - gesamt / 2
    for _ in range(3):                       # Text genau in die Mitte setzen
        ende = x
        for _ch, lay in zeichen:
            ende += schritt(ende, lay.w)
        x += cx - (x + ende) / 2
    ctx.set_source_rgb(*farbe)
    for ch, lay in zeichen:
        b = schritt(x, lay.w)
        mx = x + b / 2
        y = kurve((mx - cx) / hw) + dy
        stg = steigung(mx)
        ctx.save()
        ctx.translate(mx, y)
        ctx.rotate(math.atan(stg))
        lay.zeige(0, -lay.h / 2)
        ctx.restore()
        x += b


# ---------------------------------------------------------------------------
# Ausgabe in Dateien
# ---------------------------------------------------------------------------

class Abbruch(Exception):
    """Speichern wurde vom Benutzer abgebrochen."""


def _svg_bilder_einmal(pfad):
    """Cairo schreibt dieselbe Bildvorlage (gleiche Kennung) für jeden Ast neu
    in die Datei, das waren über 100 MB. Einmal genügt."""
    with open(pfad, "rb") as f:
        daten = f.read()
    gesehen = {}

    def ersetze(m):
        kennung, bild = m.group(1), m.group(0)
        if gesehen.get(kennung) == bild:
            return b""
        gesehen.setdefault(kennung, bild)   # das erste bleibt, abweichende auch
        return bild
    neu = re.sub(rb'<image id="([^"]+)"[^>]*/>', ersetze, daten)
    if len(neu) < len(daten):
        with open(pfad, "wb") as f:
            f.write(neu)


def speichern(plan, stil, pfad, art=None, png_faktor=2.0, dpi=200.0, fortschritt=None):
    """Speichert als PNG, PDF oder SVG (nach Dateiendung).

    fortschritt(fertig, gesamt) wird nach jedem Teilstück aufgerufen; gibt
    es False zurück, bricht das Speichern mit Abbruch ab."""
    art = (art or pfad.rsplit(".", 1)[-1]).lower()
    x0, y0, x1, y1 = plan.bbox
    w, h = x1 - x0, y1 - y0
    if art == "pdf":
        _pdf_kacheln(plan, stil, pfad, dpi=dpi, fortschritt=fortschritt)
        return
    if art == "svg" and (getattr(stil, "art", "eiche") != "eiche" or _angleichen(stil)):
        # umgefärbte und gemalte Arten wären als Vektorgrafik mehrere
        # hundert MB groß; darum wie in der PDF als Bildkacheln
        _pdf_kacheln(plan, stil, pfad, dpi=dpi, fortschritt=fortschritt, flaeche=cairo.SVGSurface)
        return
    if art == "svg":
        surf = cairo.SVGSurface(pfad, w, h)
        ctx = cairo.Context(surf)
        ctx.translate(-x0, -y0)
        if fortschritt is not None and fortschritt(0, 1) is False:
            raise Abbruch()
        zeichne(ctx, plan, stil)
        surf.finish()
        _svg_bilder_einmal(pfad)
        if fortschritt is not None:
            fortschritt(1, 1)
        return
    # PNG: höchstens etwa 30000 Pixel Kantenlänge, in Kacheln gezeichnet,
    # damit der Fortschritt angezeigt und abgebrochen werden kann
    faktor = min(png_faktor, 30000.0 / max(w, h))
    W, H = int(w * faktor) + 1, int(h * faktor) + 1
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    kachel = 2500
    teile = [(tx, ty) for ty in range(0, H, kachel) for tx in range(0, W, kachel)]
    for i, (tx, ty) in enumerate(teile):
        if fortschritt is not None and fortschritt(i, len(teile)) is False:
            raise Abbruch()
        ctx.save()
        ctx.rectangle(tx, ty, min(kachel, W - tx), min(kachel, H - ty))
        ctx.clip()
        ctx.scale(faktor, faktor)
        ctx.translate(-x0, -y0)
        zeichne(ctx, plan, stil)
        ctx.restore()
    if fortschritt is not None:
        fortschritt(len(teile), len(teile))
    surf.write_to_png(pfad)
    surf.finish()



def _jpeg(bild):
    """JPEG-Daten eines Cairo-Bildes (RGB24) oder None."""
    try:
        import gi
        gi.require_version("Gdk", "3.0")
        from gi.repository import Gdk
        pb = Gdk.pixbuf_get_from_surface(bild, 0, 0, bild.get_width(), bild.get_height())
        ok, daten = pb.save_to_bufferv("jpeg", ["quality"], ["92"])
        return bytes(daten) if ok else None
    except Exception:
        return None


def _pdf_kacheln(plan, stil, pfad, dpi=200.0, max_pixel=160e6, kachel=2500, fortschritt=None,
                 flaeche=cairo.PDFSurface):
    """PDF (oder SVG) als hoch aufgelöstes Bild in Kacheln.

    Als reine Vektorgrafik enthielte die PDF zehntausende weiche Masken
    (Blätter, Schatten, Überblendungen); viele PDF-Programme zeigen dann nur
    eine weiße Seite. Darum wird der Baum in Druckauflösung gerastert."""
    x0, y0, x1, y1 = plan.bbox
    w, h = x1 - x0, y1 - y0
    f = dpi / 72.0
    if w * h * f * f > max_pixel:
        f = math.sqrt(max_pixel / (w * h))
    W, H = int(math.ceil(w * f)), int(math.ceil(h * f))
    pdf = flaeche(pfad, w, h)
    pc = cairo.Context(pdf)
    weiss = getattr(stil, "hintergrund", "pergament") != "keiner"
    teile = [(tx, ty) for ty in range(0, H, kachel) for tx in range(0, W, kachel)]
    # Bildteile und ihre JPEG-Daten festhalten, bis die PDF geschrieben ist:
    # Cairo liest sie erst beim Abschluss; vorher freigegeben -> Absturz
    festhalten = []
    for i, (tx, ty) in enumerate(teile):
        if fortschritt is not None and fortschritt(i, len(teile)) is False:
            pdf.finish()
            raise Abbruch()
        kw = min(kachel, W - tx) + (2 if tx + kachel < W else 0)
        kh = min(kachel, H - ty) + (2 if ty + kachel < H else 0)
        bild = cairo.ImageSurface(cairo.FORMAT_RGB24 if weiss else cairo.FORMAT_ARGB32, kw, kh)
        c = cairo.Context(bild)
        if weiss:
            c.set_source_rgb(1, 1, 1)
            c.paint()
        c.translate(-tx, -ty)
        c.scale(f, f)
        c.translate(-x0, -y0)
        zeichne(c, plan, stil)
        bild.flush()
        if weiss:
            daten = _jpeg(bild)
            if daten:
                bild.set_mime_data(cairo.MIME_TYPE_JPEG, daten)
                festhalten.append(daten)
        festhalten.append(bild)
        pc.save()
        pc.translate(tx / f, ty / f)
        pc.scale(1 / f, 1 / f)
        pc.set_source_surface(bild, 0, 0)
        pc.get_source().set_filter(cairo.FILTER_GOOD)
        pc.rectangle(0, 0, kw, kh)
        pc.fill()
        pc.restore()
        del c
    pc.show_page()
    pdf.finish()
    del pc
    festhalten.clear()
    if fortschritt is not None:
        fortschritt(len(teile), len(teile))


# ---------------------------------------------------------------------------
# Neigung, gespaltener Stamm, Fotos im Bilderrahmen
# ---------------------------------------------------------------------------

def _wurzeln_anlegen(plan):
    """Der Anfang jeder Wurzel bleibt innerhalb des Stammes und wird erst
    nach außen hin so breit wie die Wurzel – sonst steht am Stammfuß ein
    blasser Schatten über den Stamm hinaus."""
    h = len(plan.stamm_poly) // 2
    halbe = (plan.stamm_poly[:h], plan.stamm_poly[h:])
    for a in plan.wurzeln + getattr(plan, "wurzeln_vorn", []):
        k = a.get("innen", 0)
        if k < 2:
            continue
        br = list(_breiten(a))
        for j in range(min(k, len(br))):
            x, y = a["punkte"][j]
            kanten = [min(seite, key=lambda p: abs(p[1] - y))[0] for seite in halbe]
            platz = min(x - min(kanten), max(kanten) - x)
            br[j] = min(br[j], 2 * max(3.0, platz + br[j] * 0.5 * (j / k) ** 5))
        if a.get("an", -1) < 0:
            _wurzel_ansatz(plan, a, br, halbe)
        a["breiten"] = br


def _wurzel_ansatz(plan, a, br, halbe):
    """Neben dem Stamm steht die Wurzel oben nur wenig vor und wird nach unten
    breiter – sonst sitzt sie dort wie ein Höcker mit einer Stufe."""
    pts, fuss = a["punkte"], plan.stammbreite(plan.y_boden)
    links = pts[-1][0] < pts[0][0]
    grenze = []
    for j, (x, y) in enumerate(pts):
        h = plan.y_boden - y
        if h < 0.02 * fuss:
            break
        kanten = [min(seite, key=lambda p: abs(p[1] - y))[0] for seite in halbe]
        vor = min(kanten) - x if links else x - max(kanten)     # Mitte so weit neben dem Stamm
        (xa, ya), (xb, yb) = pts[max(0, j - 1)], pts[min(len(pts) - 1, j + 1)]
        lang = math.hypot(xb - xa, yb - ya) or 1.0
        nx, ny = abs(yb - ya) / lang, abs(xb - xa) / lang       # zur Oberkante hin
        r = br[j] / 2
        while r > 3 and vor + r * nx > 0.6 * fuss * math.exp(-(h + r * ny) / (0.08 * fuss)):
            r *= 0.96
        grenze.append(2 * max(r, vor + 5.0, 3.0) if vor + br[j] / 2 * nx > 0 else br[j])
    for _ in range(8):
        grenze = [min(g, (grenze[max(0, j - 1)] + 2 * g + grenze[min(len(grenze) - 1, j + 1)]) / 4)
                  for j, g in enumerate(grenze)]
    for j, g in enumerate(grenze):
        br[j] = min(br[j], g)
    # danach höchstens so schnell breiter, wie die Wurzel weiterläuft
    for j in range(max(1, len(grenze)), len(br)):
        br[j] = min(br[j], br[j - 1] + 0.6 * math.dist(pts[j], pts[j - 1]))


def _neigen(plan, stil):
    """Neigt den Baum: Der Fuß bleibt stehen, nach oben wird alles seitlich
    verschoben. „baum“: der ganze Baum steht schräg. „stamm“: nur der untere
    Stamm bis zur ersten Astreihe steht schräg; darüber richtet er sich in
    einem weichen Bogen wieder auf, der Rest des Baumes steht senkrecht."""
    grad = float(getattr(stil, "neigung", 0.0) or 0.0)
    kiefer = getattr(stil, "art", "") == "kiefer"
    if abs(grad) < 0.05 and not kiefer:
        return
    t = math.tan(math.radians(grad))
    yb_ = plan.y_boden
    nur_stamm = getattr(stil, "neigen", "baum") == "stamm"
    # Höhe der ersten Astreihe: wo der unterste Hauptast den Stamm verlässt
    ansaetze = [a["punkte"][0][1] for a in plan.aeste
                if a.get("haupt") and not a.get("wurzel") and a["punkte"]]
    y_ast1 = max(ansaetze) if ansaetze else plan.y_spitze
    L = max(40.0, yb_ - y_ast1)          # gerade schräg bis zur ersten Astreihe
    B = max(60.0, min(220.0, L * 0.6))   # darüber weich wieder aufrichten

    def s(y):
        h = max(0.0, yb_ - y)
        return neigung(h) + (bogen * (1 - math.exp(-h / 260.0)) * math.sin(h / 215.0 + 0.35) if kiefer else 0.0)

    # Kiefern stehen in weichen Bögen, ihre Äste sind knickig
    bogen = 22.0 + 34.0 * getattr(plan, "alter", 0.5)

    def zacke(q):
        q = q % 1.0
        return 4 * abs(q - 0.5) - 1

    def knick(x, y):
        nah = min(1.0, max(0.0, abs(x) - 40.0) / 60.0)
        return nah * (8.0 * zacke(x / 172.0 + y / 830.0) + 3.5 * zacke(x / 61.0 + y / 410.0))

    def neigung(h):
        if not nur_stamm:
            return t * h
        if h <= L:
            return t * h
        u = min(h - L, B)
        return t * (L + u - u * u / (2 * B))

    def pkt(liste):
        return [(x + s(y), y) for x, y in liste]

    plan.verschiebung = s
    plan.stamm_poly = pkt(plan.stamm_poly)
    for a in plan.aeste + plan.wurzeln + getattr(plan, "wurzeln_vorn", []):
        if kiefer and not a.get("wurzel") and a in plan.aeste:
            a["punkte"] = [(x, y + knick(x, y)) for x, y in a["punkte"]]
        a["punkte"] = pkt(a["punkte"])
    plan.blaetter = [(x + s(y), y) + tuple(rest) for x, y, *rest in plan.blaetter]
    plan.eicheln = [(x + s(y), y) + tuple(rest) for x, y, *rest in plan.eicheln]
    plan.schilde = [(x + s(y + h / 2), y, w, h) + tuple(rest)
                    for x, y, w, h, *rest in plan.schilde]
    plan.baender = [(x + s(y), y, txt) for x, y, txt in plan.baender]
    if getattr(plan, "astloecher", None):
        plan.astloecher = [(x + s(y), y) + tuple(rest) for x, y, *rest in plan.astloecher]
    if plan.spalt:
        plan.spalt["links"] = pkt(plan.spalt["links"])
        plan.spalt["rechts"] = pkt(plan.spalt["rechts"])
    alt = getattr(plan, "stamm_mitte", lambda y: 0.0)
    plan.stamm_mitte = lambda y: alt(y) + s(y)


def _stamm_licht(ctx, plan):
    """Licht von links auf dem Stamm, Streifen für Streifen entlang der
    Stammmitte – so stimmt es auch bei geneigtem Stamm."""
    mi = getattr(plan, "stamm_mitte", lambda y: 0.0)
    ctx.save()
    _holzform(ctx, "p", plan.stamm_poly, 0)
    ctx.clip()
    ys = [y for _x, y in plan.stamm_poly]
    y = min(ys) - 4
    schritt = 5.0
    while y < max(ys) + 4:
        yy = min(max(y, plan.y_spitze), plan.y_boden + 40)
        c = mi(yy)
        w = plan.stammbreite(min(yy, plan.y_boden)) / 2 + 30
        g = cairo.LinearGradient(c - w, 0, c + w, 0)
        g.add_color_stop_rgb(0.0, 0.33, 0.29, 0.23)
        g.add_color_stop_rgb(0.30, 0.64, 0.60, 0.52)
        g.add_color_stop_rgb(0.55, 0.52, 0.47, 0.39)
        g.add_color_stop_rgb(1.0, 0.28, 0.24, 0.19)
        ctx.set_source(g)
        ctx.rectangle(c - w - 400, y, 2 * w + 800, schritt + 0.6)
        ctx.fill()
        y += schritt
    ctx.restore()


def _spalt_planen(plan, stil, rnd):
    """Der untere Stamm ist der Länge nach aufgerissen: ein Spalt zwischen
    Boden und den untersten Ästen, unten am weitesten offen."""
    st = max(0.0, min(1.0, float(getattr(stil, "spalt", 0.0) or 0.0)))
    if st <= 0.0:
        plan.spalt = None
        return
    mi = getattr(plan, "stamm_mitte", lambda y: 0.0)
    # wo die untersten Äste sichtbar aus dem Stamm treten
    austritte = []
    for a in plan.aeste:
        if a.get("zweig"):
            continue
        for x, y in a["punkte"]:
            if y < plan.y_boden and abs(x - mi(y)) > plan.stammbreite(y) / 2:
                austritte.append(y)
                break
    unterster_ast = max(austritte) if austritte else plan.y_spitze
    y_unten = plan.y_boden + 6
    y_grenze = max(unterster_ast + 8, plan.y_spitze)
    L = (y_unten - y_grenze) * (0.35 + 0.65 * st ** 0.6)
    if L < 40:
        plan.spalt = None
        return
    y_oben = y_unten - L
    seite = rnd.choice((-1, 1))
    links, rechts = [], []
    y = y_unten
    wackel = 0.0
    while y >= y_oben - 1:
        u = min(1.0, max(0.0, (y_unten - y) / L))   # 0 unten … 1 oben
        profil = (1 - u) ** 0.9 * (0.65 + 0.35 * min(1.0, u * 5))
        hw = plan.stammbreite(min(y, plan.y_boden)) * (0.006 + 0.115 * st ** 1.4) * profil + 0.6
        wackel += rnd.uniform(-2.0, 2.0)
        wackel *= 0.85
        c = (mi(min(y, plan.y_boden)) + seite * plan.stammbreite(min(y, plan.y_boden)) * 0.24
             + wackel)
        links.append((c - hw - rnd.uniform(0, 2.5), y))
        rechts.append((c + hw + rnd.uniform(0, 2.5), y))
        y -= 5.0
    plan.spalt = {"links": links, "rechts": rechts, "y_top": y_oben, "y_bot": y_unten,
                  "offen": None}


def _jung(ctx, plan):
    """Junge Eichen haben glatte, hellgraue Rinde: je jünger, desto mehr wird
    die grobe Borke übermalt."""
    jung = 1.0 - getattr(plan, "alter", 1.0)
    if jung <= 0.02:
        return
    ctx.save()
    _holzform(ctx, "p", plan.stamm_poly, 0)
    ctx.clip()
    ctx.set_source_rgba(0.58, 0.56, 0.50, 0.55 * jung)
    ctx.paint()
    ctx.restore()
    for a in plan.aeste:
        if a.get("zweig"):
            continue
        _holzform(ctx, "a", a, 0.0)
        ctx.set_source_rgba(0.58, 0.56, 0.50, 0.45 * jung)
        ctx.fill()


def _spalt(ctx, plan, stil):
    sp = plan.spalt
    if not sp:
        return
    links, rechts = sp["links"], sp["rechts"]

    def umriss():
        ctx.move_to(*links[0])
        for pt in links[1:]:
            ctx.line_to(*pt)
        for pt in reversed(rechts):
            ctx.line_to(*pt)
        ctx.close_path()

    ctx.save()
    _holzform(ctx, "p", plan.stamm_poly, 0)
    ctx.clip()
    # freiliegendes, helles Holz an den Rändern
    umriss()
    ctx.set_source_rgba(0.62, 0.50, 0.33, 0.9)
    ctx.set_line_width(9)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()
    umriss()
    ctx.set_source_rgba(0.80, 0.68, 0.48, 0.8)
    ctx.set_line_width(4)
    ctx.stroke()
    # Holzfasern am Rand
    rnd = random.Random(int(sp["y_bot"]))
    for kante, sg in ((links, -1), (rechts, 1)):
        for x, y in kante[::2]:
            l = rnd.uniform(4, 12)
            ctx.move_to(x + sg * rnd.uniform(0, 3), y)
            ctx.line_to(x + sg * rnd.uniform(1, 4), y - l)
        ctx.set_source_rgba(0.42, 0.30, 0.16, 0.6)
        ctx.set_line_width(0.8)
        ctx.stroke()
    # die Tiefe des Spalts
    umriss()
    g = cairo.LinearGradient(0, sp["y_top"], 0, sp["y_bot"])
    g.add_color_stop_rgb(0.0, 0.14, 0.10, 0.06)
    g.add_color_stop_rgb(1.0, 0.04, 0.03, 0.02)
    ctx.set_source(g)
    ctx.fill()
    # oben offen: man sieht hindurch
    durchblick = getattr(stil, "durchblick", None)
    if sp.get("offen") and (durchblick or stil.hintergrund != "keiner"):
        ctx.save()
        umriss()
        ctx.clip()
        if getattr(stil, "umgebung", None):  # Loch: darunter liegt das Bild in seinen Farben
            ctx.set_source_rgb(0, 0, 0)
            ctx.set_operator(cairo.OPERATOR_DEST_OUT)
        else:
            ctx.push_group()
            if durchblick:
                durchblick(ctx)
            else:
                _hintergrund(ctx, plan, stil)
            ctx.pop_group_to_source()
        m = cairo.LinearGradient(0, sp["y_top"], 0, sp["offen"])
        m.add_color_stop_rgba(0.0, 0, 0, 0, 1.0)
        m.add_color_stop_rgba(0.7, 0, 0, 0, 0.6)
        m.add_color_stop_rgba(1.0, 0, 0, 0, 0.0)
        ctx.mask(m)
        ctx.restore()
    # Schattenkante innen
    for kante in (links, rechts):
        ctx.move_to(*kante[0])
        for pt in kante[1:]:
            ctx.line_to(*pt)
        ctx.set_source_rgba(0.08, 0.05, 0.02, 0.8)
        ctx.set_line_width(1.4)
        ctx.stroke()
    ctx.restore()


_FOTO_SPEICHER = {}


def _foto_laden(pfad):
    """Foto als cairo-Fläche (zwischengespeichert, höchstens 1000 Punkte)."""
    try:
        stempel = os.path.getmtime(pfad)
    except OSError:
        return None
    if (pfad, stempel) in _FOTO_SPEICHER:
        return _FOTO_SPEICHER[(pfad, stempel)]
    surf = None
    try:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        gi.require_version("Gdk", "3.0")
        from gi.repository import Gdk, GdkPixbuf
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(pfad, 1000, 1000, True)
        pb = pb.apply_embedded_orientation() or pb
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, pb.get_width(), pb.get_height())
        c = cairo.Context(surf)
        Gdk.cairo_set_source_pixbuf(c, pb, 0, 0)
        c.paint()
    except Exception:
        try:
            surf = cairo.ImageSurface.create_from_png(pfad)
        except Exception:
            surf = None
    _FOTO_SPEICHER[(pfad, stempel)] = surf
    return surf


FOTO_B = 320.0       # Breite des Bildes
FOTO_TITEL_H = 46.0  # Platz für den Titel unter dem Bild

_GOLD = ((0.00, (0.42, 0.29, 0.10)), (0.18, (0.78, 0.60, 0.28)), (0.38, (0.96, 0.84, 0.52)),
         (0.55, (0.70, 0.52, 0.22)), (0.78, (0.86, 0.70, 0.38)), (1.00, (0.40, 0.27, 0.09)))
_SILBER = ((0.00, (0.38, 0.39, 0.41)), (0.18, (0.76, 0.77, 0.79)), (0.38, (0.97, 0.97, 0.98)),
           (0.55, (0.60, 0.61, 0.63)), (0.78, (0.84, 0.85, 0.86)), (1.00, (0.33, 0.34, 0.36)))
_HOLZ = ((0.00, (0.20, 0.12, 0.05)), (0.20, (0.42, 0.27, 0.13)), (0.40, (0.56, 0.38, 0.20)),
         (0.60, (0.40, 0.25, 0.12)), (0.80, (0.49, 0.32, 0.16)), (1.00, (0.19, 0.11, 0.05)))
_DUNKEL = ((0.00, (0.07, 0.06, 0.05)), (0.45, (0.24, 0.22, 0.20)), (1.00, (0.05, 0.04, 0.03)))

# Rahmenart: (Leistenbreite, Passepartout, Farbverlauf, Ecken-Rosetten)
RAHMEN = {
    "gold": (30.0, 16.0, _GOLD, True),
    "holz": (28.0, 14.0, _HOLZ, False),
    "silber": (24.0, 16.0, _SILBER, True),
    "schwarz": (12.0, 24.0, _DUNKEL, False),
    "oval": (26.0, 18.0, _GOLD, False),
    "keiner": (0.0, 0.0, None, False),
}


def _rahmen_art(stil):
    art = getattr(stil, "foto_rahmen", "gold")
    return art if art in RAHMEN else "gold"


def _fotos_planen(plan, stil, x0, x1, y0, y_boden):
    """Fotos 1, 2, 3 … neben dem Baum; mit der Maus verschobene Fotos behalten
    ihre Verschiebung. stil.foto_info[pfad] = {"dx", "dy", "titel", "seite"
    (links/rechts), "frei"}. Freie Fotos hat der Nutzer selbst ins Bild
    gesetzt: für sie wird das Blatt nicht breiter, und sie rücken nichts weg."""
    plan.fotos = []
    plan.foto_feld = (x0, x1, y0, y_boden)
    art = _rahmen_art(stil)
    r, passe = RAHMEN[art][:2]
    info = getattr(stil, "foto_info", None) or {}
    stapel = {"links": [], "rechts": []}
    frei = []
    for nr, p in enumerate(getattr(stil, "fotos", None) or [], 1):
        b = _foto_laden(p)
        if b is None:
            continue
        e = info.get(p) or {}
        seite = e.get("seite")
        if seite not in stapel:
            seite = "links" if len(stapel["links"]) <= len(stapel["rechts"]) else "rechts"
        ih = max(220.0, min(440.0, FOTO_B * b.get_height() / max(1, b.get_width())))
        # jedes Foto darf eine eigene Rahmenart haben
        eigen = e.get("rahmen")
        ri, pi = RAHMEN[eigen][:2] if eigen in RAHMEN else (r, passe)
        foto = (nr, p, ih + 2 * (ri + pi), FOTO_B + 2 * (ri + pi), e)
        if e.get("frei"):
            frei.append((seite, [foto]))
        else:
            stapel[seite].append(foto)
    fw = FOTO_B + 2 * (r + passe)
    luecke = 40.0 + FOTO_TITEL_H
    links, rechts = x0, x1
    for seite, liste in list(stapel.items()) + frei:
        if not liste:
            continue
        gesamt = sum(g[2] for g in liste) + luecke * (len(liste) - 1)
        y = max(y0 + 60, (y0 + y_boden) / 2 - gesamt / 2)
        fx = links - 30 - fw if seite == "links" else rechts + 30
        if liste is stapel[seite]:
            if seite == "links":
                x0 = fx - 80
            else:
                x1 = fx + fw + 80
        for nr, p, fh, wi, e in liste:
            bx = fx + (fw - wi) / 2
            plan.fotos.append({"x": bx + float(e.get("dx", 0)), "y": y + float(e.get("dy", 0)),
                               "w": wi, "h": fh, "pfad": p, "titel": e.get("titel", ""),
                               "rahmen": e.get("rahmen"), "blende": e.get("blende"),
                               "bx": bx, "by": y, "nummer": nr})
            y += fh + luecke
    plan.fotos.sort(key=lambda f: f["nummer"])
    return x0, x1


def fotos_plaetze(plan, stil, fotos, info):
    """Wo die Fotos mit dieser Liste stünden: {pfad: Foto}, in den
    Koordinaten des jetzigen Plans. Ändert nichts am Plan."""
    p, st = copy.copy(plan), copy.copy(stil)
    st.fotos, st.foto_info = fotos, info
    _fotos_planen(p, st, *plan.foto_feld)
    for f in p.fotos:
        for a, q in (("x", 0), ("bx", 0), ("y", 1), ("by", 1)):
            f[a] -= plan.blatt_q[q]
    return {f["pfad"]: f for f in p.fotos}


def treffer_banner(plan, x, y, eng=False):
    """Liegt die Stelle auf dem Banner der Überschrift (samt Enden)?
    eng: nur auf dem Band selbst."""
    if not plan.banner:
        return False
    cx, cy, breite, hb = plan.banner
    if hb > 0.6 * breite:                       # Zierschild
        return abs(x - cx) <= breite * 0.52 and abs(y - cy) <= hb * 0.52
    u = max(-1.0, min(1.0, (x - cx) / (breite / 2)))
    mitte = plan.banner_linie(u) if plan.banner_linie else cy
    if eng:
        return abs(x - cx) <= breite / 2 and abs(y - mitte) <= hb * 0.6
    return abs(x - cx) <= breite / 2 + hb and abs(y - mitte) <= hb * 1.2


def treffer_foto(plan, x, y):
    """Index des Fotos (samt Rahmen) an der Stelle, sonst None."""
    for i in range(len(getattr(plan, "fotos", [])) - 1, -1, -1):
        f = plan.fotos[i]
        if f["x"] <= x <= f["x"] + f["w"] and f["y"] <= y <= f["y"] + f["h"]:
            return i
    return None


def _fotos(ctx, plan, stil=None):
    if not getattr(plan, "fotos", None):
        return
    if getattr(stil, "art", "eiche") in ("schwarzweiss", "linien", "sepia"):
        eichenbaum_kunst.fotos_getoent(ctx, stil, lambda: _fotos_malen(ctx, plan, stil))
        return
    _fotos_malen(ctx, plan, stil)


def _fotos_malen(ctx, plan, stil=None):
    art = _rahmen_art(stil)
    blende = max(0.0, min(2.0, float(getattr(stil, "foto_blende", 0.5))))
    sx0, sy0, sx1, sy1 = ctx.clip_extents()
    text = None
    for f in plan.fotos:
        x, y, w, h = f["x"], f["y"], f["w"], f["h"]
        if x + w + 20 < sx0 or x - 20 > sx1 or y + h + FOTO_TITEL_H < sy0 or y - 20 > sy1:
            continue
        a_ = f.get("rahmen") if f.get("rahmen") in RAHMEN else art
        b_ = blende if f.get("blende") is None else max(0.0, min(2.0, float(f["blende"])))
        _bilderrahmen(ctx, x, y, w, h, _foto_laden(f["pfad"]), a_, b_)
        if f.get("titel"):
            if text is None:
                text = _Text(ctx)
            schrift = getattr(stil, "schrift", "Palatino Linotype")
            lay = text.layout([(f["titel"], schrift, "Italic", 19.0)], w + 40)
            ctx.set_source_rgba(1, 0.98, 0.92, 0.55)
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                lay.zeige(x + w / 2 + ox, y + h + 10 + oy)
            ctx.set_source_rgb(0.25, 0.15, 0.06)
            lay.zeige(x + w / 2, y + h + 10)


_MASKEN = {}


def _weiche_maske(blende, oval, seiten=1.0):
    """Kleine Alpha-Fläche: innen deckend, nur am Rand weich auslaufend.

    seiten = Breite / Höhe des Fotos; der weiche Streifen ist dadurch
    ringsum gleich breit. Auch bei stärkster Überblendung bleibt die Mitte
    voll deckend (Wunsch des Nutzers)."""
    seiten = round(max(0.2, min(5.0, seiten)), 1)
    key = (round(blende, 2), oval, seiten)
    if key in _MASKEN:
        return _MASKEN[key]
    n = 128
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8, n)
    daten = bytearray(stride * n)
    # Maße in Anteilen der kürzeren Seite
    bx, by = max(1.0, seiten), max(1.0, 1.0 / seiten)
    breite = 0.01 + 0.11 * blende            # höchstens knapp ein Viertel
    leer = 0.012 * blende                    # ganz außen ist das Foto schon weg
    rund = 0.13 * blende                     # Ecken runden sich mit

    def weich(d):
        t = max(0.0, min(1.0, (d - leer) / breite))
        return t * t * (3 - 2 * t)
    for j in range(n):
        v = abs((j + 0.5) / n - 0.5) * by
        for i in range(n):
            u = abs((i + 0.5) / n - 0.5) * bx
            if oval:
                d = (1.0 - math.hypot(2 * u / bx, 2 * v / by)) / 2
            else:                            # Abstand zum Rand mit runden Ecken
                a, b = u - bx / 2 + rund, v - by / 2 + rund
                d = rund - math.hypot(max(a, 0.0), max(b, 0.0)) - min(max(a, b), 0.0)
            daten[j * stride + i] = int(255 * weich(d))
    surf = cairo.ImageSurface.create_for_data(daten, cairo.FORMAT_A8, n, n, stride)
    _MASKEN[key] = (surf, daten, n)
    return _MASKEN[key]


def _foto_weich(ctx, bild, ax0, ay0, aw, ah, blende, oval):
    """Foto füllt die Fläche und läuft zu allen Seiten weich aus."""
    if bild is None or aw <= 1 or ah <= 1:
        return
    bw, bh = bild.get_width(), bild.get_height()
    f = max(aw / bw, ah / bh)
    ctx.save()
    ctx.rectangle(ax0, ay0, aw, ah)
    ctx.clip()
    ctx.push_group()
    ctx.translate(ax0 + aw / 2 - bw * f / 2, ay0 + ah / 2 - bh * f / 2)
    ctx.scale(f, f)
    ctx.set_source_surface(bild, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint()
    ctx.pop_group_to_source()
    maske, _daten, n = _weiche_maske(blende, oval, aw / max(1.0, ah))
    m = cairo.SurfacePattern(maske)
    m.set_filter(cairo.FILTER_BILINEAR)
    m.set_extend(cairo.EXTEND_PAD)
    m.set_matrix(cairo.Matrix(xx=n / aw, yy=n / ah, x0=-ax0 * n / aw, y0=-ay0 * n / ah))
    ctx.mask(m)
    ctx.restore()


def _verlauf(gx0, gy0, gx1, gy1, stopps, licht=1.0):
    g = cairo.LinearGradient(gx0, gy0, gx1, gy1)
    for t, (rr, gg, bb) in stopps:
        g.add_color_stop_rgb(t, min(1, rr * licht), min(1, gg * licht), min(1, bb * licht))
    return g


def _bilderrahmen(ctx, x, y, w, h, bild, art="gold", blende=0.5):
    """Foto im Rahmen der gewählten Art; `blende` 0 = scharfe Kanten,
    2 = Foto verblasst von der Mitte an zu allen Seiten (ins Passepartout bzw. ohne
    Rahmen in den Hintergrund)."""
    r, passe, stopps, rosetten = RAHMEN.get(art, RAHMEN["gold"])
    if art == "keiner":
        if blende < 0.15:
            for dx, dy, alpha in ((2, 3, 0.22), (4, 7, 0.10)):
                ctx.rectangle(x + dx, y + dy, w, h)
                ctx.set_source_rgba(0.10, 0.06, 0.02, alpha)
                ctx.fill()
        _foto_weich(ctx, bild, x, y, w, h, blende, False)
        return
    if art == "oval":
        _rahmen_oval(ctx, x, y, w, h, bild, r, passe, stopps, blende)
        return
    # Schlagschatten
    for dx, dy, breite, alpha in ((2, 3, 0, 0.20), (4, 7, 6, 0.10), (7, 11, 14, 0.05)):
        ctx.rectangle(x + dx, y + dy, w, h)
        ctx.set_source_rgba(0.10, 0.06, 0.02, alpha)
        if breite:
            ctx.set_line_width(breite)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke_preserve()
        ctx.fill()
    # vier Leisten mit Profil, Licht von oben links
    ix0, iy0, ix1, iy1 = x + r, y + r, x + w - r, y + h - r
    leisten = (((x, y), (x + w, y), (ix1, iy0), (ix0, iy0), (0, y, 0, iy0), 1.10),
               ((x, y), (ix0, iy0), (ix0, iy1), (x, y + h), (x, 0, ix0, 0), 1.00),
               ((x + w, y), (x + w, y + h), (ix1, iy1), (ix1, iy0), (x + w, 0, ix1, 0), 0.82),
               ((x, y + h), (ix0, iy1), (ix1, iy1), (x + w, y + h), (0, y + h, 0, iy1), 0.72))
    dunkel = stopps[0][1]
    hell = max(stopps, key=lambda s_: sum(s_[1]))[1]
    for a, b, c, d, (gx0, gy0, gx1, gy1), licht in leisten:
        ctx.move_to(*a)
        ctx.line_to(*b)
        ctx.line_to(*c)
        ctx.line_to(*d)
        ctx.close_path()
        ctx.set_source(_verlauf(gx0, gy0, gx1, gy1, stopps, licht))
        ctx.fill_preserve()
        ctx.set_source_rgba(*dunkel, 0.6)
        ctx.set_line_width(0.7)
        ctx.stroke()
    if art == "holz":
        # Maserung längs der Leisten
        rnd = random.Random(int(x * 3 + y * 7))
        ctx.set_line_width(0.6)
        for _ in range(26):
            o = rnd.uniform(2, r - 2)
            ctx.set_source_rgba(0.15, 0.08, 0.03, rnd.uniform(0.15, 0.35))
            ctx.move_to(x + o, y + o + rnd.uniform(0, h * 0.3))
            ctx.line_to(x + o + rnd.uniform(-1, 1), y + h - o - rnd.uniform(0, h * 0.3))
            ctx.move_to(x + w - o, y + o + rnd.uniform(0, h * 0.3))
            ctx.line_to(x + w - o + rnd.uniform(-1, 1), y + h - o - rnd.uniform(0, h * 0.3))
            ctx.move_to(x + o + rnd.uniform(0, w * 0.3), y + o)
            ctx.line_to(x + w - o - rnd.uniform(0, w * 0.3), y + o + rnd.uniform(-1, 1))
            ctx.move_to(x + o + rnd.uniform(0, w * 0.3), y + h - o)
            ctx.line_to(x + w - o - rnd.uniform(0, w * 0.3), y + h - o + rnd.uniform(-1, 1))
            ctx.stroke()
    _papier(ctx, x, y, w, h, 0.4)
    if art != "schwarz":
        for off, farbe in ((r * 0.30, (*dunkel, 0.55)), (r * 0.30 + 1.2, (*hell, 0.5)),
                           (r * 0.72, (*dunkel, 0.45))):
            ctx.rectangle(x + off, y + off, w - 2 * off, h - 2 * off)
            ctx.set_source_rgba(*farbe)
            ctx.set_line_width(0.8)
            ctx.stroke()
    if rosetten:
        for cx, cy in ((x + r / 2, y + r / 2), (x + w - r / 2, y + r / 2),
                       (x + r / 2, y + h - r / 2), (x + w - r / 2, y + h - r / 2)):
            g = cairo.RadialGradient(cx - 2, cy - 2, 0.5, cx, cy, r * 0.32)
            g.add_color_stop_rgb(0, *hell)
            g.add_color_stop_rgb(0.6, *stopps[1][1])
            g.add_color_stop_rgb(1, *dunkel)
            ctx.arc(cx, cy, r * 0.32, 0, 2 * math.pi)
            ctx.set_source(g)
            ctx.fill_preserve()
            ctx.set_source_rgba(*dunkel, 0.8)
            ctx.set_line_width(0.8)
            ctx.stroke()
    ctx.rectangle(x, y, w, h)
    ctx.set_source_rgb(*[c * 0.7 for c in dunkel])
    ctx.set_line_width(1.4)
    ctx.stroke()
    # Passepartout und Foto
    ctx.rectangle(ix0, iy0, ix1 - ix0, iy1 - iy0)
    ctx.set_source_rgb(0.97, 0.94, 0.86)
    ctx.fill()
    _papier(ctx, ix0, iy0, ix1 - ix0, iy1 - iy0, 0.5)
    rand = passe * (0.3 + 0.7 * max(0.0, 1 - blende))
    _foto_weich(ctx, bild, ix0 + rand, iy0 + rand, (ix1 - ix0) - 2 * rand,
                (iy1 - iy0) - 2 * rand, blende, False)
    for off, alpha in ((0, 0.35), (2, 0.18), (4, 0.08)):
        ctx.rectangle(ix0 + off, iy0 + off, ix1 - ix0 - 2 * off, iy1 - iy0 - 2 * off)
        ctx.set_source_rgba(0.20, 0.12, 0.03, alpha)
        ctx.set_line_width(1.6)
        ctx.stroke()


def _ellipse(ctx, cx, cy, rx, ry):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(rx, ry)
    ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
    ctx.restore()


def _rahmen_oval(ctx, x, y, w, h, bild, r, passe, stopps, blende):
    cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2, h / 2
    for dx, dy, alpha in ((3, 4, 0.20), (6, 9, 0.08)):
        _ellipse(ctx, cx + dx, cy + dy, rx, ry)
        ctx.set_source_rgba(0.10, 0.06, 0.02, alpha)
        ctx.fill()
    dunkel = stopps[0][1]
    # Ring: außen, Wulst, innen
    _ellipse(ctx, cx, cy, rx, ry)
    ctx.set_source(_verlauf(x, y, x + w, y + h, stopps))
    ctx.fill()
    _ellipse(ctx, cx, cy, rx - r * 0.45, ry - r * 0.45)
    ctx.set_source(_verlauf(x + w, y + h, x, y, stopps, 1.05))
    ctx.set_line_width(r * 0.35)
    ctx.stroke()
    for f_, alpha in ((0.0, 0.8), (r * 0.22, 0.4), (r, 0.7)):
        _ellipse(ctx, cx, cy, rx - f_, ry - f_)
        ctx.set_source_rgba(*dunkel, alpha)
        ctx.set_line_width(0.9)
        ctx.stroke()
    # Passepartout
    _ellipse(ctx, cx, cy, rx - r, ry - r)
    ctx.set_source_rgb(0.97, 0.94, 0.86)
    ctx.fill()
    rand = passe * (0.3 + 0.7 * max(0.0, 1 - blende))
    ix, iy = rx - r - rand, ry - r - rand
    ctx.save()
    _ellipse(ctx, cx, cy, rx - r, ry - r)
    ctx.clip()
    _foto_weich(ctx, bild, cx - ix, cy - iy, 2 * ix, 2 * iy, max(blende, 0.04), True)
    ctx.restore()
    _ellipse(ctx, cx, cy, rx - r, ry - r)
    ctx.set_source_rgba(0.20, 0.12, 0.03, 0.4)
    ctx.set_line_width(2.0)
    ctx.stroke()

def _lochform(rnd):
    """Zufällige, zerklüftete Umrissform für ein Astloch (Radiusfaktoren)."""
    n = 40
    ph = [rnd.uniform(0, 6.3) for _ in range(4)]
    spitzen = [(rnd.uniform(-1.9, -1.2), rnd.uniform(0.5, 1.1)),       # Riss nach oben
               (rnd.uniform(1.2, 1.9), rnd.uniform(0.3, 0.8))]         # Riss nach unten
    for _ in range(rnd.randint(1, 3)):
        spitzen.append((rnd.uniform(-math.pi, math.pi), rnd.uniform(0.2, 0.5)))
    form = []
    for j in range(n):
        a = 2 * math.pi * j / n - math.pi
        r = (1 + 0.22 * math.sin(2 * a + ph[0]) + 0.14 * math.sin(3 * a + ph[1])
             + 0.08 * math.sin(5 * a + ph[2]))
        for sa, sh in spitzen:
            d = math.atan2(math.sin(a - sa), math.cos(a - sa))
            r += sh * math.exp(-(d / 0.22) ** 2)
        r *= rnd.uniform(0.84, 1.12)
        form.append((a, max(0.35, r)))
    return form


def _lochpfad(ctx, form, rx, ry, zack):
    """Pfad aus der Lochform; `zack` verstärkt die Unregelmäßigkeit."""
    for j, (a, r) in enumerate(form):
        r = 1 + (r - 1) * zack
        px, py = math.cos(a) * rx * r, math.sin(a) * ry * r
        if j == 0:
            ctx.move_to(px, py)
        else:
            ctx.line_to(px, py)
    ctx.close_path()


def _eicheln_planen(plan, stil, rnd):
    """Eicheln hängen einzeln, zu zweit oder zu dritt zwischen dem Laub.
    `stil.eicheln` 0 (keine) … 3 (sehr viele)."""
    menge = max(0.0, min(3.0, float(getattr(stil, "eicheln", 1.0) or 0.0)))
    plan.eicheln = []
    if menge <= 0 or not plan.blaetter:
        return
    anzahl = int(len(plan.knoten) * 0.9 * menge)
    belegt = []
    for _ in range(anzahl * 3):
        if len(belegt) >= anzahl:
            break
        x, y, l, w, *_r = plan.blaetter[rnd.randrange(len(plan.blaetter))]
        # Ansatz am Blattgrund, nicht über einer Tafel
        if zeichne_ueber_tafel(plan, x, y + 12):
            continue
        if any(abs(x - bx) < 40 and abs(y - by) < 40 for bx, by in belegt):
            continue
        belegt.append((x, y))
        gruppe = rnd.choice((1, 2, 2, 3, 3, 3))
        dreh = rnd.uniform(-0.35, 0.35)
        groesse = rnd.uniform(1.55, 1.95)
        facher = {1: (0.0,), 2: (-0.32, 0.30), 3: (-0.55, 0.02, 0.52)}[gruppe]
        for a in facher:
            plan.eicheln.append((x, y, dreh + a + rnd.uniform(-0.08, 0.08),
                                 rnd.uniform(5.0, 11.0), groesse * rnd.uniform(0.92, 1.05)))


def zeichne_ueber_tafel(plan, x, y):
    for sx, sy, sw, sh, *_r in plan.schilde:
        if sx - 6 <= x <= sx + sw + 6 and sy - 6 <= y <= sy + sh + 6:
            return True
    return False

def treffer(plan, x, y):
    """Welches Schild liegt an Stelle (x, y) im Plan? (Mensch, Knoten)"""
    for sx, sy, w, h, m, art, k, _he in reversed(plan.schilde):
        if sx <= x <= sx + w and sy <= y <= sy + h:
            return m, k
    return None


# Baumarten, Banner und Wappen. Ganz unten, weil sie dieses Modul selbst
# benutzen; und nicht erst beim Zeichnen, weil Gramps den Plugin-Ordner nur beim
# Laden kennt (sonst "No module named", und Gramps fror ein).
import eichenbaum_kartusche  # noqa: E402
import eichenbaum_banner  # noqa: E402
import eichenbaum_foto  # noqa: E402
import eichenbaum_kunst  # noqa: E402
import eichenbaum_wappen  # noqa: E402
import eichenbaum_ordnen  # noqa: E402
import eichenbaum_wurzel  # noqa: E402
