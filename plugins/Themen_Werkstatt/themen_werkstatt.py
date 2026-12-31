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
# Themen-Werkstatt – für Gramps 5.2, 6.0 und 6.1  (Windows, Linux, macOS)
#
# Datei:  themen_werkstatt.py   (Ordner Themen_Werkstatt)
# In Gramps: Werkzeuge > Woodys Toolbox > "Themen-Werkstatt"
#
# Ersetzt das Plugin "Themen-Schrift". Zwei Teile:
#
# 1. Im Hintergrund (beim Start geladen)
#    - Themen-Schrift: wechselt man das Thema, wird die Standardschrift
#      des neuen Themas eingestellt (aus index.theme, [X-Gramps] Font=…).
#      Fehlt die Schrift auf dem Rechner (z. B. Segoe UI unter Linux),
#      wird eine passende Ersatzschrift genommen.
#    - Hell/Dunkel-Automatik: folgt der Einstellung des Betriebssystems
#      (Windows, macOS, GNOME/KDE) oder schaltet nach Uhrzeit um.
#    - Symbole: zu jedem Thema gehört ein Symbolsatz in dessen Stil und
#      Farben (themen_werkstatt_symbole.py). Er wechselt mit dem Thema.
#
# 2. Werkzeug "Themen-Werkstatt" (Werkzeuge > Woodys Toolbox)
#    - Themen:      alle Themen als Vorschaukarten, Klick = einstellen
#    - Eigenes:     Farben, Rundung, Zeilenabstand, Schrift wählen →
#                   neues Thema (hell + dunkel) wird angelegt
#    - Symbole:     Symbolsatz passend zum Thema, fest gewählt oder die
#                   Originalsymbole von Gramps
#    - Eigene Symbole: eigene Bilder laden und einzelnen Symbolen zuordnen
#    - Automatik:   Hell/Dunkel-Automatik und Themen-Schrift einstellen
#    - Etiketten:   Etikettfarben an helles/dunkles Thema anpassen,
#                   mit Sicherung und Wiederherstellung
#

import colorsys
import configparser
import json
import logging
import os
import re
import subprocess
import sys
import time

from gi.repository import Gdk, Gio, GLib, Gtk
from gramps.gen.const import GRAMPS_LOCALE as glocale

# Hilfsmodule im selben Ordner (Gramps findet sie nur beim Laden des Plugins)
from themen_werkstatt_vorlage import TEMPLATE
import themen_werkstatt_symbole as symbole
from themen_werkstatt_info import info_knopf

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:  # Sprache ohne Übersetzung: Englisch
    _trans = glocale.translation
_ = _trans.gettext

_LOG = logging.getLogger(".themenwerkstatt")
_HERE = os.path.dirname(os.path.abspath(__file__))
_SETTINGS = os.path.join(_HERE, "einstellungen.json")
_SYMBOLE = os.path.join(_HERE, "symbole")      # hier entstehen die Symbolsätze
_EIGENE = os.path.join(_HERE, "eigene_symbole")  # vom Nutzer geladene Bilder (Kopien)

# Sekunden nach dem Start, ab denen Themenwechsel beachtet werden
STARTPAUSE = 5

# Ersatzschriften, wenn die Schrift eines Themas nicht installiert ist
ERSATZ = {
    "linux": ["Noto Sans", "Cantarell", "Ubuntu", "Open Sans", "DejaVu Sans", "Liberation Sans", "Sans"],
    "darwin": ["Helvetica Neue", "Lucida Grande", "Helvetica", "Arial"],
    "win32": ["Segoe UI", "Arial"],
}


# Ersatz für Schriften mit fester Zeichenbreite (z. B. Consolas im Thema Terminal)
ERSATZ_MONO = {
    "linux": ["DejaVu Sans Mono", "Noto Sans Mono", "Ubuntu Mono", "Liberation Mono", "Monospace"],
    "darwin": ["Menlo", "Monaco", "Courier New"],
    "win32": ["Consolas", "Courier New"],
}
_MONO_NAMES = ("consolas", "courier", "lucida console", "cascadia", "mono", "menlo", "monaco")


def _platform():
    if sys.platform.startswith("win"):
        return "win32"
    if sys.platform == "darwin":
        return "darwin"
    return "linux"


# ------------------------------------------------------------------------
# Einstellungen
# ------------------------------------------------------------------------
_DEFAULTS = {
    "schrift": True,        # Standardschrift beim Themenwechsel
    "automatik": "aus",     # aus | system | uhrzeit
    "hell_ab": 7,
    "dunkel_ab": 19,
    "symbole": "thema",     # thema (passend) | original | Name eines Symbolsatzes
    "eigene_symbole": {},   # Symbolname -> Bilddatei im Ordner eigene_symbole
}


def load_settings():
    data = dict(_DEFAULTS)
    try:
        with open(_SETTINGS, encoding="utf-8") as handle:
            data.update(json.load(handle))
    except Exception:
        pass
    return data


def save_settings(data):
    try:
        with open(_SETTINGS, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=1)
    except OSError as err:
        _LOG.warning("Themen-Werkstatt: %s", err)


def _config_set(key, value):
    try:
        from gramps.gen.config import config

        config.set(key, value)
    except Exception as err:  # ohne Themes-Addon nicht vorhanden
        _LOG.debug("Themen-Werkstatt: %s nicht gesetzt (%s)", key, err)


# ------------------------------------------------------------------------
# Themen finden und lesen
# ------------------------------------------------------------------------
def theme_dirs():
    dirs = [
        os.path.join(GLib.get_user_data_dir(), "themes"),
        os.path.join(GLib.get_home_dir(), ".themes"),
    ]
    dirs.extend(os.path.join(d, "themes") for d in GLib.get_system_data_dirs())
    return dirs


def user_theme_dir():
    """Ordner für eigene Themen (GTK sucht dort auf allen Systemen)."""
    if _platform() == "win32":
        return os.path.join(GLib.get_user_data_dir(), "themes")
    return os.path.join(GLib.get_home_dir(), ".themes")


def find_theme(name, dirs=None):
    for base in dirs or theme_dirs():
        folder = os.path.join(base, name)
        if os.path.isfile(os.path.join(folder, "gtk-3.0", "gtk.css")):
            return folder
    return None


def list_themes(dirs=None):
    names = {"Adwaita"}
    for base in dirs or theme_dirs():
        try:
            for name in os.listdir(base):
                if os.path.isfile(os.path.join(base, name, "gtk-3.0", "gtk.css")):
                    names.add(name)
        except OSError:
            continue
    return sorted(names, key=lambda n: (n != "Adwaita", n != "Modern", n.lower()))


def theme_comment(name, info):
    """Beschreibung eines Themas in der Sprache von Gramps; bei fremden und eigenen Themen die aus index.theme."""
    known = {
        "Modern": _(
            "Modern GTK 3 theme for Gramps based on Adwaita"),
        "Modern-Abendrot": _(
            "Sunset: menu bar and selection fade from orange through pink to violet"),
        "Modern-Archiv": _(
            "Sepia like an archive room by lamplight, golden accent"),
        "Modern-Bauhaus": _(
            "Red, blue, yellow and bold black lines, no rounded corners – form follows function"),
        "Modern-Blaupause": _(
            "Technical drawing: white grid on blue, dashed lines; light: graph paper"),
        "Modern-Kirchenbuch": _(
            "Ivory with burgundy red, classic book typeface, slightly larger"),
        "Modern-Kompakt": _(
            "Plain, small font, tight rows – many people at a glance"),
        "Modern-Kontrast": _(
            "Maximum contrast, yellow selection, large clear font – especially easy to read"),
        "Modern-Kupferstich": _(
            "Copper and printing ink, double lines like the frame of an old engraving"),
        "Modern-Lavendel": _(
            "Soft violet and rosé, gentle rounded shapes"),
        "Modern-Nacht": _(
            "Night blue with a turquoise accent, modern narrow font"),
        "Modern-Nordisch": _(
            "Cool white and ice blue, clear sans-serif font, plenty of space"),
        "Modern-Ozean": _(
            "Deep sea: turquoise over dark teal, wave gradients, very round shapes; light: lagoon"),
        "Modern-Pergament": _(
            "Warm parchment with brown ink – like an old parish register"),
        "Modern-Polarlicht": _(
            "Northern lights: green and violet shimmer across the night sky; light: morning sky"),
        "Modern-Raumschiff": _(
            "Bridge of a spaceship: rounded control panels in amber and lilac on night blue; light: day shift"),
        "Modern-Relief": _(
            "Soft shadows instead of lines: buttons stand out, fields are pressed in (neumorphism)"),
        "Modern-Sagenwelt": _(
            "Fantasy chronicle: parchment, forest green and gold, ornate double frames; dark: elven forest at night"),
        "Modern-Sakura": _(
            "Japanese calm: white and cherry blossom pink, fine lines, plenty of room; dark: cherry blossom at night"),
        "Modern-Schiefer": _(
            "Neutral graphite grey with an orange accent, sober and high in contrast"),
        "Modern-Sternensaga": _(
            "Space saga: starry sky, golden yellow lettering and laser red; light: desert planet in sunlight"),
        "Modern-Synthwave": _(
            "Neon of the 80s: pink and cyan glow on midnight violet; light: vaporwave pastel"),
        "Modern-Terminal": _(
            "Green phosphor on black like an old mainframe; light: green-striped continuous paper"),
        "Modern-Wald": _(
            "Moss green and wood, friendly rounded font"),
    }
    return known.get(name) or info["comment"] or name


def theme_info(name, dirs=None):
    """Titel, Beschreibung, Schrift eines Themas."""
    info = {"name": name, "title": name, "comment": "", "font": None, "icons": None, "own_dark": False,
            "has_dark": name == "Adwaita"}
    folder = find_theme(name, dirs)
    if folder is None:
        return info
    info["has_dark"] = os.path.isfile(os.path.join(folder, "gtk-3.0", "gtk-dark.css"))
    index = os.path.join(folder, "index.theme")
    if os.path.isfile(index):
        parser = configparser.ConfigParser(interpolation=None)
        parser.optionxform = str
        try:
            parser.read(index, encoding="utf-8")
            info["comment"] = parser.get("Desktop Entry", "Comment", fallback="")
            info["font"] = parser.get("X-Gramps", "Font", fallback="").strip() or None
            info["icons"] = parser.get("X-Gramps", "Icons", fallback="").strip() or None
            info["own_dark"] = parser.get("X-Gramps", "OwnDark", fallback="").strip() == "yes"
        except (configparser.Error, OSError, UnicodeDecodeError):
            pass
    if not info["font"]:
        try:
            with open(os.path.join(folder, "gtk-3.0", "gtk.css"), encoding="utf-8") as handle:
                match = re.search(r"Empfohlen für dieses Thema:\s*(.+?)\s*$", handle.read(4000), re.M)
            if match:
                info["font"] = match.group(1).strip()
        except (OSError, UnicodeDecodeError):
            pass
    return info


