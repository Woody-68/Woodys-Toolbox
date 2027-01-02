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
#
"""Flussdiagramm: Orte als Kästen, Zugehörigkeiten als Linien mit Jahreszahlen.

`anordnen` rechnet ohne GTK, `Diagramm` zeichnet und meldet Klicks.
"""

import html
import math
import time
from bisect import bisect_right, insort

from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo

from gramps.gen.const import GRAMPS_LOCALE as glocale

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

SPALT = 22  # waagerechter Abstand zwischen den Spalten
LUFT = 10  # senkrechter Abstand
RAND = 14
KASTEN = 16  # Platz für das Kästchen in einer Beschriftung


class Knoten:
    """Ein Ort. art: ort, vorhanden, neu, pruefen, fremd"""

    def __init__(self, titel, zeilen=(), art="vorhanden", hinweis="", blass=False):
        self.titel = titel
        self.zeilen = [z for z in zeilen if z]
        self.art = art
        self.hinweis = hinweis
        self.blass = blass


class Zeile:
    """
    Ein Zeitraum an einer Linie. haken None: nicht wählbar.
    art: vorhanden, neu, aendern, weg, offen, folgt
    """

    def __init__(self, text, zeit, art="vorhanden", haken=None, daten=None, hinweis=""):
        self.text = text
        self.zeit = zeit  # (von, bis) als Tageszahl, False: gilt nie
        self.art = art
        self.haken = haken
        self.daten = daten
        self.hinweis = hinweis
        self.klickbar = haken is not None
        self.rang = 0  # Stelle in der Liste der Oberorte
        self.vermerk = ""  # Zusatz zum Oberort in der Antwort „Wozu gehörte …?“


# ---------------------------------------------------------------- Anordnung
def _ebenen(knoten, kanten, wurzel):
    """Spalte je Knoten (längster Weg) und die Kanten, die einen Kreis schließen."""
    nachbarn = {k: [] for k in knoten}
    for nummer, (von, nach) in enumerate(kanten):
        nachbarn[von].append((nummer, nach))
    rueck, stand, fertig = set(), {}, []
    for start in [wurzel] + list(knoten):
        if start in stand:
            continue
        stand[start] = 1
        stapel = [(start, iter(nachbarn[start]))]
        while stapel:
            eintrag, rest = stapel[-1]
            for nummer, nach in rest:
                if stand.get(nach) == 1:
                    rueck.add(nummer)
                elif nach not in stand:
                    stand[nach] = 1
                    stapel.append((nach, iter(nachbarn[nach])))
                    break
            else:
                stand[eintrag] = 2
                fertig.append(eintrag)
                stapel.pop()
    ebene = dict.fromkeys(knoten, 0)
    for von in reversed(fertig):
        for nummer, nach in nachbarn[von]:
            if nummer not in rueck:
                ebene[nach] = max(ebene[nach], ebene[von] + 1)
    return ebene, rueck


def _kreuzungen(spalten, nach_rechts):
    anzahl = 0
    for links, rechts in zip(spalten, spalten[1:]):
        stelle = {k: i for i, k in enumerate(rechts)}
        bisher = []
        for eintrag in links:
            ziele = sorted(stelle[z] for z in nach_rechts[eintrag])
            anzahl += sum(len(bisher) - bisect_right(bisher, z) for z in ziele)
            for ziel in ziele:
                insort(bisher, ziel)
    return anzahl


def _hoehen(spalte, wunsch, hoehe):
    """Lage möglichst nahe am Wunsch, ohne Überlappung und in fester Reihenfolge."""
    bloecke, versatz, vorher = [], [], None
    for eintrag in spalte:
        if vorher is not None:
            abstand = (hoehe[vorher] + hoehe[eintrag]) / 2 + LUFT
            versatz.append(versatz[-1] + abstand)
        else:
            versatz.append(0)
        vorher = eintrag
        bloecke.append([wunsch[eintrag] - versatz[-1], 1])
        while len(bloecke) > 1 and bloecke[-2][0] > bloecke[-1][0]:
            wert, zahl = bloecke.pop()
            wert2, zahl2 = bloecke[-1]
            bloecke[-1] = [(wert * zahl + wert2 * zahl2) / (zahl + zahl2), zahl + zahl2]
    werte = [wert for wert, zahl in bloecke for _nr in range(zahl)]
    return {k: w + v for k, w, v in zip(spalte, werte, versatz)}


