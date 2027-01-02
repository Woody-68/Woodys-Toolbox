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
# Beziehungsansicht Modern – für Gramps 5.2, 6.0 und 6.1
#
# Datei:  beziehungsansicht_modern.py   (Ordner Beziehungsansicht_Modern)
# In Gramps: Navigator "Beziehungen", Menü Ansicht > "Modern view"
#
# Drei Darstellungen, umschaltbar oben in der Ansicht:
#   1. Karten – Großeltern, Eltern, Familie, Kinder als Karten
#   2. Netz   – Beziehungsnetz um die Person (Eltern · Person · Kinder,
#               Paten, Zeugen, Verknüpfungen)
#   3. Kugel  – alle Verbindungen auf einer drehbaren Kugel
#               (beziehungsansicht_kugel.py)
# Lebensereignisse, Beteiligte, Quellen, Medien … zeigt das Gramplet
# "Ereignisse und Quellen" (beziehungsansicht_leiste.py) in der rechten Leiste.
# Nur Netz und Kugel zeichnen dafür eine eigene Spalte, wenn es dort fehlt.
#
# Das Aussehen von Gramps verändert dieses Plugin nicht. Die Stile unten
# gelten nur für die eigenen Elemente der Ansicht (Klassen "mrv-...").
# Das Gramplet "Ereigniskarte" ist ein eigenes Plugin (Ordner
# Gramplet_Ereigniskarte); diese Ansicht legt beide Gramplets beim ersten
# Start einmalig in ihre Leisten (_ensure_bars).
#

import html
import logging
import math
import os
import re
import weakref

from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Pango

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.display.name import displayer as name_displayer
from gramps.gen.display.place import displayer as place_displayer
from gramps.gen.datehandler import get_date
from gramps.gen.errors import WindowActiveError
from gramps.gen.db import DbTxn
from gramps.gen.lib import ChildRef, Event, EventRef, EventRoleType, EventType, Family, Person
from gramps.gen.relationship import get_relationship_calculator
from gramps.gen.utils.db import get_birth_or_fallback, get_death_or_fallback
from gramps.gui.editors import EditCitation, EditEvent, EditEventRef, EditFamily, EditPerson
from gramps.plugins.view.relview import RelationshipView

# Übersetzungen: Texte stehen englisch im Programm, Deutsch und die übrigen Sprachen in po/
try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:  # Sprache ohne Übersetzung: Englisch
    _trans = glocale.translation
_ = _trans.gettext


def N_(text):
    """Text nur zum Übersetzen vormerken; übersetzt wird erst beim Anzeigen."""
    return text

from beziehungsansicht_kugel import KugelNetz  # noqa: E402
from beziehungsansicht_buehne import Buehne, fills_screen, key_action, monitor_geometry  # noqa: E402
from beziehungsansicht_info import info_knopf  # noqa: E402
from beziehungsansicht_faden import Faden, verbinder  # noqa: E402
from beziehungsansicht_verwandt import Verwandtschaft  # noqa: E402

_LOG = logging.getLogger(".beziehungsansicht_modern")


def _safe_get(db, kind, handle):
    """Objekt aus der Datenbank holen – None statt Fehler, wenn es fehlt.

    Gramps 6 meldet einen unbekannten Handle mit HandleError, z. B. wenn
    eine Person gelöscht oder ein anderer Stammbaum geöffnet wurde.
    """
    if not handle or db is None:
        return None
    try:
        return getattr(db, "get_%s_from_handle" % kind)(handle)
    except Exception:
        return None

_SETTINGS_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "einstellungen.json"
)


# Verbindungen, die sich in Netz und Sphere einzeln ausblenden lassen (Einstellung "verbindungen_aus")
_LINK_GROUPS = ("geschwister", "paten", "zeugen", "weitere")
_GODPARENT_WORDS = ("pate", "patin", "göd", "goedel", "godparent", "godfather", "godmother",
                    "sponsor", "parrain", "marraine", "peet", "meter", "fadder", "gudfar",
                    "gudmor", "kummi", "kmotr", "chrzest", "padrin", "madrin", "guðfor")
_WITNESS_WORDS = ("zeuge", "zeugin", "witness", "témoin", "temoin", "getuige", "vittne",
                  "vidne", "vitne", "todistaja", "svědek", "świadek", "testimon", "testigo",
                  "vottur", "beistand")


def _link_group(kind, role=""):
    """Gruppe einer Verbindung: geschwister, paten, zeugen oder weitere (Pfarrer, Hebamme, Verknüpfungen)."""
    if kind == "sibling":
        return "geschwister"
    if kind == "role":
        text = (role or "").lower()
        if any(word in text for word in _GODPARENT_WORDS):
            return "paten"
        if any(word in text for word in _WITNESS_WORDS):
            return "zeugen"
        try:
            if text and text == str(EventRoleType(EventRoleType.WITNESS)).lower():
                return "zeugen"
        except Exception:
            pass
    return "weitere"


def _hidden_links():
    """Die ausgeschalteten Verbindungsgruppen."""
    hidden = _load_settings().get("verbindungen_aus") or []
    return {group for group in hidden if group in _LINK_GROUPS} if isinstance(hidden, list) else set()


def _load_settings():
    try:
        import json

        with open(_SETTINGS_FILE, encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return {}


def _save_settings(**values):
    try:
        import json

        data = _load_settings()
        data.update(values)
        with open(_SETTINGS_FILE, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=1)
    except Exception as err:
        _LOG.warning("Beziehungsansicht Modern: Einstellungen nicht gespeichert (%s)", err)


# Einpassen: größte Zoomstufe (wenige Kästchen werden nicht übergroß)
_FIT_MAX_ZOOM = 0.9
# Mausrad und Tasten: kleinste/größte Zoomstufe des Netzes (normal / Großansicht)
_NET_ZOOM_MIN = 0.4
_NET_ZOOM_MAX = 2.5
_STAGE_ZOOM_MAX = 4.0
# größte Zoomstufe der Sphere in der Großansicht (normal 2.6)
_STAGE_SPHERE_MAX = 3.5

# Generationen im Netz (Vorfahren / Nachkommen der aktiven Person)
_NET_GENERATIONS_UP = 1
_NET_GENERATIONS_DOWN = 1

_EVENTMAP_ID = "grampsmodern_eventmap"
_EVENTMAP_FLAG = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "ereigniskarte_eingerichtet.txt"
)   # bis 0.30: Ereigniskarte war schon einmal eingefügt (wird nur noch gelesen)

# Personendaten als Gramplet in der rechten Leiste (beziehungsansicht_leiste.py)
_INFO_ID = "beziehungsansicht_personendaten"
# Einstellung "leisten_stand": welche einmalige Umstellung der Leisten schon lief
_BARS_VERSION = 1
# So hoch wird die untere Leiste, wenn die Ereigniskarte neu hineinkommt
_MAP_ROOM = 320
# Breite der eigenen Spalte neben Netz und Kugel
_INFO_WIDTH = {"klein": 290, "gross": 400}


def _info_width():
    return _INFO_WIDTH.get(_load_settings().get("groesse"), 330)

# ------------------------------------------------------------------------
#
# Aussehen (passt sich hellem und dunklem Gramps-Thema an)
#
# ------------------------------------------------------------------------
_CSS = b"""
.mrv-card {
    background-image: none;
    background-color: @theme_base_color;
    border: 1px solid alpha(@theme_fg_color, 0.15);
    border-radius: 8px;
    padding: 6px 10px;
    box-shadow: none;
    text-shadow: none;
}
.mrv-card:hover {
    border-color: alpha(@theme_fg_color, 0.35);
    background-color: mix(@theme_base_color, @theme_selected_bg_color, 0.06);
}
.mrv-active {
    border: 2px solid @theme_selected_bg_color;
}
.mrv-empty {
    border: 1px dashed alpha(@theme_fg_color, 0.30);
    background-color: transparent;
}
.mrv-couple {
    background-color: alpha(@theme_selected_bg_color, 0.08);
    border-radius: 10px;
    padding: 8px;
}
/* Text colour always matches the card background: cards and panels use
   theme_base_color, so their text uses theme_text_color (light theme,
   dark theme and dark theme variant) */
.mrv-card,
.mrv-card label,
.mrv-panel,
.mrv-panel label,
.mrv-panel .mrv-link label {
    color: @theme_text_color;
}
.mrv-card:hover label {
    color: @theme_text_color;
}
.mrv-zoom-s {
    font-size: 8pt;
}
.mrv-zoom-l {
    font-size: 11.5pt;
}
.mrv-panel {
    background-color: @theme_base_color;
    border: 1px solid alpha(@theme_fg_color, 0.12);
    border-radius: 10px;
    padding: 10px 12px;
}
.mrv-link {
    background-image: none;
    background-color: transparent;
    border: none;
    box-shadow: none;
    padding: 0px 4px;
    min-height: 0px;
}
.mrv-link:hover {
    text-decoration-line: underline;
}
"""

_MALE = "#3B6FD8"
_FEMALE = "#C7447A"
_UNKNOWN = "#8A8F98"
_ROLE_COLOR = "#B08A3E"
_THREAD_COLOR = "#E5484D"   # Faden zur Ausgangsperson: Farbe, solange keine andere gewählt ist
_THREAD_ROOM = 42           # Höhe der Zeile mit dem Faden über Netz und Kugel

# Größenstufen für Schrift und Kästchen (Auswahl im Kopf der Ansicht)
_SIZES = {
    "klein": {"card": 150, "row": 132, "step": 120, "char": 6.4, "css": "mrv-zoom-s",
              "cap": 15, "card_h": 80, "pt": 8.0},
    "mittel": {"card": 190, "row": 150, "step": 136, "char": 7.3, "css": None,
               "cap": 17, "card_h": 94, "pt": 9.0},
    "gross": {"card": 240, "row": 174, "step": 158, "char": 8.8, "css": "mrv-zoom-l",
              "cap": 20, "card_h": 114, "pt": 11.5},
}
_ASSOC_COLOR = "#2A9D8F"

# Farben der Ereignistypen (wie die Etiketten: Taufe grün, Heirat orange,
# Tod braun)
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



def _circle_tip(person=False):
    """Was die Farbe des Kreises bedeutet (Hinweis beim Zeigen mit der Maus)."""
    return (_("Circle: blue = male, pink = female, gray = unknown") if person else
            _("Circle: green = birth and baptism, orange = engagement and marriage, "
              "brown = death and burial, gray = other events"))


_css_installed = False


def _round_rect_path(ctx, x, y, w, h, r):
    """Pfad eines Rechtecks mit runden Ecken (für das Glühen im Netz)."""
    import math
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def _install_css():
    global _css_installed
    if _css_installed:
        return
    provider = Gtk.CssProvider()
    provider.load_from_data(_CSS)
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(),
        provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
    )
    _css_installed = True


def _esc(text):
    return html.escape(text or "", quote=False)


# Helles oder dunkles Thema? Wird bei jedem Zeichnen neu geprüft.
_LIGHT_THEME = False
_BASE_RGB = (0.18, 0.18, 0.18)      # Grund der Kästchen, für lesbare Etikettfarben
_text_provider = None


def _muted(text):
    # Nebentexte (Datum, Ort): im hellen Thema dunkler als im dunklen
    return '<span alpha="%s">%s</span>' % ("78%" if _LIGHT_THEME else "65%", text)


def _shown_length(markup):
    """Zeichen, die von einem Markup-Text zu sehen sind."""
    return len(re.sub("&[^;]*;", "x", re.sub("<[^>]*>", "", markup)))


def _update_text_colour(widget):
    """Im hellen Thema schwarze Schrift, im dunklen die Textfarbe des Themas.

    Hell oder dunkel wird an der Helligkeit der Grundfarbe des Themas
    (theme_base_color, der Hintergrund der Kästchen) erkannt; so passt es
    auch, wenn in den Einstellungen die dunkle Variante gewählt ist.
    """
    global _LIGHT_THEME, _BASE_RGB, _text_provider
    light = False
    try:
        found, rgba = widget.get_style_context().lookup_color("theme_base_color")
        if found:
            luminance = 0.2126 * rgba.red + 0.7152 * rgba.green + 0.0722 * rgba.blue
            light = luminance > 0.5
            _BASE_RGB = (rgba.red, rgba.green, rgba.blue)
    except Exception:
        light = False
    _LIGHT_THEME = light
    css = b""
    if light:
        css = (
            b".mrv-view label, .mrv-card, .mrv-card label, "
            b".mrv-panel label, .mrv-panel .mrv-link label { color: #000000; }"
        )
    try:
        if _text_provider is None:
            _text_provider = Gtk.CssProvider()
            Gtk.StyleContext.add_provider_for_screen(
                Gdk.Screen.get_default(),
                _text_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2,
            )
        _text_provider.load_from_data(css or b"* {}")
    except Exception as err:
        _LOG.warning("Beziehungsansicht Modern: Schriftfarbe nicht gesetzt (%s)", err)


_net_font_provider = None


def _set_net_font(points):
    """Schriftgröße im Netz (ändert sich mit dem Zoom)."""
    global _net_font_provider
    css = ".mrv-net { font-size: %.1fpt; }" % max(4.0, min(30.0, points))
    try:
        if _net_font_provider is None:
            _net_font_provider = Gtk.CssProvider()
            Gtk.StyleContext.add_provider_for_screen(
                Gdk.Screen.get_default(),
                _net_font_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1,
            )
        _net_font_provider.load_from_data(css.encode("utf-8"))
    except Exception as err:
        _LOG.warning("Beziehungsansicht Modern: Schriftgröße nicht gesetzt (%s)", err)


# Faden zur Ausgangsperson: an/aus und Farbe, bei jedem Zeichnen neu gelesen
_thread = {"on": True, "color": _THREAD_COLOR, "css": None, "provider": None}


