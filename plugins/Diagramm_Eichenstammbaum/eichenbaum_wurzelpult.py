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
# Stammbaum – Wurzeln mit der Maus bearbeiten (GTK)
#
"""Stammbaum: Wurzeln mit der Maus bearbeiten.

Solange das Pult offen ist, gehören Mausklicks im Bild den Wurzeln: anfassen
und biegen, an der Spitze länger ziehen, an den Rauten breiter ziehen, am
grünen Punkt den Ansatz verschieben,
Verzweigungen und neue Wurzeln hinzufügen. Gespeichert wird die Liste aus
eichenbaum_wurzel unter der Einstellung "wurzeln" (leer = selbst gewachsen)."""

import copy
import math

from gi.repository import GLib, Gtk, Pango

import eichenbaum_wurzel as wurzel
from gramps.gen.const import GRAMPS_LOCALE as glocale

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:  # Sprache ohne Übersetzung: Englisch
    _trans = glocale.translation
_ = _trans.gettext

OHNE_WURZELN = ("linien", "bambus", "eiche_gemalt")      # diese Baumarten haben keine


def _hilfe():
    return _("Click a root, then drag: green dot = move its base, large blue dot = length, small dots = bend, "
             "diamonds = width. Orange diamonds make the trunk thicker or thinner.")


def _hilfe_neu():
    return _("New root: press on the trunk where it should begin and drag to its tip with the mouse button held "
             "down. Started on a root, it becomes a branch.")

# So weit gehen die drei Stellen am Stamm mit, wenn man unten am Fuß zieht
FUSS_MIT = (1.0, 0.6, 0.25)


