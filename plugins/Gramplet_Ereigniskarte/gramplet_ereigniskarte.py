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
# Gramplet Ereigniskarte – für Gramps 5.2, 6.0 und 6.1
#
# Datei:  gramplet_ereigniskarte.py   (Ordner Gramplet_Ereigniskarte)
# In Gramps: Gramplet-Leiste > Rechtsklick > Gramplet hinzufügen > "Ereigniskarte"
#
# Braucht die Kartenbibliothek osmgpsmap (dieselbe wie die Geografieansicht).
#
# Zeigt alle Ereignisse der aktiven Person (auf Wunsch auch der Familie)
# auf einer Landkarte, verbunden als Lebensweg. Rechts daneben eine Liste;
# ein Klick auf einen Eintrag zentriert die Karte auf diesen Ort.
# Hat ein Ort selbst keine Koordinaten (z. B. "Haus 12"), werden die
# Koordinaten des übergeordneten Ortes (z. B. des Dorfes) verwendet.
#

import html
import logging
import os

from gi.repository import Gdk, GLib, Gtk

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.datehandler import get_date
from gramps.gen.display.name import displayer as name_displayer
from gramps.gen.display.place import displayer as place_displayer
from gramps.gen.lib import EventType, Person
from gramps.gen.plug import Gramplet
from gramps.gen.utils.place import conv_lat_lon

from ereigniskarte_info import info_knopf

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:  # Sprache ohne Übersetzung: Englisch
    _trans = glocale.translation
_ = _trans.gettext

_LOG = logging.getLogger(".gramplet_ereigniskarte")
_UNKNOWN = "#8A8F98"
_GREEN, _ORANGE, _BROWN = "#2E8B57", "#D9822B", "#8B5A2B"
_EVENT_COLORS = {
    int(EventType.BIRTH): _GREEN,
    int(EventType.BAPTISM): _GREEN,
    int(EventType.CHRISTEN): _GREEN,
    int(EventType.MARRIAGE): _ORANGE,
    int(EventType.ENGAGEMENT): _ORANGE,
    int(EventType.MARR_BANNS): _ORANGE,
    int(EventType.DEATH): _BROWN,
    int(EventType.BURIAL): _BROWN,
}


def _safe_get(db, kind, handle):
    """Objekt aus der Datenbank – None statt Fehler, wenn es fehlt."""
    if not handle or db is None:
        return None
    try:
        return getattr(db, "get_%s_from_handle" % kind)(handle)
    except Exception:
        return None


def _esc(text):
    return html.escape(text or "", quote=False)


def _muted(text):
    return '<span alpha="70%%">%s</span>' % text


try:
    import gi as _gi

    _gi.require_version("OsmGpsMap", "1.0")
    from gi.repository import OsmGpsMap as osmgpsmap
except Exception:  # Kartenbibliothek fehlt
    osmgpsmap = None


def _tile_path():
    """Gleicher Kachel-Speicher wie die Gramps-Geografieansicht, wenn möglich."""
    base = ""
    try:
        from gramps.gen.config import config

        base = config.get("geography.path")
    except Exception:
        base = ""
    if not base:
        base = os.path.join(GLib.get_user_cache_dir(), "gramps-tiles")
    path = os.path.join(base, "openstreetmap")
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass
    return path


def _marker(color, size=16):
    """Runder farbiger Punkt als Kartenmarkierung."""
    import cairo

    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    ctx = cairo.Context(surface)
    rgba = Gdk.RGBA()
    rgba.parse(color)
    ctx.arc(size / 2, size / 2, size / 2 - 1.5, 0, 6.2832)
    ctx.set_source_rgba(rgba.red, rgba.green, rgba.blue, 0.95)
    ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 1)
    ctx.set_line_width(2)
    ctx.stroke()
    return Gdk.pixbuf_get_from_surface(surface, 0, 0, size, size)


