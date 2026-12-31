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
# Gramplet "Ereignisse und Quellen": die frühere rechte Spalte der Ansicht
# "Modern view" (Lebensereignisse, Paten, Quellen, Kirchenbuchseiten …) in
# der Gramplet-Leiste. Gezeichnet wird mit denselben Methoden wie in der
# Ansicht (_draw_info), Klicks und Rechtsklicks sind deshalb gleich.
#

from gi.repository import GLib, Gtk

from gramps.gen.plug import Gramplet

import beziehungsansicht_modern as ansicht


class InfoZeichner(ansicht.ModernRelationshipView):
    """Zeichnet die Personendaten, ist aber keine Ansicht.

    Wie bei NetzFenster wird __init__ der Basisklasse bewusst nicht
    aufgerufen (es meldet eine Ansicht bei Gramps an).
    """

    def __init__(self, gramplet):
        self.gramplet = gramplet
        self.dbstate, self.uistate = gramplet.dbstate, gramplet.uistate
        self.old_handle = None
        self._pending_click = None
        self._expanded = set()
        ansicht._install_css()
        self.vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.vbox.get_style_context().add_class("mrv-view")
        self.vbox.set_border_width(6)
        # Mindestbreite: danach richtet Gramps beim ersten Öffnen die Leiste ein.
        # Ist sie eingerichtet, darf man sie schmaler ziehen (Text bricht um).
        self.vbox.set_size_request(290, -1)
        self._drawn = self.vbox.connect("draw", self._first_draw)
        self.vbox.connect("destroy", lambda *_a: self._cancel_pending())

    def _first_draw(self, widget, _ctx):
        widget.disconnect(self._drawn)
        GLib.idle_add(lambda: widget.set_size_request(-1, -1) and False)
        return False

    def get_active(self):
        return self.gramplet.get_active("Person")

    def change_active(self, handle):
        self.gramplet.set_active("Person", handle)

    def _change_person(self, obj):
        """Personendaten zeichnen; False, wenn es keine Person gibt."""
        for child in self.vbox.get_children():
            self.vbox.remove(child)
        db = self.dbstate.db
        person = ansicht._safe_get(db, "person", obj) if obj and db.is_open() else None
        if person is None:
            self.old_handle = None
            hint = Gtk.Label()
            hint.set_line_wrap(True)
            hint.set_markup(ansicht._muted(ansicht._esc(ansicht._("No active person selected."))))
            self.vbox.pack_start(hint, False, False, 12)
            self.vbox.show_all()
            return False
        self.old_handle = obj
        ansicht._update_text_colour(self.vbox)
        style, size = self.vbox.get_style_context(), self._size()
        for css in ("mrv-zoom-s", "mrv-zoom-l"):
            style.remove_class(css)
        if size["css"]:
            style.add_class(size["css"])
        self.vbox.pack_start(self._draw_info(person), False, False, 0)
        self.vbox.show_all()
        return True


class InfoGramplet(Gramplet):
    """Lebensereignisse, Paten, Quellen usw. der aktiven Person."""

    _SIGNALE = ("person-add", "person-update", "person-delete", "person-rebuild",
                "family-add", "family-update", "family-delete", "family-rebuild",
                "event-update", "event-delete", "place-update",
                "citation-update", "citation-delete", "source-update", "tag-update")

    def init(self):
        self._gezeigt = None
        self.zeichner = InfoZeichner(self)
        container = self.gui.get_container_widget()
        container.remove(self.gui.textview)
        container.add(self.zeichner.vbox)
        self.zeichner.vbox.show()

    def db_changed(self):
        for name in self._SIGNALE:
            self.connect(self.dbstate.db, name, self.update)

    def active_changed(self, handle):
        self.update()

    def main(self):
        handle = self.get_active("Person")
        if handle != self._gezeigt:             # andere Person: wieder von oben, Listen gekürzt
            self._gezeigt = handle
            self.zeichner._expanded = set()
            self.gui.get_container_widget().get_vadjustment().set_value(0)
        self.set_has_data(self.zeichner._change_person(handle))
        yield False