def anordnen(knoten, kanten, wurzel):
    """
    knoten: {Schlüssel: (Breite, Höhe)}, kanten: [(von, nach, Breite, Höhe)] mit der
    Größe der Beschriftung. Jede Beschriftung bekommt eine eigene Stelle, darum
    überlappt nichts. Liefert (Kästen, Beschriftungen, Wege, Breite, Höhe).
    """
    ebene, rueck = _ebenen(knoten, [k[:2] for k in kanten], wurzel)
    breite = {("k", k): g[0] for k, g in knoten.items()}
    hoehe = {("k", k): g[1] for k, g in knoten.items()}
    spalten = [[] for _nr in range(2 * max(ebene.values()) + 1)]
    rechts = {("k", k): [] for k in knoten}
    links = {("k", k): [] for k in knoten}
    ketten = []
    for nummer, (von, nach, b, h) in enumerate(kanten):
        if nummer in rueck:
            von, nach = nach, von
        kette = [("k", von)]
        for spalte in range(2 * ebene[von] + 1, 2 * ebene[nach]):
            schild = spalte == 2 * ebene[von] + 1
            teil = ("s" if schild else "w", nummer, spalte)
            breite[teil], hoehe[teil] = (b, h) if schild else (0, 4)
            rechts[teil], links[teil] = [], []
            kette.append(teil)
        kette.append(("k", nach))
        if von != nach:
            for a, c in zip(kette, kette[1:]):
                rechts[a].append(c)
                links[c].append(a)
        ketten.append(kette)
    # Ausgangsreihenfolge: von der Wurzel aus in der gegebenen (zeitlichen) Folge
    gesehen = set()
    for start in [("k", wurzel)] + [("k", k) for k in knoten]:
        stapel = [start]
        while stapel:
            teil = stapel.pop()
            if teil in gesehen:
                continue
            gesehen.add(teil)
            spalte = 2 * ebene[teil[1]] if teil[0] == "k" else teil[2]
            spalten[spalte].append(teil)
            stapel.extend(reversed(rechts[teil]))
    beste, wenigste = [list(s) for s in spalten], _kreuzungen(spalten, rechts)
    for lauf in range(12):
        if not wenigste:
            break
        vorwaerts = lauf % 2 == 0
        nachbarn = links if vorwaerts else rechts
        folge = range(1, len(spalten)) if vorwaerts else range(len(spalten) - 2, -1, -1)
        for nummer in folge:
            fest = spalten[nummer - 1 if vorwaerts else nummer + 1]
            stelle = {k: i for i, k in enumerate(fest)}
            wert = {}
            for i, teil in enumerate(spalten[nummer]):
                orte = [stelle[n] for n in nachbarn[teil]]
                wert[teil] = sum(orte) / len(orte) if orte else i
            spalten[nummer].sort(key=wert.get)
        anzahl = _kreuzungen(spalten, rechts)
        if anzahl < wenigste:
            beste, wenigste = [list(s) for s in spalten], anzahl
    spalten = beste
    mitte = {}
    for spalte in spalten:
        mitte.update(_hoehen(spalte, dict.fromkeys(spalte, 0.0), hoehe))
    for lauf in range(16):
        nachbarn = (links, rechts)[lauf % 2]
        for spalte in spalten if lauf % 2 == 0 else reversed(spalten):
            wunsch = {
                t: sum(mitte[n] for n in nachbarn[t]) / len(nachbarn[t])
                if nachbarn[t]
                else mitte[t]
                for t in spalte
            }
            mitte.update(_hoehen(spalte, wunsch, hoehe))
    oben = min(mitte[t] - hoehe[t] / 2 for t in mitte) - RAND
    x, lage = RAND, {}
    for spalte in spalten:
        weite = max((breite[t] for t in spalte), default=0)
        for teil in spalte:
            b, h = breite[teil], hoehe[teil]
            lage[teil] = (x + (weite - b) / 2, mitte[teil] - oben - h / 2, b, h)
        x += weite + SPALT
    wege = []
    for nummer, kette in enumerate(ketten):
        punkte = []
        for stelle, teil in enumerate(kette):
            tx, ty, b, h = lage[teil]
            if stelle:
                punkte.append((tx, ty + h / 2))
            if stelle < len(kette) - 1 and (b or not stelle):
                punkte.append((tx + b, ty + h / 2))
        wege.append(punkte[::-1] if nummer in rueck else punkte)
    kaesten = {k: lage[("k", k)] for k in knoten}
    schilder = {t[1]: lage[t] for t in lage if t[0] == "s"}
    unten = max(y + h for _x, y, _b, h in lage.values()) + RAND
    return kaesten, schilder, wege, x - SPALT + RAND, unten


# ---------------------------------------------------------------- Zeichnen
HELL = {
    "vorhanden": (0.45, 0.45, 0.45), "neu": (0.10, 0.50, 0.22), "folgt": (0.10, 0.50, 0.22),
    "aendern": (0.10, 0.36, 0.72), "weg": (0.75, 0.15, 0.12), "fremd": (0.75, 0.15, 0.12),
    "offen": (0.70, 0.40, 0.00), "pruefen": (0.70, 0.40, 0.00), "ort": (0.10, 0.36, 0.72),
}  # fmt: skip
DUNKEL = {
    "vorhanden": (0.66, 0.66, 0.68), "neu": (0.42, 0.82, 0.50), "folgt": (0.42, 0.82, 0.50),
    "aendern": (0.48, 0.70, 1.00), "weg": (1.00, 0.52, 0.48), "fremd": (1.00, 0.52, 0.48),
    "offen": (1.00, 0.74, 0.35), "pruefen": (1.00, 0.74, 0.35), "ort": (0.48, 0.70, 1.00),
}  # fmt: skip