class EventMapGramplet(Gramplet):
    """Landkarte mit allen Ereignissen der aktiven Person."""

    def init(self):
        self.include_family = False
        self.points = []
        self._markers = {}
        self.gui.WIDGET = self._build_gui()
        self.gui.get_container_widget().remove(self.gui.textview)
        self.gui.get_container_widget().add(self.gui.WIDGET)
        self.gui.WIDGET.show_all()

    # ------------------------------------------------------------------
    def _build_gui(self):
        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)

        if osmgpsmap is None:
            self.osm = None
            info = Gtk.Label()
            info.set_markup(
                _muted(
                    _(
                        "The map library (osmgpsmap) is not installed.\nIt is part of the Gramps Geography "
                        "view."
                    )
                )
            )
            paned.pack1(info, True, False)
        else:
            self.osm = osmgpsmap.Map(tile_cache=_tile_path())
            try:
                self.osm.set_property(
                    "map-source", osmgpsmap.MapSource_t.OPENSTREETMAP
                )
            except Exception:
                pass
            self.osm.layer_add(
                osmgpsmap.MapOsd(
                    show_dpad=False, show_zoom=True, show_scale=True
                )
            )
            self.osm.set_size_request(300, 220)
            paned.pack1(self.osm, True, False)

        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        side.set_margin_start(6)
        side.set_margin_end(6)
        side.set_margin_top(4)
        check = Gtk.CheckButton(label=_("Include family"))
        check.connect("toggled", self._toggle_family)
        side.pack_start(check, False, False, 0)
        show_all = Gtk.Button(label=_("Show all events", "event map"))
        show_all.set_tooltip_text(
            _("Zoom the map so that all events are visible")
        )
        show_all.connect("clicked", lambda _b: self._fit_all())
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        row.pack_start(show_all, True, True, 0)
        row.pack_start(info_knopf(side.get_toplevel, "grampsmodern_eventmap"), False, False, 0)
        side.pack_start(row, False, False, 0)
        self.status = Gtk.Label(xalign=0)
        self.status.set_line_wrap(True)
        side.pack_start(self.status, False, False, 0)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.listbox.connect("row-activated", self._row_activated)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(self.listbox)
        side.pack_start(scroll, True, True, 0)
        side.set_size_request(260, -1)
        paned.pack2(side, False, False)
        return paned

    # ------------------------------------------------------------------
    def db_changed(self):
        self.connect(self.dbstate.db, "person-update", self.update)
        self.connect(self.dbstate.db, "event-update", self.update)
        self.connect(self.dbstate.db, "place-update", self.update)
        self.connect(self.dbstate.db, "family-update", self.update)
        self.connect_signal("Person", self.update)

    def _toggle_family(self, button):
        self.include_family = button.get_active()
        self.update()

    # ------------------------------------------------------------------
    def main(self):
        for row in self.listbox.get_children():
            self.listbox.remove(row)
        self.points = []
        if self.osm is not None:
            self.osm.image_remove_all()
            self.osm.track_remove_all()

        handle = self.get_active("Person")
        db = self.dbstate.db
        person = _safe_get(db, "person", handle) if handle else None
        if person is None:
            self.status.set_markup(_muted(_("No active person.")))
            self.set_has_data(False)
            yield False
            return

        items = self._collect(person)
        without = 0
        for item in items:
            event, who, own = item
            coords = self._coords(event)
            date = get_date(event)
            place = place_displayer.display_event(db, event)
            color = _EVENT_COLORS.get(int(event.get_type()), _UNKNOWN)
            text = '<span foreground="%s">●</span> %s %s' % (
                color,
                _esc(str(event.get_type())),
                _esc(date),
            )
            if not own:
                text += "  " + _muted(_esc(who))
            if place:
                text += "\n    " + _muted(_esc(place))
            if coords is None:
                without += 1
                text += "  " + _muted(_("(no coordinates)"))
            label = Gtk.Label(xalign=0)
            label.set_markup(text)
            label.set_line_wrap(True)
            row = Gtk.ListBoxRow()
            row.add(label)
            row.coords = coords
            self.listbox.add(row)
            if coords is not None:
                self.points.append((coords, color, own))

        self._draw_map()
        shown = len(items) - without
        message = _("%d events on the map") % shown
        if without:
            message += ", " + _("%d without coordinates") % without
        self.status.set_markup(_muted(message))
        self.listbox.show_all()
        self.set_has_data(bool(items))
        yield False

    # ------------------------------------------------------------------
    def _collect(self, person):
        """(Ereignis, Name, eigenes Ereignis?) nach Datum sortiert."""
        db = self.dbstate.db
        name = name_displayer.display(person)
        result = []
        seen = set()

        def add(ref_list, who, own, primary_only=True):
            for ref in ref_list:
                if ref.ref in seen:
                    continue
                if primary_only and not ref.get_role().is_primary():
                    continue
                event = _safe_get(db, "event", ref.ref)
                if event is not None:
                    seen.add(ref.ref)
                    result.append((event, who, own))

        add(person.get_event_ref_list(), name, True)
        for fam_handle in person.get_family_handle_list():
            family = _safe_get(db, "family", fam_handle)
            if family is None:
                continue
            add(family.get_event_ref_list(), name, True, primary_only=False)
            if not self.include_family:
                continue
            for partner in (family.get_father_handle(), family.get_mother_handle()):
                if partner and partner != person.get_handle():
                    other = _safe_get(db, "person", partner)
                    if other is not None:
                        add(other.get_event_ref_list(), name_displayer.display(other), False)
            for child_ref in family.get_child_ref_list():
                child = _safe_get(db, "person", child_ref.ref)
                if child is not None:
                    add(child.get_event_ref_list(), name_displayer.display(child), False)
        result.sort(key=lambda item: item[0].get_date_object().get_sort_value())
        return result

    def _coords(self, event):
        """Koordinaten des Ereignisortes oder des nächsten übergeordneten Ortes."""
        db = self.dbstate.db
        handle = event.get_place_handle()
        for _level in range(8):
            if not handle:
                return None
            place = _safe_get(db, "place", handle)
            if place is None:
                return None
            lat, lon = conv_lat_lon(place.get_latitude(), place.get_longitude(), "D.D8")
            if lat and lon:
                try:
                    return float(lat), float(lon)
                except ValueError:
                    return None
            refs = place.get_placeref_list()
            handle = refs[0].ref if refs else None
        return None

    def _draw_map(self):
        if self.osm is None:
            return
        if not self.points:
            return
        track = osmgpsmap.MapTrack()
        try:
            track.set_property("line-width", 2.0)
            rgba = Gdk.RGBA()
            rgba.parse("#2457C5")
            track.set_property("color", rgba)
        except Exception:
            pass
        for (lat, lon), color, own in self.points:
            if color not in self._markers:
                self._markers[color] = _marker(color)
            self.osm.image_add(lat, lon, self._markers[color])
            if own:
                track.add_point(osmgpsmap.MapPoint.new_degrees(lat, lon))
        self.osm.track_add(track)
        self._fit_all()

    def _fit_all(self):
        """Kartenausschnitt so wählen, dass alle Ereignisse sichtbar sind."""
        if self.osm is None or not self.points:
            return
        self.listbox.unselect_all()
        lats = [p[0][0] for p in self.points]
        lons = [p[0][1] for p in self.points]
        if max(lats) - min(lats) < 0.01 and max(lons) - min(lons) < 0.01:
            self.osm.set_center_and_zoom(lats[0], lons[0], 13)
            return
        try:
            margin = 0.02
            self.osm.zoom_fit_bbox(
                min(lats) - margin, max(lats) + margin,
                min(lons) - margin, max(lons) + margin,
            )
        except Exception:
            self.osm.set_center_and_zoom(
                (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2, 9
            )

    def _row_activated(self, listbox, row):
        coords = getattr(row, "coords", None)
        if coords is not None and self.osm is not None:
            self.osm.set_center_and_zoom(coords[0], coords[1], 14)