# Farben, mit denen die Vorschau gezeichnet wird
_ADWAITA = {
    False: dict(bg="#F6F5F4", bg2="#EDEDED", base="#FFFFFF", text="#000000", fg="#2E3436", muted="#929595",
                accent="#3584E4", sel_fg="#FFFFFF", bar="#F6F5F4", bar_fg="#2E3436", border="#CDC7C2"),
    True: dict(bg="#353535", bg2="#2D2D2D", base="#2D2D2D", text="#FFFFFF", fg="#EEEEEC", muted="#919190",
               accent="#15539E", sel_fg="#FFFFFF", bar="#353535", bar_fg="#EEEEEC", border="#1B1B1B"),
}


def theme_colours(name, dark=False, dirs=None):
    pal = dict(_ADWAITA[dark])
    folder = find_theme(name, dirs)
    if folder is None:
        return pal
    path = os.path.join(folder, "gtk-3.0", "gtk-dark.css" if dark else "gtk.css")
    if not os.path.isfile(path):
        path = os.path.join(folder, "gtk-3.0", "gtk.css")
    try:
        with open(path, encoding="utf-8") as handle:
            css = handle.read()
    except (OSError, UnicodeDecodeError):
        return pal
    found = dict(re.findall(r"@define-color\s+(\w+)\s+(#[0-9A-Fa-f]{6})", css))
    mapping = {
        "theme_bg_color": "bg", "theme_base_color": "base", "theme_text_color": "text",
        "theme_fg_color": "fg", "theme_selected_bg_color": "accent",
        "theme_selected_fg_color": "sel_fg", "insensitive_bg_color": "bg2",
        "insensitive_fg_color": "muted", "borders": "border",
    }
    for key, target in mapping.items():
        if key in found:
            pal[target] = found[key]
    pal["bar"], pal["bar_fg"] = pal["bg"], pal["fg"]
    match = re.search(r"menubar, \.menubar \{\s*background-color:\s*(#[0-9A-Fa-f]{6});\s*color:\s*(#[0-9A-Fa-f]{6})", css)
    if match:
        pal["bar"], pal["bar_fg"] = match.group(1), match.group(2)
    return pal


# ------------------------------------------------------------------------
# Schriften
# ------------------------------------------------------------------------
_families = {"list": None}


def installed_families():
    if _families["list"] is None:
        try:
            gi_require = __import__("gi")
            gi_require.require_version("PangoCairo", "1.0")
            from gi.repository import PangoCairo

            _families["list"] = {f.get_name().lower() for f in PangoCairo.FontMap.get_default().list_families()}
        except Exception:
            _families["list"] = set()
    return _families["list"]


def split_font(font):
    match = re.match(r"^(.*?)\s+(\d+(?:\.\d+)?)$", font.strip())
    if match:
        return match.group(1), match.group(2)
    return font.strip(), ""


def usable_font(font):
    """Schrift des Themas – oder eine Ersatzschrift, wenn sie fehlt."""
    if not font:
        return font
    family, size = split_font(font)
    families = installed_families()
    if not families or family.lower() in families:
        return font
    mono = any(word in family.lower() for word in _MONO_NAMES)
    for candidate in (ERSATZ_MONO if mono else ERSATZ)[_platform()]:
        if candidate.lower() in families or candidate in ("Sans", "Monospace"):
            if _platform() == "darwin" and size:
                # macOS zeigt Punktgrößen kleiner an
                size = str(round(float(size) * 1.25))
            return ("%s %s" % (candidate, size)).strip()
    return font


def system_font():
    """Schrift für Themen ohne eigene Standardschrift."""
    platform = _platform()
    if platform == "win32":
        return "Segoe UI 9"
    if platform == "linux":
        try:
            source = Gio.SettingsSchemaSource.get_default()
            if source and source.lookup("org.gnome.desktop.interface", True):
                return Gio.Settings.new("org.gnome.desktop.interface").get_string("font-name")
        except Exception:
            pass
        return "Sans 10"
    return _state.get("start_font") or ""


# ------------------------------------------------------------------------
# Hell/Dunkel des Betriebssystems
# ------------------------------------------------------------------------
def system_prefers_dark():
    """True/False – oder None, wenn es nicht festzustellen ist."""
    platform = _platform()
    if platform == "win32":
        try:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            )
            value, _type = winreg.QueryValueEx(key, "AppsUseLightTheme")
            winreg.CloseKey(key)
            return value == 0
        except Exception:
            return None
    if platform == "darwin":
        try:
            out = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True, text=True, timeout=3,
            )
            return out.stdout.strip().lower() == "dark"
        except Exception:
            return None
    # Linux: GNOME (und alles, was die GNOME-Einstellung nutzt)
    try:
        source = Gio.SettingsSchemaSource.get_default()
        schema = source.lookup("org.gnome.desktop.interface", True) if source else None
        if schema is not None and schema.has_key("color-scheme"):
            scheme = Gio.Settings.new("org.gnome.desktop.interface").get_string("color-scheme")
            if scheme in ("prefer-dark", "prefer-light"):
                return scheme == "prefer-dark"
    except Exception:
        pass
    # KDE Plasma
    try:
        path = os.path.join(GLib.get_user_config_dir(), "kdeglobals")
        if os.path.isfile(path):
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            parser.read(path, encoding="utf-8")
            scheme = parser.get("General", "ColorScheme", fallback="")
            if scheme:
                return "dark" in scheme.lower()
    except Exception:
        pass
    return None


def wanted_dark(settings, now=None):
    mode = settings.get("automatik", "aus")
    if mode == "system":
        return system_prefers_dark()
    if mode == "uhrzeit":
        hour = (now or time.localtime()).tm_hour
        light, dark = int(settings.get("hell_ab", 7)), int(settings.get("dunkel_ab", 19))
        if light <= dark:
            return not (light <= hour < dark)
        return dark <= hour < light
    return None


# ------------------------------------------------------------------------
# Hintergrund-Teil
# ------------------------------------------------------------------------
_state = {"armed": False, "theme": None, "settings": None, "start_font": None,
          "start_icons": None, "icon_theme_for": None}


def apply_font(font):
    settings = _state["settings"]
    if settings is None or not font:
        return False
    settings.set_property("gtk-font-name", font)
    _config_set("preferences.font", font)
    return False


def apply_theme(name, dark=None):
    """Thema (und auf Wunsch Hell/Dunkel) einstellen und für Gramps merken."""
    settings = _state["settings"] or Gtk.Settings.get_default()
    if settings is None:
        return
    _state["settings"] = settings
    if dark is not None:
        set_dark(dark)
    if name and settings.get_property("gtk-theme-name") != name:
        settings.set_property("gtk-theme-name", name)
        _config_set("preferences.theme", name)


def set_dark(dark):
    settings = _state["settings"] or Gtk.Settings.get_default()
    if settings is None:
        return
    if bool(settings.get_property("gtk-application-prefer-dark-theme")) != bool(dark):
        settings.set_property("gtk-application-prefer-dark-theme", bool(dark))
    _config_set("preferences.theme-dark-variant", "True" if dark else "False")


_rows = {"timer": None}


def _rows_later(*_args):
    """Thema oder Schrift geändert: Zeilenhöhe der Listen neu messen, wenn Ruhe ist."""
    if _rows["timer"] is not None:
        GLib.source_remove(_rows["timer"])
    _rows["timer"] = GLib.timeout_add(150, _refresh_rows)


def _refresh_rows():
    """Die Listen von Gramps haben feste Zeilenhöhen. GTK misst sie beim Themenwechsel
    zu früh, dann sind die Zeilen abgeschnitten oder zu hoch: hier neu messen lassen."""
    _rows["timer"] = None

    def visit(widget):
        if isinstance(widget, Gtk.TreeView):
            if widget.get_fixed_height_mode():
                for column in widget.get_columns():
                    column.queue_resize()
                widget.set_fixed_height_mode(False)
                widget.emit("style-updated")        # alle Zeilen gelten als nicht gemessen
                widget.set_fixed_height_mode(True)
        elif isinstance(widget, Gtk.Container):
            widget.forall(visit)

    for window in Gtk.Window.list_toplevels():
        visit(window)
    return False


def _theme_changed(settings, _pspec):
    name = settings.get_property("gtk-theme-name")
    if name != _state["icon_theme_for"]:
        _state["icon_theme_for"] = name
        apply_icons(name)
    if not _state["armed"]:
        _state["theme"] = name
        return
    if name == _state["theme"]:
        return
    _state["theme"] = name
    if not load_settings().get("schrift", True):
        return
    font = usable_font(theme_info(name)["font"]) or system_font()
    if font:
        GLib.idle_add(apply_font, font)


# ------------------------------------------------------------------------
# Symbole
# ------------------------------------------------------------------------
# Auf der Auswahl (gewählter Knopf, gewählte Zeile) nimmt GTK die einfarbigen
# Zweitbilder in der Schriftfarbe der Auswahl: bunte Symbole wären auf der
# Akzentfarbe schlecht zu sehen.
_SYMBOL_CSS = b"""
button:checked, button.flat:active, toolbar toolbutton button:active,
treeview.view:selected, iconview:selected, row:selected, menuitem:hover {
    -gtk-icon-style: symbolic;
}
"""
_symbol_css = {"provider": None, "path": False}


def icon_set_for(theme, settings=None, dirs=None):
    """Symbolsatz für ein Thema nach der Einstellung – oder None für die Originalsymbole von Gramps."""
    choice = (settings or load_settings()).get("symbole", "thema")
    if choice == "original":
        return None
    if choice in symbole.SAETZE:
        return choice
    if theme in symbole.SAETZE:
        return theme
    wanted = theme_info(theme, dirs)["icons"]      # steht in selbst erstellten Themen
    if wanted in symbole.SAETZE:
        return wanted
    if theme.startswith("Eigen-") and wanted != "original":
        return symbole.STANDARD                    # vor Version 1.5 angelegt
    return None                                    # fremde Themen und Adwaita: Originalsymbole


def icon_colours(icon_set, theme, dark, dirs=None, pal=None, own=None):
    """Farben des Satzes, lesbar auf dem Hintergrund des Themas."""
    pal = pal or theme_colours(theme, dark, dirs)
    if own is None:
        own = theme.startswith("Eigen-") and theme_info(theme, dirs)["icons"] in (icon_set, None)
    accent = None if own or icon_set == theme else theme_colours(icon_set, dark, dirs)["accent"]
    return symbole.farben_fuer(icon_set, pal, accent, own)


def _original_icons():
    """Symbolthema, das vor der Werkstatt eingestellt war."""
    name = _state["start_icons"]
    if not name:
        settings = _state["settings"] or Gtk.Settings.get_default()
        name = settings.get_property("gtk-icon-theme-name") if settings else None
        if not isinstance(name, str) or not name or name.startswith(symbole.VORSATZ):
            name = "Adwaita"
        _state["start_icons"] = name
    return name