def _rund(cr, x, y, b, h, r):
    cr.new_sub_path()
    cr.arc(x + b - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + b - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


MINDESTHOEHE = 110


def aufteilen(platz, oben, unten):
    """
    Höhe des oberen Diagramms: so hoch wie sein Inhalt, der Rest gehört dem
    unteren. Reicht der Platz nicht, bekommt keines weniger als nötig oder die Hälfte.
    """
    oben, unten = max(MINDESTHOEHE, oben), max(MINDESTHOEHE, unten)
    if oben + unten <= platz or oben <= platz / 2:
        return int(oben)
    return int(max(platz / 2, platz - unten))


def passend(strecken, wert, seite):
    """
    Neue Stelle der Bildlaufleiste, damit die Strecken [(Anfang, Ende)] sichtbar sind.
    Passen nicht alle hinein, zählen die ersten: der Ort und seine nächsten Oberorte.
    Vom ersten, der nicht mehr passt, ist so viel wie möglich zu sehen.
    """
    platz = seite - 2 * RAND
    anfang, ende = strecken[0]
    for von, bis in strecken[1:]:
        if max(ende, bis) - min(anfang, von) > platz:
            if ende - anfang < platz:
                if von < anfang:
                    anfang = ende - platz
                else:
                    ende = anfang + platz
            break
        anfang, ende = min(anfang, von), max(ende, bis)
    if anfang - RAND < wert:
        return anfang - RAND
    return max(wert, min(ende + RAND - seite, anfang - RAND))


def ins_bild(fenster, schirm, breite, hoehe):
    """Ein gewachsenes Fenster nicht über den Bildschirmrand ragen lassen."""
    x, y = fenster.get_position()
    neu_x = max(schirm.x, min(x, schirm.x + schirm.width - breite))
    # 40: Titelleiste
    neu_y = max(schirm.y, min(y, schirm.y + schirm.height - hoehe - 40))
    if (neu_x, neu_y) != (x, y):
        fenster.move(neu_x, neu_y)


class Blase:
    """
    Kleines Fenster an einem Kasten, höchstens eines zugleich. Es hält die Maus nicht
    fest: Ein gewöhnliches Gtk.Popover verschluckt den nächsten Klick, auch den in
    anderen Fenstern von Gramps. Zu geht es mit Klick daneben, Esc oder Knopf.
    """

    offen = None

    def __init__(self, bild, schluessel, rechteck, inhalt):
        if Blase.offen:
            Blase.offen.schliesse()
        self.bild, self.schluessel = bild, schluessel
        self.popover = Gtk.Popover.new(bild.flaeche)
        self.popover.set_modal(False)
        self.popover.set_transitions_enabled(False)
        self.popover.set_pointing_to(rechteck)
        self.popover.add(inhalt)
        inhalt.show_all()
        self.oben = bild.flaeche.get_toplevel()
        # sieht jeden Mausklick im Fenster, bevor ihn der angeklickte Teil bekommt
        self.geste = Gtk.GestureMultiPress.new(self.oben)
        self.geste.set_button(0)
        self.geste.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        self.geste.connect("pressed", self._gedrueckt)
        self.taste = self.oben.connect("key-press-event", self._taste)
        self.weg = bild.flaeche.connect("unmap", lambda _f: self.schliesse())
        Blase.offen = self
        self.popover.popup()

    def schliesse(self):
        if self.popover is None:
            return
        popover, self.popover = self.popover, None
        if Blase.offen is self:
            Blase.offen = None
        self.geste.set_propagation_phase(Gtk.PropagationPhase.NONE)
        self.geste = None
        self.oben.disconnect(self.taste)
        self.bild.flaeche.disconnect(self.weg)
        popover.popdown()
        GLib.idle_add(popover.destroy)  # nicht mitten im Klick auf seinen Knopf

    def _taste(self, _fenster, ereignis):
        if ereignis.keyval != Gdk.KEY_Escape:
            return False
        self.schliesse()
        return True

    def _gedrueckt(self, geste, _anzahl, _x, _y):
        ereignis = geste.get_last_event(geste.get_current_sequence())
        ziel = Gtk.get_event_widget(ereignis) if ereignis else None
        if ziel and (ziel == self.popover or ziel.is_ancestor(self.popover)):
            return
        if ziel == self.bild.flaeche:
            # derselbe Kasten: nur schließen, nicht gleich wieder öffnen
            _da, x, y = ereignis.get_coords()
            if self.bild.finde(x, y) == ("ort", self.schluessel):
                self.bild.nur_schliessen = ereignis.get_time()
        # erst nach dem Klick, sonst kommt er beim angeklickten Kasten nicht an
        GLib.idle_add(self.schliesse)


class Anker:
    """Lässt eine Blase an einem Knopf statt an einem Kasten im Diagramm aufgehen."""

    def __init__(self, knopf):
        self.flaeche = knopf
        self.nur_schliessen = None

    def finde(self, _x, _y):
        return "ort", None

    def zeige(self, inhalt):
        """Blase öffnen; None, wenn derselbe Klick sie gerade geschlossen hat"""
        zeit, self.nur_schliessen = self.nur_schliessen, None
        if zeit is not None and 0 <= Gtk.get_current_event_time() - zeit < 1000:
            return None
        rechteck = Gdk.Rectangle()
        rechteck.width = self.flaeche.get_allocated_width()
        rechteck.height = self.flaeche.get_allocated_height()
        return Blase(self, None, rechteck, inhalt)


NACH_DOPPEL = 0.8  # s: ein Klick zu viel nach dem Doppelklick zählt nicht


ZIEHWEG = 8  # so weit bewegt sich die Maus, bis aus dem Klick ein Ziehen wird


class Diagramm:
    """
    Zeichenfläche mit Bildlaufleisten. Klicks melden bei_ort(Schlüssel, Rechteck),
    bei_zeile(Zeile), bei_doppel(Schlüssel) und bei_rechts(Schlüssel). Zieht der
    Benutzer einen Kasten auf einen anderen, kommt bei_ziehen(gezogener, Ziel).
    """

    def __init__(
        self, bei_ort=None, bei_zeile=None, bei_doppel=None, bei_rechts=None, bei_ziehen=None
    ):
        self.bei_ort, self.bei_zeile, self.bei_doppel = bei_ort, bei_zeile, bei_doppel
        self.bei_rechts, self.bei_ziehen = bei_rechts, bei_ziehen
        self._griff = None  # (Schlüssel, x, y), solange die Maustaste unten ist
        self._zug = None  # (x, y) der Maus, während ein Kasten gezogen wird
        self._faellig = None  # Klick, der erst beim Loslassen zählt
        self.knoten, self.kanten, self.wurzel = {}, [], None
        self.leertext = ""
        self.zoom, self.einpassen = 1.0, True
        self.kleinster_zoom = 0.8  # beim Einpassen; kleiner wird unlesbar
        self.dick = set()  # Linien, Orte und Zeiträume des Weges im gewählten Jahr
        self.weg, self.gilt = [], set()
        self.plan = None
        self._klick_wartet = None
        self._doppelt = -math.inf  # Zeitpunkt des letzten Doppelklicks
        self.nur_schliessen = None  # Zeitstempel des Klicks, der ein Fenster schloss
        self._weg_halten = False
        self.flaeche = Gtk.DrawingArea()
        self.flaeche.set_has_tooltip(True)
        self.flaeche.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.SCROLL_MASK
        )
        self.flaeche.connect("draw", self._zeichne)
        self.flaeche.connect("button-press-event", self._klick)
        self.flaeche.connect("button-release-event", self._losgelassen)
        self.flaeche.connect("motion-notify-event", self._zeiger)
        self.flaeche.connect("scroll-event", self._rad)
        self.flaeche.connect("query-tooltip", self._hinweis)
        self.widget = Gtk.ScrolledWindow()
        self.widget.set_shadow_type(Gtk.ShadowType.IN)
        self.widget.add(self.flaeche)
        self.widget.connect("size-allocate", self._neue_groesse)
        for leiste, balken in (
            (self.widget.get_hadjustment(), self.widget.get_hscrollbar()),
            (self.widget.get_vadjustment(), self.widget.get_vscrollbar()),
        ):
            leiste.connect("changed", self._neuer_umfang)
            balken.connect("button-press-event", self._selbst_verschoben)

    # --- Inhalt
    def setze(self, knoten, kanten, wurzel, leertext=""):
        """knoten: {Schlüssel: Knoten}, kanten: [(von, nach, [Zeile])]"""
        if wurzel != self.wurzel or not self.knoten:
            self.einpassen = True
            # erst nach der Größenverteilung stimmen die Bildlaufleisten
            GLib.idle_add(self._zur_wurzel)
        self.knoten, self.kanten, self.wurzel = knoten, kanten, wurzel
        if self._griff and self._griff[0] not in knoten:
            self._zug_beenden()
        self.leertext = leertext
        self.plan = None
        if knoten:
            groessen = {k: self._kasten_groesse(n) for k, n in knoten.items()}
            schilder = [(v, n) + self._schild_groesse(z) for v, n, z in kanten]
            self.plan = anordnen(groessen, schilder, wurzel)
        self._anpassen()

    def _anpassen(self):
        if self.plan and self.einpassen:
            platz_b = self.widget.get_allocated_width() - 4
            platz_h = self.widget.get_allocated_height() - 4
            if platz_b > 50 and platz_h > 50:
                passt = min(platz_b / self.plan[3], platz_h / self.plan[4])
                self.zoom = max(self.kleinster_zoom, min(1.0, passt))
        if self.plan:
            self.flaeche.set_size_request(
                math.floor(self.plan[3] * self.zoom), math.floor(self.plan[4] * self.zoom)
            )
        else:
            self.flaeche.set_size_request(-1, -1)
        self.flaeche.queue_draw()

    def wunschhoehe(self):
        """Höhe, in der alles ohne Bildlauf zu sehen ist."""
        if not self.plan:
            return 60
        zoom = self.zoom
        if self.einpassen:
            platz = self.widget.get_allocated_width() - 4
            passt = platz / self.plan[3] if platz > 50 else 1.0
            zoom = max(self.kleinster_zoom, min(1.0, passt))
        # Platz für die waagerechte Bildlaufleiste
        breiter = self.plan[3] * zoom > self.widget.get_allocated_width() - 4
        return math.ceil(self.plan[4] * zoom) + (22 if breiter else 6)

    def wunschbreite(self):
        """Breite, in der alles unverkleinert und ohne Bildlauf zu sehen ist."""
        if not self.plan:
            return 0
        # 22: Platz für die senkrechte Bildlaufleiste
        return math.ceil(self.plan[3] * (1.0 if self.einpassen else self.zoom)) + 22

    def _zur_wurzel(self):
        """Den gewählten Ort in den sichtbaren Bereich holen."""
        if self.plan:
            _x, y, _b, h = self.plan[0][self.wurzel]
            leiste = self.widget.get_vadjustment()
            if leiste is None:  # Fenster inzwischen geschlossen
                return False
            leiste.set_value((y + h / 2) * self.zoom - leiste.get_page_size() / 2)
            self.zeige_weg()
        return False

    def zeige_weg(self):
        """Den dick gezeichneten Weg ins Bild holen, so wenig wie möglich verschieben."""
        leisten = self.widget.get_hadjustment(), self.widget.get_vadjustment()
        if not self.plan or not self.weg or None in leisten:  # None: Fenster geschlossen
            return
        self._weg_halten = True
        kaesten = [self.plan[0][k] for k in self.weg]
        for stelle, leiste in enumerate(leisten):
            seite = leiste.get_page_size()
            wert = passend(
                [(k[stelle] * self.zoom, (k[stelle] + k[stelle + 2]) * self.zoom)
                 for k in kaesten],
                leiste.get_value(), seite,
            )  # fmt: skip
            leiste.set_value(max(0, min(wert, leiste.get_upper() - seite)))

    def _neue_groesse(self, _widget, _platz):
        if self.einpassen:
            # nicht während der Größenverteilung selbst ändern
            GLib.idle_add(self._anpassen)

    def _neuer_umfang(self, _leiste):
        """Inhalt oder Fenster hat eine andere Größe: den Weg im Bild behalten."""
        if self._weg_halten:
            GLib.idle_add(self._halte_weg)

    def _halte_weg(self):
        if self._weg_halten:
            self.zeige_weg()
        return False

    def _selbst_verschoben(self, *_args):
        """Der Benutzer sieht sich etwas anderes an: Ausschnitt nicht mehr ändern."""
        self._weg_halten = False
        return False

    def vergroessern(self, faktor):
        self._selbst_verschoben()
        self.einpassen = False
        self.zoom = max(0.3, min(2.5, self.zoom * faktor))
        self._anpassen()

    def alles_zeigen(self):
        self.einpassen = True
        self._anpassen()

    def hervorheben(self, tag):
        """
        Den Weg fett zeichnen, der an diesem Tag gilt; liefert seine Ortsnamen.
        Passen mehrere Einträge, zählt wie in Gramps der erste (Rang).
        """
        self.dick, self.gilt, weg, vermerke = set(), set(), [], [""]
        ort = self.wurzel if self.knoten else None
        while ort is not None:
            weg.append(ort)
            passend = [
                (zeile.rang, nummer, nach, zeile)
                for nummer, (von, nach, zeilen) in enumerate(self.kanten)
                for zeile in zeilen
                if von == ort
                and zeile.zeit
                and (zeile.zeit[0] is None or zeile.zeit[0] <= tag)
                and (zeile.zeit[1] is None or tag <= zeile.zeit[1])
            ]
            if not passend:
                break
            _rang, nummer, nach, zeile = min(passend, key=lambda p: p[:2])
            if nach in weg:
                break
            self.dick.add(nummer)
            self.gilt.add(id(zeile))
            vermerke.append(" (%s)" % zeile.vermerk if zeile.vermerk else "")
            ort = nach
        self.weg = weg if self.dick else []
        self.flaeche.queue_draw()
        return [self.knoten[ort].titel + zusatz for ort, zusatz in zip(weg, vermerke)]

    # --- Maße
    def _schrift(self, text, breite=None, fett=False, klein=False):
        layout = self.flaeche.create_pango_layout("")
        text = html.escape(text)
        if klein:
            text = "<small>%s</small>" % text
        layout.set_markup("<b>%s</b>" % text if fett else text, -1)
        if breite:
            layout.set_width(breite * Pango.SCALE)
            layout.set_wrap(Pango.WrapMode.WORD_CHAR)
        return layout

    def _kasten_texte(self, knoten):
        return [self._schrift(knoten.titel, 190, fett=True)] + [
            self._schrift(z, 190, klein=True) for z in knoten.zeilen
        ]

    def _kasten_groesse(self, knoten):
        masse = [t.get_pixel_size() for t in self._kasten_texte(knoten)]
        return max(80, max(m[0] for m in masse) + 20), sum(m[1] for m in masse) + 12

    def _schild_groesse(self, zeilen):
        weite = hoehe = 0
        for zeile in zeilen:
            b, h = self._schrift(zeile.text, 230, klein=True).get_pixel_size()
            weite = max(weite, b + (KASTEN if zeile.haken is not None else 0))
            hoehe += max(h, 14) + 4
        return weite + 12, hoehe + 2

    def _zeilen_orte(self):
        """[(Zeile, Linie, x, y, Breite, Höhe)] aller Beschriftungszeilen."""
        for nummer, (x, y, b, _h) in self.plan[1].items():
            oben = y + 1
            for zeile in self.kanten[nummer][2]:
                hoehe = (
                    max(self._schrift(zeile.text, 230, klein=True).get_pixel_size()[1], 14)
                    + 4
                )
                yield zeile, nummer, x, oben, b, hoehe
                oben += hoehe

    # --- Zeichnen
    def _farben(self):
        stil = self.flaeche.get_style_context()
        text = stil.get_color(Gtk.StateFlags.NORMAL)
        dunkel = 0.3 * text.red + 0.6 * text.green + 0.1 * text.blue > 0.5
        gefunden, grund = stil.lookup_color("theme_base_color")
        if gefunden:
            grund = (grund.red, grund.green, grund.blue)
        else:
            grund = (0.16, 0.17, 0.18) if dunkel else (1, 1, 1)
        return (text.red, text.green, text.blue), grund, DUNKEL if dunkel else HELL

    @staticmethod
    def _misch(farbe, grund, anteil):
        return tuple(f * anteil + g * (1 - anteil) for f, g in zip(farbe, grund))

    def _zeichne(self, _flaeche, cr):
        text, grund, farben = self._farben()
        cr.set_source_rgb(*grund)
        cr.paint()
        if not self.plan:
            cr.set_source_rgb(*self._misch(text, grund, 0.75))
            cr.move_to(RAND, RAND)
            breite = max(200, self.flaeche.get_allocated_width() - 2 * RAND)
            PangoCairo.show_layout(cr, self._schrift(self.leertext, breite))
            return True
        cr.scale(self.zoom, self.zoom)
        kaesten, schilder, wege, _b, _h = self.plan
        # der Weg des gewählten Jahres zuletzt, damit ihn nichts überdeckt
        reihenfolge = sorted(range(len(self.kanten)), key=lambda n: n in self.dick)
        for nummer in reihenfolge:
            _von, nach, zeilen = self.kanten[nummer]
            dick = nummer in self.dick
            staerkste = next((z for z in zeilen if z.art != "vorhanden"), zeilen[0])
            matt = (
                staerkste.haken is False
                or self.knoten[_von].blass
                or self.knoten[nach].blass
            )
            self._linie(
                cr, wege[nummer],
                self._misch(farben[staerkste.art], grund, 0.55 if matt and not dick else 1),
                5 if dick else 1.4,
                not dick and (matt or staerkste.art in ("weg", "offen")),
            )  # fmt: skip
        for nummer, (x, y, b, h) in schilder.items():
            _rund(cr, x, y, b, h, 5)
            cr.set_source_rgb(*grund)
            cr.fill_preserve()
            art = next((z.art for z in self.kanten[nummer][2] if z.art != "vorhanden"),
                       "vorhanden")  # fmt: skip
            cr.set_source_rgb(*self._misch(farben[art], grund, 0.12))
            cr.fill_preserve()
            cr.set_source_rgb(*self._misch(farben[art], grund, 0.6))
            cr.set_line_width(2.4 if nummer in self.dick else 0.8)
            cr.stroke()
        for zeile, _nummer, x, y, b, h in self._zeilen_orte():
            links = x + 6
            if id(zeile) in self.gilt:
                _rund(cr, x + 2, y + 0.5, b - 4, h - 1, 4)
                cr.set_source_rgb(*self._misch(farben[zeile.art], grund, 0.38))
                cr.fill()
            if zeile.haken is not None:
                self._haken(cr, links, y + h / 2 - 5.5, zeile.haken, farben[zeile.art])
                links += KASTEN
            cr.set_source_rgb(*text)
            cr.move_to(links, y + 2)
            PangoCairo.show_layout(cr, self._schrift(zeile.text, 230, klein=True))
        for schluessel, (x, y, b, h) in kaesten.items():
            knoten = self.knoten[schluessel]
            farbe = farben[knoten.art]
            _rund(cr, x, y, b, h, 7)
            cr.set_source_rgb(*self._misch(farbe, grund, 0.24 if knoten.art == "ort" else 0.11))
            cr.fill_preserve()
            dick = schluessel in self.weg
            matt = knoten.blass and not dick
            cr.set_source_rgb(*self._misch(farbe, grund, 0.6 if matt else 1))
            cr.set_line_width(3.4 if dick else 2.2 if knoten.art == "ort" else 1.3)
            cr.set_dash([5, 4] if knoten.blass else [])
            cr.stroke()
            cr.set_dash([])
            cr.set_source_rgb(*self._misch(text, grund, 0.75 if knoten.blass else 1))
            oben = y + 6
            for layout in self._kasten_texte(knoten):
                cr.move_to(x + 10, oben)
                PangoCairo.show_layout(cr, layout)
                oben += layout.get_pixel_size()[1]
        if self._zug:
            self._zeichne_zug(cr, text, grund, farben)
        return True

    def _zeichne_zug(self, cr, text, grund, farben):
        """Der gezogene Kasten hängt an der Maus, das Ziel ist hervorgehoben."""
        ziel = self._zugziel()
        if ziel is not None:
            x, y, b, h = self.plan[0][ziel]
            _rund(cr, x - 4, y - 4, b + 8, h + 8, 9)
            cr.set_source_rgb(*farben["neu"])
            cr.set_line_width(4)
            cr.stroke()
        titel = _("“%s”") % self.knoten[self._griff[0]].titel
        if ziel is not None:
            titel += _("\nmerge with “%s”") % self.knoten[ziel].titel
        layout = self._schrift(titel, 230, fett=True)
        b, h = layout.get_pixel_size()
        x, y = self._zug[0] / self.zoom + 12, self._zug[1] / self.zoom + 12
        # am Rand auf die andere Seite der Maus, sonst wäre der Text abgeschnitten
        if x + b + 20 > self.flaeche.get_allocated_width() / self.zoom:
            x = max(0, x - b - 44)
        if y + h + 12 > self.flaeche.get_allocated_height() / self.zoom:
            y = max(0, y - h - 36)
        _rund(cr, x, y, b + 20, h + 12, 7)
        cr.set_source_rgba(*grund, 0.92)
        cr.fill_preserve()
        cr.set_source_rgb(*farben["neu" if ziel is not None else "ort"])
        cr.set_line_width(2)
        cr.stroke()
        cr.set_source_rgb(*text)
        cr.move_to(x + 10, y + 6)
        PangoCairo.show_layout(cr, layout)

    @staticmethod
    def _linie(cr, punkte, farbe, dicke, gestrichelt):
        if len(punkte) < 2:
            return
        cr.set_source_rgb(*farbe)
        cr.set_line_width(dicke)
        cr.set_dash([6, 4] if gestrichelt else [])
        cr.move_to(*punkte[0])
        for (x1, y1), (x2, y2) in zip(punkte, punkte[1:]):
            mitte = (x1 + x2) / 2
            cr.curve_to(mitte, y1, mitte, y2, x2, y2)
        cr.stroke()
        cr.set_dash([])
        x, y = punkte[-1]
        halb = 7 if dicke > 3 else 4
        zurueck = halb + 3 if punkte[-2][0] <= x else -halb - 3
        cr.move_to(x, y)
        cr.line_to(x - zurueck, y - halb)
        cr.line_to(x - zurueck, y + halb)
        cr.close_path()
        cr.fill()

    @staticmethod
    def _haken(cr, x, y, an, farbe):
        cr.set_source_rgb(*farbe)
        cr.set_line_width(1.3)
        _rund(cr, x, y, 11, 11, 2.5)
        cr.stroke()
        if an:
            cr.set_line_width(2.2)
            cr.move_to(x + 2.3, y + 5.6)
            cr.line_to(x + 4.8, y + 8.2)
            cr.line_to(x + 9, y + 2.8)
            cr.stroke()

    # --- Maus
    def finde(self, x, y):
        """('zeile', Zeile), ('ort', Schlüssel) oder None an dieser Stelle."""
        if not self.plan:
            return None
        x, y = x / self.zoom, y / self.zoom
        for zeile, _nummer, zx, zy, b, h in self._zeilen_orte():
            if zx <= x <= zx + b and zy <= y <= zy + h:
                return "zeile", zeile
        for schluessel, (kx, ky, b, h) in self.plan[0].items():
            if kx <= x <= kx + b and ky <= y <= ky + h:
                return "ort", schluessel
        return None

    def _klick(self, _flaeche, ereignis):
        self._selbst_verschoben()
        ziel = self.finde(ereignis.x, ereignis.y)
        if ziel and ziel[0] == "ort" and ereignis.button == 3 and self.bei_rechts:
            if ereignis.type == Gdk.EventType.BUTTON_PRESS:
                self._klick_abbrechen()
                self.bei_rechts(ziel[1])
            return True
        if not ziel or ereignis.button != 1:
            return False
        art, wert = ziel
        self._zug_beenden()
        # „Lücke“ hat ein Tupel als Schlüssel und ist kein Ort
        if art == "ort" and self.bei_ziehen and isinstance(wert, str):
            if ereignis.type == Gdk.EventType.BUTTON_PRESS:
                self._griff = wert, ereignis.x, ereignis.y
        if art == "zeile":
            # ein Doppelklick meldet den zweiten Klick zusätzlich, nicht doppelt zählen
            if (
                ereignis.type == Gdk.EventType.BUTTON_PRESS
                and wert.klickbar
                and self.bei_zeile
            ):
                self.bei_zeile(wert)
        elif ereignis.type == Gdk.EventType.DOUBLE_BUTTON_PRESS:
            self._klick_abbrechen()
            self._doppelt = time.monotonic()
            if self.bei_doppel:
                self.bei_doppel(wert)
        elif ereignis.type == Gdk.EventType.BUTTON_PRESS and self.bei_ort:
            # kurz warten: ein Doppelklick soll das kleine Fenster nicht öffnen
            self._klick_abbrechen()
            if ereignis.time == self.nur_schliessen or time.monotonic() - self._doppelt < NACH_DOPPEL:
                return True
            self._klick_wartet = GLib.timeout_add(280, self._einfacher_klick, wert)
        return True

    def _klick_abbrechen(self):
        if self._klick_wartet:
            GLib.source_remove(self._klick_wartet)
            self._klick_wartet = None

    def _einfacher_klick(self, schluessel):
        self._klick_wartet = None
        if self._griff:  # Taste noch unten: Es kann noch ein Ziehen werden
            self._faellig = schluessel
            return False
        if self.plan and schluessel in self.knoten and self.flaeche.get_mapped():
            self.bei_ort(schluessel, self.rechteck(schluessel))
        return False

    # --- Ziehen
    def _zugziel(self):
        """Kasten unter der Maus, mit dem sich der gezogene zusammenführen lässt"""
        if not self._zug or not self.plan:
            return None
        x, y = (w / self.zoom for w in self._zug)
        return next(
            (
                k for k, (kx, ky, b, h) in self.plan[0].items()
                if kx <= x <= kx + b and ky <= y <= ky + h
                and k != self._griff[0] and isinstance(k, str)
            ),
            None,
        )  # fmt: skip

    def _zug_beenden(self):
        war = self._zug is not None
        self._griff = self._zug = self._faellig = None
        if war:
            self.flaeche.queue_draw()

    def _ziehe(self, ereignis):
        """Mausbewegung mit gedrückter Taste; True, solange gezogen wird"""
        if not self._griff:
            return False
        if not ereignis.state & Gdk.ModifierType.BUTTON1_MASK:
            self._zug_beenden()  # Loslassen kam nicht an
            return False
        _wer, x, y = self._griff
        if self._zug is None:
            if max(abs(ereignis.x - x), abs(ereignis.y - y)) < ZIEHWEG:
                return False
            self._klick_abbrechen()
            self._faellig = None
            self._zeige_zeiger("grabbing")
            GLib.timeout_add(40, self._rolle_beim_ziehen)
        self._zug = ereignis.x, ereignis.y
        self.flaeche.queue_draw()
        return True

    def _rolle_beim_ziehen(self):
        """Am Rand weiterblättern, damit auch entfernte Kästen erreichbar sind"""
        leisten = self.widget.get_hadjustment(), self.widget.get_vadjustment()
        if not self._zug or None in leisten:  # None: Fenster inzwischen geschlossen
            return False
        neu = []
        for leiste, stelle in zip(leisten, self._zug):
            alt, seite = leiste.get_value(), leiste.get_page_size()
            schritt = -14 if stelle < alt + 24 else 14 if stelle > alt + seite - 24 else 0
            leiste.set_value(max(0, min(alt + schritt, leiste.get_upper() - seite)))
            neu.append(stelle + leiste.get_value() - alt)
        if tuple(neu) != self._zug:
            self._zug = tuple(neu)
            self.flaeche.queue_draw()
        return True

    def _losgelassen(self, _flaeche, ereignis):
        if ereignis.button != 1 or not self._griff:
            return False
        quelle, faellig = self._griff[0], self._faellig
        gezogen = self._zug is not None
        if gezogen:
            self._zug = ereignis.x, ereignis.y
        ziel = self._zugziel()
        self._zug_beenden()
        if gezogen:
            self._zeige_zeiger(None)
            if ziel is not None:
                # erst die Maus freigeben, dann das Fenster mit der Frage öffnen
                GLib.idle_add(lambda: self.bei_ziehen(quelle, ziel) and False)
        elif faellig is not None:
            self._einfacher_klick(faellig)
        return True

    def _zeige_zeiger(self, name):
        fenster = self.flaeche.get_window()
        if fenster:
            fenster.set_cursor(
                Gdk.Cursor.new_from_name(self.flaeche.get_display(), name) if name else None
            )

    def rechteck(self, schluessel):
        flaeche = Gdk.Rectangle()
        flaeche.x, flaeche.y, flaeche.width, flaeche.height = (
            int(w * self.zoom) for w in self.plan[0][schluessel]
        )
        return flaeche

    def _zeiger(self, _flaeche, ereignis):
        if self._ziehe(ereignis):
            return True
        ziel = self.finde(ereignis.x, ereignis.y)
        klickbar = ziel and (
            (ziel[0] == "ort" and (self.bei_ort or self.bei_doppel))
            or (ziel[0] == "zeile" and ziel[1].klickbar)
        )
        self._zeige_zeiger("pointer" if klickbar else None)
        return False

    def _rad(self, _flaeche, ereignis):
        self._selbst_verschoben()
        if not ereignis.state & Gdk.ModifierType.CONTROL_MASK:
            return False
        hoch = ereignis.direction == Gdk.ScrollDirection.UP
        if ereignis.direction == Gdk.ScrollDirection.SMOOTH:
            hoch = ereignis.delta_y < 0
        self.vergroessern(1.15 if hoch else 1 / 1.15)
        return True

    def _hinweis(self, _flaeche, x, y, _tastatur, fenster):
        ziel = None if self._zug else self.finde(x, y)
        if not ziel:
            return False
        text = ziel[1].hinweis if ziel[0] == "zeile" else self.knoten[ziel[1]].hinweis
        if text:
            fenster.set_text(text)
        return bool(text)
