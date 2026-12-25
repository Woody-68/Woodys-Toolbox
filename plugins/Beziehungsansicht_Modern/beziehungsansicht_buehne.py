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
# Beziehungsansicht Modern – "Großansicht" (Bühne) für Netz und Sphere
#
# Datei: beziehungsansicht_buehne.py   (gehört zu beziehungsansicht_modern.py)
#
# Ein randloses Fenster über den ganzen Bildschirm, auf dem das Gramps-
# Fenster liegt. Der Hintergrund ist leicht durchscheinend, so schimmert
# Gramps dahinter durch (nur wenn Windows/der Fenstermanager Transparenz
# kann; sonst ist der Hintergrund deckend).
#
# Tasten: Esc schließt · + / − ändern die Größe · 0 passt wieder ein.
# Die Größe des Bildschirms wird beim Öffnen geprüft und bei jeder
# Größenänderung des Fensters neu gemessen.
#

from gi.repository import Gtk, Gdk

# so stark deckt der Hintergrund (1 = gar nicht durchscheinend)
DECKKRAFT = 0.86
# ab diesem Anteil der Bildschirmfläche gilt ein Bild als "füllt den Bildschirm"
FUELLT_AB = 0.95
# Platz für die obere Leiste der Großansicht (Titel und Schließen-Knopf)
LEISTE_H = 40

_CSS = b"""
.mrv-buehne, .mrv-buehne scrolledwindow, .mrv-buehne viewport {
    background-color: transparent;
    background-image: none;
}
.mrv-buehne-leiste { padding: 4px 10px; }
"""
_css_installed = False

# Tasten → Aktion
_KEYS_IN = ("plus", "KP_Add", "equal")
_KEYS_OUT = ("minus", "KP_Subtract", "underscore")
_KEYS_FIT = ("0", "KP_0")
_KEYS_CLOSE = ("Escape",)


def key_action(name):
    """Tastenname (Gdk.keyval_name) → "in", "out", "fit", "close" oder None."""
    if name in _KEYS_IN:
        return "in"
    if name in _KEYS_OUT:
        return "out"
    if name in _KEYS_FIT:
        return "fit"
    if name in _KEYS_CLOSE:
        return "close"
    return None


def fills_screen(extent, area, share=FUELLT_AB):
    """Füllt ein Bild der Größe extent (Breite, Höhe) die Fläche area aus?
    Es reicht, wenn eine Seite (die engere) bis an den Rand geht – so
    wie ein Bild, das man "einpasst"."""
    try:
        ew, eh = float(extent[0]), float(extent[1])
        aw, ah = float(area[0]), float(area[1])
    except (TypeError, ValueError, IndexError):
        return False
    if aw <= 0 or ah <= 0:
        return False
    return ew >= aw * share or eh >= ah * share


def monitor_geometry(widget):
    """Größe des Bildschirms, auf dem widget (das Gramps-Fenster) liegt:
    (x, y, Breite, Höhe). Fällt bei Problemen auf den ersten Bildschirm
    und zuletzt auf 1280×800 zurück."""
    try:
        display = Gdk.Display.get_default()
        monitor = None
        gdkwin = widget.get_window() if widget is not None else None
        if gdkwin is not None:
            monitor = display.get_monitor_at_window(gdkwin)
        if monitor is None:
            monitor = display.get_primary_monitor() or display.get_monitor(0)
        rect = monitor.get_geometry()
        x, y, w, h = int(rect.x), int(rect.y), int(rect.width), int(rect.height)
        if w > 200 and h > 200:
            return x, y, w, h
    except Exception:
        pass
    return 0, 0, 1280, 800