class WurzelPult:
    def __init__(self, ansicht):
        self.v = ansicht
        self.aktiv = False
        self.liste = []
        self.teile = {}
        self.wahl = None               # Nummer der gewählten Wurzel
        self.schwebe = None
        self.zug = None
        self.setzt = False             # der nächste Klick setzt eine neue Wurzel
        self.offen = False             # Bild noch nicht auf dem neuen Stand
        self.umriss = None             # neue Stammdicke, solange das Bild sie noch nicht zeigt
        self.rueck = []
        self._plan = None
        self.leiste = self._bauen()

    # --- Bedienleiste --------------------------------------------------

    def _bauen(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_border_width(6)
        reihe = Gtk.Box(spacing=4)
        titel = Gtk.Label()
        titel.set_markup("<b>%s</b>" % GLib.markup_escape_text(_("Edit trunk and roots")))
        reihe.pack_start(titel, False, False, 6)
        self.nur_wahl = []
        for text, tip, fn, braucht in (
                (_("Longer"), None, lambda: self.laenge(1.15), True),
                (_("Shorter"), None, lambda: self.laenge(1 / 1.15), True),
                (_("Wider"), None, lambda: self.breite(1.18), True),
                (_("Narrower"), None, lambda: self.breite(1 / 1.18), True),
                (_("Branch"), _("Adds a branch to the selected root"),
                 lambda: self.verzweigen(), True),
                (_("Remove"), _("Removes the selected root with its branches"),
                 lambda: self.entfernen(), True)):
            b = Gtk.Button(label=text)
            if tip:
                b.set_tooltip_text(tip)
            b.connect("clicked", lambda _b, f=fn: f())
            reihe.pack_start(b, False, False, 0)
            if braucht:
                self.nur_wahl.append(b)
        self.knopf_setzen = Gtk.ToggleButton(label=_("New root"))
        self.knopf_setzen.set_tooltip_text(_hilfe_neu())
        self.knopf_setzen.connect("toggled", lambda b: self._setzen_an(b.get_active()))
        reihe.pack_start(self.knopf_setzen, False, False, 0)
        self.knopf_zurueck = Gtk.Button(label=_("Undo", "button"))
        self.knopf_zurueck.connect("clicked", lambda _b: self.zurueck())
        reihe.pack_start(self.knopf_zurueck, False, False, 0)
        self.knopf_neu = Gtk.Button(label=_("As grown"))
        self.knopf_neu.set_tooltip_text(_("Discards all your own changes to trunk and roots. “Undo” brings them "
                                          "back."))
        self.knopf_neu.connect("clicked", lambda _b: self.verwerfen())
        reihe.pack_start(self.knopf_neu, False, False, 0)
        fertig = Gtk.Button(label=_("Done"))
        fertig.get_style_context().add_class("suggested-action")
        fertig.connect("clicked", lambda _b: self.schliessen())
        reihe.pack_end(fertig, False, False, 0)
        box.pack_start(reihe, False, False, 0)
        self.hilfe = Gtk.Label(xalign=0)
        self.hilfe.set_ellipsize(Pango.EllipsizeMode.END)
        self.hilfe.set_margin_start(6)
        self._hilfe_zeigen()
        box.pack_start(self.hilfe, False, False, 0)
        box.show_all()
        box.set_no_show_all(True)
        box.hide()
        return box

    def _hilfe_zeigen(self):
        text = _hilfe_neu() if self.setzt else _hilfe()
        self.hilfe.set_text(text)
        self.hilfe.set_tooltip_text(text)

    def _setzen_an(self, an):
        """Der nächste Klick (oder Zug) im Bild setzt eine neue Wurzel."""
        self.setzt = bool(an)
        if self.knopf_setzen.get_active() != self.setzt:
            self.knopf_setzen.set_active(self.setzt)
        self._hilfe_zeigen()

    def _knoepfe(self):
        for b in self.nur_wahl:
            b.set_sensitive(self.wahl is not None)
        self.knopf_zurueck.set_sensitive(bool(self.rueck))
        self.knopf_neu.set_sensitive(bool(self.v.werte.get("wurzeln") or self.v.werte.get("stamm_dicke")))

    # --- Öffnen und Schließen ------------------------------------------

    def moeglich(self):
        return self.v.plan is not None and bool(self.v.plan.wurzeln) \
            and (self.v.werte.get("baumart") or "eiche") not in OHNE_WURZELN

    def oeffnen(self, punkt=None):
        if not self.moeglich():
            return
        self.v.knopf_gestaltung.set_active(False)
        if self.v.bildpult is not None and self.v.bildpult.aktiv:
            self.v.bildpult.schliessen()
        self.aktiv, self._plan, self.rueck, self.wahl = True, None, [], None
        self.umriss = None
        self.offen, self.zug = False, None
        self._setzen_an(False)
        self._abgleichen()
        if punkt is not None:
            self.wahl = self._treffer(*punkt)[0]
        self.leiste.show()
        self._knoepfe()
        self._heranholen()
        self.v.flaeche.queue_draw()

    def schliessen(self):
        self.aktiv, self.zug, self.wahl = False, None, None
        self._setzen_an(False)
        self.leiste.hide()
        self.v.flaeche.queue_draw()

    def _heranholen(self):
        """Die Wurzeln groß ins Fenster holen."""
        v = self.v
        xs = [x for t in self.teile.values() for x, _y in t["punkte"]]
        ys = [y for t in self.teile.values() for _x, y in t["punkte"]] + [min(v.plan.stamm_griffe) - 40]
        if not xs or not v.zoom:
            return
        ha, va = v.scroll.get_hadjustment(), v.scroll.get_vadjustment()
        z = min(ha.get_page_size() / (max(xs) - min(xs) + 160), va.get_page_size() / (max(ys) - min(ys) + 200), 1.6)
        if z > v.zoom:
            v._zoom_um(z / v.zoom)

        def rollen():
            x0, y0, _x1, _y1 = v.plan.bbox
            for a, m in ((ha, ((min(xs) + max(xs)) / 2 - x0)), (va, ((min(ys) + max(ys)) / 2 - y0))):
                a.set_value(max(a.get_lower(), min(a.get_upper() - a.get_page_size(),
                                                   m * v.zoom - a.get_page_size() / 2)))
            return False
        GLib.timeout_add(60, rollen)

    # --- Stand halten --------------------------------------------------

    def _abgleichen(self):
        """Neuer Plan (andere Person, andere Baumart …): Liste neu holen."""
        if self._plan is self.v.plan:
            return
        self._plan = self.v.plan
        if self._plan is None or not self.moeglich():
            self.liste, self.teile, self.wahl = [], {}, None
            return
        self.liste = copy.deepcopy(self.v.werte.get("wurzeln") or self._plan.wurzel_liste)
        if self.wahl is not None and self.wahl >= len(self.liste):
            self.wahl = None
        self._formen()

    def _formen(self):
        p = self._plan
        self.teile = {}
        for t in wurzel.bauen(self.liste, p.wurzel_fuss, p.y_boden, p.wurzel_halbe):
            schub = getattr(p, "verschiebung", None)
            if schub is not None:
                t["punkte"] = [(x + schub(y), y) for x, y in t["punkte"]]
            self.teile[t["nr"]] = t

    def sichern(self):
        """Den jetzigen Stand für „Rückgängig“ merken."""
        self.rueck.append((copy.deepcopy(self.v.werte.get("wurzeln") or []),
                           list(self.v.werte.get("stamm_dicke") or [])))
        del self.rueck[:-60]

    def _geaendert(self, sichern=True):
        if sichern:
            self.sichern()
        self._formen()
        self.offen = True
        self.v._setze("wurzeln", copy.deepcopy(self.liste))
        self._knoepfe()
        self.v.flaeche.queue_draw()

    def zurueck(self):
        if self.rueck:
            self._setzen(*self.rueck.pop())

    def verwerfen(self):
        if self.v.werte.get("wurzeln") or self.v.werte.get("stamm_dicke"):
            self.sichern()
            self._setzen([], [])

    def _setzen(self, liste, dicke):
        self.wahl = None
        if liste:
            self.liste = copy.deepcopy(liste)
            self._formen()
        self.offen = False
        self.v._setze("wurzeln", liste)
        self.v._setze("stamm_dicke", dicke)
        self._knoepfe()
        self.v.flaeche.queue_draw()

    # --- Ändern --------------------------------------------------------

    def laenge(self, f):
        if self.wahl is None:
            return
        e = self.liste[self.wahl]
        i0 = 1 if e["an"] < 0 and len(e["p"]) > 3 else 0     # der Ansatz am Stamm bleibt
        ox, oy = e["p"][i0]
        e["p"] = e["p"][:i0 + 1] + [[round(ox + (x - ox) * f, 4), round(oy + (y - oy) * f, 4)]
                                    for x, y in e["p"][i0 + 1:]]
        self._geaendert()

    def breite(self, f):
        if self.wahl is not None:
            e = self.liste[self.wahl]
            e["b"] = round(max(0.008, min(self.teile[self.wahl]["grenze"], e["b"] * f)), 4)
            self._geaendert()

    def verzweigen(self, stelle=None, seite=None):
        """Neue Verzweigung, ohne Angabe an einer noch freien Stelle."""
        if self.wahl is None:
            return
        t = self.teile[self.wahl]
        kinder = [e for e in self.liste if e["an"] == self.wahl]
        if stelle is None:
            belegt = [e["t"] for e in kinder]
            stelle = max((0.45, 0.6, 0.72, 0.36, 0.82), key=lambda q: min([abs(q - b) for b in belegt] + [0.12]))
        pts = t["punkte"]
        j = max(1, min(len(pts) - 2, int(stelle * (len(pts) - 1))))
        richtung = math.atan2(pts[j + 1][1] - pts[j - 1][1], pts[j + 1][0] - pts[j - 1][0])
        if seite is None:
            seite = 1 if len(kinder) % 2 == 0 else -1
        self.liste.append(wurzel.neuer_zweig(
            self.liste, self.wahl, round(stelle, 4), seite, richtung, t["breiten"][j] / self._plan.wurzel_fuss))
        self.wahl = len(self.liste) - 1
        self._geaendert()

    def _modell(self, px, py):
        """Stelle im Bild in Fußbreiten, wie die Wurzelliste sie zählt."""
        p = self._plan
        schub = getattr(p, "verschiebung", None)
        return (px - (schub(py) if schub else 0.0)) / p.wurzel_fuss, (py - p.y_boden) / p.wurzel_fuss

    def _auf_stamm(self, px, py):
        x, y = self._modell(px, py)
        return y < 0.02 and abs(x) < self._plan.wurzel_halbe(max(0.0, -y))

    def _neu_beginnen(self, ev, px, py):
        """Maustaste gedrückt: Hier beginnt eine neue Wurzel oder Verzweigung."""
        nr, j = self._treffer(px, py)
        if nr is not None and not self._auf_stamm(px, py):
            t = self.teile[nr]
            stelle = max(0.04, min(0.97, j / (len(t["punkte"]) - 1.0)))
            start = ("zweig", nr, round(stelle, 4), t["punkte"][j], t["breiten"][j] / self._plan.wurzel_fuss)
        else:
            start = ("stamm", self._modell(px, py))
        self.zug = {"griff": ("neu", 0), "maus": (ev.x_root, ev.y_root), "p": (px, py), "los": False,
                    "start": start, "basis": copy.deepcopy(self.liste)}

    def _neu_ziehen(self, px, py):
        """Die neue Wurzel reicht bis zur Maus."""
        start, basis = self.zug["start"], self.zug["basis"]
        if start[0] == "stamm":
            x, y = self._modell(px, py)
            neu = wurzel.neue_wurzel(x, y, self._plan.wurzel_halbe, len(basis), start[1])
        else:
            f = self._plan.wurzel_fuss
            neu = wurzel.zweig_bis(basis, start[1], start[2], (px - start[3][0]) / f, (py - start[3][1]) / f, start[4])
        self.liste = copy.deepcopy(basis) + [neu]
        self.wahl = len(basis)

    def neue_ab(self, px, py):
        """Neue Wurzel, die an dieser Stelle des Stamms beginnt."""
        halbe = self._plan.wurzel_halbe
        x, y = wurzel.am_stamm(*self._modell(px, py), halbe)
        aussen = min(1.0, abs(x) / (halbe(-y) or 1.0))
        ziel = x + math.copysign(0.9 * aussen, x), 0.32 - 0.24 * aussen
        self.liste.append(wurzel.neue_wurzel(ziel[0], ziel[1], halbe, len(self.liste), (x, y)))
        self.wahl = len(self.liste) - 1
        self._geaendert()

    def neue(self, punkt=None):
        p = self._plan
        if punkt is None:
            # in die größte Lücke zwischen den Wurzelspitzen
            enden = sorted(t["punkte"][-1][0] for t in self.teile.values() if t["an"] < 0)
            enden = [-1.0 * p.wurzel_fuss] + [x for x in enden if abs(x) < p.wurzel_fuss] + [1.0 * p.wurzel_fuss]
            a, b = max(zip(enden, enden[1:]), key=lambda q: q[1] - q[0])
            punkt = ((a + b) / 2, p.y_boden + 0.30 * p.wurzel_fuss)
        x, y = self._modell(*punkt)
        self.liste.append(wurzel.neue_wurzel(x, y, p.wurzel_halbe, len(self.liste)))
        self.wahl = len(self.liste) - 1
        self._geaendert()

    def entfernen(self):
        if self.wahl is None or len(self.liste) < 2:
            return
        self.liste = wurzel.entfernen(self.liste, self.wahl)
        self.wahl = None
        self._geaendert()

    # --- Maus ----------------------------------------------------------

    def _stammgriffe(self):
        """Rauten an beiden Seiten des unteren Stammes: (Art, Nummer, x, y)."""
        p = self._plan
        z = self.v.zoom or 1.0
        return [("stamm", i, p.stamm_mitte(y) + seite * (p.stammbreite(y) / 2 + 14 / z), y)
                for i, y in enumerate(p.stamm_griffe) for seite in (-1, 1)]

    def _griffe(self):
        """Griffe der gewählten Wurzel: (Art, Nummer, x, y)."""
        if self.wahl is None or self.wahl not in self.teile:
            return []
        t, e = self.teile[self.wahl], self.liste[self.wahl]
        pts, br, n = t["punkte"], t["breiten"], len(t["punkte"]) - 1
        aus = []
        for i, m in enumerate(t["marken"]):
            x, y = pts[max(0, min(n, int(round(m * n))))]
            aus.append(("ansatz" if i == 0 else "spitze" if i == len(t["marken"]) - 1 else "punkt", i, x, y))
        z = self.v.zoom or 1.0
        j = max(1, min(n - 1, int(n * (0.42 if e["an"] < 0 else 0.30))))
        (ax, ay), (bx, by) = pts[j - 1], pts[j + 1]
        d = math.hypot(bx - ax, by - ay) or 1.0
        for seite in (-1, 1):
            q = seite * (br[j] / 2 + 13 / z)
            aus.append(("breit", j, pts[j][0] - (by - ay) / d * q, pts[j][1] + (bx - ax) / d * q))
        return aus

    def _treffer(self, px, py):
        """(Nummer der Wurzel, Punkt darauf) an dieser Stelle; die vorderste zählt."""
        z = self.v.zoom or 1.0
        bester = (None, 0)
        nah = 1e9
        for nr, t in self.teile.items():
            for j, ((x, y), b) in enumerate(zip(t["punkte"], t["breiten"])):
                d = math.hypot(x - px, y - py) - b / 2 - 6 / z
                if d < 0 and d / (b / 2 + 6 / z) < nah - (0.15 if nr == self.wahl else 0):
                    nah, bester = d / (b / 2 + 6 / z), (nr, j)
        return bester

    def _griff_bei(self, px, py):
        z = self.v.zoom or 1.0
        griffe = [(math.hypot(g[2] - px, g[3] - py), g) for g in self._griffe() + self._stammgriffe()]
        griffe = [g for g in griffe if g[0] < (13 if g[1][0] in ("spitze", "ansatz", "stamm") else 10) / z]
        return min(griffe, key=lambda g: g[0])[1] if griffe else None

    def druck(self, ev, px, py):
        """Mausklick im Bild. Liefert, ob er den Wurzeln galt."""
        self._abgleichen()
        nr, j = self._treffer(px, py)
        if ev.button == 3:
            if nr is not None:
                self.wahl = nr
            self._knoepfe()
            self._menue(ev, nr, j, px, py)
            self.v.flaeche.queue_draw()
            return True
        if ev.button != 1:
            return False
        if self.setzt:
            self._neu_beginnen(ev, px, py)
            return True
        griff = self._griff_bei(px, py)
        if griff is None:
            self.wahl = nr
            self._knoepfe()
            self.v.flaeche.queue_draw()
            if nr is None:
                return False
            # am Holz angefasst: der nächste Stützpunkt geht mit
            griff = min((g for g in self._griffe() if g[0] not in ("breit", "ansatz")),
                        key=lambda g: math.hypot(g[2] - px, g[3] - py))
        if griff[0] == "stamm":
            self.zug = {"griff": griff, "maus": (ev.x_root, ev.y_root), "p": (px, py), "los": False,
                        "dicke": None}
            return True
        t = self.teile[self.wahl]
        self.zug = {"griff": griff, "maus": (ev.x_root, ev.y_root), "p": (px, py), "los": False,
                    "alt": copy.deepcopy(self.liste[self.wahl]),
                    "mitte": t["punkte"][griff[1]] if griff[0] == "breit" else None,
                    "br": t["breiten"][griff[1]] if griff[0] == "breit" else None}
        return True

    def bewegung(self, ev, px, py):
        self._abgleichen()
        zug = self.zug
        if zug is None:
            griff = None if self.setzt else self._griff_bei(px, py)
            nr = self._treffer(px, py)[0]
            self.v._zeiger_setzen("crosshair" if self.setzt else
                                  {"breit": "col-resize", "stamm": "col-resize", "spitze": "grab"}.get(griff[0], "move") if griff
                                  else "pointer" if nr is not None else "default")
            if nr != self.schwebe:
                self.schwebe = nr
                self.v.flaeche.queue_draw()
            return
        if not zug["los"] and math.hypot(ev.x_root - zug["maus"][0], ev.y_root - zug["maus"][1]) < 4:
            return
        zug["los"] = True
        art, i = zug["griff"][:2]
        if art == "stamm":
            p = self._plan
            y = p.stamm_griffe[i]
            halb = max(8.0, abs(px - p.stamm_mitte(y)) - 14 / (self.v.zoom or 1.0))
            dicke = (list(self.v.werte.get("stamm_dicke") or []) + [1.0] * 3)[:3]
            alt = list(dicke)
            # am Fuß gezogen, geht der Stamm darüber ein Stück mit
            anteile = FUSS_MIT if i == 0 else [float(k == i) for k in range(3)]
            wenig, viel = 0.4, 2.5
            for _n in range(14):
                mitte = (wenig + viel) / 2
                dicke = [round(max(0.4, min(2.5, a + (mitte - alt[i]) * q)), 3) for a, q in zip(alt, anteile)]
                if p.stammbreite(y, dicke) < 2 * halb:
                    wenig = mitte
                else:
                    viel = mitte
            zug["dicke"] = dicke
            self.v.flaeche.queue_draw()
            return
        if art == "neu":
            self._neu_ziehen(px, py)
            self.offen = True
            self._formen()
            self.v.flaeche.queue_draw()
            return
        e = self.liste[self.wahl]
        if art == "ansatz" and e["an"] >= 0:
            # die Verzweigung gleitet an ihrer Mutterwurzel entlang
            pts = self.teile[e["an"]]["punkte"]
            j = min(range(len(pts)), key=lambda k: math.dist(pts[k], (px, py)))
            e["t"] = round(max(0.04, min(0.97, j / (len(pts) - 1.0))), 4)
        elif art == "ansatz":
            # am Stamm entlang; die Spitze bleibt, wo sie ist
            alt, f = zug["alt"]["p"], self._plan.wurzel_fuss
            x, y = wurzel.am_stamm(alt[0][0] + (px - zug["p"][0]) / f, alt[0][1] + (py - zug["p"][1]) / f,
                                   self._plan.wurzel_halbe)
            dx, dy = x - alt[0][0], y - alt[0][1]
            neu = []
            for k, p in enumerate(alt):
                q = (1 - k / (len(alt) - 1.0)) 
                neu.append([round(p[0] + dx * q, 4), round(p[1] + dy * q * (1.0 if k == 0 else 0.45), 4)])
            e["p"] = neu
        elif art == "breit":
            z = self.v.zoom or 1.0
            ab = 2 * max(1.0, math.hypot(px - zug["mitte"][0], py - zug["mitte"][1]) - 13 / z)
            e["b"] = round(max(0.008, min(self.teile[self.wahl]["grenze"], zug["alt"]["b"] * ab / max(1.0, zug["br"]))), 4)
        else:
            f = self._plan.wurzel_fuss
            dx, dy = (px - zug["p"][0]) / f, (py - zug["p"][1]) / f
            alt = zug["alt"]["p"]
            neu = []
            for k, (x, y) in enumerate(alt):
                if art == "spitze":          # die ganze Wurzel streckt sich mit
                    fest = 1 if e["an"] < 0 and len(alt) > 3 else 0
                    q = max(0.0, (k - fest) / (len(alt) - 1.0 - fest)) ** 1.4
                else:
                    q = {0: 1.0, 1: 0.35}.get(abs(k - i), 0.0) if k else 0.0
                neu.append([round(x + dx * q, 4), round(y + dy * q, 4)])
            e["p"] = neu
        self.offen = True
        self._formen()
        self.v.flaeche.queue_draw()

    def los(self):
        zug, self.zug = self.zug, None
        if zug is not None and zug["griff"][0] == "stamm":
            if zug["dicke"]:
                self.sichern()
                self.umriss = (self._plan, zug["dicke"])
                self.v._setze("stamm_dicke", zug["dicke"])
                self._knoepfe()
            self.v.flaeche.queue_draw()
        elif zug is not None and zug["griff"][0] == "neu":
            self._setzen_an(False)
            if zug["los"]:
                self._geaendert()
            elif zug["start"][0] == "zweig":         # nur geklickt
                self.wahl = zug["start"][1]
                self.verzweigen(zug["start"][2])
            elif self._auf_stamm(*zug["p"]):
                self.neue_ab(*zug["p"])
            else:
                self.neue(zug["p"])
        elif zug is not None and zug["los"]:
            self._geaendert()

    def _menue(self, ev, nr, j, px, py):
        menu = Gtk.Menu()
        eintraege = []
        if nr is not None:
            pts = self.teile[nr]["punkte"]
            a, b = pts[max(0, j - 1)], pts[min(len(pts) - 1, j + 1)]
            kreuz = (b[0] - a[0]) * (py - pts[j][1]) - (b[1] - a[1]) * (px - pts[j][0])
            stelle = max(0.12, min(0.92, j / (len(pts) - 1.0)))
            eintraege += [(_("Branch at this spot"),
                           lambda: self.verzweigen(stelle, 1 if kreuz >= 0 else -1)),
                          (_("Wider"), lambda: self.breite(1.18)),
                          (_("Narrower"), lambda: self.breite(1 / 1.18)),
                          (_("Remove root"), self.entfernen)]
        if self._auf_stamm(px, py):
            eintraege.append((_("New root from here"), lambda: self.neue_ab(px, py)))
        elif nr is None:
            eintraege.append((_("New root up to here"), lambda: self.neue((px, py))))
        eintraege.append((_("Done"), self.schliessen))
        for text, fn in eintraege:
            item = Gtk.MenuItem(label=text)
            item.connect("activate", lambda _i, f=fn: f())
            menu.append(item)
        menu.show_all()
        menu.attach_to_widget(self.v.flaeche, None)
        menu.popup_at_pointer(ev)

    # --- Zeichnen ------------------------------------------------------

    def bild_fertig(self):
        """Das Bild zeigt jetzt den neuesten Stand."""
        if self.zug is None and not getattr(self.v, "_setze_id", None):
            self.offen = False
            self.umriss = None

    def _stamm_vorschau(self, cr):
        """Linien dort, wo der Stamm nach dem Ziehen endet."""
        zug = self.zug
        if zug is not None and zug["griff"][0] == "stamm" and zug["dicke"]:
            dicke = zug["dicke"]
        elif self.umriss is not None and self.umriss[0] is self._plan:
            dicke = self.umriss[1]
        else:
            return
        p, z = self._plan, self.v.zoom or 1.0
        g = p.stamm_griffe
        oben = g[2] - 0.9 * (p.y_boden - g[2]) - 150.0
        for seite in (-1, 1):
            cr.new_path()
            for k in range(41):
                y = p.y_boden + (oben - p.y_boden) * k / 40.0
                cr.line_to(p.stamm_mitte(y) + seite * p.stammbreite(y, dicke) / 2, y)
            for breite, farbe in ((5, (1, 1, 1, 0.8)), (2.5, (0.10, 0.45, 0.95, 1.0))):
                cr.set_line_width(breite / z)
                cr.set_source_rgba(*farbe)
                cr.stroke_preserve()
            cr.new_path()

    def _familie(self, nr):
        aus = [nr]
        for i, e in enumerate(self.liste):
            if e["an"] in aus:
                aus.append(i)
        return aus

    @staticmethod
    def _umriss(cr, t, extra=0.0):
        k = max(0, t["innen"] - 1)               # der Teil im Stamm ist nicht zu sehen
        pts, br = t["punkte"][k:], t["breiten"][k:]
        n = len(pts) - 1
        li, re = [], []
        for j, (x, y) in enumerate(pts):
            a, b = pts[max(0, j - 1)], pts[min(n, j + 1)]
            d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
            w = br[j] / 2 + extra
            li.append((x - (b[1] - a[1]) / d * w, y + (b[0] - a[0]) / d * w))
            re.append((x + (b[1] - a[1]) / d * w, y - (b[0] - a[0]) / d * w))
        cr.move_to(*li[0])
        for p in li[1:] + re[::-1]:
            cr.line_to(*p)
        cr.close_path()

    def malen(self, cr):
        """Vorschau und Griffe über dem fertigen Bild."""
        self._abgleichen()
        if not self.teile:
            return
        z = self.v.zoom or 1.0
        x0, y0, _x1, _y1 = self._plan.bbox
        cr.save()
        cr.scale(z, z)
        cr.translate(-x0, -y0)
        if self.offen and self.wahl in self.teile:
            for nr in self._familie(self.wahl):
                t = self.teile.get(nr)
                if t is None:
                    continue
                self._umriss(cr, t)
                cr.set_source_rgba(0.42, 0.34, 0.25, 0.92)
                cr.fill_preserve()
                cr.set_source_rgba(0.16, 0.11, 0.07, 0.9)
                cr.set_line_width(1.6 / z)
                cr.stroke()
        for nr, farbe in ((self.schwebe, (1, 1, 1, 0.55)), (self.wahl, (0.10, 0.45, 0.95, 0.95))):
            if nr in self.teile and not (nr == self.schwebe and nr == self.wahl and farbe[0] == 1):
                self._umriss(cr, self.teile[nr], 2 / z)
                cr.set_source_rgba(*farbe)
                cr.set_line_width(2 / z)
                cr.stroke()
        self._stamm_vorschau(cr)
        for art, _i, x, y in self._griffe() + self._stammgriffe():
            cr.new_path()
            if art in ("breit", "stamm"):
                r = (7 if art == "breit" else 11) / z
                cr.move_to(x, y - r)
                cr.line_to(x + r, y)
                cr.line_to(x, y + r)
                cr.line_to(x - r, y)
                cr.close_path()
                cr.set_source_rgb(*((1.0, 0.72, 0.10) if art == "breit" else (1.0, 0.50, 0.05)))
            else:
                cr.arc(x, y, (5.5 if art == "punkt" else 9) / z, 0, 2 * math.pi)
                cr.set_source_rgb(*{"spitze": (0.10, 0.45, 0.95), "ansatz": (0.13, 0.65, 0.25)}.get(art, (1, 1, 1)))
            cr.fill_preserve()
            cr.set_source_rgb(*((1, 1, 1) if art in ("spitze", "ansatz") else (0.05, 0.25, 0.60)))
            cr.set_line_width(1.8 / z)
            cr.stroke()
        cr.restore()
