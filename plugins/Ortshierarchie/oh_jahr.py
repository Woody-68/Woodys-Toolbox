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
"""Jahresfenster: klappt am Jahresfeld auf und läuft beim Zeigen nach oben und unten.

`tempo` und `Lauf` rechnen ohne GTK, `Jahresfenster` zeichnet.
"""

import math
import time

from gi.repository import Gdk, GLib, Gtk, PangoCairo

DANEBEN = 5  # Jahre über und unter der Mitte
ZEILE = 24
RUHE = 0.6  # Zeilen um die Mitte, in denen nichts läuft
VERZUG = 250  # ms, damit bloßes Darüberfahren nichts öffnet
VORSCHAU = 0.12  # s zwischen zwei Vorschauen im Diagramm


def tempo(abstand):
    """Jahre je Sekunde bei so vielen Zeilen Abstand zur Mitte (negativ: nach oben)."""
    weit = min(abs(abstand), DANEBEN + 0.5) - RUHE
    if weit <= 0:
        return 0.0
    return math.copysign(0.6 * weit + 1.1 * weit**2.1, abstand)


class Lauf:
    """Die Liste der Jahre: Welches steht in der Mitte, welches unter der Maus?"""

    def __init__(self, jahr, kleinstes, groesstes):
        self.stelle = float(jahr)
        self.grenzen = (kleinstes, groesstes)

    @property
    def jahr(self):
        return int(math.floor(self.stelle + 0.5))

    def _setze(self, stelle):
        self.stelle = min(max(stelle, self.grenzen[0]), self.grenzen[1])

    def weiter(self, abstand, sekunden):
        """Einen Takt weiterlaufen; True, wenn sich etwas bewegt hat."""
        vorher, schnell = self.stelle, tempo(abstand)
        if schnell:
            self._setze(self.stelle + schnell * sekunden)
        else:  # in Ruhe rastet das nächste Jahr in der Mitte ein
            rest = self.jahr - self.stelle
            weg = min(abs(rest), 4 * sekunden)
            self.stelle = float(self.jahr) if weg == abs(rest) else (
                self.stelle + math.copysign(weg, rest)
            )  # fmt: skip
        return self.stelle != vorher

    def springe(self, schritte):
        self._setze(float(self.jahr + schritte))

    def unter(self, abstand):
        """Jahr, das so viele Zeilen von der Mitte entfernt steht, oder None"""
        jahr = int(math.floor(self.stelle + abstand + 0.5))
        return jahr if self.grenzen[0] <= jahr <= self.grenzen[1] else None