def _load_thread():
    settings = _load_settings()
    color = settings.get("faden_farbe")
    _thread["on"] = settings.get("faden_an", True) is not False
    _thread["color"] = color if isinstance(color, str) and re.fullmatch("#[0-9A-Fa-f]{6}", color) else _THREAD_COLOR
    if _thread["css"] == _thread["color"]:
        return
    try:
        if _thread["provider"] is None:
            _thread["provider"] = Gtk.CssProvider()
            Gtk.StyleContext.add_provider_for_screen(
                Gdk.Screen.get_default(), _thread["provider"], Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        _thread["provider"].load_from_data((".mrv-thread { border: 2px solid %s; }" % _thread["color"]).encode("ascii"))
        _thread["css"] = _thread["color"]
    except Exception as err:
        _LOG.warning("Beziehungsansicht Modern: Farbe des Fadens nicht gesetzt (%s)", err)


def _thread_room():
    return _THREAD_ROOM if _thread["on"] else 0


def _rect_exit(cx, cy, half_w, half_h, dx, dy):
    """Punkt, an dem eine Linie von der Mitte eines Kästchens in Richtung
    (dx, dy) dessen Rand verlässt – so enden Linien genau am Kästchen."""
    if not dx and not dy:
        return None
    tx = half_w / abs(dx) if dx else float("inf")
    ty = half_h / abs(dy) if dy else float("inf")
    t = min(tx, ty)
    return (cx + dx * t, cy + dy * t)


def _fit_label(label, chars, lines):
    """Text darf auf `lines` Zeilen umbrechen; was dann nicht passt,
    endet mit … (der volle Text steht im Tooltip der Karte)."""
    label.set_line_wrap(True)
    label.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    label.set_lines(lines)
    label.set_ellipsize(Pango.EllipsizeMode.END)
    label.set_max_width_chars(max(4, int(chars)))


def _tag_color(color):
    """Gramps speichert Farben als #RRRRGGGGBBBB; Pango braucht #RRGGBB."""
    color = color or ""
    if len(color) == 13 and color.startswith("#"):
        return "#" + color[1:3] + color[5:7] + color[9:11]
    if len(color) == 7 and color.startswith("#"):
        return color
    return "#888888"


def _contrast(one, two):
    """Kontrast zweier Farben (0–1 je Anteil) nach WCAG: 1 = gleich, 21 = schwarz/weiß."""
    def light(rgb):
        r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    high, low = sorted((light(one), light(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _readable(color, base):
    """Etikettfarbe als Schriftfarbe. Nur wenn sie sich vom Grund kaum abhebt
    (Hellgelb auf Weiß), wird sie schrittweise dunkler bzw. heller."""
    rgb = tuple(int(color[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
    goal = 0.0 if _contrast(base, (0, 0, 0)) > _contrast(base, (1, 1, 1)) else 1.0
    for _step in range(20):
        if _contrast(rgb, base) >= 3.0:
            break
        rgb = tuple(c + (goal - c) * 0.12 for c in rgb)
    return "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in rgb)


def _tag_ink_of(tag):
    """Schriftfarbe eines Etiketts; "" bei Schwarz (in Gramps die Vorgabe)."""
    color = _tag_color(tag.get_color())
    return "" if color == "#000000" else _readable(color, _BASE_RGB)


def _tag_ink(db, *objects):
    """Schriftfarbe nach dem Etikett: das erste Objekt mit Etikett zählt, bei
    mehreren Etiketten wie in den Listen von Gramps das oberste. "" = keine."""
    for obj in objects:
        if obj is None or not hasattr(obj, "get_tag_list"):
            continue
        tags = [tag for tag in (_safe_get(db, "tag", h) for h in obj.get_tag_list()) if tag is not None]
        if tags:
            return _tag_ink_of(min(tags, key=lambda tag: tag.get_priority()))
    return ""


def _inked(ink, text):
    """Markup in Etikettfarbe, auch innerhalb blasser Nebentexte voll deckend."""
    return '<span foreground="%s" alpha="100%%">%s</span>' % (ink, text) if ink and text else text


def _crop_percent(pixbuf, rect):
    """Schneidet den in Gramps gespeicherten Ausschnitt aus.

    rect = (x1, y1, x2, y2) in Prozent der Bildgröße; leer oder
    (0, 0, 100, 100) bedeutet das ganze Bild.
    """
    if not rect or len(rect) != 4 or tuple(rect) == (0, 0, 100, 100):
        return pixbuf
    w, h = pixbuf.get_width(), pixbuf.get_height()
    x1, y1, x2, y2 = rect
    x = max(0, min(w - 1, int(w * x1 / 100.0)))
    y = max(0, min(h - 1, int(h * y1 / 100.0)))
    cw = max(1, min(w - x, int(w * (x2 - x1) / 100.0)))
    ch = max(1, min(h - y, int(h * (y2 - y1) / 100.0)))
    return pixbuf.new_subpixbuf(x, y, cw, ch)


class _ScanViewer:
    """Fenster mit der Kirchenbuchseite eines Ereignisses.

    Mausrad: vergrößern/verkleinern · Ziehen: verschieben ·
    der im Medienverweis gespeicherte Ausschnitt ist rot markiert.
    Mehrere Seiten: Knöpfe zum Blättern. PDF und andere Dateien:
    Knopf "Mit Standardprogramm öffnen".
    """

    def __init__(self, dbstate, uistate, event):
        self.db = dbstate.db
        self.refs = list(event.get_media_list())
        self.index = 0
        self.zoom = None
        self.pixbuf = None
        self.drag = None
        title = "%s %s" % (str(event.get_type()), get_date(event))
        self.window = Gtk.Window(title=_("Parish register page") + " – " + title)
        parent = getattr(uistate, "window", None)
        if parent is not None:
            self.window.set_transient_for(parent)
        self.window.set_default_size(900, 1000)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        bar.set_margin_start(6)
        bar.set_margin_end(6)
        bar.set_margin_top(6)
        self.prev = Gtk.Button(label="◀")
        self.prev.connect("clicked", lambda _b: self._show(self.index - 1))
        self.next = Gtk.Button(label="▶")
        self.next.connect("clicked", lambda _b: self._show(self.index + 1))
        self.info = Gtk.Label(xalign=0)
        self.info.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        fit = Gtk.Button(label=_("Fit"))
        fit.connect("clicked", lambda _b: self._fit())
        extern = Gtk.Button(label=_("Open with default application"))
        extern.connect("clicked", lambda _b: self._open_external())
        for widget in (self.prev, self.next):
            bar.pack_start(widget, False, False, 0)
        bar.pack_start(self.info, True, True, 0)
        bar.pack_end(extern, False, False, 0)
        bar.pack_end(fit, False, False, 0)
        box.pack_start(bar, False, False, 0)

        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self._draw)
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.add(self.area)
        events = Gtk.EventBox()
        events.add(self.scroll)
        events.add_events(
            Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        self.area.add_events(
            Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        self.area.connect("scroll-event", self._scroll)
        self.area.connect("button-press-event", self._press)
        self.area.connect("button-release-event", self._release)
        self.area.connect("motion-notify-event", self._motion)
        box.pack_start(events, True, True, 0)
        self.window.add(box)
        self.window.show_all()
        self._show(0)

    def _path(self):
        from gramps.gen.utils.file import media_path_full

        ref = self.refs[self.index]
        media = _safe_get(self.db, "media", ref.ref)
        if media is None:
            return None, None, ref
        return media_path_full(self.db, media.get_path()), media, ref

    def _show(self, index):
        if not self.refs:
            return
        self.index = max(0, min(len(self.refs) - 1, index))
        self.prev.set_sensitive(self.index > 0)
        self.next.set_sensitive(self.index < len(self.refs) - 1)
        path, media, _ref = self._path()
        self.pixbuf = None
        text = os.path.basename(path or "")
        if media is not None and (media.get_mime_type() or "").startswith("image"):
            try:
                self.pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 3000, 3000, True)
                self.pixbuf = self.pixbuf.apply_embedded_orientation() or self.pixbuf
            except Exception as err:
                text += "  –  " + _("image cannot be loaded") + " (%s)" % err
        elif media is not None:
            text += "  –  " + _("not an image: open with default application")
        if len(self.refs) > 1:
            text = "%d / %d   %s" % (self.index + 1, len(self.refs), text)
        self.info.set_text(text)
        self._fit()

    def _fit(self):
        if self.pixbuf is None:
            self.area.set_size_request(1, 1)
            self.area.queue_draw()
            return
        width = max(200, self.scroll.get_allocated_width() - 20) if self.scroll.get_allocated_width() > 50 else 860
        height = max(200, self.scroll.get_allocated_height() - 20) if self.scroll.get_allocated_height() > 50 else 900
        self.zoom = min(width / float(self.pixbuf.get_width()), height / float(self.pixbuf.get_height()))
        self._resize()

    def _resize(self):
        self.area.set_size_request(
            int(self.pixbuf.get_width() * self.zoom), int(self.pixbuf.get_height() * self.zoom)
        )
        self.area.queue_draw()

    def _draw(self, _area, ctx):
        if self.pixbuf is None:
            return False
        ctx.save()
        ctx.scale(self.zoom, self.zoom)
        Gdk.cairo_set_source_pixbuf(ctx, self.pixbuf, 0, 0)
        ctx.paint()
        ctx.restore()
        rect = tuple(self.refs[self.index].get_rectangle() or ())
        if len(rect) == 4 and rect != (0, 0, 100, 100):
            w = self.pixbuf.get_width() * self.zoom
            h = self.pixbuf.get_height() * self.zoom
            x1, y1, x2, y2 = rect
            ctx.set_source_rgba(0.85, 0.1, 0.1, 0.9)
            ctx.set_line_width(3)
            ctx.rectangle(w * x1 / 100.0, h * y1 / 100.0, w * (x2 - x1) / 100.0, h * (y2 - y1) / 100.0)
            ctx.stroke()
        return False

    def _scroll(self, _widget, event):
        if self.pixbuf is None:
            return False
        ok, _dx, dy = event.get_scroll_deltas()
        if ok and dy:
            up = dy < 0
        else:
            up = event.direction == Gdk.ScrollDirection.UP
        self.zoom = max(0.05, min(4.0, self.zoom * (1.15 if up else 1 / 1.15)))
        self._resize()
        return True

    def _press(self, _widget, event):
        if event.button == 1:
            self.drag = (
                event.x_root, event.y_root,
                self.scroll.get_hadjustment().get_value(),
                self.scroll.get_vadjustment().get_value(),
            )
        return True

    def _motion(self, _widget, event):
        if self.drag:
            x0, y0, h0, v0 = self.drag
            self.scroll.get_hadjustment().set_value(h0 - (event.x_root - x0))
            self.scroll.get_vadjustment().set_value(v0 - (event.y_root - y0))
        return True

    def _release(self, _widget, _event):
        self.drag = None
        return True

    def _open_external(self):
        path, _media, _ref = self._path()
        if not path:
            return
        try:
            from gramps.gui.utils import open_file_with_default_application

            open_file_with_default_application(path, None)
        except Exception as err:
            _LOG.warning("Beziehungsansicht Modern: Datei nicht geöffnet: %s (%s)", path, err)


def _trifft(a, b, x, y, hw, hh):
    """Geht die Strecke a–b durch das Rechteck um (x, y)?"""
    von, bis = 0.0, 1.0
    for start, weg, mitte, halb in ((a[0], b[0] - a[0], x, hw), (a[1], b[1] - a[1], y, hh)):
        if abs(weg) < 1e-6:
            if abs(start - mitte) >= halb:
                return False
            continue
        t1, t2 = sorted(((mitte - halb - start) / weg, (mitte + halb - start) / weg))
        von, bis = max(von, t1), min(bis, t2)
        if von >= bis:
            return False
    return True


def _umweg(start, end, others, hw, hh, mid_a, mid_b):
    """Punkte einer Linie. Läge ein fremdes Kästchen dazwischen, sähe es so aus,
    als gehörte die Linie zu ihm: dann in einem Bogen um alle herum."""
    blocked = [p for p in others if _trifft(start, end, p[0], p[1], hw, hh)]
    if not blocked:
        return [start, end]
    gap = 14
    left, right = min(p[0] for p in blocked) - hw - gap, max(p[0] for p in blocked) + hw + gap
    top, bottom = min(p[1] for p in blocked) - hh - gap, max(p[1] for p in blocked) + hh + gap
    ways = [[(left, top), (right, top)], [(left, bottom), (right, bottom)],
            [(left, top), (left, bottom)], [(right, top), (right, bottom)],
            [(left, top)], [(right, top)], [(left, bottom)], [(right, bottom)]]
    best = None
    for way in ways + [way[::-1] for way in ways if len(way) == 2]:
        if min(min(p) for p in way) < 2:
            continue
        first = _rect_exit(mid_a[0], mid_a[1], hw, hh, way[0][0] - mid_a[0], way[0][1] - mid_a[1])
        last = _rect_exit(mid_b[0], mid_b[1], hw, hh, way[-1][0] - mid_b[0], way[-1][1] - mid_b[1])
        if not first or not last:
            continue
        points = [first] + way + [last]
        legs = list(zip(points, points[1:]))
        if any(_trifft(p, q, o[0], o[1], hw, hh) for p, q in legs for o in others):
            continue
        length = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in legs)
        if best is None or length < best[0]:
            best = (length, points)
    return best[1] if best else [start, end]


class _SizeBox(Gtk.Bin):
    """Behälter mit fester Größe: meldet immer genau width × height und
    gibt dem Inhalt genau diese Fläche (nicht mehr)."""

    def __init__(self, width, height):
        Gtk.Bin.__init__(self)
        self.set_has_window(False)
        self._w = max(1, int(width))
        self._h = max(1, int(height))

    def do_get_request_mode(self):
        return Gtk.SizeRequestMode.CONSTANT_SIZE

    def do_get_preferred_width(self):
        return self._w, self._w

    def do_get_preferred_height(self):
        return self._h, self._h

    def do_get_preferred_width_for_height(self, _height):
        return self._w, self._w

    def do_get_preferred_height_for_width(self, _width):
        return self._h, self._h

    def do_size_allocate(self, allocation):
        allocation.width = self._w
        allocation.height = self._h
        self.set_allocation(allocation)
        child = self.get_child()
        if child is not None and child.get_visible():
            child.size_allocate(allocation)


# Höhe der Bilder auf den Karten der Kinder
_CHILD_PHOTO = 100


class _PhotoArea(Gtk.DrawingArea):
    """Foto, das sich der Höhe seines Kästchens anpasst.

    Die Höhe kommt vom Kästchen (Text, Heiratsangabe), die Breite folgt dem
    Seitenverhältnis des Bildes. Zwischen min_height und max_height.

    Sind beide gleich, bleibt die Größe fest. Das ist Pflicht in einer FlowBox: Dort
    ändert die Breite die Zahl der Spalten, damit die Höhe, damit wieder die Breite,
    und die Karten springen endlos hin und her.
    """

    def __init__(self, pixbuf, min_height, max_height, start_height=None):
        Gtk.DrawingArea.__init__(self)
        self._src = pixbuf
        self._aspect = pixbuf.get_width() / float(max(1, pixbuf.get_height()))
        self._min = min_height
        self._max = max_height
        # start_height: erwartete Höhe (Netz: feste Kästchen). Dann stimmt die
        # Breite gleich beim ersten Zeichnen und das Kästchen zuckt nicht
        start = max(min_height, min(max_height, start_height or min_height))
        self._width = max(1, int(start * self._aspect))
        self._scaled = None
        self.set_size_request(self._width, min_height)
        self.connect("draw", self._on_draw)
        if min_height == max_height:
            self.set_valign(Gtk.Align.START)
            if self._width > 1.4 * min_height:      # breites Querformat: niedriger statt breiter
                self._width = int(1.4 * min_height)
                self.set_size_request(self._width, max(1, int(self._width / self._aspect)))
        else:
            self.set_valign(Gtk.Align.FILL)
            self.connect("size-allocate", self._on_allocate)

    def _on_allocate(self, _widget, alloc):
        height = max(self._min, min(self._max, alloc.height))
        width = max(1, int(height * self._aspect))
        if abs(width - self._width) > 1:
            self._width = width
            GLib.idle_add(self._apply_width, width)

    def _apply_width(self, width):
        if width == self._width:
            self.set_size_request(width, self._min)
        return False

    def _on_draw(self, _widget, ctx):
        alloc = self.get_allocation()
        height = max(1, min(self._max, alloc.height))
        width = max(1, alloc.width)
        factor = min(
            width / float(self._src.get_width()),
            height / float(self._src.get_height()),
        )
        w = max(1, int(self._src.get_width() * factor))
        h = max(1, int(self._src.get_height() * factor))
        if self._scaled is None or self._scaled.get_width() != w:
            self._scaled = self._src.scale_simple(
                w, h, GdkPixbuf.InterpType.BILINEAR
            )
        x = (width - w) / 2.0
        y = (alloc.height - h) / 2.0
        radius = 5.0
        ctx.new_sub_path()
        ctx.arc(x + w - radius, y + radius, radius, -1.5708, 0)
        ctx.arc(x + w - radius, y + h - radius, radius, 0, 1.5708)
        ctx.arc(x + radius, y + h - radius, radius, 1.5708, 3.1416)
        ctx.arc(x + radius, y + radius, radius, 3.1416, 4.7124)
        ctx.close_path()
        ctx.clip()
        Gdk.cairo_set_source_pixbuf(ctx, self._scaled, x, y)
        ctx.paint()
        return False


def _double_click_type():
    return getattr(
        Gdk.EventType,
        "DOUBLE_BUTTON_PRESS",
        getattr(Gdk.EventType, "_2BUTTON_PRESS", None),
    )



# ========================================================================
# TEIL 1: MODERNE BEZIEHUNGSANSICHT
# ========================================================================

# ------------------------------------------------------------------------
#
# ModernRelationshipView
#
# ------------------------------------------------------------------------
class ModernRelationshipView(RelationshipView):
    """Beziehungsansicht mit Karten, Netz und Kugel."""

    # Welche Darstellungen diese Ansicht anbietet und wo die Wahl gespeichert wird
    _MODES = ("karten", "netz", "kugel")
    _MODE_KEY = "modus"
    _MODE_DEFAULT = "karten"
    _TITLE = N_("Modern Relationships")
    _PLUGIN_ID = "grampsmodern_relview"

    def __init__(self, pdata, dbstate, uistate, nav_group=0):
        RelationshipView.__init__(self, pdata, dbstate, uistate, nav_group)
        # eigener Titel, damit sich die Aktionsgruppen nicht mit der
        # klassischen Beziehungsansicht überschneiden
        self.title = _(self._TITLE)
        self._pending_click = None
        self._photo_cache = {}
        self._expanded = set()
        self._expanded_for = None
        self._mode = _load_settings().get(self._MODE_KEY, self._MODE_DEFAULT)
        if self._mode not in self._MODES:
            self._mode = self._MODE_DEFAULT
        # Thema umgestellt (auch dunkle Variante): Schriftfarbe neu bestimmen
        try:
            gtk_settings = Gtk.Settings.get_default()
            for prop in ("gtk-theme-name", "gtk-application-prefer-dark-theme"):
                gtk_settings.connect(
                    "notify::" + prop, lambda *_a: GLib.idle_add(self._theme_changed)
                )
        except Exception:
            pass
        try:
            self._zoom = float(_load_settings().get("zoom", 1.0))
        except (TypeError, ValueError):
            self._zoom = 1.0
        self._zoom_timer = None
        self._zoom_anchor = None
        self._drag = None
        self._stage = None      # Großansicht über den ganzen Bildschirm (Buehne)
        self._offene.add(self)
        _install_css()

    # Faden zur Ausgangsperson, gemeinsam für „Modern view“ und „Sphere“
    _faden = Faden()
    _offene = weakref.WeakSet()     # Ansichten und Netzfenster, die ihn zeigen

    def _connect_db_signals(self):
        """Auch neu zeichnen, wenn sich Etiketten oder ihre Farben ändern."""
        RelationshipView._connect_db_signals(self)
        for name in ("tag-update", "place-update", "citation-update", "source-update"):
            self.callman.add_db_signal(name, self.family_update)

    # --------------------------------------------------------------------
    # Leisten: Personendaten rechts, Ereigniskarte unten
    # --------------------------------------------------------------------
    _INFO_DEFAULT = True    # Personendaten gehören von Haus aus in die rechte Leiste

    def get_default_gramplets(self):
        """Standard-Gramplets beim ersten Öffnen dieser Ansicht."""
        try:
            side, bottom = RelationshipView.get_default_gramplets(self)
        except Exception:
            side, bottom = (), ()
        side, bottom = tuple(side), tuple(bottom)
        if self._INFO_DEFAULT and _INFO_ID not in side:
            side = (_INFO_ID,) + side
        if _EVENTMAP_ID not in bottom:
            bottom = bottom + (_EVENTMAP_ID,)
        return (side, bottom)

    def set_active(self):
        if self.dbstate.db.is_open():
            self._faden.ankunft(self.dbstate.db, self.get_active())
        RelationshipView.set_active(self)
        self._ensure_bars()
        self._watch_sidebar()
        if self._mode == "kugel":
            GLib.idle_add(self._sphere_check)
        if self._mode in ("netz", "kugel"):
            GLib.idle_add(self._stage_auto)

    def set_inactive(self):
        # andere Ansicht gewählt: Großansicht schließen, ohne neu zu zeichnen
        self._close_stage()
        RelationshipView.set_inactive(self)

    # --------------------------------------------------------------------
    # Großansicht: Netz und Sphere über den ganzen Bildschirm
    # --------------------------------------------------------------------
    def _stage_auto(self):
        """Beim Öffnen von Netz oder Sphere gleich groß zeigen (abschaltbar)."""
        if (self._stage is None and getattr(self, "active", False)
                and self._mode in ("netz", "kugel")
                and _load_settings().get("grossansicht", True)):
            self._open_stage()
        return False

    def _main_window(self):
        uistate = getattr(self, "uistate", None)
        return getattr(uistate, "window", None) if uistate is not None else None

    def _open_stage(self, _button=None):
        """Großansicht öffnen und Netz bzw. Sphere dorthin umziehen."""
        parent = self._main_window()
        handle = self.get_active() if hasattr(self, "get_active") else None
        handle = handle or self.old_handle
        if self._stage is not None or parent is None or not handle:
            return False
        texts = {
            "close": "✕ " + _("Close (Esc)"),
            "close_tip": _("Close full screen and show it in Gramps again"),
            "auto": _("Show full screen when opening"),
            "auto_tip": _("Show the network and Sphere on the whole screen right away when the view opens"),
        }
        stage = Buehne(parent, self._stage_key, lambda: self._stage_closed(stage), texts,
                       auto=_load_settings().get("grossansicht", True),
                       on_auto=lambda on: _save_settings(grossansicht=bool(on)))
        self._stage = stage
        self._manual_for = None          # in der Großansicht neu einpassen
        self._zoom_anchor = None
        self.old_handle = None
        self._change_person(handle)
        return False

    def _close_stage(self):
        """Großansicht schließen, ohne die Ansicht neu zu zeichnen."""
        stage, self._stage = self._stage, None
        if stage is not None:
            stage.close()

    def _stage_closed(self, stage):
        """Großansicht wurde geschlossen (Esc oder Knopf): Bild zurück in
        die Ansicht holen und wieder an deren Größe anpassen."""
        if self._stage is not stage:
            return
        self._stage = None
        self._manual_for = None
        self._zoom_anchor = None
        handle = self.old_handle
        self.old_handle = None
        GLib.idle_add(lambda: self._change_person(handle) and False)

    def _stage_key(self, action):
        """Tasten der Großansicht: "in", "out" (Größe) und "fit" (einpassen)."""
        if self._mode == "kugel":
            sphere = getattr(self, "_sphere", None)
            if sphere is None:
                return
            if action == "fit":
                sphere.zoom_to(1.0)
            else:
                sphere.zoom_step(0.12 if action == "in" else -0.12)
            return
        if self._mode != "netz":
            return
        if action == "fit":
            self._fit_now()
            return
        scroller = self._scroller()
        x = y = None
        if scroller is not None:
            hadj, vadj = scroller.get_hadjustment(), scroller.get_vadjustment()
            # Mitte des sichtbaren Ausschnitts bleibt stehen
            x = hadj.get_value() + hadj.get_page_size() / 2.0
            y = vadj.get_value() + vadj.get_page_size() / 2.0
        self._net_zoom_step(1 if action == "in" else -1, x, y, scroller)

    def _stage_button(self):
        """Knopf „Großansicht“ über Netz und Sphere (nur in Gramps selbst)."""
        button = Gtk.Button(label="⛶ " + _("Full screen"))
        button.set_tooltip_text(_("Show on the whole screen (Esc closes, + and − change the size)"))
        button.connect("clicked", self._open_stage)
        return button

    def _stage_placeholder(self):
        """Platzhalter in Gramps, solange die Großansicht offen ist."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(24)
        label = Gtk.Label()
        label.set_markup(_muted(_esc(_("The picture is open in full screen."))))
        box.pack_start(label, False, False, 0)
        back = Gtk.Button(label=_("Show here again"))
        back.set_halign(Gtk.Align.CENTER)
        back.connect("clicked", lambda _b: self._stage.close() if self._stage is not None else None)
        box.pack_start(back, False, False, 0)
        return box

    def _sphere_check(self):
        """Nach dem Wechsel in diese Ansicht: steht die Kugel wirklich da?
        Wenn nicht (z. B. nach dem Umschalten zwischen Beziehungen und
        Diagramme), die Ansicht neu aufbauen."""
        sphere = getattr(self, "_sphere", None)
        handle = self.get_active()
        if not handle:
            return False
        if (sphere is None or sphere.get_parent() is None or not sphere.nodes
                or sphere.focus != handle or not sphere.get_mapped()):
            self.old_handle = None
            self._change_person(handle)
        else:
            sphere.set_size_request(*self._available_area())
            sphere.refresh()
        return False

    def _ensure_bars(self):
        """Richtet die Leisten einmalig ein, auch wenn sie schon gespeichert
        waren: Personendaten nach rechts, Ereigniskarte nach unten. Andere
        Gramplets bleiben. Schließt man danach eines, kommt es nicht wieder."""
        if (getattr(self, "_bars_ready", False)
                or _load_settings().get("leisten_stand", 0) >= _BARS_VERSION):
            return
        side, bottom = getattr(self, "sidebar", None), getattr(self, "bottombar", None)
        if side is None or bottom is None:
            return
        try:
            map_right = side.has_gramplet(_EVENTMAP_ID)
            map_new = not bottom.has_gramplet(_EVENTMAP_ID) or not os.path.exists(bottom.configfile)
            # früher eingefügt und inzwischen geschlossen: nicht wieder aufdrängen
            if map_right or not os.path.exists(_EVENTMAP_FLAG):
                if not bottom.has_gramplet(_EVENTMAP_ID):
                    bottom.add_gramplet(_EVENTMAP_ID)
            if not side.has_gramplet(_INFO_ID):
                side.add_gramplet(_INFO_ID)
            if map_right and bottom.has_gramplet(_EVENTMAP_ID):
                side.remove_gramplet(_EVENTMAP_ID)
            self._bars_ready = True         # gemerkt wird es in on_delete
            side.set_active()
            bottom.set_active()
            # Die Spalte war immer zu sehen: eine ausgeblendete Leiste einmal zeigen
            GLib.idle_add(self._show_bar, side, "Sidebar")
            if map_right:
                GLib.idle_add(self._show_bar, bottom, "Bottombar")
            if map_new and bottom.has_gramplet(_EVENTMAP_ID):
                self._give_map_room(bottom.get_parent())
        except Exception as err:
            _LOG.warning("Beziehungsansicht Modern: Leisten nicht eingerichtet (%s)", err)

    @staticmethod
    def _give_map_room(paned):
        """Untere Leiste einmalig so hoch ziehen, dass die Landkarte zu sehen
        ist (von sich aus öffnet Gramps sie nur ein paar Zeilen hoch)."""
        if paned is None:
            return

        def adjust():
            height = paned.get_allocated_height()
            if height - paned.get_position() < _MAP_ROOM:
                paned.set_position(max(int(height * 0.55), height - _MAP_ROOM))
            return False

        def drawn(widget, _ctx):            # erst jetzt steht die Höhe fest
            widget.disconnect(handler)
            GLib.idle_add(adjust)
            return False

        handler = paned.connect("draw", drawn)
        paned.queue_draw()

    def on_delete(self):
        """Gramps wird beendet und speichert die Leisten: erst jetzt gilt die
        Umstellung als erledigt (nach einem Absturz läuft sie noch einmal)."""
        RelationshipView.on_delete(self)
        if getattr(self, "_bars_ready", False):
            _save_settings(leisten_stand=_BARS_VERSION)

    def _show_bar(self, bar, action_name):
        """Leiste einblenden, der Haken im Menü Ansicht folgt."""
        if not bar.get_property("visible"):
            bar.show()
            try:
                action = self.uimanager.get_action(self.action_group, action_name)
                action.set_state(GLib.Variant.new_boolean(True))
            except Exception as err:
                _LOG.debug("Haken für %s nicht gesetzt (%s)", action_name, err)
        return False

    def _info_gramplet(self):
        """Das Gramplet mit den Personendaten in der sichtbaren rechten Leiste, sonst None."""
        bar = getattr(self, "sidebar", None)
        if bar is None or not bar.get_property("visible"):
            return None
        for page in list(bar.get_children()) + list(bar.detached_gramplets):
            if getattr(page, "gname", None) == _INFO_ID:
                return page
        return None

    def _has_column(self):
        """Eigene Spalte zeichnen? Nie bei den Karten; neben Netz und Kugel
        nur, wenn die Leiste die Personendaten nicht schon zeigt."""
        return self._mode in ("netz", "kugel") and self._info_gramplet() is None

    def _watch_sidebar(self):
        """Personendaten in der Leiste geöffnet, geschlossen oder Leiste
        ausgeblendet: Spalte neben Netz und Kugel anpassen."""
        bar = getattr(self, "sidebar", None)
        if bar is None or getattr(self, "_sidebar_watched", None) is bar:
            return
        self._sidebar_watched = bar
        for signal in ("page-added", "page-removed", "show", "hide"):
            bar.connect(signal, lambda *_a: GLib.idle_add(self._sidebar_changed))

    def _sidebar_changed(self):
        if (getattr(self, "active", False) and self.old_handle
                and self._has_column() != getattr(self, "_column_drawn", None)):
            self._refit()
        return False

    def _update_info(self):
        """Personendaten in der Leiste neu zeichnen (Größe oder Thema geändert)."""
        page = self._info_gramplet()
        if page is not None and getattr(page, "pui", None) is not None:
            page.pui.update()

    # --------------------------------------------------------------------
    # Hauptmethode: wird von RelationshipView.change_person aufgerufen
    # --------------------------------------------------------------------
    def _change_person(self, obj):
        if self.redrawing:
            return False
        self.redrawing = True
        try:
            self._draw(obj)
        finally:
            self.redrawing = False
        return True

    def _draw(self, handle):
        _update_text_colour(self.vbox)
        _load_thread()
        for child in self.header.get_children():
            self.header.remove(child)
        for child in self.vbox.get_children():
            self.vbox.remove(child)
        self.child = None

        db = self.dbstate.db
        person = None
        if handle and db.is_open():
            person = _safe_get(db, "person", handle)

        if person is None:
            self.uimanager.set_actions_sensitive(self.family_action, False)
            self.uimanager.set_actions_sensitive(self.order_action, False)
            hint = Gtk.Label()
            hint.set_markup(_muted(_("No active person selected.")))
            hint.set_margin_top(24)
            self.vbox.pack_start(hint, False, False, 0)
            self.vbox.show_all()
            return

        if handle != self._expanded_for:
            self._expanded = set()
            self._expanded_for = handle
        self.old_handle = handle
        self.uimanager.set_actions_sensitive(self.family_action, True)
        self.reorder_sensitive = len(person.get_family_handle_list()) > 1
        self.uimanager.set_actions_sensitive(
            self.order_action, self.reorder_sensitive
        )

        self._thread_step(handle)
        self._draw_header(person)
        if _thread["on"]:
            self.header.pack_start(self._thread_bar(), False, False, 0)

        columns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        columns.get_style_context().add_class("mrv-view")
        columns.set_margin_top(8)
        columns.set_margin_start(4)
        columns.set_margin_end(4)

        if self._mode not in ("netz", "kugel") and self._stage is not None:
            self._close_stage()
        if self._mode == "netz":
            content = self._draw_network(person)
        elif self._mode == "kugel":
            content = self._draw_sphere(person)
        else:
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            self._draw_grandparents(content, person)
            self._draw_parent_families(content, person)
            self._draw_own_families(content, person)
        if self._stage is not None:
            # Großansicht offen: Netz bzw. Sphere dort zeigen, hier einen Hinweis
            if _thread["on"]:
                content.pack_start(self._thread_bar(), False, False, 0)
                content.reorder_child(content.get_children()[-1], 0)
            self._stage.set_content(content, '<span size="large" weight="bold">%s</span>  %s' % (
                _esc(name_displayer.display(person)), _muted("[%s]" % _esc(person.get_gramps_id()))))
            content = self._stage_placeholder()
        columns.pack_start(content, True, True, 0)

        size = self._size()
        for css in ("mrv-zoom-s", "mrv-zoom-l"):
            self.header.get_style_context().remove_class(css)
        if size["css"]:
            columns.get_style_context().add_class(size["css"])
            self.header.get_style_context().add_class(size["css"])

        self._column_drawn = self._has_column()
        if self._column_drawn:
            info = self._draw_info(person)
            info.set_size_request(_info_width(), -1)
            columns.pack_start(info, False, False, 0)

        self.child = columns
        self.vbox.pack_start(columns, False, False, 0)
        self.header.show_all()
        self.vbox.show_all()

    # --------------------------------------------------------------------
    # Faden zur Ausgangsperson
    # --------------------------------------------------------------------
    def _thread_step(self, handle):
        db = self.dbstate.db
        self._faden.schritt(db, handle)
        self._faden.entfernen(lambda h: _safe_get(db, "person", h) is None)

    def _thread_bar(self):
        """Zeile „Ausgangsperson ━ … ━ gezeigte Person“. Sie ist immer da, damit
        beim ersten Klick nichts verrutscht."""
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        bar.get_style_context().add_class("mrv-view")
        bar.set_size_request(-1, _THREAD_ROOM - 6)
        start, hidden, rest = self._faden.ausschnitt()

        def line(text):
            label = Gtk.Label()
            label.set_markup('<span foreground="%s" weight="bold">%s</span>' % (_thread["color"], text))
            bar.pack_start(label, False, False, 0)

        line("●")
        for handle in start:
            bar.pack_start(self._thread_person(handle, _("Start person")), False, True, 0)
        if hidden:
            line("━━")
            more = Gtk.Button(label="… %d …" % len(hidden))
            more.set_relief(Gtk.ReliefStyle.NONE)
            more.get_style_context().add_class("mrv-link")
            more.set_tooltip_text(_("Show the people in between"))
            more.connect("clicked", self._thread_menu, hidden)
            bar.pack_start(more, False, False, 0)
        bar.pack_end(self._thread_switch(), False, False, 4)
        for handle in rest:
            line("━━")
            bar.pack_start(self._thread_person(handle), False, True, 0)
        if not rest:
            hint = Gtk.Label(xalign=0)
            hint.set_markup(_muted(_esc(_("Start person – the thread leads back here."))))
            hint.set_ellipsize(Pango.EllipsizeMode.END)
            bar.pack_start(hint, True, True, 6)
            return bar
        new = Gtk.Button(label=_("Start here"))
        new.set_tooltip_text(_("Make the person shown the new start person"))
        new.connect("clicked", self._thread_new)
        bar.pack_end(new, False, False, 0)
        back = Gtk.Button(label="↩ " + _("Back to start person"))
        back.set_tooltip_text(self._person_name(start[0]))
        back.connect("clicked", lambda _b: self.change_active(start[0]))
        bar.pack_end(back, False, False, 4)
        return bar

    def _thread_switch(self):
        """Aufklappmenü „Faden“: anzeigen oder nicht, Farbe wählen. Ist der Faden
        aus, steht es bei Karten, Netz und Sphere, damit man ihn wiederfindet."""
        button = Gtk.MenuButton()
        button.set_valign(Gtk.Align.CENTER)
        button.set_tooltip_text(_("Show or hide the thread to the start person, choose its color"))
        inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        inner.pack_start(Gtk.Label(label=_("Thread")), False, False, 0)
        inner.pack_start(Gtk.Image.new_from_icon_name("pan-down-symbolic", Gtk.IconSize.MENU), False, False, 0)
        button.add(inner)
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        column.set_border_width(8)
        check = Gtk.CheckButton(label=_("Show thread"))
        check.set_active(_thread["on"])
        check.connect("toggled", lambda c: self._thread_save(faden_an=c.get_active()))
        column.pack_start(check, False, False, 0)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row.pack_start(Gtk.Label(label=_("Color")), False, False, 0)
        rgba = Gdk.RGBA()
        rgba.parse(_thread["color"])
        choose = Gtk.ColorButton()
        choose.set_rgba(rgba)
        choose.set_title(_("Color of the thread"))
        choose.connect("color-set", self._thread_color_set)
        row.pack_start(choose, False, False, 0)
        original = Gtk.Button(label=_("Original red"))
        original.set_sensitive(_thread["color"].upper() != _THREAD_COLOR)
        original.connect("clicked", lambda _b: self._thread_save(faden_farbe=_THREAD_COLOR))
        row.pack_start(original, False, False, 0)
        column.pack_start(row, False, False, 0)
        column.show_all()
        popover = Gtk.Popover()
        popover.add(column)
        button.set_popover(popover)
        return button

    def _thread_color_set(self, button):
        rgba = button.get_rgba()
        self._thread_save(faden_farbe="#%02X%02X%02X" % tuple(
            int(round(c * 255)) for c in (rgba.red, rgba.green, rgba.blue)))

    def _thread_save(self, **values):
        """Einstellung merken und überall neu zeichnen, wo der Faden zu sehen ist."""
        _save_settings(**values)
        for view in list(self._offene):
            GLib.idle_add(view._thread_redraw)
            if "faden_an" in values:
                # Zeile kommt dazu oder fällt weg: noch einmal, wenn die neue Höhe feststeht
                GLib.timeout_add(200, view._thread_redraw)

    def _thread_redraw(self):
        if getattr(self, "active", False) and self.old_handle:      # sonst zeichnet set_active neu
            self._refit()
        return False

    def _stands_alone(self):
        """Großansicht oder eigenes Fenster: der Kopf der Ansicht ist nicht zu sehen."""
        return self._stage is not None

    def _thread_people(self):
        return list(self._faden.personen) if _thread["on"] else []

    def _person_name(self, handle):
        person = _safe_get(self.dbstate.db, "person", handle)
        return name_displayer.display(person) if person is not None else _("unknown")

    def _thread_person(self, handle, note=""):
        """Name auf dem roten Faden: Klick, Doppelklick, Rechtsklick wie überall."""
        person = _safe_get(self.dbstate.db, "person", handle)
        name = self._person_name(handle)
        button = Gtk.Button()
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.get_style_context().add_class("mrv-link")
        label = Gtk.Label()
        text = _inked(_tag_ink(self.dbstate.db, person), _esc(name))
        label.set_markup("<b>%s</b>" % text if handle == self.old_handle else text)
        label.set_ellipsize(Pango.EllipsizeMode.END)
        label.set_width_chars(min(len(name), 12))
        label.set_max_width_chars(28)
        button.add(label)
        button.set_tooltip_text("\n".join(
            x for x in (note, name, _("Click: move to center · Double-click: edit person")) if x))
        button.connect("button-press-event", self._person_press, handle)
        return button

    def _thread_menu(self, button, handles):
        menu = Gtk.Menu()
        for handle in handles:
            item = Gtk.MenuItem(label=self._person_name(handle))
            item.connect("activate", lambda _i, h=handle: self.change_active(h))
            menu.append(item)
        menu.show_all()
        menu.attach_to_widget(button, None)
        menu.popup_at_widget(button, Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST, None)

    def _thread_new(self, _button=None):
        self._faden.neu()
        handle, self.old_handle = self.old_handle, None
        GLib.idle_add(lambda: self._change_person(handle) and False)

    # --------------------------------------------------------------------
    # Kopfbereich
    # --------------------------------------------------------------------
    def _draw_header(self, person):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.get_style_context().add_class("mrv-view")

        initials = "".join(
            part[:1] for part in name_displayer.display(person).split()[:2]
        )
        avatar = Gtk.Label()
        avatar.set_markup(
            '<span size="x-large" weight="bold" foreground="%s">%s</span>'
            % (self._sex_color(person), _esc(initials.upper()))
        )
        avatar.set_size_request(44, 44)
        photo = self._photo(person, 72, 110)
        box.pack_start(photo if photo is not None else avatar, False, False, 0)

        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title = Gtk.Label(xalign=0)
        title.set_markup(
            '<span size="x-large" weight="bold">%s</span>  %s'
            % (
                _inked(_tag_ink(self.dbstate.db, person), _esc(name_displayer.display(person))),
                _muted("[%s]" % _esc(person.get_gramps_id())),
            )
        )
        title.set_selectable(True)
        text.pack_start(title, False, False, 0)

        rows = self._life_rows(person, age=False)
        occupation = self._occupation(person)
        joined = "  ·  ".join([sign + "\u00a0" + line for sign, line in rows]
                              + ([_esc(occupation)] if occupation else []))
        if self._mode != "karten" and "\n" not in joined and _shown_length(joined) <= 70:
            # Netz und Sphere brauchen die Höhe: Kurzes bleibt in einer Zeile
            line = Gtk.Label(xalign=0)
            line.set_markup(_muted(joined))
            line.set_line_wrap(True)
            text.pack_start(line, False, False, 0)
        else:
            if rows:
                text.pack_start(self._life_grid(rows), False, False, 0)
            if occupation:
                line = Gtk.Label(xalign=0)
                line.set_markup(_muted(_esc(occupation)))
                line.set_line_wrap(True)
                text.pack_start(line, False, False, 0)
        box.pack_start(text, True, True, 0)

        chips = []
        for tag_handle in person.get_tag_list():
            tag = _safe_get(self.dbstate.db, "tag", tag_handle)
            if tag is not None:
                chips.append('<span foreground="%s">●</span>\u00a0%s' % (
                    _tag_color(tag.get_color()), _inked(_tag_ink_of(tag), _esc(tag.get_name()))))
        tags = Gtk.Label(xalign=0)
        tags.set_markup("   ".join(chips))
        tags.set_tooltip_text(_("Tags of this person, each circle in the color of its tag"))
        tags_beside = _shown_length("   ".join(chips)) <= 40
        if chips and not tags_beside:       # viele oder lange: eigene Zeile, sonst laufen sie aus dem Fenster
            tags.set_line_wrap(True)
            text.pack_start(tags, False, False, 0)
        box.pack_end(info_knopf(self._main_window, self._PLUGIN_ID), False, False, 0)
        box.pack_end(self._mode_switch(), False, False, 0)
        box.pack_end(self._size_switch(), False, False, 6)
        if not _thread["on"]:
            box.pack_end(self._thread_switch(), False, False, 0)
        if chips and tags_beside:
            box.pack_end(tags, False, False, 0)

        self.header.pack_start(box, False, False, 0)

    # --------------------------------------------------------------------
    # Großeltern
    # --------------------------------------------------------------------
    def _draw_grandparents(self, content, person):
        db = self.dbstate.db
        fam_handle = person.get_main_parents_family_handle()
        if not fam_handle:
            return
        family = _safe_get(db, "family", fam_handle)
        if family is None:
            return

        grid = Gtk.Grid(column_spacing=8, row_spacing=8)
        grid.set_column_homogeneous(True)
        col = 0
        for parent_handle in (family.get_father_handle(), family.get_mother_handle()):
            father = mother = None
            parent = _safe_get(db, "person", parent_handle) if parent_handle else None
            if parent is not None:
                gp_handle = parent.get_main_parents_family_handle()
                if gp_handle:
                    gp_family = _safe_get(db, "family", gp_handle)
                    if gp_family is not None:
                        father = gp_family.get_father_handle()
                        mother = gp_family.get_mother_handle()
            for gp in (father, mother):
                if gp:
                    widget = self._person_card(gp)
                elif parent is not None:
                    widget = self._add_card(
                        _("+ Add parents"),
                        self._add_parents_for,
                        parent.get_handle(),
                    )
                else:
                    widget = self._empty_card(_("unknown"))
                grid.attach(widget, col, 0, 1, 1)
                col += 1

        content.pack_start(self._section(_("Grandparents")), False, False, 0)
        content.pack_start(grid, False, False, 0)

    # --------------------------------------------------------------------
    # Elternfamilien mit Geschwistern
    # --------------------------------------------------------------------
    def _draw_parent_families(self, content, person):
        db = self.dbstate.db
        handles = person.get_parent_family_handle_list()
        if not handles:
            content.pack_start(self._section(_("Parents")), False, False, 0)
            content.pack_start(
                self._add_card(
                    _("+ Add parents"),
                    self._add_parents_for,
                    person.get_handle(),
                ),
                False,
                False,
                0,
            )
            return

        main = person.get_main_parents_family_handle()
        handles = sorted(handles, key=lambda h: h != main)
        for fam_handle in handles:
            family = _safe_get(db, "family", fam_handle)
            if family is None:
                continue
            label = _("Parents") + "  ·  " + family.get_gramps_id()
            if fam_handle != main:
                label = _("Other parents") + "  ·  " + family.get_gramps_id()
            content.pack_start(self._section(label, _tag_ink(db, family)), False, False, 0)
            content.pack_start(
                self._couple_row(
                    family, family.get_father_handle(), family.get_mother_handle()
                ),
                False,
                False,
                0,
            )

            if self.show_siblings:
                siblings = [
                    ref.ref
                    for ref in family.get_child_ref_list()
                    if ref.ref != person.get_handle()
                ]
                if siblings:
                    row = Gtk.FlowBox()
                    row.set_selection_mode(Gtk.SelectionMode.NONE)
                    row.set_max_children_per_line(12)
                    lead = Gtk.Label()
                    lead.set_markup(_muted(_("Siblings:")))
                    row.add(lead)
                    for sib in siblings:
                        row.add(self._person_link(sib))
                    content.pack_start(row, False, False, 0)

    # --------------------------------------------------------------------
    # eigene Familien mit Kindern
    # --------------------------------------------------------------------
    def _draw_own_families(self, content, person):
        db = self.dbstate.db
        handles = person.get_family_handle_list()
        if not handles:
            content.pack_start(self._section(_("Family")), False, False, 0)
            content.pack_start(
                self._add_card(
                    _("+ Add partner"),
                    self._add_spouse_for,
                    person.get_handle(),
                ),
                False,
                False,
                0,
            )
            return

        for fam_handle in handles:
            family = _safe_get(db, "family", fam_handle)
            if family is None:
                continue
            content.pack_start(
                self._section(_("Family") + "  ·  " + family.get_gramps_id(), _tag_ink(db, family)),
                False,
                False,
                0,
            )
            content.pack_start(
                self._couple_row(
                    family,
                    family.get_father_handle(),
                    family.get_mother_handle(),
                    highlight=person.get_handle(),
                ),
                False,
                False,
                0,
            )

            kids = Gtk.FlowBox()
            kids.set_selection_mode(Gtk.SelectionMode.NONE)
            kids.set_homogeneous(True)
            kids.set_min_children_per_line(2)
            kids.set_max_children_per_line(6)
            kids.set_column_spacing(8)
            kids.set_row_spacing(8)
            for ref in family.get_child_ref_list():
                kids.add(self._person_card(ref.ref, fixed_photo=True))
            add = self._add_card(_("+ Child"), self._edit_family, family.get_handle())
            add.set_valign(Gtk.Align.START)     # nicht so hoch wie das höchste Kind
            kids.add(add)
            content.pack_start(kids, False, False, 0)

    # --------------------------------------------------------------------
    # Umschalter Ansicht 1 (Karten) / Ansicht 2 (Netz)
    # --------------------------------------------------------------------
    def _mode_switch(self):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        box.get_style_context().add_class("linked")
        choices = {
            "karten": (_("Cards"), _("View 1: family as cards")),
            "netz": (_("Network"), _("View 2: relationship network around the person")),
            "kugel": ("Sphere", _("View 3: relationship sphere – drag with the mouse button to rotate")),
        }
        first = None
        buttons = []
        for mode in self._MODES:
            text, tip = choices[mode]
            if first is None:
                first = Gtk.RadioButton.new_with_label(None, text)
                button = first
            else:
                button = Gtk.RadioButton.new_with_label_from_widget(first, text)
            buttons.append((button, mode, tip))
        for button, mode, tip in buttons:
            button.set_mode(False)
            button.set_tooltip_text(tip)
            button.set_active(self._mode == mode)
            button.connect("toggled", self._mode_toggled, mode)
            box.pack_start(button, False, False, 0)
        box.set_valign(Gtk.Align.CENTER)
        return box

    def _size(self):
        return _SIZES.get(_load_settings().get("groesse", "mittel"), _SIZES["mittel"])

    def _size_switch(self):
        combo = Gtk.ComboBoxText()
        keys = ["klein", "mittel", "gross"]
        for key, text in zip(keys, (_("Small"), _("Medium"), _("Large"))):
            combo.append(key, text)
        current = _load_settings().get("groesse", "mittel")
        combo.set_active(keys.index(current) if current in keys else 1)
        combo.set_tooltip_text(_("Font and box size"))
        combo.set_valign(Gtk.Align.CENTER)
        combo.connect("changed", self._size_changed)
        return combo

    def _size_changed(self, combo):
        key = combo.get_active_id()
        if not key:
            return
        _save_settings(groesse=key)
        self._update_info()
        handle = self.old_handle
        self.old_handle = None
        GLib.idle_add(lambda: self._change_person(handle) and False)

    def _mode_toggled(self, button, mode):
        if not button.get_active() or mode == self._mode:
            return
        self._mode = mode
        _save_settings(**{self._MODE_KEY: mode})
        # aktive Person nehmen (old_handle kann beim Netz gerade leer sein)
        handle = self.get_active() or self.old_handle
        self.old_handle = None
        GLib.idle_add(lambda: self._change_person(handle) and False)
        if mode == "kugel":
            GLib.timeout_add(300, self._sphere_check)
        if mode in ("netz", "kugel"):
            GLib.timeout_add(350, self._stage_auto)

    def show_net(self, handle):
        """Netz dieser Person zeigen (Rechtsklick in den Referenzen). Die
        gespeicherte Wahl der Darstellung bleibt unverändert."""
        self._mode = "netz"
        self.change_active(handle)
        self.old_handle = None
        GLib.idle_add(lambda: self._change_person(handle) and False)
        GLib.timeout_add(350, self._stage_auto)

    # --------------------------------------------------------------------
    # Ansicht 2: Beziehungsnetz
    # --------------------------------------------------------------------
    _SLOT = 152     # Breite eines Platzes im Netz
    _CARD = 144     # Breite einer Karte im Netz
    _ROW = 118      # Abstand zwischen zwei Generationen
    _SIDE = 210     # Breite einer Seitenspalte für Verbindungen
    _LINK_STEP = 96 # Abstand der Verbindungskarten
    _MAX_NET = 300  # höchstens so viele Vorfahren und Nachkommen zusammen
    _MAX_LINKS = 40 # höchstens so viele Verbindungen im Netz
    _MAX_GENERATIONS = 10 # höchstens so viele Reihen Vorfahren bzw. Nachkommen
    _BIG_NET = 35   # ab so vielen Kästchen rückt das Netz enger zusammen …
    _NET_ROOM = 4.0 # … bis so viel Platz je Kästchen bleibt (1 = lückenlos)
    _SHRINK_PASSES = 8 # … in höchstens so vielen Schritten

    def _apply_net_size(self, zoom):
        """Maße aller Kästchen im Netz für eine Zoomstufe."""
        size = self._size()
        self._CARD = int(size["card"] * zoom)
        self._SLOT = self._CARD + int(12 * zoom)
        self._ROW = int(size["row"] * zoom)
        self._LINK_STEP = int(size["step"] * zoom)
        self._SIDE = self._CARD + int(60 * zoom)
        self._CHAR = size["char"] * zoom
        self._CAP_H = int(size["cap"] * zoom)
        self._CARD_H = int(size["card_h"] * zoom)
        self._NODE_H = self._CAP_H + self._CARD_H
        # Schrift nie kleiner als 7 pt, damit sie lesbar bleibt
        self._net_font(max(7.0, size["pt"] * zoom))

    def _net_font(self, points):
        _set_net_font(points)

    def _fit_mode(self):
        """Einpassen ist immer an – außer man hat für die gerade gezeigte
        Person selbst gezoomt (Mausrad oder 100 %). Beim nächsten
        Personenwechsel wird wieder eingepasst."""
        manual = getattr(self, "_manual_for", None)
        return manual is None or manual != getattr(self, "_net_person", None)

    def _available_area(self):
        """Freier Platz für das Netz im sichtbaren Bereich (Breite, Höhe)."""
        if self._stage is not None:
            # Großansicht: ganzer Bildschirm, keine rechte Spalte
            width, height = self._stage.area()
            return max(300, width), max(250, height - (44 + 34 + 24) - _thread_room())
        scroller = self._scroller()
        width = height = 0
        if scroller is not None:
            width = scroller.get_allocated_width()
            height = scroller.get_allocated_height()
        if width < 300 or height < 250:
            return 1000, 650
        if self._has_column():
            width -= _info_width() + 16  # rechte Spalte mit Abstand
        width -= 24                      # Rollbalken, Ränder
        height -= 44 + 34 + 24           # Zeile über dem Netz, Legende, Ränder
        return max(300, width), max(250, height)

    def _watch_resize(self):
        """Bei geänderter Fenstergröße neu einpassen."""
        scroller = self._scroller()
        if scroller is None or getattr(self, "_resize_watch", None) is scroller:
            return
        self._resize_watch = scroller
        self._fit_size = (scroller.get_allocated_width(), scroller.get_allocated_height())
        self._resize_timer = None

        def changed(widget, allocation):
            old = getattr(self, "_fit_size", (0, 0))
            new = (allocation.width, allocation.height)
            if abs(new[0] - old[0]) < 60 and abs(new[1] - old[1]) < 60:
                return
            self._fit_size = new
            if self._mode == "netz" and self._fit_mode():
                # schon für (fast) diese Größe angeordnet? Dann nicht noch
                # einmal aufbauen – sonst zucken die Kästchen beim Öffnen
                # der Großansicht
                done = getattr(self, "_net_target", None)
                area = self._available_area()
                if done and abs(area[0] - done[0]) < 60 and abs(area[1] - done[1]) < 60:
                    return
            if self._mode == "kugel":
                if self._resize_timer is not None:
                    GLib.source_remove(self._resize_timer)
                self._resize_timer = GLib.timeout_add(300, self._sphere_resize)
                return
            if self._mode != "netz" or not self._fit_mode():
                return
            if self._resize_timer is not None:
                GLib.source_remove(self._resize_timer)
            self._resize_timer = GLib.timeout_add(300, self._refit)

        scroller.connect("size-allocate", changed)

    def _theme_changed(self):
        if getattr(self, "old_handle", None):
            self._refit()
            self._update_info()
        return False

    def _refit(self):
        self._resize_timer = None
        handle = self.old_handle
        self.old_handle = None
        db = self.dbstate.db
        if handle and (db is None or not db.is_open() or _safe_get(db, "person", handle) is None):
            # Person gelöscht oder anderer Stammbaum geöffnet: aktive Person nehmen
            handle = self.get_active() if hasattr(self, "get_active") else None
        self._change_person(handle)
        return False

    def _draw_network(self, person):
        """Beziehungsnetz: bis zu 10 Generationen Vorfahren über der Person,
        bis zu 10 Generationen Nachkommen darunter (getrennt einstellbar,
        zusammen höchstens _MAX_NET Personen, die nächsten zuerst),
        Geschwister links, Partner rechts und alle Verbindungen zu anderen
        Personen in den Seitenspalten. Wird bei jedem Personenwechsel neu
        aufgebaut."""
        db = self.dbstate.db
        me = person.get_handle()
        settings = _load_settings()
        # Reihen Vorfahren und Nachkommen (einstellbar über dem Netz)
        up, down = self._net_generations()
        self._net_person = person.get_handle()
        if getattr(self, "_manual_for", None) not in (None, self._net_person):
            # andere Person: eigene Größe vergessen, wieder einpassen
            self._manual_for = None
        fit = self._fit_mode()
        # immer bei 100 % anordnen und danach vergrößern/verkleinern: so
        # behält das Netz beim Zoomen seine Form (quer wie der Bildschirm)
        self._apply_net_size(1.0)
        half = self._NODE_H / 2.0                 # halbe Höhe eines Knotens
        card_mid = half - self._CARD_H / 2.0      # Mitte des Kästchens zur Knotenmitte
        slot, row_h = self._SLOT, self._ROW

        # --- Vorfahren und Nachkommen Reihe für Reihe sammeln, die nächsten
        # zuerst; nie mehr als nötig aus der Datenbank lesen
        def parents_of(handle):
            pers = _safe_get(db, "person", handle)
            fam_h = pers.get_main_parents_family_handle() if pers else None
            fam = _safe_get(db, "family", fam_h) if fam_h else None
            if fam is None:
                return None, None
            return fam.get_father_handle(), fam.get_mother_handle()

        def kids_of(handle):
            pers = _safe_get(db, "person", handle)
            kids = []
            for fam_h in pers.get_family_handle_list() if pers else []:
                fam = _safe_get(db, "family", fam_h)
                if fam is None:
                    continue
                for ref in fam.get_child_ref_list():
                    if ref.ref not in kids:
                        kids.append(ref.ref)
            return kids

        # Einträge: [Reihe, Platz bzw. Nummer des Elternteils, Handle]; known
        # = Zahl der bekannten Verwandten der Einträge, die schon geprüft sind
        def collect(depth, relatives):
            found, known, at = [[0, 0, me]], [], 0
            while at < len(found) and len(found) <= self._MAX_NET:
                level, place_no, handle = found[at]
                nearest = relatives(handle, place_no, at) if level < depth else []
                known.append(len(nearest))
                found.extend([level + 1, number, h] for number, h in nearest)
                at += 1
            return found, known

        anc_found, anc_known = collect(up, lambda h, place_no, _at: [
            (place_no * 2 + side, p) for side, p in enumerate(parents_of(h)) if p])
        desc_found, desc_known = collect(down, lambda h, _no, at: [(at, kid) for kid in kids_of(h)])

        # Plätze verteilen: jede Seite bekommt mindestens die Hälfte, was die
        # eine nicht braucht, darf die andere nutzen
        anc_count, desc_count = len(anc_found) - 1, len(desc_found) - 1
        room = self._MAX_NET
        desc_count = min(desc_count, max(room // 2, room - anc_count))
        anc_count = min(anc_count, room - desc_count)

        def left_out(known, shown):
            # bekannte, aber nicht gezeigte Verwandte der gezeigten Personen
            return max(0, sum(known[:shown + 1]) - shown)

        hidden_anc = left_out(anc_known, anc_count)
        hidden = [left_out(desc_known, desc_count)]

        # Ahnenreihen: Platz 0 = Vater des Vaters …, leere Plätze sind None
        anc = {0: [me]}
        for level, place_no, handle in anc_found[1:anc_count + 1]:
            anc.setdefault(level, [None] * (2 ** level))[place_no] = handle
        up = max(anc)

        # Nachkommen als Baum (Handle, [Kinder])
        nodes = [(me, [])]
        for _level, parent_no, handle in desc_found[1:desc_count + 1]:
            node = (handle, [])
            nodes[parent_no][1].append(node)
            nodes.append(node)
        tree = nodes[0]
        desc_pos = {}

        def place(node, left, depth):
            handle, kids = node
            if not kids:
                desc_pos[(handle, depth, left)] = (left + slot / 2.0, depth, handle)
                return left + slot, left + slot / 2.0
            cursor = left
            centers = []
            for kid in kids:
                cursor, center = place(kid, cursor, depth + 1)
                centers.append(center)
            middle = (centers[0] + centers[-1]) / 2.0
            desc_pos[(handle, depth, left)] = (middle, depth, handle)
            return cursor, middle

        desc_width, root_x = place(tree, 0.0, 0)

        # --- Geschwister und Partner
        siblings = []
        fam_h = person.get_main_parents_family_handle()
        fam = _safe_get(db, "family", fam_h) if fam_h else None
        if fam is not None:
            siblings = [r.ref for r in fam.get_child_ref_list() if r.ref != me]
        spouses = []
        for fh in person.get_family_handle_list():
            family = _safe_get(db, "family", fh)
            if family is None:
                continue
            for handle in (family.get_father_handle(), family.get_mother_handle()):
                if handle and handle != me and handle not in spouses:
                    spouses.append(handle)
        if "geschwister" in _hidden_links():
            siblings = []
        more_sib = max(0, len(siblings) - 6)
        siblings = siblings[:6]
        spouses = spouses[:3]

        # --- Verbindungen zu anderen Personen
        # Jede Person erscheint nur einmal: Ist sie schon in der Familie
        # zu sehen (z. B. Bruder und Trauzeuge), wird die Rolle an ihre
        # Beschriftung gehängt ("Bruder / Zeuge"). Mehrere Rollen einer
        # anderen Person werden in einer Karte zusammengefasst.
        family_handles = set(h for row in anc.values() for h in row if h)
        family_handles.update(self._tree_handles(tree))
        family_handles.update(siblings)
        family_handles.update(spouses)
        link_total, raw_links = self._connections(person, self._MAX_LINKS)
        extra_roles = {}
        grouped = []
        index_of = {}
        for handle, caption, kind, short in raw_links:
            if handle in family_handles:
                roles = extra_roles.setdefault(handle, [])
                if short not in roles:
                    roles.append(short)
                continue
            if handle in index_of:
                entry = grouped[index_of[handle]]
                if caption not in entry[1]:
                    entry[1].append(caption)
                continue
            index_of[handle] = len(grouped)
            grouped.append([handle, [caption], kind])
        links = [(h, " / ".join(c), k) for h, c, k in grouped]

        # --- Netz rund um die Person berechnen
        positions, edges = self._radial_layout(
            me, anc, up, tree, desc_width, siblings, spouses, links
        )
        # Form immer am sichtbaren Bereich ausrichten (breiter Bildschirm ->
        # Netz in die Breite), auch wenn man selbst gezoomt hat
        target = self._available_area()
        self._net_target = target
        positions = self._force_layout(positions, edges, target)
        ext_w, ext_h = self._net_extent
        if fit:
            # so skalieren, dass das Netz in den sichtbaren Bereich passt
            # (nicht kleiner als 55 %, damit die Schrift lesbar bleibt).
            # Wenige Kästchen werden nicht größer als normal – auch in der
            # Großansicht nicht (Platz für mehr Generationen)
            avail_w, avail_h = target
            factor = max(0.55, min(_FIT_MAX_ZOOM, min(avail_w / ext_w, avail_h / ext_h)))
            self._zoom = factor
        else:
            factor = self._zoom
        self._apply_net_size(factor)
        positions = {k: (x * factor, y * factor) for k, (x, y) in positions.items()}
        self._net_extent = (int(ext_w * factor) + 1, int(ext_h * factor) + 1)
        if fit:
            self._watch_resize()
        width, height = self._net_extent

        lines = []
        thread = verbinder(self._thread_people(), edges, lambda key: self._net_labels[key][0])
        hw = self._CARD / 2.0
        hh = self._NODE_H / 2.0
        for key_a, key_b, kind in edges:
            ax, ay = positions[key_a]
            bx, by = positions[key_b]
            start = _rect_exit(ax, ay, hw, hh, bx - ax, by - ay)
            end = _rect_exit(bx, by, hw, hh, ax - bx, ay - by)
            if frozenset((key_a, key_b)) in thread:
                kind = "thread"
            if start and end:
                lines.append((_umweg(start, end, [p for k, p in positions.items() if k not in (key_a, key_b)],
                                     hw, hh, (ax, ay), (bx, by)) if len(positions) <= 60 else [start, end], kind))

        lines.sort(key=lambda line: line[1] == "thread")     # Faden obenauf

        # --- Zeichenfläche
        area = Gtk.DrawingArea()
        area.set_size_request(width, height)
        # Großansicht und das Netz füllt den Bildschirm: leichtes Glühen
        self._net_glows = (self._stage is not None
                           and fills_screen(self._net_extent, target or self._available_area()))
        area._mrv_glow = ([(x - hw, y - hh, self._CARD, self._NODE_H) for x, y in positions.values()]
                          if self._net_glows else None)
        area.connect("draw", self._draw_lines, lines)
        fixed = Gtk.Fixed()
        fixed.set_size_request(width, height)
        for key, (x, y) in positions.items():
            handle, caption, active = self._net_labels[key]
            if handle in extra_roles and not active:
                caption = " / ".join([caption] + extra_roles[handle])
            fixed.put(
                self._net_node(handle, caption, self._CARD, active=active),
                int(round(x - hw)),
                int(round(y - hh)),
            )
        overlay = Gtk.Overlay()
        overlay.add(area)
        overlay.add_overlay(fixed)

        # Mausrad: Größe ändern · gedrückte Maustaste: verschieben
        events = Gtk.EventBox()
        events.add(overlay)
        # ein kleines Netz steht mittig im freien Bereich
        events.set_halign(Gtk.Align.CENTER if fit or width <= target[0] else Gtk.Align.START)
        if self._stage is not None and height < target[1]:
            events.set_margin_top(int((target[1] - height) / 2))
            events.set_margin_bottom(int((target[1] - height) / 2))
        events.add_events(
            Gdk.EventMask.SCROLL_MASK
            | Gdk.EventMask.SMOOTH_SCROLL_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        events.connect("scroll-event", self._net_scroll)
        events.connect("button-press-event", self._net_press)
        events.connect("button-release-event", self._net_release)
        events.connect("motion-notify-event", self._net_motion)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        outer.pack_start(self._net_controls(), False, False, 0)
        outer.pack_start(events, False, False, 0)
        if self._zoom_anchor is not None:
            GLib.idle_add(self._apply_zoom_anchor)
        elif fit and (width > target[0] or height > target[1]):
            # größer als der Bildschirm: aktive Person in die Mitte holen
            # (etwas später, wenn Gramps die Größe des Netzes kennt)
            GLib.timeout_add(150, self._center_net, me, positions[("me",)], target)

        more = []
        if more_sib:
            more.append(_("%d more siblings") % more_sib)
        if hidden_anc:
            more.append(_("%d more ancestors") % hidden_anc)
        if hidden[0]:
            more.append(_("%d more descendants") % hidden[0])
        if link_total > len(links):
            more.append(_("%d more connections") % (link_total - len(links)))
        legend = Gtk.Label(xalign=0)
        legend.set_markup(
            _muted(
                "—— %s    <span foreground=\"%s\">——</span> %s    "
                "<span foreground=\"%s\">- - -</span> %s    "
                "<span foreground=\"%s\">- - -</span> %s    %s%s"
                % (
                    _esc(_("Family")),
                    _FEMALE,
                    _esc(_("Marriage", "relationship view")),
                    _ROLE_COLOR,
                    _esc(_("Godparents, witnesses, priest")),
                    _ASSOC_COLOR,
                    _esc(_("Associations", "relationship view")),
                    _esc(_("“Godparent → Baptism” = the active person was godparent at this person's event")),
                    ("    · " + _esc(", ".join(more))) if more else "",
                )
            )
        )
        outer.pack_start(legend, False, False, 0)
        return outer

    # --------------------------------------------------------------------
    # Ansicht 3: Beziehungskugel (Zeichnen in beziehungsansicht_kugel.py)
    # --------------------------------------------------------------------
    def _draw_sphere(self, person):
        settings = _load_settings()
        depth = int(settings.get("kugel_tiefe", 6))
        # jedes Mal eine frische Zeichenfläche, Zustand der alten übernehmen
        old = getattr(self, "_sphere", None)
        sphere = KugelNetz(self, _)
        sphere.adopt(old)
        self._sphere = sphere
        sphere.thread = self._thread_people()
        sphere.set_thread_color(_thread["color"])
        sphere.simple = bool(settings.get("kugel_einfach", False))
        # Großansicht: größer zoomen erlaubt, Glühen, wenn sie den Bildschirm füllt
        sphere.max_zoom = _STAGE_SPHERE_MAX if self._stage is not None else 2.6
        sphere.zoom = min(sphere.zoom, sphere.max_zoom)
        sphere.glow_full = self._stage is not None
        width, height = self._available_area()
        sphere.set_size_request(width, height)

        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        label = Gtk.Label(label=_("Levels"))
        controls.pack_start(label, False, False, 0)
        combo = Gtk.ComboBoxText()
        for value in range(3, 9):
            combo.append(str(value), str(value))
        combo.set_active_id(str(depth))
        combo.set_tooltip_text(_("How many levels of connections the sphere shows (3 in front, the rest behind)"))
        combo.connect("changed", self._sphere_depth_changed)
        controls.pack_start(combo, False, False, 0)
        back = Gtk.Button(label="◀ " + _("Back"))
        back.set_tooltip_text(_("Back to the previous main person of the sphere"))
        back.connect("clicked", lambda _b: sphere.back())
        controls.pack_start(back, False, False, 0)
        align = Gtk.Button(label=_("Realign"))
        align.set_tooltip_text(_("Turn the sphere back to the person"))
        align.connect("clicked", lambda _b: sphere.realign())
        controls.pack_start(align, False, False, 0)
        simple = Gtk.CheckButton(label=_("Simple"))
        simple.set_active(sphere.simple)
        simple.set_tooltip_text(_(
            "Simple display for less powerful PCs: no grid, blur or photos. While rotating, the sphere "
            "switches to it automatically if needed."))
        simple.connect("toggled", self._sphere_simple_toggled)
        controls.pack_start(simple, False, False, 8)
        controls.pack_start(self._link_switches(self._links_changed_sphere, live=True), False, False, 0)
        if self._stage is None:
            controls.pack_start(self._stage_button(), False, False, 0)
        if not _thread["on"] and self._stands_alone():
            controls.pack_start(self._thread_switch(), False, False, 0)
        tip = Gtk.Label()
        tip.set_markup(_muted(_esc(_(
            "Drag: rotate sphere · Release: front person snaps in · Click: bring person to front · "
            "Double-click: edit · Wheel: size")
            + ("  ·  " + _("Keys + − 0, Esc closes") if self._stage is not None else ""))))
        tip.set_ellipsize(Pango.EllipsizeMode.END)
        controls.pack_start(tip, True, True, 0)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        outer.pack_start(controls, False, False, 0)
        outer.pack_start(sphere, True, True, 0)
        legend = Gtk.Label(xalign=0)
        legend.set_markup(_muted(
            "—— %s    <span foreground=\"%s\">——</span> %s    "
            "<span foreground=\"%s\">- - -</span> %s"
            % (_esc(_("Family")), _FEMALE, _esc(_("Marriage", "relationship view")), _ROLE_COLOR,
               _esc(_("Godparents, witnesses, priest, associations")))))
        outer.pack_start(legend, False, False, 0)
        sphere.show_person(person.get_handle(), depth=depth)
        GLib.idle_add(self._watch_resize)
        self._sphere_diag = Gtk.Label(xalign=0)
        outer.pack_start(self._sphere_diag, False, False, 0)
        GLib.timeout_add(1500, self._sphere_verify, sphere, getattr(self, "_sphere_retries", 0))
        return outer

    def _sphere_verify(self, sphere, tries):
        """Prüfen, ob die Kugel wirklich gezeichnet wurde. Wenn nicht: neu
        aufbauen; klappt auch das nicht, einen Hinweis zur Fehlersuche zeigen."""
        if sphere is not self._sphere or self._mode != "kugel" or not self.active:
            return False
        if getattr(sphere, "draw_count", 0) > 0:
            self._sphere_retries = 0
            return False
        if tries == 0:
            self._sphere_retries = 1
            sphere.queue_draw()
            self.old_handle = None
            self._change_person(self.get_active())
            return False
        label = getattr(self, "_sphere_diag", None)
        if label is not None:
            alloc = sphere.get_allocation()
            label.set_text(
                "Sphere: nicht gezeichnet – Größe %dx%d, sichtbar=%s, abgebildet=%s, "
                "Personen=%d" % (alloc.width, alloc.height, sphere.get_visible(),
                                 sphere.get_mapped(), len(sphere.nodes)))
        return False

    def _sphere_simple_toggled(self, button):
        _save_settings(kugel_einfach=button.get_active())
        sphere = getattr(self, "_sphere", None)
        if sphere is not None:
            sphere.simple = button.get_active()
            sphere.queue_draw()

    def _sphere_depth_changed(self, combo):
        value = combo.get_active_id()
        if not value:
            return
        _save_settings(kugel_tiefe=int(value))
        sphere = getattr(self, "_sphere", None)
        if sphere is not None and sphere.focus:
            sphere.depth = int(value)
            sphere._rebuild(sphere.focus, keep_rotation=True)

    def _sphere_resize(self):
        self._resize_timer = None
        sphere = getattr(self, "_sphere", None)
        if sphere is not None and self._mode == "kugel":
            sphere.set_size_request(*self._available_area())
            GLib.idle_add(lambda: sphere._relayout() and False)
        return False

    # Schnittstelle für die Kugel -------------------------------------------
    def _ahnen(self, handle, stufen=12):
        """Handles der Vorfahren (Haupteltern) einer Person"""
        db, found, row = self.dbstate.db, set(), [handle]
        for _stufe in range(stufen):
            above = []
            for h in row:
                person = _safe_get(db, "person", h)
                family = _safe_get(db, "family", person.get_main_parents_family_handle()) if person else None
                if family is not None:
                    above += [p for p in (family.get_father_handle(), family.get_mother_handle())
                              if p and p not in found]
            found.update(above)
            row = above
            if not row:
                break
        return found

    def kugel_nachbarn(self, handle, depth):
        """Direkte Verbindungen einer Person: [(Handle, Art, Beschriftung)]."""
        db = self.dbstate.db
        person = _safe_get(db, "person", handle)
        if person is None:
            return []
        if depth == 0:
            # Sind Geschwister ausgeschaltet, dürfen sie auch nicht als „Tochter
            # von Vater“ über die Eltern wiederkommen
            self._kugel_mitte = handle
            self._kugel_ahnen = self._ahnen(handle) if "geschwister" in _hidden_links() else set()
        ahnen = getattr(self, "_kugel_ahnen", set())
        out = []
        family = _safe_get(db, "family", person.get_main_parents_family_handle())
        if family is not None:
            for parent in (family.get_father_handle(), family.get_mother_handle()):
                if parent:
                    other = _safe_get(db, "person", parent)
                    female = other is not None and other.get_gender() == Person.FEMALE
                    out.append((parent, "parent", _("Mother") if female else _("Father")))
            if "geschwister" not in _hidden_links():
                for ref in family.get_child_ref_list():
                    if ref.ref != handle:
                        out.append((ref.ref, "sibling", self._kin_caption(ref.ref, "sib")))
        for fam_handle in person.get_family_handle_list():
            fam = _safe_get(db, "family", fam_handle)
            if fam is None:
                continue
            for partner in (fam.get_father_handle(), fam.get_mother_handle()):
                if partner and partner != handle:
                    out.append((partner, "spouse", self._kin_caption(partner, "spouse")))
            for ref in fam.get_child_ref_list():
                if handle in ahnen and ref.ref not in ahnen and ref.ref != self._kugel_mitte:
                    continue            # Geschwister sind ausgeschaltet
                out.append((ref.ref, "child", self._kin_caption(ref.ref, "child")))
        if depth <= 2:
            # Paten, Zeugen, Verknüpfungen – nur in den vorderen Stufen,
            # sonst würde die Kugel unübersichtlich (und langsam)
            try:
                _total, links = self._connections(person, limit=12 if depth == 0 else 6)
            except Exception:
                links = []
            for other, _caption, _kind, short in links:
                out.append((other, "link", short))
        return out

    def kugel_info(self, handle):
        db = self.dbstate.db
        person = _safe_get(db, "person", handle)
        if person is None:
            return {"name": "?", "dates": "", "color": _UNKNOWN}

        def year(event):
            if event is None:
                return ""
            date = event.get_date_object()
            text = str(date.get_year()) if date and date.get_year() else ""
            if text and event.get_type() not in (EventType.BIRTH, EventType.DEATH):
                text = "~" + text   # Ersatzereignis (Taufe, Begräbnis)
            return text

        birth = year(get_birth_or_fallback(db, person))
        death = year(get_death_or_fallback(db, person))
        if birth and death:
            dates = "%s – %s" % (birth, death)
        elif birth:
            dates = "* " + birth
        elif death:
            dates = "† " + death
        else:
            dates = person.get_gramps_id()
        return {
            "name": name_displayer.display(person),
            "dates": dates,
            "color": self._sex_color(person),
            "ink": _tag_ink(db, person),        # Schrift in Etikettfarbe
            "photo": self._photo_pixbuf(person),
        }

    def _photo_pixbuf(self, person):
        """Kleines Foto für die Kugel (oder None)."""
        db = self.dbstate.db
        for ref in person.get_media_list():
            media = _safe_get(db, "media", ref.ref)
            if media is None:
                continue
            mime = media.get_mime_type() or ""
            if mime and not mime.startswith("image"):
                continue
            rect = tuple(ref.get_rectangle() or ())
            key = ("kugel", ref.ref, rect, media.get_change_time())
            pixbuf = self._photo_cache.get(key)
            if pixbuf is None:
                pixbuf = self._load_photo(media, rect, 120, 150)
                if pixbuf is None:
                    continue
                if len(self._photo_cache) > 500:
                    self._photo_cache.clear()
                self._photo_cache[key] = pixbuf
            return pixbuf
        return None

    def kugel_beschriftung(self, path):
        """Beschriftung über einer Karte, aus dem Weg von der Hauptperson.

        path: [(Art, Handle, Kurzbeschriftung), …]
        """
        if not path:
            return ""
        kinds = [kind for kind, _h, _s in path]
        handle = path[-1][1]
        person = _safe_get(self.dbstate.db, "person", handle)
        female = person is not None and person.get_gender() == Person.FEMALE
        if len(path) == 1:
            return path[0][2]
        if all(kind == "parent" for kind in kinds):
            return self._anc_caption(len(path), 1 if female else 0)
        if all(kind == "child" for kind in kinds):
            return self._desc_caption(len(path), handle)
        pairs = {
            ("parent", "sibling"): (_("Uncle"), _("Aunt")),
            ("sibling", "child"): (_("Nephew"), _("Niece")),
            ("spouse", "parent"): (_("Father-in-law"), _("Mother-in-law")),
            ("child", "spouse"): (_("Son-in-law"), _("Daughter-in-law")),
            ("spouse", "sibling"): (_("Brother-in-law"), _("Sister-in-law")),
            ("sibling", "spouse"): (_("Brother-in-law"), _("Sister-in-law")),
            ("parent", "sibling", "child"): (_("Cousin"), _("Cousin", "female")),
        }
        pair = pairs.get(tuple(kinds))
        if pair:
            return pair[1] if female else pair[0]
        return _("%s of %s") % (path[-1][2], self.kugel_beschriftung(path[:-1]))

    def kugel_aktivieren(self, handle):
        if handle != self.get_active():
            self.change_active(handle)

    def kugel_bearbeiten(self, handle):
        self._edit_person(handle)

    def kugel_menue(self, event, handle):
        self._popup(event, handle)

    # --------------------------------------------------------------------
    # Zoom mit dem Mausrad und Verschieben mit gedrückter Maustaste
    # --------------------------------------------------------------------
    def _scroller(self, widget=None):
        if getattr(self, "_stage", None) is not None:
            return self._stage.scroll
        scroll = getattr(self, "scroll", None)
        if isinstance(scroll, Gtk.ScrolledWindow):
            return scroll
        if widget is not None:
            return widget.get_ancestor(Gtk.ScrolledWindow)
        return None

    def _local_xy(self, widget, event):
        try:
            origin = widget.get_window().get_origin()
            ox, oy = origin[-2], origin[-1]
            return event.x_root - ox, event.y_root - oy
        except Exception:
            return event.x, event.y

    def _net_scroll(self, widget, event):
        step = 0
        ok, dx, dy = False, 0.0, 0.0
        try:
            ok, dx, dy = event.get_scroll_deltas()
        except Exception:
            ok = False
        if ok and dy:
            step = -1 if dy > 0 else 1
        elif event.direction == Gdk.ScrollDirection.UP:
            step = 1
        elif event.direction == Gdk.ScrollDirection.DOWN:
            step = -1
        if not step:
            return True
        x, y = self._local_xy(widget, event)
        self._net_zoom_step(step, x, y, self._scroller(widget))
        return True

    def _net_zoom_step(self, step, x, y, scroller):
        """Netz eine Stufe größer (step > 0) oder kleiner; der Punkt x, y
        (im Netz gemessen) bleibt ungefähr an seinem Platz."""
        old = self._zoom
        biggest = _STAGE_ZOOM_MAX if self._stage is not None else _NET_ZOOM_MAX
        new = max(_NET_ZOOM_MIN, min(biggest, old * (1.12 if step > 0 else 1 / 1.12)))
        if abs(new - old) < 0.001:
            return
        if scroller is not None and x is not None:
            hadj, vadj = scroller.get_hadjustment(), scroller.get_vadjustment()
            base = self._zoom_anchor
            ratio = new / (base[4] if base else old)
            start = base[:4] if base else (x, y, hadj.get_value(), vadj.get_value())
            self._zoom_anchor = start + (base[4] if base else old,)
            self._zoom_target_ratio = new / self._zoom_anchor[4]
        self._zoom = new
        # eigene Größe nur für die gerade gezeigte Person
        self._manual_for = getattr(self, "_net_person", None)
        if self._zoom_timer is not None:
            GLib.source_remove(self._zoom_timer)
        self._zoom_timer = GLib.timeout_add(120, self._zoom_redraw)

    def _zoom_redraw(self):
        self._zoom_timer = None
        _save_settings(zoom=round(self._zoom, 3))
        handle = self.old_handle
        self.old_handle = None
        self._change_person(handle)
        return False

    def _apply_zoom_anchor(self):
        """Hält den Punkt unter der Maus beim Zoomen ungefähr an seinem Platz."""
        anchor, self._zoom_anchor = self._zoom_anchor, None
        scroller = self._scroller()
        if anchor is None or scroller is None:
            return False
        x, y, hval, vval, _base = anchor
        ratio = getattr(self, "_zoom_target_ratio", 1.0)
        hadj, vadj = scroller.get_hadjustment(), scroller.get_vadjustment()
        hadj.set_value(max(0, hval + x * (ratio - 1)))
        vadj.set_value(max(0, vval + y * (ratio - 1)))
        return False

    def _center_net(self, handle, point, target):
        """Schiebt ein großes Netz so, dass die aktive Person mittig steht."""
        scroller = self._scroller()
        if scroller is None or self._mode != "netz" or self._net_person != handle:
            return False
        scroller.get_hadjustment().set_value(max(0, point[0] - target[0] / 2.0))
        scroller.get_vadjustment().set_value(max(0, point[1] - target[1] / 2.0))
        return False

    def _net_press(self, widget, event):
        if event.button != 1 or event.type != Gdk.EventType.BUTTON_PRESS:
            return False
        scroller = self._scroller(widget)
        if scroller is None:
            return False
        self._drag = (
            event.x_root,
            event.y_root,
            scroller.get_hadjustment().get_value(),
            scroller.get_vadjustment().get_value(),
            scroller,
        )
        try:
            cursor = Gdk.Cursor.new_from_name(widget.get_display(), "grabbing")
            widget.get_window().set_cursor(cursor)
        except Exception:
            pass
        return True

    def _net_motion(self, widget, event):
        if self._drag is None:
            return False
        x0, y0, h0, v0, scroller = self._drag
        scroller.get_hadjustment().set_value(h0 - (event.x_root - x0))
        scroller.get_vadjustment().set_value(v0 - (event.y_root - y0))
        return True

    def _net_release(self, widget, event):
        if self._drag is None:
            return False
        self._drag = None
        try:
            widget.get_window().set_cursor(None)
        except Exception:
            pass
        return True

    def _fit_now(self, _button=None):
        """Sofort wieder einpassen."""
        self._manual_for = None
        self._zoom_anchor = None
        handle = self.old_handle
        self.old_handle = None
        GLib.idle_add(lambda: self._change_person(handle) and False)

    def _zoom_reset(self, _button=None):
        self._zoom = 1.0
        self._zoom_anchor = None
        self._manual_for = getattr(self, "_net_person", None)
        _save_settings(zoom=1.0)
        handle = self.old_handle
        self.old_handle = None
        GLib.idle_add(lambda: self._change_person(handle) and False)

    def _radial_layout(self, me, anc, up, tree, desc_width, siblings, spouses, links):
        """Ordnet alle Personen als Netz um die Mitte an.

        Vorfahren: Ringe oben (Vaterseite links, Mutterseite rechts),
        Nachkommen: Ringe unten, Geschwister links, Partner rechts,
        Verbindungen auf einem äußeren Ring. Überlappen sich Kästchen,
        wird das ganze Netz etwas weiter aufgezogen, bis alles frei ist.
        """
        import math

        slot = self._SLOT
        node_w, node_h = self._CARD, self._NODE_H
        base = self._ROW * 1.15
        arc = math.radians(140)
        labels = {("me",): (me, _("active person"), True)}
        edges = []

        # Nachkommen: Winkel aus der Blattposition im Baum
        desc_nodes = []

        def walk(node, depth, left, parent_key):
            handle, kids = node
            if depth:
                key = ("d", depth, handle, left)
                labels[key] = (handle, self._desc_caption(depth, handle), False)
                desc_nodes.append((key, depth, self._desc_center(node, left)))
                edges.append((parent_key, key, "fam"))
            else:
                key = ("me",)
            cursor = left
            for kid in kids:
                walk(kid, depth + 1, cursor, key)
                cursor += self._leaves(kid) * slot

        walk(tree, 0, 0.0, None)
        # Winkel: jeder Teilbaum bekommt einen Bogenabschnitt; Kinder liegen
        # so immer in der Nähe ihrer Eltern und Linien kreuzen sich kaum
        desc_angle = {}

        def assign(node, depth, left, a0, a1):
            handle, kids = node
            if depth:
                desc_angle[("d", depth, handle, left)] = (a0 + a1) / 2.0
            if not kids:
                return
            weights = [math.sqrt(self._leaves(kid)) for kid in kids]
            total = sum(weights)
            cursor_a, cursor = a0, left
            for kid, weight in zip(kids, weights):
                span = (a1 - a0) * weight / total
                assign(kid, depth + 1, cursor, cursor_a, cursor_a + span)
                cursor_a += span
                cursor += self._leaves(kid) * slot

        assign(tree, 0, 0.0, 20.0, 160.0)
        per_depth = {}
        for _key, depth, _x in desc_nodes:
            per_depth[depth] = per_depth.get(depth, 0) + 1

        anc_nodes = []
        for level in range(1, up + 1):
            for index, handle in enumerate(anc[level]):
                if not handle:
                    continue
                key = ("a", level, index)
                labels[key] = (handle, self._anc_caption(level, index), False)
                anc_nodes.append((key, level, index))
                child = ("me",) if level == 1 else ("a", level - 1, index // 2)
                if level == 1 or anc[level - 1][index // 2]:
                    edges.append((child, key, "fam"))

        for index, handle in enumerate(siblings):
            key = ("s", index)
            labels[key] = (handle, self._kin_caption(handle, "sib"), False)
            edges.append((("me",), key, "sib"))
        for index, handle in enumerate(spouses):
            key = ("p", index)
            labels[key] = (handle, self._kin_caption(handle, "spouse"), False)
            edges.append((("me",), key, "spouse"))
        for index, (handle, caption, kind) in enumerate(links):
            key = ("l", index)
            labels[key] = (handle, caption, False)
            edges.append((("me",), key, kind))

        # Abstand zweier Nachbarn auf einem Ring: Diagonale eines Kästchens,
        # damit sich auch schräg versetzte Kästchen nicht berühren
        spacing = math.hypot(node_w + 12, node_h + 12)

        # Ringradien: jeder Ring mindestens eine Kästchendiagonale weiter
        # außen als der vorige und groß genug für alle seine Kästchen
        def rings(counts, gaps=None):
            radii, previous = {}, 0.0
            for level in sorted(counts):
                need = counts[level] * spacing / arc
                if gaps and gaps.get(level):
                    need = max(need, spacing / gaps[level])
                previous = max(previous + spacing, need)
                radii[level] = previous
            return radii

        # kleinster Winkelabstand je Nachkommen-Ring
        desc_gaps = {}
        for depth in set(d for _k, d, _x in desc_nodes):
            angles = sorted(a for k, a in desc_angle.items() if k[1] == depth)
            diffs = [b - a for a, b in zip(angles, angles[1:])]
            if diffs:
                desc_gaps[depth] = math.radians(max(1.0, min(diffs)))

        big = len(labels) > self._BIG_NET
        anc_angle = {}
        if big:
            # großes Netz: nur die wirklich vorhandenen Vorfahren zählen; jeder
            # Zweig bekommt so viel Bogen, wie er Endpunkte hat
            present = set((level, index) for _k, level, index in anc_nodes)
            ends = {}
            for level, index in sorted(present, reverse=True):
                ends[(level, index)] = max(1, sum(
                    ends.get((level + 1, index * 2 + side), 0) for side in (0, 1)))

            def spread(level, index, a0, a1):
                if level:
                    anc_angle[(level, index)] = (a0 + a1) / 2.0
                above = [(level + 1, index * 2 + side) for side in (0, 1)
                         if (level + 1, index * 2 + side) in present]
                total = sum(math.sqrt(ends[node]) for node in above)
                for node in above:
                    part = (a1 - a0) * math.sqrt(ends[node]) / total
                    spread(node[0], node[1], a0, a0 + part)
                    a0 += part

            spread(0, 0, -160.0, -20.0)
            per_level = {}
            for level, _index in present:
                per_level[level] = per_level.get(level, 0) + 1
            anc_r = rings(per_level)
            desc_gaps = {}
        else:
            anc_r = rings({level: 2 ** level for level in range(1, up + 1)})

        def compute(scale):
            pos = {("me",): (0.0, 0.0)}
            outer = 0.0
            desc_r = rings(per_depth, desc_gaps)
            for key, level, index in anc_nodes:
                r = scale * anc_r[level]
                degrees = anc_angle.get((level, index))
                if degrees is None:
                    degrees = -160 + (index + 0.5) * 140.0 / (2 ** level)
                angle = math.radians(degrees)
                pos[key] = (r * math.cos(angle), r * math.sin(angle))
                outer = max(outer, r)
            for key, depth, x in desc_nodes:
                r = scale * desc_r[depth]
                angle = math.radians(desc_angle[key])
                pos[key] = (r * math.cos(angle), r * math.sin(angle))
                outer = max(outer, r)
            for group, items, centre in (("s", siblings, 180.0), ("p", spouses, 0.0)):
                if not items:
                    continue
                # so weit außen, dass die Gruppe höchstens 40° einnimmt
                r = scale * max(base * 1.25, len(items) * (node_h + 16) / math.radians(40))
                step = math.degrees((node_h + 16) / r)
                for index in range(len(items)):
                    angle = math.radians(centre + (index - (len(items) - 1) / 2.0) * step)
                    pos[(group, index)] = (r * math.cos(angle), r * math.sin(angle))
                outer = max(outer, r)
            if links:
                r = max(outer + spacing * scale, len(links) * spacing / (2 * math.pi))
                for index in range(len(links)):
                    angle = math.radians(-90 + 360.0 * (index + 0.5) / len(links))
                    pos[("l", index)] = (r * math.cos(angle), r * math.sin(angle))
            return pos

        def overlaps(pos):
            items = list(pos.values())
            for i, (x1, y1) in enumerate(items):
                for x2, y2 in items[i + 1:]:
                    if abs(x1 - x2) < node_w + 8 and abs(y1 - y2) < node_h + 8:
                        return True
            return False

        scale = 1.0
        pos = compute(scale)
        for _attempt in range(25):
            # große Netze entzerrt allein das Kräfte-Modell (schneller)
            if big or not overlaps(pos):
                break
            scale *= 1.06
            pos = compute(scale)
        self._net_scale = scale

        # verschieben, damit alles im sichtbaren Bereich liegt
        margin = 20
        min_x = min(x for x, y in pos.values()) - node_w / 2.0 - margin
        min_y = min(y for x, y in pos.values()) - node_h / 2.0 - margin
        max_x = max(x for x, y in pos.values()) + node_w / 2.0 + margin
        max_y = max(y for x, y in pos.values()) + node_h / 2.0 + margin
        pos = {k: (x - min_x, y - min_y) for k, (x, y) in pos.items()}
        self._net_extent = (int(max_x - min_x), int(max_y - min_y))
        self._net_labels = labels
        return pos, edges

    def _force_layout(self, start, edges, target=None):
        """Die Kästchen richten sich selbst aus (Kräfte-Modell).

        Verbundene Personen ziehen sich an, alle Kästchen stoßen sich ab,
        bis keines mehr ein anderes berührt. Die aktive Person bleibt in der
        Mitte; Eltern streben nach oben, Kinder nach unten, Geschwister nach
        links, Partner nach rechts, Paten/Zeugen/Verknüpfungen nach außen.
        Gleiche Daten ergeben immer dasselbe Bild.
        """
        import math

        width, height = self._CARD, self._NODE_H
        if target:
            # Einpassen: Kästchen enger zusammen, damit sie größer bleiben
            gap = 26.0
            length = math.hypot(width, height) * 1.05
        else:
            gap = 44 * self._zoom
            length = math.hypot(width, height) * 1.25
        keys = list(start)
        mx, my = start[("me",)]
        pos = {k: [x - mx, y - my] for k, (x, y) in start.items()}
        movable = [k for k in keys if k != ("me",)]
        temperature = length * 0.6
        rounds = 240 if len(keys) <= 50 else 140

        big = len(keys) > self._BIG_NET

        def neighbours(cell_w, cell_h):
            """Für jedes Kästchen die, die ihm nahe sein könnten. Kleine Netze:
            alle; große: nur die aus den angrenzenden Feldern eines Rasters."""
            if not big:
                for i, a in enumerate(keys):
                    yield a, keys[i + 1:]
                return
            cells, where = {}, []
            for i, key in enumerate(keys):
                cell = (int(pos[key][0] // cell_w), int(pos[key][1] // cell_h))
                where.append(cell)
                cells.setdefault(cell, []).append(i)
            for i, a in enumerate(keys):
                cx, cy = where[i]
                near = [j for x in (cx - 1, cx, cx + 1) for y in (cy - 1, cy, cy + 1)
                        for j in cells.get((x, y), ()) if j > i]
                yield a, [keys[j] for j in sorted(near)]

        for _round in range(rounds):
            push = {k: [0.0, 0.0] for k in keys}
            # Abstoßung zwischen allen Kästchen (weiter weg als 2,6 Längen
            # wirkt sie nicht mehr)
            for a, others in neighbours(length * 2.6, length * 2.6):
                ax, ay = pos[a]
                for b in others:
                    dx, dy = ax - pos[b][0], ay - pos[b][1]
                    if dx == 0 and dy == 0:
                        dx = 0.5
                    over_x = width + gap - abs(dx)
                    over_y = height + gap - abs(dy)
                    if over_x > 0 and over_y > 0:
                        # Kästchen berühren sich: entlang der kleineren
                        # Überlappung auseinanderschieben
                        if over_x * height < over_y * width:
                            fx, fy = math.copysign(over_x * 0.6, dx), 0.0
                        else:
                            fx, fy = 0.0, math.copysign(over_y * 0.6, dy)
                    else:
                        dist = math.hypot(dx, dy)
                        if dist > length * 2.6:
                            continue
                        strength = length * length / (dist * dist) * length * 0.03
                        fx, fy = dx / dist * strength, dy / dist * strength
                    push[a][0] += fx
                    push[a][1] += fy
                    push[b][0] -= fx
                    push[b][1] -= fy
            # Anziehung entlang der Verbindungen
            for a, b, kind in edges:
                dx = pos[b][0] - pos[a][0]
                dy = pos[b][1] - pos[a][1]
                dist = math.hypot(dx, dy) or 0.01
                wanted = length * (1.7 if kind in ("role", "assoc") else 1.0)
                force = (dist - wanted) * 0.08
                fx, fy = dx / dist * force, dy / dist * force
                push[a][0] += fx
                push[a][1] += fy
                push[b][0] -= fx
                push[b][1] -= fy
            # Richtung je Beziehung
            reach = length * 0.85
            for key in movable:
                x, y = pos[key]
                group = key[0]
                if group == "a" and y > -reach:
                    push[key][1] -= (y + reach) * 0.12
                elif group == "d" and y < reach:
                    push[key][1] += (reach - y) * 0.12
                elif group == "s" and x > -reach:
                    push[key][0] -= (x + reach) * 0.12
                elif group == "p" and x < reach:
                    push[key][0] += (reach - x) * 0.12
                elif group == "l":
                    dist = math.hypot(x, y) or 0.01
                    if dist < length * 1.8:
                        push[key][0] += x / dist * (length * 1.8 - dist) * 0.06
                        push[key][1] += y / dist * (length * 1.8 - dist) * 0.06
            # Bewegen, begrenzt durch die "Temperatur"
            for key in movable:
                fx, fy = push[key]
                size = math.hypot(fx, fy)
                if size > 0:
                    step = min(size, temperature)
                    pos[key][0] += fx / size * step
                    pos[key][1] += fy / size * step
            temperature = max(length * 0.02, temperature * 0.982)

        def separate(rounds):
            """Letzte Berührungen sicher auflösen (Kästchen auseinanderschieben)."""
            for _round in range(rounds):
                moved = False
                for a, others in list(neighbours(width + gap, height + gap)):
                    for b in others:
                        dx = pos[a][0] - pos[b][0]
                        dy = pos[a][1] - pos[b][1]
                        over_x = width + gap / 2 - abs(dx)
                        over_y = height + gap / 2 - abs(dy)
                        if over_x > 0 and over_y > 0:
                            moved = True
                            if over_x * height < over_y * width:
                                shift = math.copysign(over_x / 2 + 0.5, dx or 1)
                                axis = 0
                            else:
                                shift = math.copysign(over_y / 2 + 0.5, dy or 1)
                                axis = 1
                            if a == ("me",):
                                pos[b][axis] -= shift * 2
                            elif b == ("me",):
                                pos[a][axis] += shift * 2
                            else:
                                pos[a][axis] += shift
                                pos[b][axis] -= shift
                if not moved:
                    break

        separate(200)

        if big:
            # großes Netz: schrittweise zusammenrücken, bis die großen Lücken
            # zwischen den Generationen weg sind. Nicht weiter, sonst würden
            # sich die Linien kreuzen.
            enough = len(keys) * (width + gap) * (height + gap) * self._NET_ROOM
            for _pass in range(self._SHRINK_PASSES):
                ext_w = max(x for x, y in pos.values()) - min(x for x, y in pos.values()) + width
                ext_h = max(y for x, y in pos.values()) - min(y for x, y in pos.values()) + height
                if ext_w * ext_h < enough:
                    break
                for key in movable:
                    pos[key][0] *= 0.9
                    pos[key][1] *= 0.9
                separate(60)
            separate(400)

        if target:
            # Form an den Bildschirm anpassen: breiter Bildschirm -> Netz in
            # die Breite ziehen, danach stoßen sich die Kästchen wieder ab
            for _pass in range(3):
                ext_w = max(x for x, y in pos.values()) - min(x for x, y in pos.values()) + width
                ext_h = max(y for x, y in pos.values()) - min(y for x, y in pos.values()) + height
                wanted = target[0] / float(target[1])
                current = ext_w / float(ext_h)
                stretch = max(0.7, min(1.5, math.sqrt(wanted / current)))
                if abs(stretch - 1.0) < 0.04:
                    break
                for key in movable:
                    pos[key][0] *= stretch
                    pos[key][1] /= stretch
                separate(200)

        margin = 20
        min_x = min(x for x, y in pos.values()) - width / 2.0 - margin
        min_y = min(y for x, y in pos.values()) - height / 2.0 - margin
        max_x = max(x for x, y in pos.values()) + width / 2.0 + margin
        max_y = max(y for x, y in pos.values()) + height / 2.0 + margin
        self._net_extent = (int(max_x - min_x), int(max_y - min_y))
        return {k: (x - min_x, y - min_y) for k, (x, y) in pos.items()}

    def _desc_center(self, node, left):
        """Mittelpunkt eines Nachkommen im Baum (in Blatt-Einheiten)."""
        handle, kids = node
        slot = self._SLOT
        if not kids:
            return left + slot / 2.0
        first = self._desc_center(kids[0], left)
        cursor = left
        for kid in kids[:-1]:
            cursor += self._leaves(kid) * slot
        last = self._desc_center(kids[-1], cursor)
        return (first + last) / 2.0

    def _tree_handles(self, node):
        handle, kids = node
        result = [handle]
        for kid in kids:
            result.extend(self._tree_handles(kid))
        return result

    def _leaves(self, node):
        handle, kids = node
        if not kids:
            return 1
        return sum(self._leaves(kid) for kid in kids)

    @staticmethod
    def _net_generations():
        """(Reihen Vorfahren 1–10, Reihen Nachkommen 0–10). Wer noch die
        frühere gemeinsame Einstellung (2–10 Generationen) hat, behält sie."""
        settings = _load_settings()

        def number(key, default):
            try:
                return int(settings.get(key, default))
            except (TypeError, ValueError):
                return default

        total = max(2, min(10, number("netz_generationen", 3)))
        most = ModernRelationshipView._MAX_GENERATIONS
        up = number("netz_vorfahren", total // 2)
        down = number("netz_nachkommen", (total - 1) // 2)
        return max(1, min(most, up)), max(0, min(most, down))

    def _net_controls(self):
        """Generationen, Zoom-Anzeige und Bedienhinweis über dem Netz."""
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        up, down = self._net_generations()
        for text, key, first, value in (
            (_("Ancestors"), "netz_vorfahren", 1, up),
            (_("Descendants"), "netz_nachkommen", 0, down),
        ):
            box.pack_start(Gtk.Label(label=text), False, False, 0)
            combo = Gtk.ComboBoxText()
            for number in range(first, self._MAX_GENERATIONS + 1):
                combo.append(str(number), str(number))
            combo.set_active_id(str(value))
            combo.set_tooltip_text(_("Number of generations shown in the network (at most 10)"))
            combo.connect("changed", self._net_generations_changed, key)
            box.pack_start(combo, False, False, 0)
        box.pack_start(self._link_switches(self._links_changed_net, live=False), False, False, 8)
        fit = Gtk.Button(label=_("Fit"))
        fit.set_tooltip_text(_("Automatically fit the network to the visible area"))
        fit.set_sensitive(not self._fit_mode())
        fit.connect("clicked", self._fit_now)
        box.pack_start(fit, False, False, 12)
        reset = Gtk.Button(label="100 %")
        reset.set_tooltip_text(_("Reset size to 100 %"))
        reset.connect("clicked", self._zoom_reset)
        box.pack_start(reset, False, False, 0)
        current = Gtk.Label()
        current.set_markup(_muted("%d %%" % round(self._zoom * 100)))
        box.pack_start(current, False, False, 4)
        if self._stage is None:
            box.pack_start(self._stage_button(), False, False, 4)
        if not _thread["on"] and self._stands_alone():
            box.pack_start(self._thread_switch(), False, False, 0)
        tip = Gtk.Label()
        tip.set_markup(
            _muted(_("Mouse wheel: change size · drag with mouse button: move")
                   + ("  ·  " + _("Keys + − 0, Esc closes") if self._stage is not None else ""))
        )
        box.pack_start(tip, False, False, 0)
        return box

    def _link_switches(self, changed, live):
        """Aufklappmenü „Verbindungen“: Geschwister, Paten, Zeugen und weitere Verbindungen einzeln zeigen
        oder ausblenden. Gilt für Netz und Sphere gemeinsam. live: sofort neu zeichnen (Sphere); sonst erst
        beim Schließen des Menüs, weil das Netz die ganze Ansicht samt Menü neu aufbaut."""
        hidden = _hidden_links()
        button = Gtk.MenuButton()
        button.set_tooltip_text(_("Choose which links the network and Sphere show"))
        caption = Gtk.Label()
        inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        inner.pack_start(caption, False, False, 0)
        inner.pack_start(Gtk.Image.new_from_icon_name("pan-down-symbolic", Gtk.IconSize.MENU), False, False, 0)
        button.add(inner)

        def show_count():
            shown = len(_LINK_GROUPS) - len(_hidden_links())
            text = _("Links")
            caption.set_text(text if shown == len(_LINK_GROUPS) else "%s (%d/%d)" % (text, shown, len(_LINK_GROUPS)))

        show_count()
        popover = Gtk.Popover()
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        column.set_border_width(8)
        pending = []
        for group, text, tip in (
            ("geschwister", _("Siblings"), _("Show or hide brothers and sisters")),
            ("paten", _("Godparents"), _("Show or hide godparents (in both directions)")),
            ("zeugen", _("Witnesses"), _("Show or hide marriage witnesses and other witnesses")),
            ("weitere", _("Others"), _("Show or hide priest, midwife, other roles and associations")),
        ):
            check = Gtk.CheckButton(label=text)
            check.set_active(group not in hidden)
            check.set_tooltip_text(tip)
            check.connect("toggled", self._link_toggled, group, changed if live else (lambda: pending.append(True)), show_count)
            column.pack_start(check, False, False, 0)
        column.show_all()
        popover.add(column)
        button.set_popover(popover)

        def closed(_popover):
            if pending:
                del pending[:]
                changed()

        popover.connect("closed", closed)
        return button

    def _link_toggled(self, button, group, changed, show_count=None):
        hidden = _hidden_links()
        if button.get_active():
            hidden.discard(group)
        else:
            hidden.add(group)
        _save_settings(verbindungen_aus=sorted(hidden))
        if show_count is not None:
            show_count()
        changed()

    def _links_changed_net(self):
        handle = self.get_active() or self.old_handle
        self.old_handle = None
        GLib.idle_add(lambda: self._change_person(handle) and False)

    def _links_changed_sphere(self):
        sphere = getattr(self, "_sphere", None)
        if sphere is not None and sphere.focus:
            sphere._rebuild(sphere.focus, keep_rotation=True)

    def _net_generations_changed(self, combo, key):
        value = combo.get_active_id()
        if not value:
            return
        _save_settings(**{key: int(value)})
        handle = self.get_active() or self.old_handle
        self.old_handle = None
        GLib.idle_add(lambda: self._change_person(handle) and False)

    def _generations_changed(self, combo, key):
        value = combo.get_active()
        if value < 0:
            return
        _save_settings(**{key: value})
        handle = self.old_handle
        self.old_handle = None
        GLib.idle_add(lambda: self._change_person(handle) and False)

    def _anc_caption(self, level, index):
        male = index % 2 == 0
        names = {
            1: (_("Father"), _("Mother")),
            2: (_("Grandfather"), _("Grandmother")),
            3: (_("Great-grandfather"), _("Great-grandmother")),
            4: (_("2x great-grandfather"), _("2x great-grandmother")),
        }
        if level > 4:
            # ab der 5. Reihe "3× Urgroßvater", "4× Urgroßvater" …
            return "%d× %s" % (level - 2, names[3][0] if male else names[3][1])
        pair = names.get(level, (_("Ancestor"), _("Ancestor", "female")))
        return pair[0] if male else pair[1]

    def _desc_caption(self, depth, handle):
        if depth == 1:
            return self._kin_caption(handle, "child")
        person = _safe_get(self.dbstate.db, "person", handle)
        female = person is not None and person.get_gender() == Person.FEMALE
        names = {
            2: (_("Grandson"), _("Granddaughter")),
            3: (_("Great-grandson"), _("Great-granddaughter")),
            4: (_("2x great-grandson"), _("2x great-granddaughter")),
        }
        if depth > 4:
            # ab der 5. Reihe "3× Urenkel", "4× Urenkel" …
            return "%d× %s" % (depth - 2, names[3][1] if female else names[3][0])
        pair = names.get(depth, (_("Descendant"), _("Descendant")))
        return pair[1] if female else pair[0]

    def _connections(self, person, limit):
        """Alle Verbindungen zu anderen Personen.

        - Paten, Zeugen, Pfarrer … bei eigenen Ereignissen (auch Heirat)
        - Ereignisse anderer, bei denen die Person eine Rolle hat
          (z. B. Pate bei der Taufe von …)
        - Verknüpfungen, die die Person selbst hat
        - Verknüpfungen anderer Personen zu ihr
        Gibt (Gesamtzahl, Liste[(Handle, Beschriftung, Art)]) zurück.
        """
        db = self.dbstate.db
        me = person.get_handle()
        result, seen = [], set()
        hidden = _hidden_links()                    # ausgeschaltete Gruppen (Paten, Zeugen, Weitere)

        def add(handle, caption, kind, short, role=None):
            key = (handle, caption)
            if _link_group(kind, short if role is None else role) in hidden:
                return
            if handle and handle != me and key not in seen:
                seen.add(key)
                result.append((handle, caption, kind, short))

        for event in self._own_events(person):
            for role, handle in self._participants(event, exclude=me):
                add(handle, "%s · %s" % (role, str(event.get_type())), "role", role)
        for ref in person.get_person_ref_list():
            relation = ref.get_relation() or _("associated")
            add(ref.ref, relation, "assoc", relation)
        for handle, relation in self._associations_in(person):
            relation = relation or _("associated")
            add(handle, "%s ←" % relation, "assoc", relation + " ←")
        if {"paten", "zeugen", "weitere"} <= hidden:
            total_roles, roles = 0, []              # alle Rollen ausgeblendet: gar nicht erst suchen
        else:
            total_roles, roles = self._roles_elsewhere(person, limit=limit)
        for role, event, main in roles:
            date = get_date(event)
            # bei einer Heirat beide Brautleute (der Trauzeuge gehört zum Paar)
            mains = self._main_people(event) if event is not None else [main]
            for handle in mains or [main]:
                add(
                    handle,
                    ("%s → %s %s" % (role, str(event.get_type()), date)).strip(),
                    "role",
                    "%s → %s" % (role, str(event.get_type())),
                    role,
                )
        total = len(result) + max(0, total_roles - len(roles))
        return total, result[:limit]

    def _associations_in(self, person):
        """Personen, die eine Verknüpfung zu dieser Person haben."""
        db = self.dbstate.db
        me = person.get_handle()
        found = []
        for cls, handle in db.find_backlink_handles(me, include_classes=["Person"]):
            other = _safe_get(db, "person", handle)
            if other is None:
                continue
            for ref in other.get_person_ref_list():
                if ref.ref == me:
                    found.append((handle, ref.get_relation()))
        return found

    def _net_node(self, handle, caption, width, active=False):
        """Knoten im Netz: Beschriftung (1 Zeile) über einem Kästchen.
        Alle Knoten sind gleich groß, damit Linien genau anschließen."""
        card = self._person_card(
            handle, active=active, compact=True, width=width,
            height=getattr(self, "_NODE_H", None), caption=caption,
        )
        card.get_style_context().add_class("mrv-net")
        # feste Größe erzwingen: das Kästchen kann nicht mehr wachsen,
        # zu lange Texte werden mit … gekürzt (voller Text im Tooltip)
        holder = _SizeBox(width, getattr(self, "_NODE_H", 90))
        holder.add(card)
        return holder

    def _kin_caption(self, handle, kind):
        person = _safe_get(self.dbstate.db, "person", handle)
        female = person is not None and person.get_gender() == Person.FEMALE
        male = person is not None and person.get_gender() == Person.MALE
        if kind == "sib":
            return _("Sister") if female else _("Brother") if male else _("Sibling")
        if kind == "child":
            return _("Daughter") if female else _("Son") if male else _("Child")
        return _("Wife") if female else _("Husband") if male else _("Partner", "relationship view")

    def _draw_lines(self, area, ctx, lines):
        color = area.get_style_context().get_color(Gtk.StateFlags.NORMAL)
        glow = getattr(area, "_mrv_glow", None)
        if glow:
            self._draw_glow(area, ctx, lines, glow)
        for points, kind in lines:
            ctx.save()
            if kind == "thread":
                rgba = Gdk.RGBA()
                rgba.parse(_thread["color"])
                ctx.set_source_rgba(rgba.red, rgba.green, rgba.blue, 1.0)
                ctx.set_line_width(3.5)
            elif kind == "spouse":
                rgba = Gdk.RGBA()
                rgba.parse(_FEMALE)
                ctx.set_source_rgba(rgba.red, rgba.green, rgba.blue, 0.9)
                ctx.set_line_width(2.5)
            elif kind in ("role", "assoc"):
                rgba = Gdk.RGBA()
                rgba.parse(_ROLE_COLOR if kind == "role" else _ASSOC_COLOR)
                ctx.set_source_rgba(rgba.red, rgba.green, rgba.blue, 0.75)
                ctx.set_line_width(1.3)
                ctx.set_dash([5.0, 5.0])
            else:
                ctx.set_source_rgba(color.red, color.green, color.blue, 0.4)
                ctx.set_line_width(1.5)
            ctx.move_to(*points[0])
            for point in points[1:]:
                ctx.line_to(*point)
            ctx.stroke()
            ctx.restore()
        return False

    def _draw_glow(self, area, ctx, lines, rects):
        """Leichtes Glühen hinter Kästchen und Linien (Großansicht, wenn
        das Netz den Bildschirm füllt). Mehrere weiche, immer größere und
        blassere Lagen in der Akzentfarbe des Themas."""
        try:
            found, accent = area.get_style_context().lookup_color("theme_selected_bg_color")
            rgb = (accent.red, accent.green, accent.blue) if found else (0.35, 0.6, 1.0)
        except Exception:
            rgb = (0.35, 0.6, 1.0)
        ctx.save()
        for points, _kind in lines:
            ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.10)
            ctx.set_line_width(7.0)
            ctx.move_to(*points[0])
            for point in points[1:]:
                ctx.line_to(*point)
            ctx.stroke()
        for spread, alpha in ((14, 0.05), (9, 0.07), (5, 0.10), (2, 0.14)):
            ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], alpha)
            for x, y, w, h in rects:
                _round_rect_path(ctx, x - spread, y - spread, w + 2 * spread, h + 2 * spread, 8 + spread)
                ctx.fill()
        ctx.restore()

    # --------------------------------------------------------------------
    # Personendaten: Gramplet in der rechten Leiste bzw. Spalte neben Netz und Kugel
    # --------------------------------------------------------------------
    def _draw_info(self, person):
        db = self.dbstate.db
        column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)

        own_events = self._own_events(person)

        # Lebensereignisse
        writable = not getattr(db, "readonly", True)
        if own_events or writable:
            panel, body = self._panel(_("Life events"), self._event_add_button(person) if writable else None)
            personal = {ref.ref for ref in person.get_event_ref_list() if ref.get_role().is_primary()}
            for event in own_events:
                # Familienereignisse (Heirat) hängen an der Familie, nicht an der Person
                row = self._event_row(event)
                if writable and event.get_handle() in personal:
                    line = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
                    line.pack_start(row, True, True, 0)
                    line.pack_start(self._event_remove_button(person, event), False, False, 0)
                    row = line
                body.pack_start(row, False, False, 0)
            column.pack_start(panel, False, False, 0)

        # Paten, Zeugen, Pfarrer bei den eigenen Ereignissen
        others = []
        for event in own_events:
            for role, other in self._participants(event, exclude=person.get_handle()):
                others.append((event, role, other))
        if others:
            panel, body = self._panel(_("Participants in own events"))
            for event, role, other in others:
                body.pack_start(
                    self._link_row(
                        "%s · %s" % (str(event.get_type()), role), other, event
                    ),
                    False,
                    False,
                    0,
                )
            column.pack_start(panel, False, False, 0)

        # Rollen bei Ereignissen anderer (z. B. Pate bei …)
        total, roles = self._roles_elsewhere(
            person, limit=500 if "roles" in self._expanded else 10
        )
        if total:
            panel, body = self._panel(
                _("Involved in events of others") + "  (%d)" % total
            )
            for role, event, main in roles:
                text = "%s · %s %s" % (role, str(event.get_type()), get_date(event))
                if main:
                    # bei einer Heirat: Bräutigam und Braut
                    for index, handle in enumerate(self._main_people(event) or [main]):
                        body.pack_start(
                            self._link_row(text.strip() if index == 0 else "", handle, event),
                            False, False, 0,
                        )
                else:
                    body.pack_start(
                        self._event_clickable(
                            self._text_row(_inked(_tag_ink(db, event), _esc(text.strip())), ""), event
                        ),
                        False,
                        False,
                        0,
                    )
            if total > len(roles):
                body.pack_start(
                    self._more_row("roles", total - len(roles)), False, False, 0
                )
            column.pack_start(panel, False, False, 0)

        # Namensvarianten
        names = person.get_alternate_names()
        if names:
            panel, body = self._panel(_("Other names", "relationship view"))
            for name in names:
                body.pack_start(
                    self._clickable(
                        self._text_row(
                            _esc(name_displayer.display_name(name)),
                            _esc(str(name.get_type())),
                        ),
                        self._edit_active,
                        _("Double-click: edit person (Names tab)"),
                    ),
                    False,
                    False,
                    0,
                )
            column.pack_start(panel, False, False, 0)

        # Attribute
        attributes = person.get_attribute_list()
        if attributes:
            panel, body = self._panel(_("Attributes"))
            for attr in attributes:
                body.pack_start(
                    self._clickable(
                        self._text_row(
                            _esc(attr.get_value()), _esc(str(attr.get_type()))
                        ),
                        self._edit_active,
                        _("Double-click: edit person (Attributes tab)"),
                    ),
                    False,
                    False,
                    0,
                )
            column.pack_start(panel, False, False, 0)

        # Verknüpfungen (Associations)
        assoc = person.get_person_ref_list()
        if assoc:
            panel, body = self._panel(_("Associations", "relationship view"))
            for ref in assoc:
                body.pack_start(
                    self._link_row(
                        ref.get_relation() or _("associated"),
                        ref.ref,
                        lead_action=self._edit_active,
                        lead_tip=_("Double-click: edit person (Associations tab)"),
                    ),
                    False,
                    False,
                    0,
                )
            column.pack_start(panel, False, False, 0)

        # Verknüpfungen anderer zu dieser Person
        incoming = self._associations_in(person)
        if incoming:
            panel, body = self._panel(_("Associated by others"))
            for handle, relation in incoming:
                body.pack_start(
                    self._link_row(relation or _("associated"), handle), False, False, 0
                )
            column.pack_start(panel, False, False, 0)

        # Quellen
        sources = self._sources(person, own_events)
        if sources:
            panel, body = self._panel(_("Sources") + "  (%d)" % len(sources))
            limit = len(sources) if "sources" in self._expanded else 8
            for title, page, cit_handle in sources[:limit]:
                cit_ink, title_ink = self._source_inks(cit_handle)
                body.pack_start(
                    self._clickable(
                        self._text_row(_inked(title_ink, _esc(title)), _inked(cit_ink, _esc(page))),
                        lambda h=cit_handle: self._edit_citation(h),
                        _("Double-click: edit citation"),
                    ),
                    False,
                    False,
                    0,
                )
            if len(sources) > limit:
                body.pack_start(
                    self._more_row("sources", len(sources) - limit), False, False, 0
                )
            column.pack_start(panel, False, False, 0)

        # Zähler
        counts = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        for text, tab in (
            (_("Notes %d") % len(person.get_note_list()), _("Notes")),
            (_("Media %d") % len(person.get_media_list()), _("Gallery")),
            (_("Citations %d") % len(person.get_citation_list()), _("Source Citations")),
        ):
            label = Gtk.Label()
            label.set_markup(_muted(_esc(text)))
            counts.pack_start(
                self._clickable(
                    label,
                    self._edit_active,
                    _("Double-click: edit person (%s tab)") % tab,
                ),
                False,
                False,
                0,
            )
        column.pack_start(counts, False, False, 0)
        return column

    def _event_add_button(self, person):
        button = Gtk.Button.new_from_icon_name("list-add", Gtk.IconSize.MENU)
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.set_tooltip_text(_("Add an event to this person"))
        button.connect("clicked", self._event_add_menu, person.get_handle())
        return button

    def _event_add_menu(self, button, handle):
        menu = Gtk.Menu()
        for text, action in ((_("New event …"), self._event_new), (_("Existing event …"), self._event_share)):
            item = Gtk.MenuItem(label=text)
            item.connect("activate", lambda _i, do=action: do(handle))
            menu.append(item)
        menu.show_all()
        menu.attach_to_widget(button, None)
        menu.popup_at_widget(button, Gdk.Gravity.SOUTH_EAST, Gdk.Gravity.NORTH_EAST, None)

    def _event_remove_button(self, person, event):
        button = Gtk.Button.new_from_icon_name("list-remove", Gtk.IconSize.MENU)
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.set_valign(Gtk.Align.START)
        button.set_tooltip_text(_("Remove this event from the person"))
        button.connect("clicked", lambda _b: self._event_remove(person.get_handle(), event.get_handle()))
        return button

    def _person_is_open(self, handle):
        """Ist „Person bearbeiten“ für sie offen? Dann würde dessen Speichern die
        Änderung hier überschreiben: Fenster nach vorn holen und Bescheid sagen."""
        window = self.uistate.gwm.get_item_from_id(handle)
        if window is None:
            return False
        from gramps.gui.dialog import OkDialog

        window.window.present()
        OkDialog(_("This person is being edited"),
                 _("Please close the window “Edit Person” first, or change the events there."),
                 parent=self.uistate.window)
        return True

    def _event_new(self, handle):
        person = _safe_get(self.dbstate.db, "person", handle)
        if person is None or self._person_is_open(handle):
            return
        # Vorschlag wie in Gramps: was noch fehlt, Geburt zuerst
        present = {int(e.get_type()) for e in (_safe_get(self.dbstate.db, "event", r.ref)
                                               for r in person.get_event_ref_list()) if e is not None}
        event = Event()
        event.set_type(next((kind for kind in (EventType.BIRTH, EventType.DEATH, EventType.BURIAL)
                             if kind not in present), EventType.BIRTH))
        self._event_window(handle, event)

    def _event_share(self, handle):
        if self._person_is_open(handle):
            return
        from gramps.gui.selectors import SelectorFactory

        event = SelectorFactory("Event")(self.dbstate, self.uistate, []).run()
        if event:
            self._event_window(handle, event)

    def _event_window(self, handle, event):
        """Ereignisfenster von Gramps; nach „OK“ kommt das Ereignis zur Person."""
        ref = EventRef()
        ref.set_role(EventRoleType(EventRoleType.PRIMARY))
        try:
            EditEventRef(self.dbstate, self.uistate, [], event, ref,
                         lambda new, saved: self._event_attach(handle, new, saved))
        except WindowActiveError:
            from gramps.gui.dialog import OkDialog

            OkDialog(_("This event is being edited"), _("Please close its window first."),
                     parent=self.uistate.window)

    def _event_attach(self, handle, ref, event):
        db = self.dbstate.db
        person = _safe_get(db, "person", handle)        # Stand von jetzt, nicht von vorhin
        if person is None:
            return
        ref.ref = event.get_handle()
        person.add_event_ref(ref)
        db.set_birth_death_index(person)
        with DbTxn(_("Add event to %s") % name_displayer.display(person), db) as trans:
            db.commit_person(person, trans)

    def _event_remove(self, handle, event_handle):
        """Löst nur die Verbindung zur Person; das Ereignis bleibt in der Datenbank."""
        db = self.dbstate.db
        person, event = _safe_get(db, "person", handle), _safe_get(db, "event", event_handle)
        if person is None or event is None or self._person_is_open(handle):
            return
        from gramps.gui.dialog import QuestionDialog2

        what = " ".join(x for x in (str(event.get_type()), get_date(event)) if x)
        if not QuestionDialog2(
            _("Remove this event from the person?"),
            _esc(_("%(event)s will no longer belong to %(person)s. The event itself stays in the family tree. "
                   "You can take this back with Edit > Undo.")
                 % {"event": what, "person": name_displayer.display(person)}),
            _("Remove"), _("Cancel"), parent=self.uistate.window,
        ).run():
            return
        person = _safe_get(db, "person", handle)
        if person is None:
            return
        refs = person.get_event_ref_list()
        gone = next((r for r in refs if r.ref == event_handle and r.get_role().is_primary()), None)
        if gone is None:
            return
        person.set_event_ref_list([r for r in refs if r is not gone])
        db.set_birth_death_index(person)        # Verweise auf Geburt und Tod neu bestimmen
        with DbTxn(_("Remove event from %s") % name_displayer.display(person), db) as trans:
            db.commit_person(person, trans)

    def _panel(self, title, button=None):
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        panel.get_style_context().add_class("mrv-panel")
        head = Gtk.Label(xalign=0)
        head.set_markup('<span weight="bold">%s</span>' % _esc(title))
        if button is not None:
            line = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            line.pack_start(head, True, True, 0)
            line.pack_start(button, False, False, 0)
            head = line
        panel.pack_start(head, False, False, 0)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        panel.pack_start(body, False, False, 0)
        return panel, body

    def _source_inks(self, cit_handle):
        """Etikettfarben für Seite (Fundstelle) und Titel (Quelle, sonst Fundstelle)."""
        db = self.dbstate.db
        citation = _safe_get(db, "citation", cit_handle)
        if citation is None:
            return "", ""
        source = _safe_get(db, "source", citation.get_reference_handle())
        return _tag_ink(db, citation), _tag_ink(db, source, citation)

    def _place_markup(self, event):
        """Ort eines Ereignisses, in der Farbe seines Etiketts."""
        db = self.dbstate.db
        text = _esc(place_displayer.display_event(db, event))
        if not text or not hasattr(event, "get_place_handle"):
            return text
        return _inked(_tag_ink(db, _safe_get(db, "place", event.get_place_handle())), text)

    def _event_row(self, event):
        etype = event.get_type()
        color = _EVENT_COLORS.get(int(etype), _UNKNOWN)
        date = get_date(event)
        ink = _tag_ink(self.dbstate.db, event)
        line = '<span foreground="%s">●</span> %s' % (
            color, _inked(ink, _esc(str(etype)) + ("  " + _esc(date) if date else "")))
        extra = [x for x in (self._place_markup(event), _inked(ink, _esc(event.get_description()))) if x]
        label = Gtk.Label(xalign=0)
        label.set_line_wrap(True)
        text = line
        if extra:
            text += "\n    " + _muted(" · ".join(extra))
        label.set_markup(text)
        tip = [_("Double-click: edit event"), _circle_tip()]
        tip.extend(p for _t, p in self._event_sources(event) if p)
        clickable = self._event_clickable(label, event, "\n".join(tip))
        media = event.get_media_list()
        if not media:
            return clickable
        # Kirchenbuchseite(n) am Ereignis: Knopf zum Anzeigen
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        row.pack_start(clickable, True, True, 0)
        button = Gtk.Button.new_from_icon_name("image-x-generic", Gtk.IconSize.MENU)
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.set_valign(Gtk.Align.START)
        button.set_tooltip_text(
            _("Show parish register page") + (" (%d)" % len(media) if len(media) > 1 else "")
        )
        button.connect("clicked", lambda _b: _ScanViewer(self.dbstate, self.uistate, event))
        row.pack_start(button, False, False, 0)
        return row

    def _event_clickable(self, widget, event, tooltip=None):
        """Macht ein Element doppelklickbar: öffnet den Ereigniseditor."""
        handle = event.get_handle()
        return self._clickable(
            widget,
            lambda: self._edit_event(handle),
            tooltip or _("Double-click: edit event"),
        )

    def _clickable(self, widget, on_double=None, tooltip=None, on_single=None):
        """Macht ein Element anklickbar (Doppelklick und/oder Klick)."""
        box = Gtk.EventBox()
        box.set_visible_window(False)
        box.add(widget)
        if tooltip:
            box.set_tooltip_text(tooltip)

        def press(_widget, event):
            if event.button != 1:
                return False
            if event.type == _double_click_type() and on_double is not None:
                on_double()
                return True
            if event.type == Gdk.EventType.BUTTON_PRESS and on_single is not None:
                GLib.idle_add(lambda: on_single() and False)
                return True
            return False

        box.connect("button-press-event", press)
        return box

    def _edit_active(self):
        if self.old_handle:
            self._edit_person(self.old_handle)

    def _more_row(self, key, count):
        """ "und N weitere" – ein Klick zeigt alle Einträge."""
        label = Gtk.Label(xalign=0)
        label.set_markup(_muted(_("and %d more – click to show all") % count))
        return self._clickable(
            label,
            tooltip=_("Click: show all entries"),
            on_single=lambda: self._expand(key),
        )

    def _expand(self, key):
        self._expanded.add(key)
        handle = self.old_handle
        self.old_handle = None
        self._change_person(handle)

    def _text_row(self, value, kind):
        label = Gtk.Label(xalign=0)
        label.set_line_wrap(True)
        label.set_markup("%s  %s" % (value, _muted(kind)) if kind else value)
        return label

    def _link_row(self, lead, handle, event=None, lead_action=None, lead_tip=None):
        """Zeile "Rolle: Person". Mit Ereignis ist der vordere Teil
        doppelklickbar (Ereigniseditor), der Name immer (Personeneditor)."""
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        lab = Gtk.Label(xalign=0)
        # ohne Text (zweite Person eines Paares): nur das Heiratszeichen
        lab.set_markup(_muted(_inked(_tag_ink(self.dbstate.db, event), _esc(lead) + ":") if lead else "   ⚭"))
        lab.set_ellipsize(Pango.EllipsizeMode.END)
        if event is not None:
            row.pack_start(self._event_clickable(lab, event), False, False, 0)
        elif lead_action is not None:
            row.pack_start(self._clickable(lab, lead_action, lead_tip), False, False, 0)
        else:
            row.pack_start(lab, False, False, 0)
        row.pack_start(self._person_link(handle), False, False, 0)
        return row

    # --------------------------------------------------------------------
    # Daten dafür
    # --------------------------------------------------------------------
    def _own_events(self, person):
        """Eigene Ereignisse und Familienereignisse (Heirat), nach Datum."""
        db = self.dbstate.db
        events = []
        refs = [ref for ref in person.get_event_ref_list() if ref.get_role().is_primary()]
        for fam_handle in person.get_family_handle_list():
            family = _safe_get(db, "family", fam_handle)
            if family is not None:
                refs.extend(family.get_event_ref_list())
        seen = set()
        for ref in refs:
            if ref.ref in seen:
                continue
            seen.add(ref.ref)
            event = _safe_get(db, "event", ref.ref)
            if event is not None:
                events.append(event)
        events.sort(key=lambda e: e.get_date_object().get_sort_value())
        return events

    def _participants(self, event, exclude=None):
        """Andere Personen an einem Ereignis mit ihrer Rolle (Pate, Zeuge …)."""
        db = self.dbstate.db
        result = []
        for cls, handle in db.find_backlink_handles(
            event.get_handle(), include_classes=["Person"]
        ):
            if handle == exclude:
                continue
            other = _safe_get(db, "person", handle)
            if other is None:
                continue
            for ref in other.get_event_ref_list():
                if ref.ref == event.get_handle() and not ref.get_role().is_primary():
                    result.append((str(ref.get_role()), handle))
        result.sort(key=lambda item: item[0])
        return result

    def _roles_elsewhere(self, person, limit=10):
        """Ereignisse anderer, an denen die Person mit Rolle beteiligt ist.

        Gibt (Gesamtzahl, Liste der ersten `limit` Einträge) zurück. Die
        Hauptperson wird nur für die angezeigten Einträge gesucht, damit die
        Ansicht auch bei einem Pfarrer mit tausend Taufen schnell bleibt.
        """
        db = self.dbstate.db
        found = []
        for ref in person.get_event_ref_list():
            role = ref.get_role()
            if role.is_primary() or role.is_family():
                continue
            event = _safe_get(db, "event", ref.ref)
            if event is not None:
                found.append((str(role), event))
        found.sort(key=lambda item: item[1].get_date_object().get_sort_value())
        result = []
        for role, event in found[:limit]:
            mains = self._main_people(event)
            result.append((role, event, mains[0] if mains else None))
        return len(found), result

    def _main_people(self, event):
        """Hauptpersonen eines Ereignisses. Bei Familienereignissen (Heirat,
        Aufgebot …) hat keine Person die Rolle Hauptperson – dann das
        Brautpaar aus der Familie, an der das Ereignis hängt."""
        db = self.dbstate.db
        main = self._main_person(event)
        if main:
            return [main]
        people = []
        for cls, handle in db.find_backlink_handles(
            event.get_handle(), include_classes=["Family"]
        ):
            family = _safe_get(db, "family", handle)
            if family is None:
                continue
            for partner in (family.get_father_handle(), family.get_mother_handle()):
                if partner and partner not in people:
                    people.append(partner)
        return people

    def _main_person(self, event):
        db = self.dbstate.db
        for cls, handle in db.find_backlink_handles(
            event.get_handle(), include_classes=["Person"]
        ):
            other = _safe_get(db, "person", handle)
            if other is None:
                continue
            for oref in other.get_event_ref_list():
                if oref.ref == event.get_handle() and oref.get_role().is_primary():
                    return handle
        return None

    def _event_sources(self, event):
        db = self.dbstate.db
        result = []
        for cit_handle in event.get_citation_list():
            citation = _safe_get(db, "citation", cit_handle)
            if citation is None:
                continue
            source = _safe_get(db, "source", citation.get_reference_handle())
            title = source.get_title() if source is not None else ""
            result.append((title, citation.get_page()))
        return result

    def _sources(self, person, events):
        db = self.dbstate.db
        seen = []
        handles = list(person.get_citation_list())
        for event in events:
            handles.extend(event.get_citation_list())
        for cit_handle in handles:
            citation = _safe_get(db, "citation", cit_handle)
            if citation is None:
                continue
            source = _safe_get(db, "source", citation.get_reference_handle())
            item = (
                source.get_title() if source is not None else _("Source"),
                citation.get_page(),
            )
            if item not in [entry[:2] for entry in seen]:
                seen.append(item + (cit_handle,))
        return seen

    def _photo(self, person, min_height, max_height, start_height=None):
        """Erstes Bild der Person (mit gespeichertem Ausschnitt), verkleinert.

        Das Bild wird direkt aus der Datei geladen; nur wenn das scheitert,
        wird das Gramps-Vorschaubild verwendet. Ergebnisse werden
        zwischengespeichert, ein geändertes Medium wird über seine
        Änderungszeit erkannt. Probleme stehen im Gramps-Protokoll.
        """
        db = self.dbstate.db
        for ref in person.get_media_list():
            media = _safe_get(db, "media", ref.ref)
            if media is None:
                continue
            mime = media.get_mime_type() or ""
            if mime and not mime.startswith("image"):
                continue
            rect = tuple(ref.get_rectangle() or ())
            key = (ref.ref, rect, media.get_change_time())
            pixbuf = self._photo_cache.get(key)
            if pixbuf is None:
                pixbuf = self._load_photo(media, rect, 260, 340)
                if pixbuf is None:
                    continue
                if len(self._photo_cache) > 500:
                    self._photo_cache.clear()
                self._photo_cache[key] = pixbuf
            return _PhotoArea(pixbuf, min_height, max_height, start_height)
        return None

    def _load_photo(self, media, rect, width, height):
        from gramps.gen.utils.file import media_path_full

        path = media_path_full(self.dbstate.db, media.get_path())
        source = None
        try:
            source = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 1200, 1200, True)
            try:
                source = source.apply_embedded_orientation() or source
            except Exception:
                pass
            source = _crop_percent(source, rect)
        except Exception as err:
            _LOG.warning("Beziehungsansicht Modern: Bild nicht ladbar: %s (%s)", path, err)
            source = None
        if source is None:
            try:
                try:
                    from gramps.gui.thumbnails import get_thumbnail_image
                except ImportError:                 # Gramps 5.2
                    from gramps.gen.utils.thumbnails import get_thumbnail_image

                source = get_thumbnail_image(path, media.get_mime_type(), rect or None)
            except Exception as err:
                _LOG.warning("Beziehungsansicht Modern: kein Vorschaubild: %s (%s)", path, err)
                return None
        if source is None:
            return None
        factor = min(
            width / float(source.get_width()), height / float(source.get_height())
        )
        return source.scale_simple(
            max(1, int(source.get_width() * factor)),
            max(1, int(source.get_height() * factor)),
            GdkPixbuf.InterpType.HYPER,
        )

    def _age_at(self, person, event):
        """Alter einer Person zum Zeitpunkt eines Ereignisses."""
        birth = get_birth_or_fallback(self.dbstate.db, person)
        if birth is None or event is None:
            return ""
        try:
            start = birth.get_date_object()
            end = event.get_date_object()
            if not (start.get_year() and end.get_year()):
                return ""
            span = end - start
            precision = getattr(self, "age_precision", 1) or 1
            text = span.format(precision=precision)
            return str(text) if text else ""
        except Exception:
            return ""

    # --------------------------------------------------------------------
    # Bausteine
    # --------------------------------------------------------------------
    def _section(self, text, ink=""):
        label = Gtk.Label(xalign=0)
        label.set_markup(
            '<span size="small" weight="bold" alpha="60%%">%s</span>'
            % _inked(ink, _esc(text.upper()))
        )
        label.set_margin_top(6)
        return label

    def _couple_row(self, family, father, mother, highlight=None):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        row.get_style_context().add_class("mrv-couple")

        for index, handle in enumerate((father, mother)):
            if handle:
                card = self._person_card(handle, active=(handle == highlight))
            else:
                card = self._add_card(
                    _("+ Add partner"),
                    self._edit_family,
                    family.get_handle(),
                )
            row.pack_start(card, True, True, 0)
            if index == 0:
                row.pack_start(self._marriage_widget(family), False, False, 0)
        return row

    def _marriage_widget(self, family):
        db = self.dbstate.db
        lines = []
        for ref in family.get_event_ref_list():
            event = _safe_get(db, "event", ref.ref)
            if event is None:
                continue
            if event.get_type() == EventType.MARRIAGE:
                date = get_date(event)
                ink = _tag_ink(db, event, family)
                lines.append(_inked(ink, "⚭ " + _esc(date) if date else "⚭"))
                place = self._place_markup(event)
                if place:
                    lines.append(_muted(place))
                if event.get_description():
                    lines.append(_muted(_inked(ink, _esc(event.get_description()))))
                ages = []
                for handle in (family.get_father_handle(), family.get_mother_handle()):
                    partner = _safe_get(db, "person", handle) if handle else None
                    if partner is not None:
                        age = self._age_at(partner, event)
                        if age:
                            # farbiger Punkt wie auf den Karten: wessen Alter es ist
                            ages.append('<span foreground="%s">●</span>\u00a0%s'
                                        % (self._sex_color(partner), _esc(age).replace(" ", "\u00a0")))
                if ages:
                    # kurze Angaben nebeneinander, lange untereinander
                    gap = " | " if _shown_length("".join(ages)) <= 20 else "\n"
                    lines.append('<span size="small">%s</span>' % _muted(gap.join(ages)))
                break
        if not lines:
            lines.append("⚭")
        related, related_tip = self._related_markup(family)
        if related:
            lines.append(related)

        label = Gtk.Label()
        label.set_markup("\n".join(lines))
        label.set_justify(Gtk.Justification.CENTER)
        label.set_line_wrap(True)
        label.set_max_width_chars(26)

        box = Gtk.EventBox()
        box.add(label)
        tips = [related_tip] if related_tip else []
        if "●" in "".join(lines):
            tips.append(_circle_tip(person=True))
        box.set_tooltip_text("\n".join([_("Double-click: edit family")] + tips))
        box.connect(
            "button-press-event", self._family_press, family.get_handle()
        )
        box.set_size_request(120, -1)
        return box

    def _related_markup(self, family):
        """(Text, Hinweis), wenn die Partner blutsverwandt sind, sonst ("", "")."""
        db = self.dbstate.db
        handles = family.get_father_handle(), family.get_mother_handle()
        if not all(handles) or not _load_settings().get("blutsverwandt", True):
            return "", ""
        try:
            found = Verwandtschaft.fuer(db).suche(*handles)
            if found is None:
                return "", ""
            one, two = (_safe_get(db, "person", h) for h in handles)
            calc = get_relationship_calculator()
            # zwei ist … von eins, und umgekehrt
            kin_two = calc.get_single_relationship_string(
                found.gen_a, found.gen_b, one.get_gender(), two.get_gender(), found.weg_a, found.weg_b)
            kin_one = calc.get_single_relationship_string(
                found.gen_b, found.gen_a, two.get_gender(), one.get_gender(), found.weg_b, found.weg_a)
        except Exception as err:
            _LOG.warning("Beziehungsansicht Modern: Verwandtschaft nicht bestimmt (%s)", err)
            return "", ""
        text = "<b>%s</b>\n" % _esc(_("Blood relatives"))
        text += '<span size="small">%s</span>' % _muted("\n".join(
            '<span foreground="%s">●</span>\u00a0%s' % (self._sex_color(who), _esc(kin))
            for who, kin in ((one, kin_one), (two, kin_two))))
        names = [name_displayer.display(p) for p in (_safe_get(db, "person", h) for h in found.vorfahren) if p]
        tip = ["%s: %s" % (name_displayer.display(one), kin_one), "%s: %s" % (name_displayer.display(two), kin_two),
               _("Common ancestors: %s") % "; ".join(names)]
        if found.weitere:
            tip.append(_("They are also related through other ancestors."))
        return text, "\n".join(tip)

    def _get_configure_page_funcs(self):
        return list(RelationshipView._get_configure_page_funcs(self)) + [self._cards_panel]

    def _cards_panel(self, _configdialog):
        """Seite „Karten“ im Fenster „Konfigurieren“."""
        grid = Gtk.Grid()
        grid.set_border_width(12)
        check = Gtk.CheckButton(label=_("Show when partners are blood relatives"))
        check.set_active(_load_settings().get("blutsverwandt", True) is not False)
        check.connect("toggled", self._related_toggled)
        grid.attach(check, 0, 0, 1, 1)
        return _("Cards"), grid

    def _related_toggled(self, check):
        _save_settings(blutsverwandt=check.get_active())
        if self.old_handle:
            self._refit()

    def _person_card(self, handle, active=False, compact=False, width=None, height=None,
                     caption=None, fixed_photo=False):
        db = self.dbstate.db
        person = _safe_get(db, "person", handle)
        button = Gtk.Button()
        button.set_relief(Gtk.ReliefStyle.NONE)
        style = button.get_style_context()
        style.add_class("mrv-card")
        if active:
            style.add_class("mrv-active")
        elif _thread["on"] and handle in self._faden.personen:
            style.add_class("mrv-thread")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        name = Gtk.Label(xalign=0)
        name.set_ellipsize(Pango.EllipsizeMode.END)
        if person is None:
            name.set_text(_("unknown"))
            button.add(name)
            return button

        if compact:
            zoom = getattr(self, "_zoom", 1.0)
            photo = self._photo(person, int(34 * zoom), int(52 * zoom), int(52 * zoom))
        elif fixed_photo:
            photo = self._photo(person, _CHILD_PHOTO, _CHILD_PHOTO)
        else:
            photo = self._photo(person, 48, 170)
        if width:
            # feste Größe im Netz: alle Kästchen gleich groß
            button.set_size_request(-1, -1)
            box.set_valign(Gtk.Align.START)
            room = width - 26 - (int(52 * getattr(self, "_zoom", 1.0)) if photo is not None else 0)
            chars = max(8, int(room / getattr(self, "_CHAR", 7.3)))
        else:
            chars = 0

        weight = "bold" if active else "normal"
        name.set_markup(
            '<span foreground="%s">●</span> <span weight="%s">%s</span>'
            % (self._sex_color(person), weight,
               _inked(_tag_ink(db, person), _esc(name_displayer.display(person))))
        )
        if chars:
            _fit_label(name, chars, 2)
        if caption:
            # Beziehung (z. B. "Bruder / Zeuge") klein über dem Namen
            head = Gtk.Label(xalign=0)
            head.set_markup('<span size="small">%s</span>' % _muted(_esc(caption)))
            head.set_ellipsize(Pango.EllipsizeMode.END)
            head.set_max_width_chars(max(4, int((chars or 20) * 1.15)))
            box.pack_start(head, False, False, 0)
        box.pack_start(name, False, False, 0)

        if chars:
            self._card_lines(box, person, chars)
        else:
            rows = self._life_rows(person)
            if rows:
                box.pack_start(self._life_grid(rows), False, False, 0)
            else:
                number = Gtk.Label(xalign=0)
                number.set_markup(_muted(_esc(person.get_gramps_id())))
                box.pack_start(number, False, False, 0)

        if photo is not None:
            outer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            outer.pack_start(photo, False, False, 0)
            outer.pack_start(box, True, True, 0)
            button.add(outer)
        else:
            button.add(box)
        button.set_tooltip_text(
            "%s [%s]\n%s\n%s"
            % (
                name_displayer.display(person),
                person.get_gramps_id(),
                _("Click: move to center · Double-click: edit"),
                _circle_tip(person=True),
            )
        )
        button.connect("button-press-event", self._person_press, handle)
        return button

    def _card_lines(self, box, person, chars):
        """Lebensdaten in den Kästchen des Netzes: feste Größe, je eine gekürzte Zeile."""
        db = self.dbstate.db
        dates = Gtk.Label(xalign=0)
        dates.set_markup('<span size="small">%s</span>' % _muted(self._life_span(person)))
        dates.set_max_width_chars(int(chars * 1.15))
        dates.set_ellipsize(Pango.EllipsizeMode.END)
        box.pack_start(dates, False, False, 0)
        first, last = get_birth_or_fallback(db, person), get_death_or_fallback(db, person)
        place = self._place_markup(first) if first is not None else ""
        age = self._age_at(person, last) if last is not None else ""
        extra = ([place] if place else []) + (["† " + _esc(age)] if age else [])
        if extra:
            more = Gtk.Label(xalign=0)
            more.set_markup('<span size="x-small">%s</span>' % _muted(" · ".join(extra)))
            more.set_ellipsize(Pango.EllipsizeMode.END)
            more.set_max_width_chars(int(chars * 1.3))
            box.pack_start(more, False, False, 0)

    def _life_rows(self, person, age=True):
        """Geburt und Tod als [(Zeichen, Markup)], je Ereignis ein Eintrag. Der Ort steht
        hinter dem Datum, wenn beides zusammen kurz ist, sonst in einer neuen Zeile."""
        db = self.dbstate.db
        rows = []
        for sign, event in (("*", get_birth_or_fallback(db, person)), ("†", get_death_or_fallback(db, person))):
            if event is None:
                continue
            line = self._event_text(event, with_place=False)
            years = self._age_at(person, event) if age and sign == "†" else ""
            if years:
                years = _esc(years).replace(" ", "\u00a0")
                line = "%s (%s)" % (line, years) if line else years
            place = self._place_markup(event)
            if place and line:
                line += ("  " if _shown_length(line) + _shown_length(place) <= 28 else "\n") + place
            if line or place:
                rows.append((sign, line or place))
        return rows

    def _life_grid(self, rows):
        """Zeilen mit dem Zeichen links; Umgebrochenes bleibt eingerückt daneben."""
        grid = Gtk.Grid(column_spacing=5, row_spacing=1)
        for number, (sign, line) in enumerate(rows):
            mark = Gtk.Label(xalign=0.5)
            mark.set_markup(_muted(sign))
            mark.set_valign(Gtk.Align.START)
            grid.attach(mark, 0, number, 1, 1)
            label = Gtk.Label(xalign=0)
            label.set_markup(_muted(line))
            label.set_line_wrap(True)
            label.set_max_width_chars(34)
            label.set_hexpand(True)
            grid.attach(label, 1, number, 1, 1)
        return grid

    def _person_link(self, handle):
        person = _safe_get(self.dbstate.db, "person", handle)
        button = Gtk.Button()
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.get_style_context().add_class("mrv-link")
        label = Gtk.Label()
        if person is not None:
            birth = self._event_text(
                get_birth_or_fallback(self.dbstate.db, person), with_place=False
            )
            text = _inked(_tag_ink(self.dbstate.db, person), _esc(name_displayer.display(person)))
            if birth:
                text += " " + _muted(birth)
            label.set_markup(text)
        button.add(label)
        button.set_tooltip_text(_("Click: move to center · Double-click: edit person"))
        button.connect("button-press-event", self._person_press, handle)
        return button

    def _add_card(self, text, callback, handle):
        button = Gtk.Button()
        button.set_relief(Gtk.ReliefStyle.NONE)
        style = button.get_style_context()
        style.add_class("mrv-card")
        style.add_class("mrv-empty")
        label = Gtk.Label(xalign=0)
        label.set_markup(_muted(_esc(text)))
        button.add(label)
        button.connect("clicked", lambda _b: callback(handle))
        return button

    def _empty_card(self, text):
        frame = Gtk.Box()
        frame.get_style_context().add_class("mrv-card")
        frame.get_style_context().add_class("mrv-empty")
        label = Gtk.Label(xalign=0)
        label.set_markup(_muted(_esc(text)))
        frame.pack_start(label, True, True, 0)
        return frame

    # --------------------------------------------------------------------
    # Texte
    # --------------------------------------------------------------------
    def _sex_color(self, person):
        gender = person.get_gender()
        if gender == Person.MALE:
            return _MALE
        if gender == Person.FEMALE:
            return _FEMALE
        return _UNKNOWN

    def _event_text(self, event, with_place=True):
        if event is None:
            return ""
        text = _inked(_tag_ink(self.dbstate.db, event), _esc(get_date(event)))
        if with_place:
            place = self._place_markup(event)
            if place:
                text = (text + " " + place).strip()
        if event.get_type() not in (EventType.BIRTH, EventType.DEATH):
            # Ersatzereignis (z. B. Taufe statt Geburt) kursiv wie in Gramps
            text = "<i>%s</i>" % text
        return text

    def _life_span(self, person):
        db = self.dbstate.db
        birth = self._event_text(get_birth_or_fallback(db, person), with_place=False)
        death = self._event_text(get_death_or_fallback(db, person), with_place=False)
        if birth and death:
            return "%s – %s" % (birth, death)
        if birth:
            return "* " + birth
        if death:
            return "† " + death
        return _esc(person.get_gramps_id())

    def _occupation(self, person):
        db = self.dbstate.db
        for ref in person.get_event_ref_list():
            event = _safe_get(db, "event", ref.ref)
            if event is not None and event.get_type() == EventType.OCCUPATION:
                return event.get_description()
        return ""

    # --------------------------------------------------------------------
    # Mausaktionen
    # --------------------------------------------------------------------
    def _person_press(self, widget, event, handle):
        if event.button == 3 and event.type == Gdk.EventType.BUTTON_PRESS:
            self._popup(event, handle)
            return True
        if event.button != 1:
            return False
        if event.type == _double_click_type():
            self._cancel_pending()
            self._edit_person(handle)
            return True
        if event.type == Gdk.EventType.BUTTON_PRESS:
            self._cancel_pending()
            delay = Gtk.Settings.get_default().props.gtk_double_click_time
            self._pending_click = GLib.timeout_add(
                delay + 20, self._activate_later, handle
            )
            return True
        return False

    def _activate_later(self, handle):
        self._pending_click = None
        if handle != self.get_active():
            self.change_active(handle)
        return False

    def _cancel_pending(self):
        if self._pending_click is not None:
            GLib.source_remove(self._pending_click)
            self._pending_click = None

    def _event_press(self, widget, event, event_handle):
        if event.button == 1 and event.type == _double_click_type():
            self._edit_event(event_handle)
            return True
        return False

    def _family_press(self, widget, event, family_handle):
        if event.button == 1 and event.type == _double_click_type():
            self._edit_family(family_handle)
            return True
        return False

    def _popup(self, event, handle):
        menu = Gtk.Menu()
        item = Gtk.MenuItem(label=_("Edit person …"))
        item.connect("activate", lambda _i: self._edit_person(handle))
        menu.append(item)
        item = Gtk.MenuItem(label=_("Add new event …"))
        item.set_sensitive(not getattr(self.dbstate.db, "readonly", True))
        item.connect("activate", lambda _i: self._event_new(handle))
        menu.append(item)
        item = Gtk.MenuItem(label=self._mitte_text())
        item.connect("activate", lambda _i: self.change_active(handle))
        menu.append(item)
        menu.append(Gtk.SeparatorMenuItem())
        item = Gtk.MenuItem(label=_("Godparent connections of this person …"))
        item.connect("activate", lambda _i: self._open_paten(handle))
        if not self._has_sponsor_role(handle):
            item.set_sensitive(False)
            item.set_tooltip_text(_("This person was never a godparent or witness"))
        menu.append(item)
        menu.show_all()
        menu.attach_to_widget(self.vbox, None)
        menu.popup_at_pointer(event)

    def _mitte_text(self):
        return _("Move to center (active person)")

    def _has_sponsor_role(self, handle):
        """War die Person bei einem Ereignis anderer Pate, Zeuge o. ä.?"""
        person = _safe_get(self.dbstate.db, "person", handle)
        if person is None:
            return False
        for ref in person.get_event_ref_list():
            role = ref.get_role()
            if not role.is_primary() and not role.is_family():
                return True
        return False

    def _open_paten(self, handle):
        """Öffnet das Werkzeug "Patenverbindungen" mit dieser Person."""
        module = None
        try:
            from gramps.gen.plug import BasePluginManager

            pmgr = BasePluginManager.get_instance()
            pdata = pmgr.get_plugin("werkzeug_patenverbindungen")
            module = pmgr.load_plugin(pdata) if pdata is not None else None
        except Exception:
            module = None
        if module is None or not hasattr(module, "open_for"):
            from gramps.gui.dialog import OkDialog

            OkDialog(_("Godparent connections"),
                     _("The tool “Godparent connections” is not installed. It is part of Woodys-Toolbox "
                       "(folder Werkzeug_Patenverbindungen)."),
                     parent=self.uistate.window)
            return
        module.open_for(self.dbstate, self.uistate, handle)

    # --------------------------------------------------------------------
    # Editoren
    # --------------------------------------------------------------------
    def _edit_person(self, handle):
        person = _safe_get(self.dbstate.db, "person", handle)
        if person is None:
            return
        try:
            EditPerson(self.dbstate, self.uistate, [], person)
        except WindowActiveError:
            pass

    def _edit_citation(self, cit_handle):
        citation = _safe_get(self.dbstate.db, "citation", cit_handle)
        if citation is None:
            return
        try:
            EditCitation(self.dbstate, self.uistate, [], citation)
        except WindowActiveError:
            pass

    def _edit_event(self, event_handle):
        event = _safe_get(self.dbstate.db, "event", event_handle)
        if event is None:
            return
        try:
            EditEvent(self.dbstate, self.uistate, [], event)
        except WindowActiveError:
            pass

    def _edit_family(self, family_handle):
        family = _safe_get(self.dbstate.db, "family", family_handle)
        if family is None:
            return
        try:
            EditFamily(self.dbstate, self.uistate, [], family)
        except WindowActiveError:
            pass

    def _add_parents_for(self, child_handle):
        family = Family()
        ref = ChildRef()
        ref.ref = child_handle
        family.add_child_ref(ref)
        try:
            EditFamily(self.dbstate, self.uistate, [], family)
        except WindowActiveError:
            pass

    def _add_spouse_for(self, person_handle):
        person = _safe_get(self.dbstate.db, "person", person_handle)
        if person is None:
            return
        family = Family()
        if person.get_gender() == Person.FEMALE:
            family.set_mother_handle(person_handle)
        else:
            family.set_father_handle(person_handle)
        try:
            EditFamily(self.dbstate, self.uistate, [], family)
        except WindowActiveError:
            pass


# ========================================================================
# "Sphere": Netz und Kugel als eigene Ansicht unter Diagramme
# ========================================================================
class SphereView(ModernRelationshipView):
    """Die beiden Netzdiagramme (Netz und Kugel) als Ansicht in der
    Kategorie Diagramme – mit eigener Merkposition für die Darstellung."""

    _MODES = ("kugel", "netz")
    _MODE_KEY = "sphere_modus"
    _MODE_DEFAULT = "kugel"
    _TITLE = "Sphere"
    _PLUGIN_ID = "beziehungsansicht_sphere"

    # Die Leisten richtet nur die Beziehungsansicht ein; hier bleibt die eigene
    # Spalte, außer man legt das Gramplet selbst in die Leiste.
    _INFO_DEFAULT = False

    def _ensure_bars(self):
        return


# ========================================================================
# Netz in einem eigenen Fenster (Rechtsklick in den Referenzen)
# ========================================================================
class NetzFenster(ModernRelationshipView):
    """Das Netz einer Person in einem eigenen, frei beweglichen Fenster.

    Benutzt das Zeichnen der Ansicht, ist aber selbst keine: Gramps wechselt
    weder die Ansicht noch die aktive Person. __init__ der Basisklasse wird
    deshalb bewusst nicht aufgerufen (es meldet eine Ansicht bei Gramps an).
    """

    offen = []          # alle offenen Fenster
    _nummer = 0

    def __init__(self, dbstate, uistate, handle, in_gramps):
        self.dbstate, self.uistate = dbstate, uistate
        self.in_gramps = in_gramps      # Aufruf mit der Person: Netz in Gramps zeigen
        self.redrawing = self.closed = False
        self.old_handle = self._person = None
        self._mode = "netz"
        self._stage = None
        self._pending_click = self._zoom_timer = self._resize_timer = None
        self._zoom_anchor = self._drag = self._manual_for = None
        self._zoom = 1.0
        self._photo_cache = {}
        self._expanded = set()
        self._expanded_for = None
        self._font_provider = None
        self._faden = Faden()           # eigener Faden je Fenster
        NetzFenster._nummer += 1
        self._klasse = "mrv-fenster-%d" % NetzFenster._nummer
        _install_css()

        win = self.window = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
        win.get_style_context().add_class(self._klasse)
        parent = self._main_window()
        icon = parent.get_icon() if parent is not None else None
        if icon is not None:
            win.set_icon(icon)
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.vbox.set_border_width(8)
        self.scroll.add(self.vbox)
        win.add(self.scroll)
        win.set_default_size(*self._start_size(parent))
        win.connect("key-press-event", self._key)
        win.connect("delete-event", lambda *_a: self.close() or True)
        win.connect("destroy", lambda *_a: self.close())

        # Änderungen in Gramps gleich zeigen; anderer Stammbaum: schließen
        self._signale = []
        db = dbstate.db
        for name in ("person-update", "person-delete", "person-rebuild", "family-add",
                     "family-update", "family-delete", "family-rebuild", "event-update",
                     "place-update", "tag-update"):
            self._signale.append((db, db.connect(name, self._geaendert)))
        for name in ("database-changed", "no-database"):
            self._signale.append((dbstate, dbstate.connect(name, self._stammbaum_weg)))
        self._neu_timer = None
        self._gramps_ende = (parent, parent.connect("destroy", lambda *_a: self.close())) if parent is not None else None

        NetzFenster.offen.append(self)
        self._offene.add(self)
        win.show_all()
        self._change_person(handle)
        win.present()

    @classmethod
    def zeige(cls, dbstate, uistate, handle, in_gramps):
        """Fenster öffnen; zeigt schon eines diese Person, kommt es nach vorne."""
        for fenster in cls.offen:
            if fenster._person == handle and fenster.dbstate is dbstate:
                fenster.window.present()
                return fenster
        return cls(dbstate, uistate, handle, in_gramps)

    # ------------------------------------------------------------ Größe
    @staticmethod
    def _start_size(parent):
        """Zuletzt benutzte Größe, nie größer als der Bildschirm."""
        _x, _y, width, height = monitor_geometry(parent)
        try:
            w, h = (int(v) for v in _load_settings()["netzfenster"])
        except (KeyError, TypeError, ValueError):
            w, h = 1200, 800
        return max(500, min(w, int(width * 0.95))), max(350, min(h, int(height * 0.88)))

    def _available_area(self):
        width = self.scroll.get_allocated_width()
        height = self.scroll.get_allocated_height()
        if width < 300 or height < 250:         # noch nicht auf dem Bildschirm
            width, height = self.window.get_default_size()
        return max(300, width - 24), max(250, height - (44 + 34 + 24) - _thread_room())

    def _scroller(self, widget=None):
        return None if self.closed else self.scroll     # Zeitgeber laufen noch nach

    def _net_font(self, points):
        """Schrift nur für dieses Fenster, andere Netze behalten ihre Größe."""
        if self._font_provider is None:
            self._font_provider = Gtk.CssProvider()
            Gtk.StyleContext.add_provider_for_screen(
                Gdk.Screen.get_default(), self._font_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        css = ".%s .mrv-net { font-size: %.1fpt; }" % (self._klasse, max(4.0, min(30.0, points)))
        self._font_provider.load_from_data(css.encode("utf-8"))

    # ------------------------------------------------------------ Person
    def get_active(self):
        return self._person

    def change_active(self, handle):
        """Klick auf eine Person: ihr Netz im selben Fenster zeigen."""
        self._zoom_anchor = None
        self._change_person(handle)

    def _change_person(self, obj):
        return False if self.closed else ModernRelationshipView._change_person(self, obj)

    def _draw(self, handle):
        person = _safe_get(self.dbstate.db, "person", handle) if handle else None
        if person is None:                      # Person gelöscht
            self.close()
            return
        _update_text_colour(self.vbox)
        for child in self.vbox.get_children():
            self.vbox.remove(child)
        self.old_handle = self._person = handle
        self._thread_step(handle)
        _load_thread()
        self.window.set_title("%s – %s [%s]" % (
            _("Network diagram"), name_displayer.display(person), person.get_gramps_id()))
        content = self._draw_network(person)
        content.get_style_context().add_class("mrv-view")
        if _thread["on"]:
            self.vbox.pack_start(self._thread_bar(), False, False, 0)
        self.vbox.pack_start(content, False, False, 0)
        self.vbox.show_all()

    def _stage_button(self):
        """Statt „Großansicht“: das Netz wie bisher in Gramps zeigen."""
        button = Gtk.Button(label=_("Show in Gramps"))
        button.set_tooltip_text(_("Switch to the relationship view and show this person's network there"))
        button.connect("clicked", self._nach_gramps)
        return button

    def _nach_gramps(self, _button=None):
        person, parent = self._person, self._main_window()
        self.close()
        self.in_gramps(person)
        if parent is not None:
            parent.present()

    def _mitte_text(self):
        return _("Move to center")

    def _stands_alone(self):
        return True

    def _thread_redraw(self):
        if not self.closed:
            self._neu()
        return False

    # ------------------------------------------------------------ Ereignisse
    def _geaendert(self, *_args):
        """In Gramps wurde etwas geändert: einmal neu zeichnen, wenn Ruhe ist."""
        if self._neu_timer is None and not self.closed:
            self._neu_timer = GLib.timeout_add(200, self._neu)

    def _stammbaum_weg(self, *_args):
        # erst danach schließen: Trennt sich ein Fenster schon während der Meldung ab,
        # überspringt Gramps das nächste
        GLib.idle_add(self.close)

    def _neu(self):
        self._neu_timer = None
        self._photo_cache = {}
        self._change_person(self._person)
        return False

    def _key(self, _widget, event):
        action = key_action(Gdk.keyval_name(event.keyval))
        if action is None:
            return False
        if action == "close":
            self.close()
        else:
            self._stage_key(action)
        return True

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self in NetzFenster.offen:
            NetzFenster.offen.remove(self)
        self._cancel_pending()
        for name in ("_zoom_timer", "_resize_timer", "_neu_timer"):
            timer = getattr(self, name, None)
            if timer is not None:
                GLib.source_remove(timer)
                setattr(self, name, None)
        for quelle, nummer in self._signale:
            try:
                quelle.disconnect(nummer)
            except Exception:
                _LOG.debug("Signal schon getrennt", exc_info=True)
        self._signale = []
        if self._gramps_ende is not None:
            parent, nummer = self._gramps_ende
            if parent.handler_is_connected(nummer):
                parent.disconnect(nummer)
        if not self.window.is_maximized() and self.window.get_mapped():
            _save_settings(netzfenster=list(self.window.get_size()))
        if self._font_provider is not None:
            Gtk.StyleContext.remove_provider_for_screen(Gdk.Screen.get_default(), self._font_provider)
        self.window.destroy()