def _install_css():
    global _css_installed
    if _css_installed:
        return
    try:
        provider = Gtk.CssProvider()
        provider.load_from_data(_CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        _css_installed = True
    except Exception:
        pass


class Buehne:
    """Großansicht über den ganzen Bildschirm.

    parent:   Gramps-Hauptfenster (darüber liegt die Großansicht)
    on_key:   Aufruf mit "in", "out" oder "fit"
    on_close: Aufruf, wenn die Großansicht geschlossen wurde
    texts:    übersetzte Texte {"close", "close_tip", "auto", "auto_tip"}
    auto:     Haken "Beim Öffnen groß zeigen" gesetzt?
    on_auto:  Aufruf mit True/False, wenn der Haken geändert wird
    """

    def __init__(self, parent, on_key, on_close, texts, auto=True, on_auto=None):
        _install_css()
        self.on_key = on_key
        self.on_close = on_close
        self.closed = False
        self.geometry = monitor_geometry(parent)
        x, y, w, h = self.geometry
        win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
        self.window = win
        win.get_style_context().add_class("mrv-buehne")
        win.set_decorated(False)
        win.set_skip_taskbar_hint(True)
        if parent is not None:
            try:
                win.set_transient_for(parent)
            except Exception:
                pass
        # durchscheinender Hintergrund, wenn möglich
        self.transparent = False
        try:
            screen = win.get_screen()
            visual = screen.get_rgba_visual()
            if visual is not None and screen.is_composited():
                win.set_visual(visual)
                self.transparent = True
        except Exception:
            pass
        win.set_app_paintable(True)
        win.connect("draw", self._paint)
        win.connect("key-press-event", self._key)
        win.connect("delete-event", lambda *_a: self.close() or True)

        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        bar.get_style_context().add_class("mrv-buehne-leiste")
        self.title = Gtk.Label(xalign=0)
        bar.pack_start(self.title, True, True, 0)
        check = Gtk.CheckButton(label=texts.get("auto", ""))
        check.set_active(bool(auto))
        check.set_tooltip_text(texts.get("auto_tip", ""))
        if on_auto is not None:
            check.connect("toggled", lambda b: on_auto(b.get_active()))
        bar.pack_end(Gtk.Label(), False, False, 0)
        close = Gtk.Button(label=texts.get("close", "✕"))
        close.set_tooltip_text(texts.get("close_tip", ""))
        close.connect("clicked", lambda _b: self.close())
        bar.pack_end(close, False, False, 0)
        bar.pack_end(check, False, False, 0)
        bar.set_size_request(-1, LEISTE_H)
        column.pack_start(bar, False, False, 0)

        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        column.pack_start(self.scroll, True, True, 0)
        self.holder = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.holder.set_margin_start(12)
        self.holder.set_margin_end(12)
        self.scroll.add(self.holder)
        win.add(column)

        # Bildschirmgröße beim Öffnen: Fenster genau auf diesen Bildschirm
        win.move(x, y)
        win.set_default_size(w, h)
        win.resize(w, h)
        win.show_all()
        win.fullscreen()
        win.present()

    # ------------------------------------------------------------ Größe
    def area(self):
        """Freie Fläche für Netz oder Sphere (Breite, Höhe). Vor dem ersten
        Zeichnen kennt GTK die Größe noch nicht: dann die beim Öffnen
        gemessene Bildschirmgröße nehmen."""
        width = height = 0
        try:
            width = self.scroll.get_allocated_width()
            height = self.scroll.get_allocated_height()
        except Exception:
            pass
        if not isinstance(width, int) or not isinstance(height, int) or width < 300 or height < 250:
            _x, _y, w, h = self.geometry
            width, height = w, h - LEISTE_H
        return width - 24, height

    # ------------------------------------------------------------ Inhalt
    def set_content(self, widget, title=""):
        for child in self.holder.get_children():
            self.holder.remove(child)
        self.holder.pack_start(widget, True, True, 0)
        self.title.set_markup(title)
        self.holder.show_all()

    # ------------------------------------------------------------ Ereignisse
    def _paint(self, widget, cr):
        try:
            ctx = widget.get_style_context()
            found, bg = ctx.lookup_color("theme_bg_color")
            rgb = (bg.red, bg.green, bg.blue) if found else (0.15, 0.15, 0.17)
        except Exception:
            rgb = (0.15, 0.15, 0.17)
        try:
            import cairo
            cr.set_operator(cairo.OPERATOR_SOURCE)
        except Exception:
            pass
        cr.set_source_rgba(rgb[0], rgb[1], rgb[2], DECKKRAFT if self.transparent else 1.0)
        cr.paint()
        try:
            import cairo
            cr.set_operator(cairo.OPERATOR_OVER)
        except Exception:
            pass
        return False

    def _key(self, _widget, event):
        try:
            name = Gdk.keyval_name(event.keyval)
        except Exception:
            return False
        action = key_action(name)
        if action is None:
            return False
        if action == "close":
            self.close()
        else:
            self.on_key(action)
        return True

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            self.window.destroy()
        except Exception:
            pass
        if self.on_close is not None:
            self.on_close()