def own_icons(settings=None):
    """Zuordnung des Nutzers {Symbolname: Dateiname}, nur was es auch gibt."""
    table = (settings or load_settings()).get("eigene_symbole")
    if not isinstance(table, dict):
        return {}
    return {name: fname for name, fname in table.items()
            if isinstance(fname, str) and os.path.basename(fname) == fname
            and os.path.isfile(os.path.join(_EIGENE, fname))}


def own_icon_data(settings=None):
    data = {}
    for name, fname in own_icons(settings).items():
        try:
            with open(os.path.join(_EIGENE, fname), "rb") as handle:
                data[name] = handle.read()
        except OSError as err:
            _LOG.warning("Themen-Werkstatt: %s", err)
    return data


def own_pictures():
    """Geladene Bilder (Dateinamen)."""
    try:
        return sorted((f for f in os.listdir(_EIGENE) if f.endswith(".png")), key=str.lower)
    except OSError:
        return []


_ICON_SIZE = 128     # so groß werden eigene Bilder höchstens gespeichert


def import_picture(path):
    """Bild (PNG, SVG, JPG, ICO …) verkleinert in den Ordner eigene_symbole kopieren. Gibt den Dateinamen zurück.
    Es ist eine Kopie: das Original darf danach verschoben oder gelöscht werden."""
    from gi.repository import GdkPixbuf

    _format, width, height = GdkPixbuf.Pixbuf.get_file_info(path)
    if path.lower().endswith((".svg", ".svgz")) or max(width, height) > _ICON_SIZE:
        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, _ICON_SIZE, _ICON_SIZE, True)
    else:
        pixbuf = GdkPixbuf.Pixbuf.new_from_file(path)
    saved = pixbuf.save_to_bufferv("png", [], [])
    data = bytes(saved[1] if isinstance(saved, tuple) else saved)
    os.makedirs(_EIGENE, exist_ok=True)
    stem = re.sub(r"[^\w\-]+", "_", os.path.splitext(os.path.basename(path))[0], flags=re.UNICODE).strip("_") or "bild"
    number = 1
    while True:
        fname = "%s%s.png" % (stem, "" if number == 1 else "-%d" % number)
        target = os.path.join(_EIGENE, fname)
        if not os.path.exists(target):
            with open(target, "wb") as handle:
                handle.write(data)
            return fname
        with open(target, "rb") as handle:
            if handle.read() == data:              # dasselbe Bild ist schon da
                return fname
        number += 1


def assign_picture(names, fname):
    """Symbolen ein geladenes Bild zuordnen; fname=None hebt die Zuordnung auf."""
    data = load_settings()
    table = data.get("eigene_symbole")
    table = dict(table) if isinstance(table, dict) else {}
    for name in names:
        if fname is None:
            table.pop(name, None)
        else:
            table[name] = fname
    data["eigene_symbole"] = table
    save_settings(data)


def remove_picture(fname):
    """Geladenes Bild (die Kopie) entfernen, samt seinen Zuordnungen."""
    assign_picture([n for n, f in own_icons().items() if f == fname], None)
    os.remove(os.path.join(_EIGENE, os.path.basename(fname)))


def icon_labels():
    """Symbole, denen man ein Bild zuordnen kann: (Symbolname, Bezeichnung). Mit "@" beginnende Wörter
    übersetzt Gramps selbst."""
    try:
        from gramps.gen.const import GRAMPS_LOCALE
        translate = GRAMPS_LOCALE.translation.gettext
        assert isinstance(translate("Person"), str)
    except Exception:
        def translate(text):
            return text
    new, edit, remove = "@Add", "@Edit", "@Remove"
    bookmark, zoom, on_map = _("Bookmark"), _("Zoom", "map or chart"), "@Geography"
    table = (
        ("gramps", "@Family Trees"), ("gramps-gramplet", "@Dashboard"), ("gramps-person", "@Person"),
        ("gramps-relation", "@Relationships"), ("gramps-family", "@Family"), ("gramps-pedigree", "@Charts"),
        ("gramps-event", "@Event"), ("gramps-place", "@Place"), ("gramps-geo", "@Geography"), ("gramps-source", "@Source"),
        ("gramps-citation", "@Citation"), ("gramps-repository", "@Repository"), ("gramps-media", "@Media"),
        ("gramps-notes", "@Note"), ("gramps-tag", "@Tag"), ("gramps-tag-new", "@New Tag"), ("gramps-address", "@Address"),
        ("gramps-attribute", "@Attribute"), ("gramps-date", "@Date"), ("gramps-date-edit", "@Date", edit),
        ("gramps-parents", "@Parents"), ("gramps-parents-add", "@Parents", new), ("gramps-parents-open", "@Parents", "@Select"),
        ("gramps-spouse", "@Spouse"), ("gramps-fanchart", "@Fan Chart"), ("gramps-fanchartdesc", "@Descendant Fan Chart"),
        ("gramps-fanchart2way", "@2-Way Fan"), ("gramps-view", "@View"), ("gramps-tree-list", _("List")),
        ("gramps-tree-group", _("List, grouped")), ("gramps-tree-select", "@Select"), ("gramps-reports", "@Reports"),
        ("gramps-tools", "@Tools"), ("gramps-addon", "@Addon Manager"), ("gramps-config", "@Configuration"),
        ("gramps-preferences", "@Preferences"), ("gramps-merge", _("Merge", "icon")), ("gramps-lock", "@Private"),
        ("gramps-unlock", _("Not private")), ("gramps-viewmedia", "@Media", "@View"), ("gramps-font", _("Font")),
        ("gramps-font-color", "@Font Color"), ("gramps-font-bgcolor", "@Background Color"),
        ("gramps-zoom-in", zoom, "+"), ("gramps-zoom-out", zoom, "−"), ("gramps-zoom-best-fit", zoom, _("Show all", "zoom")),
        ("gramps-zoom-fit-width", zoom, _("Full width")), ("gramps-bookmark", bookmark),
        ("gramps-bookmark-new", bookmark, new), ("gramps-bookmark-edit", bookmark, edit),
        ("gramps-bookmark-delete", bookmark, remove),
        ("gramps-geo-mainmap", on_map, _("Map pin")), ("gramps-geo-altmap", on_map, _("Map pin"), "2"),
        ("gramps-geo-birth", on_map, "@Birth"), ("gramps-geo-death", on_map, "@Death"),
        ("gramps-geo-marriage", on_map, "@Marriage"), ("geo-show-person", on_map, "@Person"),
        ("geo-show-family", on_map, "@Family"), ("geo-show-family-down", on_map, "@Family", "↓"),
        ("geo-show-family-up", on_map, "@Family", "↑"), ("geo-show-event", on_map, "@Events"),
        ("geo-show-place", on_map, "@Places"), ("geo-place-add", "@Place", new), ("geo-place-link", "@Place", "@Link"),
        ("list-add", new), ("gtk-edit", edit), ("list-remove", remove), ("gtk-index", "@Select", _("List")),
        ("gtk-ok", "@OK"), ("window-close", "@Close"), ("edit-clear", "@Clear"), ("edit-undo", "@Undo"), ("edit-redo", "@Redo"),
        ("edit-copy", _("Copy")), ("edit-paste", _("Paste")), ("edit-find", _("Search", "icon")),
        ("go-home", "@Home"), ("go-previous", _("Back")), ("go-next", "@Forward"), ("go-up", _("Up")),
        ("go-down", _("Down")), ("go-jump", "@Link", "→"), ("document-new", _("New")), ("document-open", _("Open")),
        ("document-save", _("Save")), ("document-print", _("Print")), ("folder", "@Folder"),
        ("system-run", "@Run"), ("stock_link", "@Link"), ("dialog-information", _("Information")), ("dialog-question", _("Question")),
        ("dialog-warning", "@Warning"), ("dialog-error", "@Error"), ("dialog-password", "@Private", _("Key", "icon")),
    )
    return [(name, " – ".join(translate(p[1:]) if p.startswith("@") else p for p in parts)) for name, *parts in table]


def apply_icons(theme=None):
    """Symbole passend zum Thema und zur Einstellung umstellen (sofort, ohne Neustart)."""
    settings = _state["settings"] or Gtk.Settings.get_default()
    if settings is None:
        return False
    original = _original_icons()
    theme = theme or settings.get_property("gtk-theme-name") or "Adwaita"
    name, selection = None, False
    try:
        icon_set = icon_set_for(theme)
        own_data = own_icon_data()
        if icon_set or own_data:
            dark = bool(settings.get_property("gtk-application-prefer-dark-theme"))
            inherit = [original] + [n for n in ("Adwaita", "hicolor") if n != original]
            own = None if load_settings().get("symbole", "thema") == "thema" else False
            colours = icon_colours(icon_set, theme, dark, own=own) if icon_set else None
            name = symbole.anlegen(_SYMBOLE, icon_set, colours, inherit, own_data)
            selection = icon_set is not None
            if not _symbol_css["path"]:
                Gtk.IconTheme.get_default().append_search_path(_SYMBOLE)
                _symbol_css["path"] = True
    except Exception as err:                       # z. B. Ordner nicht beschreibbar: dann bleiben die Originale
        _LOG.warning("Themen-Werkstatt: Symbole nicht umgestellt (%s)", err)
        name = None
    if settings.get_property("gtk-icon-theme-name") != (name or original):
        settings.set_property("gtk-icon-theme-name", name or original)
    _selection_css(name is not None and selection)
    _refresh_clipboard_icons()
    if name:
        symbole.aufraeumen(_SYMBOLE, name)
    return False


