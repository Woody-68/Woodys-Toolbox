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
"""Fenster „Verbindungen“: ein Ort mit allen Ober- und Unterorten, wie sie in Gramps stehen."""

import time

from gi.repository import GLib, Gtk

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.errors import WindowActiveError
from gramps.gui.editors import EditPlace
from gramps.gui.managedwindow import ManagedWindow

import oh_ansicht as ansicht
import oh_kern as kern
import oh_menue as menue
from oh_diagramm import Diagramm, ins_bild

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

OFFENE = {}  # Handle: Fenster
WENIGE, VIELE = 30, 300  # Unterorte zunächst und nach „weitere“
ANTEIL = 0.85  # so viel vom Bildschirm darf das Fenster höchstens einnehmen


def zeige(dbstate, uistate, handle, track=()):
    """Fenster für diesen Ort öffnen oder das vorhandene nach vorn holen."""
    if handle in OFFENE:
        OFFENE[handle].window.present()
    elif kern.ort(dbstate.db, handle):
        Verbindungen(dbstate, uistate, handle, list(track))


class Verbindungen(ManagedWindow):
    def __init__(self, dbstate, uistate, handle, track):
        self.dbstate, self.uistate = dbstate, uistate
        self.place, self.grenze = handle, WENIGE
        ManagedWindow.__init__(self, uistate, track, self)
        fenster = Gtk.Window()
        self.set_window(fenster, None, _("Connections"))
        self.bild = Diagramm(
            bei_ort=self._angeklickt,
            bei_doppel=self._bearbeite,
            bei_rechts=lambda h: isinstance(h, str)
            and zeige(self.dbstate, self.uistate, h, self.track),
        )
        self.bild.kleinster_zoom = 1.0  # Kästen behalten ihre Größe, das Fenster folgt
        self.bild.widget.set_propagate_natural_width(True)
        self.bild.widget.set_propagate_natural_height(True)
        self.text = Gtk.Label(xalign=0)
        self.text.set_line_wrap(True)
        self.text.set_width_chars(40)
        self.text.set_max_width_chars(60)
        self.unterorte = Gtk.CheckButton(label=_("Also show smaller places belonging to it"))
        self.unterorte.set_active(True)
        self.unterorte.connect("toggled", lambda _k: self.zeichne())
        kopf = Gtk.Box(spacing=6)
        kopf.pack_start(self.text, True, True, 0)
        kopf.pack_end(self.unterorte, False, False, 0)
        fuss = Gtk.Box(spacing=6)
        for text, tun in (
            (_("Edit place …"), lambda _k: self._bearbeite(self.place)),
            (
                _("Open in Place Hierarchy …"),
                lambda _k: menue.oeffne(self.dbstate, self.uistate, self.place),
            ),
        ):
            fuss.pack_start(self._knopf(text, tun), False, False, 0)
        for text, tun in (
            (_("Close"), self.close),
            (_("Normal size"), lambda _k: self.bild.alles_zeigen()),
            ("+", lambda _k: self.bild.vergroessern(1.2)),
            ("−", lambda _k: self.bild.vergroessern(1 / 1.2)),
        ):
            fuss.pack_end(self._knopf(text, tun), False, False, 0)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(10)
        box.pack_start(kopf, False, False, 0)
        box.pack_start(self.bild.widget, True, True, 0)
        box.pack_start(fuss, False, False, 0)
        fenster.add(box)
        box.show_all()
        self.box = box
        self._wartet = False
        self._groesse, self._gesetzt = None, 0.0  # zuletzt selbst eingestellt
        self._db = dbstate.db
        self._signal = dbstate.connect("database-changed", lambda *_a: self.close())
        self._ort_signale = [
            self._db.connect("place-" + art, self._geaendert)
            for art in ("add", "update", "delete", "rebuild")
        ]
        OFFENE[handle] = self
        self.zeichne()
        self.show()
        GLib.idle_add(self._ins_bild)

    @staticmethod
    def _knopf(text, tun):
        knopf = Gtk.Button(label=text)
        knopf.connect("clicked", tun)
        return knopf

    def build_menu_names(self, _obj):
        # Das zweite Feld erlaubt Unterfenster (Ortseditor)
        return (_("Connections"), _("Connections"))

    def close(self, *obj):
        if self._signal is None:
            return
        self.dbstate.disconnect(self._signal)
        self._signal = None
        for signal in self._ort_signale:
            self._db.disconnect(signal)
        for handle in [h for h, f in OFFENE.items() if f is self]:
            del OFFENE[handle]
        ManagedWindow.close(self, *obj)

    def _geaendert(self, *_args):
        if not self._wartet:
            self._wartet = True
            GLib.idle_add(self._neu_zeichnen)

    def _neu_zeichnen(self):
        self._wartet = False
        if self._signal is not None:
            self.zeichne()
        return False

    def zeichne(self):
        place = kern.ort(self._db, self.place)
        if place is None:
            self.bild.setze({}, [], None, _("This place no longer exists."))
            self.text.set_text("")
            return
        knoten, kanten, oben, unten = ansicht.verbindungen(
            self._db, self.place, self.grenze if self.unterorte.get_active() else 0
        )
        self.bild.setze(knoten, kanten, self.place)
        self.text.set_text(
            _(
                "%s: %s, %s. The smaller places belonging to it are on the left, the larger "
                "territories on the right. A click on a box moves it to the center, a "
                "double-click opens the place."
            )
            % (
                kern.bezeichnung(place),
                _("1 enclosing place") if oben == 1 else _("%d enclosing places") % oben,
                _("1 smaller place") if unten == 1 else _("%d smaller places") % unten,
            )
        )
        self._passe_an()

    def _schirm(self):
        """Nutzbare Fläche des Bildschirms, auf dem das Fenster steht (oder Gramps)."""
        anzeige = self.window.get_display()
        eltern = self.window.get_transient_for()
        for fenster in (self.window, eltern, getattr(self, "parent_window", None)):
            flaeche = fenster.get_window() if isinstance(fenster, Gtk.Window) else None
            if flaeche:
                return anzeige.get_monitor_at_window(flaeche).get_workarea()
        return (anzeige.get_primary_monitor() or anzeige.get_monitor(0)).get_workarea()

    def _passe_an(self):
        """
        Fenster so groß wie der Inhalt machen, höchstens ANTEIL des Bildschirms.
        Hat der Benutzer die Größe selbst gezogen, bleibt seine.
        """
        fenster, sichtbar = self.window, self.window.get_mapped()
        if sichtbar:
            ist = fenster.get_size()
            eigene = any(abs(a - b) > 3 for a, b in zip(ist, self._groesse))
            if fenster.is_maximized() or (eigene and time.monotonic() - self._gesetzt > 1):
                return
        schirm = self._schirm()
        grenze_b, grenze_h = int(schirm.width * ANTEIL), int(schirm.height * ANTEIL)
        balken = self.bild.widget.get_vscrollbar().get_preferred_width()[1]
        breite = self.box.get_preferred_width()[1] + 4
        hoehe = self.box.get_preferred_height_for_width(min(breite, grenze_b))[1] + 4
        # passt eine Richtung nicht, braucht die andere Platz für die Bildlaufleiste
        zu_breit, zu_hoch = breite > grenze_b, hoehe > grenze_h
        self._groesse = (
            min(breite + (balken if zu_hoch else 0), grenze_b),
            min(hoehe + (balken if zu_breit else 0), grenze_h),
        )
        self._gesetzt = time.monotonic()
        if sichtbar:
            fenster.resize(*self._groesse)
            GLib.idle_add(self._ins_bild)
        else:
            fenster.set_default_size(*self._groesse)

    def _ins_bild(self):
        """Ein gewachsenes Fenster nicht über den Bildschirmrand ragen lassen."""
        if self._signal is None or not self.window.get_mapped():
            return False
        ins_bild(self.window, self._schirm(), *self._groesse)
        return False

    def _angeklickt(self, schluessel, _rechteck):
        if schluessel == ansicht.WEITERE:
            self.grenze = VIELE
        elif schluessel == self.place or not kern.ort(self._db, schluessel):
            return
        else:
            if OFFENE.get(self.place) is self:
                del OFFENE[self.place]
            self.place, self.grenze = schluessel, WENIGE
            OFFENE.setdefault(schluessel, self)
        self.zeichne()

    def _bearbeite(self, handle):
        place = isinstance(handle, str) and kern.ort(self._db, handle)
        if place:
            try:
                EditPlace(self.dbstate, self.uistate, self.track, place)
            except WindowActiveError:
                pass