class Jahresfenster:
    """
    Gehört zu einem Gtk.SpinButton. Ein Klick übernimmt das Jahr unter der Maus,
    Verlassen lässt das alte stehen. bei_vorschau(Jahr) meldet währenddessen die Mitte.
    """

    def __init__(self, feld, bei_vorschau):
        self.feld, self.bei_vorschau = feld, bei_vorschau
        self.fenster = self.lauf = None
        self._wartet = self._takt = None
        self._gesperrt = False  # bis die Maus das Feld verlassen hat
        feld.add_events(
            Gdk.EventMask.ENTER_NOTIFY_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        feld.connect("enter-notify-event", self._am_feld)
        feld.connect("motion-notify-event", self._am_feld)
        feld.connect("leave-notify-event", self._vom_feld)
        feld.connect("key-press-event", self._taste)
        feld.connect("unmap", lambda _f: self.schliesse())
        feld.connect("destroy", lambda _f: self.schliesse())

    # --- Feld
    def _zahlenfeld(self):
        """Fläche der Ziffern (ohne die Knöpfe − und +) auf dem Bildschirm."""
        fenster = self.feld.get_window()
        platz = self.feld.get_allocation()
        _da, links, oben = fenster.get_origin()
        if not self.feld.get_has_window():
            links, oben = links + platz.x, oben + platz.y
        # die Ziffern enden, wo der erste Knopf beginnt
        knoepfe = [
            teil.get_origin()[1] - links
            for teil in fenster.get_children()
            if teil.is_visible() and oben <= teil.get_origin()[2] < oben + platz.height
        ]
        knoepfe = [x for x in knoepfe if platz.width / 4 < x < platz.width]
        return links, oben, min(knoepfe, default=platz.width), platz.height

    def _am_feld(self, _feld, ereignis):
        links, _oben, breite, _hoehe = self._zahlenfeld()
        if links <= ereignis.x_root < links + breite:
            if not (self._gesperrt or self._wartet or self.fenster):
                self._wartet = GLib.timeout_add(VERZUG, self._nach_verzug)
        else:
            self._nicht_oeffnen()
        return False

    def _vom_feld(self, _feld, ereignis):
        if ereignis.detail != Gdk.NotifyType.INFERIOR and not self.fenster:
            self._gesperrt = False
            self._nicht_oeffnen()
        return False

    def _nicht_oeffnen(self):
        if self._wartet:
            GLib.source_remove(self._wartet)
            self._wartet = None

    def _nach_verzug(self):
        self._wartet = None
        self.oeffne()
        return False

    def _taste(self, _feld, _ereignis):
        """Wer tippt, will seine Ziffern sehen."""
        self._nicht_oeffnen()
        self._gesperrt = True
        if self.fenster:
            self.schliesse()
        return False

    # --- Fenster
    def oeffne(self):
        if self.fenster or not self.feld.get_mapped():
            return
        kleinstes, groesstes = self.feld.get_range()
        self.lauf = Lauf(self.feld.get_value_as_int(), int(kleinstes), int(groesstes))
        self._gemeldet, self._zuletzt = self.lauf.jahr, 0.0
        links, oben, breite, hoehe = self._zahlenfeld()
        self.breite = max(breite, 72)
        self.hoehe = (2 * DANEBEN + 1) * ZEILE
        self.fenster = Gtk.Window(type=Gtk.WindowType.POPUP)
        self.fenster.set_transient_for(self.feld.get_toplevel())
        self.fenster.set_type_hint(Gdk.WindowTypeHint.DROPDOWN_MENU)
        self.flaeche = Gtk.DrawingArea()
        self.flaeche.set_size_request(self.breite, self.hoehe)
        self.flaeche.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.SCROLL_MASK
        )
        self.flaeche.connect("draw", self._zeichne)
        self.flaeche.connect("button-press-event", self._klick)
        self.flaeche.connect("scroll-event", self._rad)
        self.fenster.add(self.flaeche)
        # die Mitte liegt genau über dem Feld, der Bildschirmrand geht vor
        oben += (hoehe - self.hoehe) // 2
        schirm = self.feld.get_display().get_monitor_at_window(self.feld.get_window())
        rand = schirm.get_workarea()
        oben = max(rand.y, min(oben, rand.y + rand.height - self.hoehe))
        self.fenster.move(links, oben)
        self.fenster.show_all()
        self._anfang = self._maus()
        self._bereit = False
        self._zeit = time.monotonic()
        self._takt = GLib.timeout_add(20, self._weiter)

    def _maus(self):
        """Stelle der Maus im Fenster oder None, wenn sie außerhalb ist."""
        fenster = self.flaeche.get_window()
        zeiger = self.feld.get_display().get_default_seat().get_pointer()
        _fenster, x, y, _tasten = fenster.get_device_position(zeiger)
        drin = 0 <= x < self.breite and 0 <= y < self.hoehe
        return (x, y) if drin else None

    def abstand(self, y):
        """Zeilen zwischen dieser Höhe und der Mitte."""
        return (y - self.hoehe / 2) / ZEILE

    def _weiter(self):
        maus = self._maus()
        if maus is None:
            self._takt = None
            self.schliesse()
            return False
        jetzt = time.monotonic()
        self._schritt(maus[1], min(jetzt - self._zeit, 0.1), jetzt)
        self._zeit = jetzt
        return True

    def _schritt(self, y, sekunden, jetzt):
        abstand = self.abstand(y)
        # am Bildschirmrand liegt die Maus beim Öffnen nicht in der Mitte:
        # erst loslaufen, wenn sie sich bewegt hat
        if abs(abstand) <= RUHE or not self._anfang or abs(y - self._anfang[1]) > ZEILE / 2:
            self._bereit = True
        self.lauf.weiter(abstand if self._bereit else 0, sekunden)
        self.flaeche.queue_draw()
        if self.lauf.jahr != self._gemeldet and jetzt - self._zuletzt >= VORSCHAU:
            self._gemeldet, self._zuletzt = self.lauf.jahr, jetzt
            self.bei_vorschau(self.lauf.jahr)

    def _klick(self, _flaeche, ereignis):
        if ereignis.button == 1:
            jahr = self.lauf.unter(self.abstand(ereignis.y))
            if jahr is not None:
                self.schliesse(jahr)
        return True

    def _rad(self, _flaeche, ereignis):
        hoch = ereignis.direction == Gdk.ScrollDirection.UP
        if ereignis.direction == Gdk.ScrollDirection.SMOOTH:
            hoch = ereignis.delta_y < 0
        self.lauf.springe(-1 if hoch else 1)
        return True

    def schliesse(self, jahr=None):
        """Mit Jahr: übernehmen. Ohne: das bisherige gilt weiter."""
        self._nicht_oeffnen()
        if self._takt:
            GLib.source_remove(self._takt)
            self._takt = None
        if not self.fenster:
            return
        if jahr is not None and self._ueber_feld():
            self._gesperrt = True  # nicht gleich wieder aufklappen
        fenster, self.fenster = self.fenster, None
        fenster.destroy()
        if jahr is not None and jahr != self.feld.get_value_as_int():
            self.feld.set_value(jahr)  # meldet sich über value-changed
        elif self._gemeldet != self.feld.get_value_as_int():
            self.bei_vorschau(self.feld.get_value_as_int())

    def _ueber_feld(self):
        zeiger = self.feld.get_display().get_default_seat().get_pointer()
        _schirm, x, y = zeiger.get_position()
        links, oben, breite, hoehe = self._zahlenfeld()
        return links <= x < links + breite and oben <= y < oben + hoehe

    def _zeichne(self, _flaeche, cr):
        stil = self.feld.get_style_context()

        def farbe(name, ersatz):
            da, wert = stil.lookup_color(name)
            return (wert.red, wert.green, wert.blue) if da else ersatz

        grund = farbe("theme_base_color", (1, 1, 1))
        text = farbe("theme_text_color", (0.1, 0.1, 0.1))
        wahl = farbe("theme_selected_bg_color", (0.2, 0.45, 0.8))
        wahl_text = farbe("theme_selected_fg_color", (1, 1, 1))
        cr.set_source_rgb(*grund)
        cr.paint()
        mitte = self.hoehe / 2
        cr.set_source_rgb(*wahl)
        cr.rectangle(0, mitte - ZEILE / 2, self.breite, ZEILE)
        cr.fill()
        for jahr in range(self.lauf.jahr - DANEBEN - 1, self.lauf.jahr + DANEBEN + 2):
            if not self.lauf.grenzen[0] <= jahr <= self.lauf.grenzen[1]:
                continue
            weit = jahr - self.lauf.stelle
            layout = self.flaeche.create_pango_layout("")
            layout.set_markup("<b>%d</b>" % jahr if jahr == self.lauf.jahr else str(jahr), -1)
            b, h = layout.get_pixel_size()
            blass = max(0.35, 1 - abs(weit) / (DANEBEN + 3))
            # im blauen Balken hell, darüber und darunter in Textfarbe
            for start, ende, ton in (
                (0, mitte - ZEILE / 2, (*text, blass)),
                (mitte - ZEILE / 2, mitte + ZEILE / 2, (*wahl_text, 1)),
                (mitte + ZEILE / 2, self.hoehe, (*text, blass)),
            ):
                cr.save()
                cr.rectangle(0, start, self.breite, ende - start)
                cr.clip()
                cr.set_source_rgba(*ton)
                cr.move_to((self.breite - b) / 2, mitte + weit * ZEILE - h / 2)
                PangoCairo.show_layout(cr, layout)
                cr.restore()
        cr.set_source_rgba(*text, 0.45)
        cr.set_line_width(1)
        cr.rectangle(0.5, 0.5, self.breite - 1, self.hoehe - 1)
        cr.stroke()
        return True