def _selection_css(on):
    screen = Gdk.Screen.get_default()
    if screen is None:
        return
    if on and _symbol_css["provider"] is None:
        provider = Gtk.CssProvider()
        provider.load_from_data(_SYMBOL_CSS)
        Gtk.StyleContext.add_provider_for_screen(screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        _symbol_css["provider"] = provider
    elif not on and _symbol_css["provider"] is not None:
        Gtk.StyleContext.remove_provider_for_screen(screen, _symbol_css["provider"])
        _symbol_css["provider"] = None


def _refresh_clipboard_icons():
    """Die Zwischenablage von Gramps lädt ihre Symbole nur einmal beim Start: hier nachladen."""
    module = sys.modules.get("gramps.gui.clipboard")
    icons = getattr(module, "ICONS", None)
    if not isinstance(icons, dict):
        return
    try:
        icon_theme = Gtk.IconTheme.get_default()
        old = {id(icons[key]): (icons, key, name) for key, name in module.OBJ2ICON.items()}
        fresh = {number: icon_theme.load_icon(name, 16, 0) for number, (_i, _k, name) in old.items()}
        link = getattr(module, "LINK_PIC", None)
        fresh[id(link)] = icon_theme.load_icon("stock_link", 16, 0)
        for cls in list(vars(module).values()):    # die Klassen merken sich ihr Symbol selbst
            if isinstance(cls, type) and id(cls.__dict__.get("ICON")) in fresh:
                cls.ICON = fresh[id(cls.__dict__["ICON"])]
        for number, (table, key, _name) in old.items():
            table[key] = fresh[number]
        module.LINK_PIC = fresh[id(link)]
    except Exception as err:
        _LOG.debug("Themen-Werkstatt: Zwischenablage (%s)", err)


def _dark_changed(_settings, _pspec):
    apply_icons()


def _auto_check():
    dark = wanted_dark(load_settings())
    if dark is not None:
        set_dark(dark)
    return True


def _arm():
    settings = _state["settings"]
    _state["theme"] = settings.get_property("gtk-theme-name") if settings else None
    _state["armed"] = True
    _auto_check()
    return False


def load_on_reg(dbstate, uistate, plugin):
    """Wird von Gramps beim Registrieren der Plugins aufgerufen."""
    if uistate is None:
        return []
    settings = Gtk.Settings.get_default()
    if settings is None:
        return []
    _state["settings"] = settings
    _state["theme"] = settings.get_property("gtk-theme-name")
    _state["start_font"] = settings.get_property("gtk-font-name")
    settings.connect("notify::gtk-theme-name", _theme_changed)
    settings.connect("notify::gtk-theme-name", _rows_later)
    settings.connect("notify::gtk-font-name", _rows_later)
    settings.connect("notify::gtk-application-prefer-dark-theme", _rows_later)
    settings.connect("notify::gtk-application-prefer-dark-theme", _dark_changed)
    _state["icon_theme_for"] = _state["theme"]
    apply_icons(_state["theme"])
    GLib.timeout_add_seconds(STARTPAUSE, _arm)
    GLib.timeout_add_seconds(60, _auto_check)
    return []


# ------------------------------------------------------------------------
# Farben rechnen
# ------------------------------------------------------------------------
def hex_rgb(colour):
    colour = colour.lstrip("#")
    if len(colour) == 12:  # Gramps-Format #rrrrggggbbbb
        return tuple(int(colour[i:i + 4], 16) / 65535.0 for i in (0, 4, 8))
    return tuple(int(colour[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def rgb_hex(rgb):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(c * 255))) for c in rgb)


def mix(a, b, t):
    ra, rb = hex_rgb(a), hex_rgb(b)
    return rgb_hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))


def luminance(colour):
    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in hex_rgb(colour))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def on_colour(colour):
    return "#111111" if luminance(colour) > 0.42 else "#FFFFFF"


def light_palette(bg, base, text, accent, bar):
    return dict(
        bg=bg, bg2=mix(bg, text, 0.05), base=base, fg=mix(text, bg, 0.08), text=text,
        muted=mix(text, bg, 0.45), accent=accent, sel_fg=on_colour(accent),
        border=mix(bg, text, 0.2), bar=bar, bar_fg=on_colour(bar) if luminance(bar) < 0.42 else text,
        hover=mix(base, accent, 0.12), tip=text, tip_fg=base,
    )


def dark_colours(bg, base, text, accent, bar):
    """Dunkle Grundfarben aus den hellen ableiten (gleicher Farbton)."""
    hue = colorsys.rgb_to_hls(*hex_rgb(bg))
    dark_bg = rgb_hex(colorsys.hls_to_rgb(hue[0], 0.27, min(hue[2], 0.25)))
    h, l, s = colorsys.rgb_to_hls(*hex_rgb(accent))
    return dict(
        bg=dark_bg, base=mix(dark_bg, "#000000", 0.3),    # Listen und Felder dunkler als der Hintergrund: mehr Kontrast
        text="#F0F0F0", accent=rgb_hex(colorsys.hls_to_rgb(h, max(l, 0.55), s)), bar=mix(dark_bg, "#000000", 0.15),
    )


def dark_palette(bg, base, text, accent, bar):
    """Alle Farben der dunklen Variante aus ihren Grundfarben."""
    return dict(
        bg=bg, bg2=mix(bg, "#000000", 0.15), base=base, fg=mix(text, bg, 0.08),
        text=text, muted=mix(text, bg, 0.4), accent=accent,
        sel_fg=on_colour(accent), border=mix(bg, text, 0.15), bar=bar,
        bar_fg=mix(text, bg, 0.08) if luminance(bar) < 0.42 else on_colour(bar), hover=mix(base, accent, 0.18),
        tip=text, tip_fg=bg,
    )


def write_theme(name, comment, font, radius, row, light, dark, folder=None, icons=None, own_dark=False):
    """Legt ein Thema (hell + dunkel) an und gibt den Ordner zurück.
    own_dark: die dunklen Farben sind selbst gewählt, nicht berechnet."""
    folder = folder or os.path.join(user_theme_dir(), name)
    os.makedirs(os.path.join(folder, "gtk-3.0"), exist_ok=True)
    family, size = split_font(font or "Sans 10")
    for fname, variant, pal, label in (
        ("gtk.css", "", light, _("light variant")),
        ("gtk-dark.css", "-dark", dark, _("dark variant")),
    ):
        values = dict(pal)
        values.update(name=name, desc="%s (%s)" % (comment, label), font=family, size=size,
                      radius=int(radius), row=int(row), weight="normal")
        with open(os.path.join(folder, "gtk-3.0", fname), "w", encoding="utf-8") as handle:
            handle.write(TEMPLATE.format(variant=variant, **values))
    with open(os.path.join(folder, "index.theme"), "w", encoding="utf-8") as handle:
        handle.write(
            "[Desktop Entry]\nType=X-GNOME-Metatheme\nName=%s\nComment=%s\nEncoding=UTF-8\n\n"
            "[X-GNOME-Metatheme]\nGtkTheme=%s\n\n[X-Gramps]\nFont=%s\nIcons=%s\nOwnDark=%s\n"
            % (name, comment, name, ("%s %s" % (family, size)).strip(), icons or symbole.STANDARD,
               "yes" if own_dark else "no")
        )
    return folder


# ------------------------------------------------------------------------
# Etikettfarben
# ------------------------------------------------------------------------
def adapt_tag_colour(colour, dark):
    """Farbton behalten, Helligkeit an helles/dunkles Thema anpassen.

    Gramps färbt mit der Etikettfarbe die SCHRIFT der Listenzeilen:
    im dunklen Thema braucht es also helle, im hellen dunkle Farben.
    """
    h, l, s = colorsys.rgb_to_hls(*hex_rgb(colour))
    if dark:
        l, s = 0.74, min(s, 0.70)
    else:
        l, s = 0.33, min(max(s, 0.45), 0.80)
    rgb = colorsys.hls_to_rgb(h, l, s)
    if len(colour.lstrip("#")) == 12:
        return "#%04x%04x%04x" % tuple(round(c * 65535) for c in rgb)
    return rgb_hex(rgb).lower()


def _tag_backup_file(db):
    try:
        name = db.get_dbname() or "Stammbaum"
    except Exception:
        name = "Stammbaum"
    safe = re.sub(r"[^\w\-]+", "_", name, flags=re.UNICODE)
    return os.path.join(_HERE, "etikettfarben_%s.json" % safe)


def adapt_tags(db, dark):
    """Alle Etikettfarben anpassen. Vorher werden die Originale gesichert."""
    from gramps.gen.db import DbTxn

    backup = _tag_backup_file(db)
    if not os.path.isfile(backup):
        original = {tag.get_handle(): tag.get_color() for tag in db.iter_tags()}
        with open(backup, "w", encoding="utf-8") as handle:
            json.dump(original, handle, indent=1)
    count = 0
    with DbTxn(_("Adapt tag colours to theme"), db) as trans:
        for tag in list(db.iter_tags()):
            colour = tag.get_color()
            if not colour:
                continue
            if not dark and colour.lower() in ("#000000000000", "#000000"):
                continue  # Schwarz ist im hellen Thema gut lesbar
            tag.set_color(adapt_tag_colour(colour, dark))
            db.commit_tag(tag, trans)
            count += 1
    return count


def restore_tags(db):
    from gramps.gen.db import DbTxn

    backup = _tag_backup_file(db)
    if not os.path.isfile(backup):
        return 0
    with open(backup, encoding="utf-8") as handle:
        original = json.load(handle)
    count = 0
    with DbTxn(_("Restore tag colours"), db) as trans:
        for handle, colour in original.items():
            tag = db.get_tag_from_handle(handle)
            if tag is not None:
                tag.set_color(colour)
                db.commit_tag(tag, trans)
                count += 1
    os.remove(backup)
    return count


# ------------------------------------------------------------------------
# Vorschau zeichnen
# ------------------------------------------------------------------------
def _rgb(cr, colour):
    cr.set_source_rgb(*hex_rgb(colour))


def _round_rect(cr, x, y, w, h, r):
    r = min(r, h / 2, w / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -1.5708, 0)
    cr.arc(x + w - r, y + h - r, r, 0, 1.5708)
    cr.arc(x + r, y + h - r, r, 1.5708, 3.1416)
    cr.arc(x + r, y + r, r, 3.1416, 4.7124)
    cr.close_path()


_SAMPLE = (("Becker, Anna Maria", "12.03.1782"), ("Hofmann, Johann Georg", "04.11.1779"),
           ("Keller, Elisabeth", "28.01.1801"), ("Lang, Peter", "15.07.1798"), ("Schuster, Margaretha", "09.05.1805"),
           ("Vogt, Andreas", "22.12.1776"))


def _text(cr, x, y, text, colour, size, width=None):
    """Text ab (x, y); mit 'width' wird abgeschnitten, was nicht in die Spalte passt."""
    cr.save()
    if width:
        cr.rectangle(x, y - size * 1.2, width, size * 1.6)
        cr.clip()
    _rgb(cr, colour)
    cr.set_font_size(size)
    cr.move_to(x, y)
    cr.show_text(text)
    cr.restore()


_svg_cache = {}


def icon_pixbuf(name, icon_set, colours, size, single=None):
    """Ein Symbol des Satzes als Bild; single: einfarbig in dieser Farbe. None, wenn GTK kein SVG lesen kann."""
    style = symbole.stil_von(icon_set)
    svg = symbole.zeichne_einfarbig(name, style, single) if single else symbole.zeichne(name, style, colours)
    key = (svg, size)
    if key not in _svg_cache:
        if len(_svg_cache) > 1500:
            _svg_cache.clear()
        try:
            from gi.repository import GdkPixbuf

            loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
            loader.set_size(size, size)
            loader.write(svg.encode("utf-8"))
            loader.close()
            _svg_cache[key] = loader.get_pixbuf()
        except Exception as err:
            _LOG.debug("Themen-Werkstatt: Symbol %s (%s)", name, err)
            _svg_cache[key] = None
    return _svg_cache[key]


def _draw_icon(cr, pixbuf, x, y, size):
    """Bild in doppelter Größe geladen, damit es auch auf feinen Bildschirmen scharf ist."""
    cr.save()
    cr.translate(x, y)
    cr.scale(size / pixbuf.get_width(), size / pixbuf.get_height())
    Gdk.cairo_set_source_pixbuf(cr, pixbuf, 0, 0)
    cr.paint()
    cr.restore()


_PREVIEW_TOOLS = ("gramps-person", "gramps-family", "gramps-pedigree", "list-add", "gtk-edit", "list-remove")
_PREVIEW_NAV = ("gramps-person", "gramps-relation", "gramps-family", "gramps-pedigree", "gramps-event")


def draw_preview(cr, w, h, pal, radius=6, font=None, icons=None):
    """Kleines Gramps-Fenster mit Menüleiste, Werkzeugleiste, Navigator, Personenliste und Reitern.
    Für Themen ohne Vorschaubild (z. B. ein eigenes Thema). icons: (Symbolsatz, Farben) oder None."""
    import cairo

    family = (split_font(font)[0] if font else "") or "Segoe UI"
    cr.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    small = max(5.0, min(h * 0.05, w * 0.03))
    cr.set_font_size(small)                         # auch für die Breitenmessung mit text_extents
    _rgb(cr, pal["bg"])
    cr.rectangle(0, 0, w, h)
    cr.fill()
    # Menüleiste
    bar_h = h * 0.085
    _rgb(cr, pal["bar"])
    cr.rectangle(0, 0, w, bar_h)
    cr.fill()
    x = 7
    for word in (_("Family Trees", "menu"), _("Edit"), _("View", "menu"), _("Help", "menu")):
        _text(cr, x, bar_h * 0.7, word, pal["bar_fg"], small)
        x += cr.text_extents(word)[4] + 10
    # Werkzeugleiste: Knöpfe, der erste ist gewählt
    tool_y, tool_h = bar_h, h * 0.13
    _rgb(cr, pal["bg2"])
    cr.rectangle(0, tool_y, w, tool_h)
    cr.fill()
    size = tool_h * 0.72
    for i in range(6):
        bx = 7 + i * (size + 5) + (8 if i > 2 else 0)
        by = tool_y + (tool_h - size) / 2
        if i == 0:
            _round_rect(cr, bx, by, size, size, radius * 0.6)
            _rgb(cr, pal["accent"])
            cr.fill()
        picture = icon_pixbuf(_PREVIEW_TOOLS[i], *icons, size=48, single=pal["sel_fg"] if i == 0 else None) if icons else None
        if picture is not None:
            _draw_icon(cr, picture, bx + size * 0.1, by + size * 0.1, size * 0.8)
            continue
        _rgb(cr, pal["sel_fg"] if i == 0 else pal["fg"])
        cx, cy = bx + size / 2, by + size / 2
        if i < 3:                                   # Person, Familie, Diagramm
            cr.arc(cx, cy - size * 0.14, size * 0.13, 0, 6.2832)
            cr.fill()
            cr.arc(cx, cy + size * 0.3, size * 0.25, 3.1416, 6.2832)
            cr.fill()
        else:                                       # Plus, Stift, Minus
            cr.set_line_width(max(1.0, size * 0.1))
            if i == 4:
                cr.move_to(cx - size * 0.22, cy + size * 0.22)
                cr.line_to(cx + size * 0.22, cy - size * 0.22)
            else:
                cr.move_to(cx - size * 0.25, cy)
                cr.line_to(cx + size * 0.25, cy)
            if i == 3:
                cr.move_to(cx, cy - size * 0.25)
                cr.line_to(cx, cy + size * 0.25)
            cr.stroke()
    # Navigator links
    top = tool_y + tool_h
    side_w = w * 0.27
    _rgb(cr, pal["bg2"])
    cr.rectangle(0, top, side_w, h - top)
    cr.fill()
    row_n = (h - top) / 6.0
    for i, word in enumerate((_("People"), _("Relationships"), _("Families"), _("Charts"), _("Events"))):
        y = top + 3 + i * row_n
        if i == 0:
            _round_rect(cr, 3, y, side_w - 6, row_n - 2, radius * 0.6)
            _rgb(cr, pal["accent"])
            cr.fill()
        colour = pal["sel_fg"] if i == 0 else pal["fg"]
        picture = icon_pixbuf(_PREVIEW_NAV[i], *icons, size=32, single=colour if i == 0 else None) if icons else None
        left = 17
        if picture is not None:
            icon_size = min(row_n * 0.7, small * 1.5)
            _draw_icon(cr, picture, 6, y + (row_n - 2 - icon_size) / 2, icon_size)
            left = 9 + icon_size
        else:
            _rgb(cr, colour)
            cr.arc(10, y + row_n / 2 - 1, small * 0.32, 0, 6.2832)
            cr.fill()
        _text(cr, left, y + row_n / 2 + small * 0.35, word, colour, small, side_w - left - 4)
    # Personenliste
    lx, lw = side_w + 5, w - side_w - 10
    list_top, list_h = top + 5, (h - top) * 0.68
    _rgb(cr, pal["base"])
    cr.rectangle(lx, list_top, lw, list_h)
    cr.fill()
    row_h = list_h / 7.0
    _rgb(cr, pal["bg2"])
    cr.rectangle(lx, list_top, lw, row_h)
    cr.fill()
    _text(cr, lx + 5, list_top + row_h * 0.68, _("Name"), pal["muted"], small, lw * 0.57 - 5)
    _text(cr, lx + lw * 0.62, list_top + row_h * 0.68, _("Birth date"), pal["muted"], small)
    for i, (name, date) in enumerate(_SAMPLE):
        y = list_top + (i + 1) * row_h
        colour = pal["text"]
        if i == 2:
            _rgb(cr, pal["accent"])
            cr.rectangle(lx, y, lw, row_h)
            cr.fill()
            colour = pal["sel_fg"]
        _text(cr, lx + 5, y + row_h * 0.68, name, colour, small, lw * 0.57 - 5)
        _text(cr, lx + lw * 0.62, y + row_h * 0.68, date, colour, small)
    _rgb(cr, pal["border"])
    cr.set_line_width(1)
    _round_rect(cr, lx + 0.5, list_top + 0.5, lw - 1, list_h - 1, radius * 0.5)
    cr.stroke()
    # Reiter und ein Eingabefeld
    tab_y = list_top + list_h + 4
    tab_h = (h - tab_y) * 0.45
    x = lx + 4
    for i, word in enumerate((_("Events"), _("Notes"))):
        _text(cr, x, tab_y + tab_h * 0.75, word, pal["fg"] if i == 0 else pal["muted"], small)
        width = cr.text_extents(word)[4]
        if i == 0:
            _rgb(cr, pal["accent"])
            cr.rectangle(x - 2, tab_y + tab_h, width + 4, 2)
            cr.fill()
        x += width + 14
    field_y = tab_y + tab_h + 4
    field_h = h - field_y - 4
    if field_h > 6:
        _round_rect(cr, lx + 4, field_y, lw * 0.5, field_h, radius * 0.5)
        _rgb(cr, pal["base"])
        cr.fill_preserve()
        _rgb(cr, pal["border"])
        cr.stroke()
        _text(cr, lx + 9, field_y + field_h * 0.7, _("Baptism") + " 1801", pal["text"], small)


# ------------------------------------------------------------------------
# Werkzeug-Fenster
# ------------------------------------------------------------------------
from gramps.gui.plug import tool  # noqa: E402
from gramps.gui.managedwindow import ManagedWindow  # noqa: E402


_pictures = {}


def preview_picture(name, dark=False, dirs=None):
    """Mitgeliefertes Vorschaubild eines Themas (mit echten Bedienelementen gezeichnet), sonst None.
    Es liegt im Themenordner (vorschau.png, vorschau-dunkel.png), für Adwaita im Ordner vorschau des Plugins."""
    files = ("vorschau-dunkel.png", "vorschau.png") if dark else ("vorschau.png",)
    folder = find_theme(name, dirs)
    places = [os.path.join(folder, f) for f in files] if folder else []
    places += [os.path.join(_HERE, "vorschau", name + ("-dunkel.png" if f.endswith("dunkel.png") else ".png"))
               for f in files]
    return next((path for path in places if os.path.isfile(path)), None)


def _load_picture(path):
    if path not in _pictures:
        try:
            from gi.repository import GdkPixbuf
            _pictures[path] = GdkPixbuf.Pixbuf.new_from_file(path)
        except Exception:                           # Bild fehlt oder ist beschädigt: dann gezeichnet
            _pictures[path] = None
    return _pictures[path]


class _Preview(Gtk.DrawingArea):
    def __init__(self, pal, radius=6, width=220, height=140, picture=None, font=None, icons=None):
        Gtk.DrawingArea.__init__(self)
        self.pal, self.radius, self.picture, self.font, self.icons = pal, radius, picture, font, icons
        self.set_size_request(width, height)
        self.connect("draw", self._draw)

    def set_palette(self, pal, radius=None, picture=None, font=None, icons=None):
        self.pal, self.picture, self.icons = pal, picture, icons
        if radius is not None:
            self.radius = radius
        if font is not None:
            self.font = font
        self.queue_draw()

    def _draw(self, widget, cr):
        width, height = widget.get_allocated_width(), widget.get_allocated_height()
        pixbuf = _load_picture(self.picture) if self.picture else None
        if pixbuf is None:
            draw_preview(cr, width, height, self.pal, self.radius, self.font, self.icons)
            return False
        import cairo

        scale = min(width / pixbuf.get_width(), height / pixbuf.get_height())
        cr.save()
        cr.translate((width - pixbuf.get_width() * scale) / 2, (height - pixbuf.get_height() * scale) / 2)
        cr.scale(scale, scale)
        Gdk.cairo_set_source_pixbuf(cr, pixbuf, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_BEST)
        cr.paint()
        cr.restore()
        return False


_CARD_ICONS = ("gramps-person", "gramps-family", "gramps-event", "gramps-place", "gramps-source", "gramps-media",
               "gramps-pedigree", "gramps-notes", "list-add", "gtk-edit")


class _IconCard(Gtk.DrawingArea):
    """Kostprobe eines Symbolsatzes auf dem Hintergrund des eingestellten Themas."""

    def __init__(self, pal, icon_set, colours, width=220, height=92):
        Gtk.DrawingArea.__init__(self)
        self.pal, self.icon_set, self.colours = pal, icon_set, colours
        self.original = None
        if not icon_set:                           # Originalsymbole, auch wenn gerade andere eingestellt sind
            self.original = Gtk.IconTheme.new()
            self.original.set_search_path(Gtk.IconTheme.get_default().get_search_path())
            self.original.set_custom_theme(_original_icons())
        self.set_size_request(width, height)
        self.connect("draw", self._draw)

    def _picture(self, name):
        if self.icon_set:
            return icon_pixbuf(name, self.icon_set, self.colours, 48)
        try:
            return self.original.load_icon(name, 24, Gtk.IconLookupFlags.FORCE_SIZE)
        except Exception:
            return None

    def _draw(self, widget, cr):
        width, height = widget.get_allocated_width(), widget.get_allocated_height()
        _rgb(cr, self.pal["bg"])
        cr.rectangle(0, 0, width, height)
        cr.fill()
        for i, name in enumerate(_CARD_ICONS):
            picture = self._picture(name)
            if picture is not None:
                _draw_icon(cr, picture, width / 5 * (i % 5 + 0.5) - 12, height / 2 * (i // 5 + 0.5) - 12, 24)
        return False


def _margins(widget, size=10):
    for side in ("start", "end", "top", "bottom"):
        getattr(widget, "set_margin_" + side)(size)
    return widget


class WerkstattTool(tool.Tool, ManagedWindow):
    def __init__(self, dbstate, user, options_class, name, callback=None):
        uistate = user.uistate
        tool.Tool.__init__(self, dbstate, options_class, name)
        ManagedWindow.__init__(self, uistate, [], self.__class__)
        self.dbstate, self.uistate = dbstate, uistate
        if _state["settings"] is None:
            _state["settings"] = Gtk.Settings.get_default()
        self.gsettings = _state["settings"]

        window = Gtk.Window()
        window.set_default_size(980, 680)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.notebook = Gtk.Notebook()
        self.notebook.append_page(self._page_themes(), Gtk.Label(label=_("Themes")))
        self.notebook.append_page(self._page_own(), Gtk.Label(label=_("Own theme")))
        self.notebook.append_page(self._page_icons(), Gtk.Label(label=_("Icons")))
        self.notebook.append_page(self._page_own_icons(), Gtk.Label(label=_("Own icons")))
        self.notebook.append_page(self._page_auto(), Gtk.Label(label=_("Automatic")))
        self.notebook.append_page(self._page_tags(), Gtk.Label(label=_("Tag colours")))
        box.pack_start(self.notebook, True, True, 0)
        bottom = _margins(Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8), 8)
        self.status = Gtk.Label(xalign=0)
        bottom.pack_start(self.status, True, True, 0)
        close = Gtk.Button(label=_("Close"))
        close.connect("clicked", lambda _b: self.close())
        bottom.pack_end(close, False, False, 0)
        bottom.pack_end(info_knopf(window, "themenwerkstatt_tool"), False, False, 0)
        box.pack_start(bottom, False, False, 0)
        window.add(box)
        self.set_window(window, None, _("Theme workshop"))
        self.show()

    def build_menu_names(self, obj):
        return (_("Theme workshop"), None)

    def _is_dark(self):
        return bool(self.gsettings.get_property("gtk-application-prefer-dark-theme"))

    # ---------------- Themen ----------------
    def _page_themes(self):
        page = _margins(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8))
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.dark_switch = Gtk.Switch()
        self.dark_switch.set_active(self._is_dark())
        self.dark_switch.connect("notify::active", self._dark_toggled)
        row.pack_start(Gtk.Label(label=_("Dark variant")), False, False, 0)
        row.pack_start(self.dark_switch, False, False, 0)
        self.undo_button = Gtk.Button(label=_("Back to previous theme"))
        self.undo_button.set_sensitive(False)
        self.undo_button.connect("clicked", self._undo)
        row.pack_end(self.undo_button, False, False, 0)
        page.pack_start(row, False, False, 0)
        hint = Gtk.Label(xalign=0, label=_("Clicking a card applies the theme immediately.")
                         + "  " + _("Right-click: Preferences › Theme and more"))
        page.pack_start(hint, False, False, 0)
        self.flow = Gtk.FlowBox()
        self.flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.flow.set_max_children_per_line(6)
        self.flow.set_row_spacing(10)
        self.flow.set_column_spacing(10)
        scroll = Gtk.ScrolledWindow()
        scroll.add(self.flow)
        page.pack_start(scroll, True, True, 0)
        self._previous = None
        self._fill_gallery()
        return page

    def _fill_gallery(self):
        for child in self.flow.get_children():
            self.flow.remove(child)
        self.previews = []
        dark = self._is_dark()
        current = self.gsettings.get_property("gtk-theme-name")
        for name in list_themes():
            info = theme_info(name)
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            preview = _Preview(theme_colours(name, dark), picture=preview_picture(name, dark), font=info["font"],
                               icons=self._preview_icons(name, dark))
            self.previews.append((name, preview))
            button = Gtk.Button()
            button.add(preview)
            button.set_tooltip_text(theme_comment(name, info))
            button.connect("clicked", self._choose_theme, name)
            button.connect("button-press-event", self._card_press, name)
            card.pack_start(button, False, False, 0)
            title = name.replace("Modern-", "")
            if name == current:
                title = "✔ " + title
            label = Gtk.Label(label=title)
            card.pack_start(label, False, False, 0)
            font = usable_font(info["font"]) if info["font"] else _("System font")
            small = Gtk.Label(label=font)
            small.get_style_context().add_class("dim-label")
            card.pack_start(small, False, False, 0)
            self.flow.add(card)
        self.flow.show_all()

    @staticmethod
    def _preview_icons(name, dark):
        """Symbole für die gezeichnete Vorschau: die, die zum Thema gehören."""
        icon_set = icon_set_for(name, {"symbole": "thema"})
        return (icon_set, icon_colours(icon_set, name, dark)) if icon_set else None

    def _choose_theme(self, _button, name):
        self._previous = (self.gsettings.get_property("gtk-theme-name"), self.gsettings.get_property("gtk-font-name"))
        self.undo_button.set_sensitive(True)
        apply_theme(name)
        if not _state["armed"]:
            # Werkzeug sofort nach dem Start geöffnet: Schrift selbst setzen
            _state["armed"] = True
            _theme_changed(self.gsettings, None)
        self.status.set_text(_("Theme: %s") % name)
        GLib.timeout_add(300, self._refresh_marks)

    # ---------------- Rechtsklick auf eine Karte ----------------
    def _card_press(self, _widget, event, name):
        if event.type != Gdk.EventType.BUTTON_PRESS or event.button != 3:
            return False
        menu = Gtk.Menu()
        for text, action in (
            (_("Open Preferences › Theme (theme is applied)"), self._open_preferences),
            (_("Apply theme"), lambda n: self._choose_theme(None, n)),
            (_("Use as starting point for your own theme"), self._use_as_start),
            (_("Open theme folder"), self._open_theme_folder),
        ):
            item = Gtk.MenuItem(label=text)
            item.connect("activate", lambda _i, a=action: a(name))
            menu.append(item)
        if find_theme(name) is None:  # eingebautes Thema (Adwaita): kein Ordner
            menu.get_children()[-1].set_sensitive(False)
        menu.show_all()
        menu.attach_to_widget(self.flow, None)
        menu.popup_at_pointer(event)
        return True

    def _open_preferences(self, name):
        """Thema einstellen und Bearbeiten › Einstellungen beim Reiter
        "Thema" (Addon Themes) öffnen."""
        if name and name != self.gsettings.get_property("gtk-theme-name"):
            self._choose_theme(None, name)
        try:
            from gramps.gen.errors import WindowActiveError
            from gramps.gui.configure import GrampsPreferences
        except ImportError:
            return
        prefs = None
        try:
            prefs = GrampsPreferences(self.uistate, self.dbstate)
        except WindowActiveError:
            # schon offen: vorhandenes Fenster nach vorn holen
            try:
                prefs = self.uistate.gwm.get_item_from_id(GrampsPreferences)
            except Exception:
                prefs = None
        except Exception as err:
            self.status.set_text(str(err))
            return
        if prefs is None:
            return
        if not hasattr(GrampsPreferences, "def_theme"):
            self.status.set_text(_("The “Themes” addon is not installed – Preferences has no “Theme” tab."))
        GLib.idle_add(self._select_theme_page, prefs)

    @staticmethod
    def _select_theme_page(prefs):
        panel = getattr(prefs, "panel", None)
        if panel is None:
            return False
        names = ("theme", "thema", "thème", "tema", "motyw", "motiv", "teema", "þema")
        target = panel.get_n_pages() - 1   # das Addon hängt seinen Reiter hinten an
        for index in range(panel.get_n_pages()):
            label = panel.get_tab_label(panel.get_nth_page(index))
            text = (label.get_text() if hasattr(label, "get_text") else "").strip().lower()
            if text in names:
                target = index
                break
        panel.set_current_page(target)
        try:
            prefs.window.present()
        except Exception:
            pass
        return False

    def _use_as_start(self, name):
        self.own_start.set_active_id(name)
        self.notebook.set_current_page(1)

    def _open_theme_folder(self, name):
        folder = find_theme(name)
        if not folder:
            return
        try:
            from gramps.gui.utils import open_file_with_default_application

            open_file_with_default_application(folder, self.uistate)
        except Exception as err:
            self.status.set_text(str(err))

    def _refresh_marks(self):
        self._fill_gallery()
        self._fill_icon_cards()
        self._fill_symbol_list()
        return False

    def _undo(self, _button):
        if not self._previous:
            return
        name, font = self._previous
        apply_theme(name)
        GLib.timeout_add(200, apply_font, font)
        self.undo_button.set_sensitive(False)
        self.status.set_text(_("Theme: %s") % name)
        GLib.timeout_add(300, self._refresh_marks)

    def _dark_toggled(self, switch, _pspec):
        set_dark(switch.get_active())
        dark = switch.get_active()
        for name, preview in self.previews:
            preview.set_palette(theme_colours(name, dark), picture=preview_picture(name, dark),
                                icons=self._preview_icons(name, dark))
        if hasattr(self, "icon_flow"):
            self._fill_icon_cards()
            self._fill_symbol_list()
        if hasattr(self, "own_preview"):
            self._own_changed()

    # ---------------- Eigenes Thema ----------------
    def _page_own(self):
        page = _margins(Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16))
        grid = Gtk.Grid(column_spacing=10, row_spacing=8)
        page.pack_start(grid, False, False, 0)
        row = 0

        def add(label, widget):
            nonlocal row
            grid.attach(Gtk.Label(label=label, xalign=0), 0, row, 1, 1)
            grid.attach(widget, 1, row, 1, 1)
            row += 1

        self.own_name = Gtk.Entry()
        self.own_name.set_text(_("My theme"))
        add(_("Name"), self.own_name)
        self.own_start = Gtk.ComboBoxText()
        for name in list_themes():
            self.own_start.append(name, name.replace("Modern-", ""))
        self.own_start.set_active_id(self.gsettings.get_property("gtk-theme-name"))
        if self.own_start.get_active() < 0:
            self.own_start.set_active(0)
        self.own_start.connect("changed", self._own_from_theme)
        add(_("Starting theme"), self.own_start)
        self.own_heading = Gtk.Label(xalign=0)
        grid.attach(self.own_heading, 0, row, 2, 1)
        row += 1
        self.own_dark = False               # welche Farben die Knöpfe gerade zeigen
        self.own_dark_changed = False       # dunkle Farben selbst gewählt (sonst aus den hellen berechnet)
        self.own_values = {False: {}, True: {}}
        self.own_colours = {}
        for key, label in (("bg", _("Background")), ("base", _("Lists and fields")), ("text", _("Text", "theme color")),
                           ("accent", _("Accent / selection")), ("bar", _("Menu bar"))):
            button = Gtk.ColorButton()
            button.connect("color-set", self._own_colour_set, key)
            self.own_colours[key] = button
            add(label, button)
        self.own_calculate = Gtk.Button(label=_("Calculate from the light colours"))
        self.own_calculate.connect("clicked", self._own_calculate)
        grid.attach(self.own_calculate, 0, row, 2, 1)
        row += 1
        self.own_radius = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 14, 1)
        self.own_radius.set_value(6)
        self.own_radius.set_size_request(200, -1)
        self.own_radius.connect("value-changed", lambda _s: self._own_changed())
        add(_("Corner rounding"), self.own_radius)
        self.own_row = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 12, 1)
        self.own_row.set_value(6)
        add(_("Row spacing in lists"), self.own_row)
        self.own_font = Gtk.FontButton()
        self.own_font.set_font(self.gsettings.get_property("gtk-font-name") or "Sans 10")
        self.own_font.connect("font-set", lambda _b: self._own_changed())
        add(_("Font", "own theme"), self.own_font)
        self.own_icons = Gtk.ComboBoxText()
        for icon_set in self._icon_set_names():
            self.own_icons.append(icon_set, _("In the style of %s") % icon_set.replace("Modern-", ""))
        self.own_icons.append("original", _("Original Gramps icons"))
        self.own_icons.set_active_id(symbole.STANDARD)
        self.own_icons.connect("changed", lambda _c: self._own_changed())
        add(_("Icons"), self.own_icons)
        create = Gtk.Button(label=_("Create and apply theme"))
        create.connect("clicked", self._own_create)
        grid.attach(create, 0, row, 2, 1)
        row += 1
        note = Gtk.Label(xalign=0, wrap=True, max_width_chars=45,
                         label=_("Click a preview to change the colours of the light or dark theme. The dark colours "
                                 "are calculated from the light ones until you change them yourself."))
        grid.attach(note, 0, row, 2, 1)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.own_choice, first = {}, None
        for dark, label in ((False, _("Light")), (True, _("Dark"))):
            right.pack_start(Gtk.Label(label=label, xalign=0), False, False, 0)
            preview = _Preview(_ADWAITA[dark], 6, 420, 230)
            # Vorschaubild als Umschalter: das gewählte ist farbig umrandet
            button = Gtk.RadioButton.new_from_widget(first)
            button.set_mode(False)
            button.set_halign(Gtk.Align.START)
            button.set_tooltip_text(_("Change the colours of the dark theme") if dark
                                    else _("Change the colours of the light theme"))
            button.add(preview)
            button.connect("toggled", self._own_variant, dark)
            right.pack_start(button, False, False, 0)
            self.own_choice[dark] = button
            first = first or button
            if dark:
                self.own_preview_dark = preview
            else:
                self.own_preview = preview
        page.pack_start(right, True, True, 0)
        self._own_from_theme(self.own_start)
        return page

    def _own_from_theme(self, combo):
        name = combo.get_active_id() or "Adwaita"
        info = theme_info(name)
        for dark in (False, True):
            pal = theme_colours(name, dark)
            self.own_values[dark] = {key: pal[key] for key in self.own_colours}
        self.own_dark_changed = info["own_dark"]
        if not info["has_dark"]:
            self.own_values[True] = dark_colours(**self.own_values[False])
        font = usable_font(info["font"])
        if font:
            self.own_font.set_font(font)
        self.own_icons.set_active_id(icon_set_for(name, {"symbole": "thema"}) or "original")
        self._own_show()

    def _own_show(self):
        """Farbknöpfe auf die gewählte Variante (hell oder dunkel) stellen."""
        for key, button in self.own_colours.items():
            rgba = Gdk.RGBA()
            rgba.parse(self.own_values[self.own_dark][key])
            button.set_rgba(rgba)
        self.own_heading.set_markup("<b>%s</b>" % GLib.markup_escape_text(
            _("Colours of the dark theme") if self.own_dark else _("Colours of the light theme")))
        self.own_calculate.set_sensitive(self.own_dark)
        self._own_changed()

    def _own_variant(self, button, dark):
        if button.get_active() and dark != self.own_dark:
            self.own_dark = dark
            self._own_show()

    def _own_colour_set(self, button, key):
        rgba = button.get_rgba()
        self.own_values[self.own_dark][key] = rgb_hex((rgba.red, rgba.green, rgba.blue))
        if self.own_dark:
            self.own_dark_changed = True
        elif not self.own_dark_changed:
            self.own_values[True] = dark_colours(**self.own_values[False])
        self._own_changed()

    def _own_calculate(self, _button):
        self.own_values[True] = dark_colours(**self.own_values[False])
        self.own_dark_changed = False
        self._own_show()

    def _own_palettes(self):
        return light_palette(**self.own_values[False]), dark_palette(**self.own_values[True])

    def _own_changed(self):
        radius = self.own_radius.get_value()
        font = self.own_font.get_font()
        icon_set = self.own_icons.get_active_id()
        for preview, pal in zip((self.own_preview, self.own_preview_dark), self._own_palettes()):
            icons = None
            if icon_set in symbole.SAETZE:
                icons = (icon_set, icon_colours(icon_set, "", False, pal=pal, own=True))
            preview.set_palette(pal, radius, font=font, icons=icons)

    def _own_create(self, _button):
        title = self.own_name.get_text().strip() or _("My theme")
        safe = re.sub(r"[^\w\-]+", "-", title, flags=re.UNICODE).strip("-")
        name = "Eigen-" + safe
        try:
            write_theme(name, title, self.own_font.get_font(), self.own_radius.get_value(),
                        self.own_row.get_value(), *self._own_palettes(),
                        icons=self.own_icons.get_active_id(), own_dark=self.own_dark_changed)
        except OSError as err:
            self.status.set_text(_("Theme not created: %s") % err)
            return
        # GTK neu einlesen lassen, falls das Thema schon aktiv war
        if self.gsettings.get_property("gtk-theme-name") == name:
            self.gsettings.set_property("gtk-theme-name", "Adwaita")
        apply_theme(name)
        apply_icons(name)
        GLib.idle_add(apply_font, self.own_font.get_font())
        self.status.set_text(_("Theme “%s” created in %s") % (name, user_theme_dir()))
        self._refresh_marks()

    # ---------------- Symbole ----------------
    @staticmethod
    def _icon_set_names():
        return sorted(symbole.SAETZE, key=lambda n: (n != "Modern", n.lower()))

    def _page_icons(self):
        page = _margins(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8))
        page.pack_start(Gtk.Label(xalign=0, wrap=True, label=_(
            "Each theme has its own set of icons, which changes along with the theme. Here you can also choose "
            "one set permanently; it then stays the same for every theme.")), False, False, 0)
        self.icon_flow = Gtk.FlowBox()
        self.icon_flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.icon_flow.set_max_children_per_line(6)
        self.icon_flow.set_row_spacing(10)
        self.icon_flow.set_column_spacing(10)
        scroll = Gtk.ScrolledWindow()
        scroll.add(self.icon_flow)
        page.pack_start(scroll, True, True, 0)
        page.pack_start(Gtk.Label(xalign=0, wrap=True, label=_(
            "Maps that are already open show the new map pins only after restarting Gramps.")), False, False, 0)
        self._fill_icon_cards()
        return page

    def _fill_icon_cards(self):
        for child in self.icon_flow.get_children():
            self.icon_flow.remove(child)
        dark = self._is_dark()
        theme = self.gsettings.get_property("gtk-theme-name") or "Adwaita"
        pal = theme_colours(theme, dark)
        choice = load_settings().get("symbole", "thema")
        cards = [("thema", _("Matching the theme"), icon_set_for(theme, {"symbole": "thema"})),
                 ("original", _("Original Gramps icons"), None)]
        cards += [(name, name.replace("Modern-", ""), name) for name in self._icon_set_names()]
        for key, title, icon_set in cards:
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            button = Gtk.Button()
            own = None if key == "thema" else False
            button.add(_IconCard(pal, icon_set, icon_colours(icon_set, theme, dark, own=own) if icon_set else None))
            button.connect("clicked", self._choose_icons, key)
            card.pack_start(button, False, False, 0)
            card.pack_start(Gtk.Label(label="✔ " + title if key == choice else title), False, False, 0)
            self.icon_flow.add(card)
        self.icon_flow.show_all()

    def _choose_icons(self, _button, key):
        data = load_settings()
        data["symbole"] = key
        save_settings(data)
        apply_icons()
        title = {"thema": _("Matching the theme"), "original": _("Original Gramps icons")}.get(
            key, key.replace("Modern-", ""))
        self.status.set_text(_("Icons: %s") % title)
        GLib.idle_add(self._refresh_marks)

    # ---------------- Eigene Symbole ----------------
    def _page_own_icons(self):
        page = _margins(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8))
        page.pack_start(Gtk.Label(xalign=0, wrap=True, label=_(
            "Load your own pictures (PNG, SVG, JPG, ICO …), choose one or more icons on the left, click a "
            "picture on the right and assign it. Own icons apply to every theme. If a picture file is named like "
            "an icon (e.g. gramps-person.png), it is assigned right away when loading.")), False, False, 0)
        columns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        page.pack_start(columns, True, True, 0)
        # links: die Symbole von Gramps (Bild, Bezeichnung, eigener Name, zugeordnetes Bild)
        from gi.repository import GdkPixbuf

        self.symbol_store = Gtk.ListStore(GdkPixbuf.Pixbuf, str, str, str)
        self.symbol_view = Gtk.TreeView(model=self.symbol_store)
        self.symbol_view.append_column(Gtk.TreeViewColumn(_("Now"), Gtk.CellRendererPixbuf(), pixbuf=0))
        for index, title in ((1, _("Icon")), (3, _("Own picture")), (2, _("File name"))):
            column = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=index)
            column.set_resizable(True)
            self.symbol_view.append_column(column)
        self.symbol_view.set_search_column(1)
        self.symbol_view.get_selection().set_mode(Gtk.SelectionMode.MULTIPLE)
        scroll = Gtk.ScrolledWindow()
        scroll.set_shadow_type(Gtk.ShadowType.IN)
        scroll.add(self.symbol_view)
        scroll.set_size_request(470, -1)  # Platz für die Spalte mit dem eigenen Bild
        columns.pack_start(scroll, True, True, 0)
        # rechts: die geladenen Bilder
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        columns.pack_start(right, True, True, 0)
        self.picture_store = Gtk.ListStore(GdkPixbuf.Pixbuf, str)
        self.picture_view = Gtk.IconView(model=self.picture_store)
        self.picture_view.set_pixbuf_column(0)
        self.picture_view.set_text_column(1)
        self.picture_view.set_item_width(90)
        self.picture_view.connect("item-activated", lambda _v, _p: self._assign(None))
        scroll = Gtk.ScrolledWindow()
        scroll.set_shadow_type(Gtk.ShadowType.IN)
        scroll.add(self.picture_view)
        right.pack_start(scroll, True, True, 0)
        for row in (((_("Load pictures …"), self._load_pictures), (_("Remove picture"), self._remove_picture)),
                    ((_("Assign picture to icons"), self._assign), (_("Remove assignment"), self._unassign))):
            line = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            for text, action in row:
                button = Gtk.Button(label=text)
                button.connect("clicked", action)
                line.pack_start(button, True, True, 0)
            right.pack_start(line, False, False, 0)
        self._fill_symbol_list()
        self._fill_pictures()
        return page

    def _fill_symbol_list(self):
        icon_theme = Gtk.IconTheme.get_default()
        own = own_icons()
        # vorhandene Zeilen ändern statt neu anlegen: Auswahl und Blätterstand bleiben
        rows = {row[2]: row for row in self.symbol_store}
        for name, label in icon_labels():
            try:
                picture = icon_theme.load_icon(name, 24, Gtk.IconLookupFlags.FORCE_SIZE)
            except Exception:
                picture = None
            if name in rows:
                rows[name][0], rows[name][3] = picture, own.get(name, "")
            else:
                self.symbol_store.append([picture, label, name, own.get(name, "")])

    def _fill_pictures(self, choose=None):
        self.picture_store.clear()
        from gi.repository import GdkPixbuf

        for fname in own_pictures():
            try:
                picture = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(_EIGENE, fname), 48, 48, True)
            except Exception as err:               # beschädigte Datei
                _LOG.warning("Themen-Werkstatt: %s", err)
                continue
            row = self.picture_store.append([picture, fname])
            if fname == choose:
                self.picture_view.select_path(self.picture_store.get_path(row))

    def _chosen_symbols(self):
        model, paths = self.symbol_view.get_selection().get_selected_rows()
        return [model[path][2] for path in paths]

    def _chosen_picture(self):
        paths = self.picture_view.get_selected_items()
        return self.picture_store[paths[0]][1] if paths else None

    def _load_pictures(self, _button):
        dialog = Gtk.FileChooserDialog(title=_("Load pictures …"), transient_for=self.window,
                                       action=Gtk.FileChooserAction.OPEN)
        dialog.add_buttons(_("Cancel"), Gtk.ResponseType.CANCEL, _("Open"), Gtk.ResponseType.OK)
        dialog.set_select_multiple(True)
        only = Gtk.FileFilter()
        only.set_name(_("Images"))
        only.add_pixbuf_formats()
        dialog.add_filter(only)
        files = dialog.get_filenames() if dialog.run() == Gtk.ResponseType.OK else []
        dialog.destroy()
        if files:
            self._import(files)

    def _import(self, files):
        known = {name for name, _label in icon_labels()} | set(symbole.namen())
        loaded, assigned, failed, last = 0, 0, [], None
        for path in files:
            try:
                last = import_picture(path)
            except Exception as err:               # kein Bild oder nicht lesbar
                _LOG.warning("Themen-Werkstatt: %s: %s", path, err)
                failed.append(os.path.basename(path))
                continue
            loaded += 1
            name = os.path.splitext(os.path.basename(path))[0]
            if name in known:
                assign_picture([name], last)
                assigned += 1
        if assigned:
            apply_icons()
        self._fill_symbol_list()
        self._fill_pictures(last)
        text = _("%d pictures loaded, %d of them assigned right away.") % (loaded, assigned)
        if failed:
            text += " " + _("Not readable: %s") % ", ".join(failed)
        self.status.set_text(text)

    def _assign(self, _button):
        names, fname = self._chosen_symbols(), self._chosen_picture()
        if not names or not fname:
            self.status.set_text(_("Please choose an icon on the left and a picture on the right."))
            return
        self._change_assignment(names, fname, _("Picture assigned: %s") % fname)

    def _unassign(self, _button):
        own = own_icons()
        names = [name for name in self._chosen_symbols() if name in own]
        if not names:
            self.status.set_text(_("Please choose an icon that has its own picture on the left."))
            return
        self._change_assignment(names, None, _("Assignment removed."))

    def _change_assignment(self, names, fname, text):
        assign_picture(names, fname)
        apply_icons()
        self._fill_symbol_list()
        self.status.set_text(text)

    def _remove_picture(self, _button):
        fname = self._chosen_picture()
        if not fname:
            self.status.set_text(_("Please choose a picture on the right."))
            return
        try:
            remove_picture(fname)
        except OSError as err:
            self.status.set_text(str(err))
            return
        apply_icons()
        self._fill_symbol_list()
        self._fill_pictures()
        self.status.set_text(_("Picture removed: %s") % fname)

    # ---------------- Automatik ----------------
    def _page_auto(self):
        settings = load_settings()
        page = _margins(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10))
        self.font_check = Gtk.CheckButton(label=_("Apply the theme's default font when switching themes"))
        self.font_check.set_active(bool(settings.get("schrift", True)))
        self.font_check.connect("toggled", self._auto_save)
        page.pack_start(self.font_check, False, False, 0)
        page.pack_start(Gtk.Separator(), False, False, 4)
        page.pack_start(Gtk.Label(label=_("Switch light/dark automatically"), xalign=0), False, False, 0)
        self.auto_off = Gtk.RadioButton.new_with_label(None, _("Off – I switch myself"))
        system_names = {"win32": "Windows", "darwin": "macOS", "linux": "GNOME/KDE"}
        self.auto_system = Gtk.RadioButton.new_with_label_from_widget(
            self.auto_off, _("Like the operating system (%s)") % system_names[_platform()])
        self.auto_time = Gtk.RadioButton.new_with_label_from_widget(self.auto_off, _("By time of day"))
        for widget in (self.auto_off, self.auto_system, self.auto_time):
            page.pack_start(widget, False, False, 0)
        times = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        times.set_margin_start(28)
        self.light_from = Gtk.SpinButton.new_with_range(0, 23, 1)
        self.dark_from = Gtk.SpinButton.new_with_range(0, 23, 1)
        self.light_from.set_value(int(settings.get("hell_ab", 7)))
        self.dark_from.set_value(int(settings.get("dunkel_ab", 19)))
        times.pack_start(Gtk.Label(label=_("Light from")), False, False, 0)
        times.pack_start(self.light_from, False, False, 0)
        times.pack_start(Gtk.Label(label=_("o'clock, dark from")), False, False, 0)
        times.pack_start(self.dark_from, False, False, 0)
        times.pack_start(Gtk.Label(label=_("o'clock")), False, False, 0)
        page.pack_start(times, False, False, 0)
        {"aus": self.auto_off, "system": self.auto_system, "uhrzeit": self.auto_time}.get(
            settings.get("automatik"), self.auto_off).set_active(True)
        for widget in (self.auto_off, self.auto_system, self.auto_time):
            widget.connect("toggled", self._auto_save)
        self.light_from.connect("value-changed", self._auto_save)
        self.dark_from.connect("value-changed", self._auto_save)
        self.auto_info = Gtk.Label(xalign=0, wrap=True)
        page.pack_start(self.auto_info, False, False, 6)
        self._auto_info()
        return page

    def _auto_save(self, _widget):
        data = load_settings()
        data["schrift"] = self.font_check.get_active()
        data["automatik"] = "system" if self.auto_system.get_active() else (
            "uhrzeit" if self.auto_time.get_active() else "aus")
        data["hell_ab"] = int(self.light_from.get_value())
        data["dunkel_ab"] = int(self.dark_from.get_value())
        save_settings(data)
        dark = wanted_dark(data)
        if dark is not None:
            set_dark(dark)
            self.dark_switch.set_active(dark)
        self._auto_info()

    def _auto_info(self):
        system = system_prefers_dark()
        if system is None:
            text = _("The operating system setting cannot be read.")
        else:
            text = _("The operating system is currently set to “dark”.") if system else \
                _("The operating system is currently set to “light”.")
        self.auto_info.set_text(text + " " + _("The automatic mode checks every minute."))

    # ---------------- Etikettfarben ----------------
    def _page_tags(self):
        page = _margins(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8))
        page.pack_start(Gtk.Label(xalign=0, wrap=True, label=_(
            "Tags colour the text of rows in the lists. Dark tag colours are hard to read in a dark theme, light "
            "ones in a light theme. Here all tag colours can be adapted – the hue stays, only the brightness "
            "changes. The original colours are saved beforehand.")),
            False, False, 0)
        self.tag_store = Gtk.ListStore(str, str, str, str)
        view = Gtk.TreeView(model=self.tag_store)
        view.append_column(Gtk.TreeViewColumn(_("Tag"), Gtk.CellRendererText(), text=0))
        for index, title in ((1, _("Now")), (2, _("Suggestion"))):
            renderer = Gtk.CellRendererText()
            col = Gtk.TreeViewColumn(title, renderer, text=index, foreground=index, background=3)
            col.set_min_width(140)
            view.append_column(col)
        scroll = Gtk.ScrolledWindow()
        scroll.add(view)
        page.pack_start(scroll, True, True, 0)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.tag_dark = Gtk.ComboBoxText()
        self.tag_dark.append("hell", _("for light themes"))
        self.tag_dark.append("dunkel", _("for dark themes"))
        self.tag_dark.set_active_id("dunkel" if self._is_dark() else "hell")
        self.tag_dark.connect("changed", lambda _c: self._tags_refresh())
        row.pack_start(self.tag_dark, False, False, 0)
        apply = Gtk.Button(label=_("Adapt tag colours"))
        apply.connect("clicked", self._tags_apply)
        row.pack_start(apply, False, False, 0)
        self.tag_restore = Gtk.Button(label=_("Restore original colours"))
        self.tag_restore.connect("clicked", self._tags_restore)
        row.pack_start(self.tag_restore, False, False, 0)
        page.pack_start(row, False, False, 0)
        self._tags_refresh()
        return page

    @staticmethod
    def _short(colour):
        return rgb_hex(hex_rgb(colour)) if colour else ""

    def _tags_refresh(self):
        self.tag_store.clear()
        db = self.dbstate.db
        if db is None or not db.is_open():
            return
        dark = self.tag_dark.get_active_id() == "dunkel"
        for tag in sorted(db.iter_tags(), key=lambda t: t.get_name().lower()):
            colour = tag.get_color() or "#000000"
            self.tag_store.append([tag.get_name(), self._short(colour), self._short(adapt_tag_colour(colour, dark)),
                                   "#2E2E33" if dark else "#FFFFFF"])
        self.tag_restore.set_sensitive(os.path.isfile(_tag_backup_file(db)))

    def _tags_apply(self, _button):
        db = self.dbstate.db
        if db is None or not db.is_open():
            return
        count = adapt_tags(db, self.tag_dark.get_active_id() == "dunkel")
        self.status.set_text(_("%d tag colours adapted.") % count)
        self._tags_refresh()

    def _tags_restore(self, _button):
        count = restore_tags(self.dbstate.db)
        self.status.set_text(_("%d tag colours restored.") % count)
        self._tags_refresh()


class WerkstattToolOptions(tool.ToolOptions):
    def __init__(self, name, person_id=None):
        tool.ToolOptions.__init__(self, name, person_id)
