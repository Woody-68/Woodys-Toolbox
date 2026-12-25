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
# Info-Fenster eines Plugins: Version, Dateistand, Autoren, Lizenz, Ordner.
#
# ERZEUGT von werkzeuge/info_erzeugen.py aus werkzeuge/info_vorlage.py – nicht
# von Hand ändern. Jedes Plugin hat seine eigene Kopie, weil Modulnamen in
# Gramps über alle Plugins eindeutig sein müssen und jedes Plugin auch allein
# laufen soll.
#
import glob
import logging
import os
import re
import time

from gi.repository import Gtk, Pango

from patenverbindungen_sprache import _

LOG = logging.getLogger(".woodys_toolbox_info")
ORDNER = os.path.dirname(os.path.abspath(__file__))


def lies(name):
    """Textdatei aus dem Plugin-Ordner; None, wenn sie fehlt."""
    try:
        with open(os.path.join(ORDNER, name), encoding="utf-8-sig", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def _anmeldung(plugin_id):
    """Eintrag des Plugins bei Gramps (Name, Beschreibung, Version …)."""
    try:
        from gramps.gen.plug import BasePluginManager
        return BasePluginManager.get_instance().get_plugin(plugin_id)
    except Exception:
        LOG.debug("Plugin-Eintrag nicht lesbar", exc_info=True)
        return None


def _version_aus_datei(plugin_id):
    """Version aus der .gpr.py, falls Gramps den Eintrag nicht hergibt."""
    for path in glob.glob(os.path.join(ORDNER, "*.gpr.py")):
        text = lies(os.path.basename(path)) or ""
        found = re.search(r'id\s*=\s*"%s".*?version\s*=\s*"([^"]+)"' % re.escape(plugin_id), text, re.S)
        if found:
            return found.group(1)
    return "?"


def _dateistand():
    """Datum der neuesten Programmdatei im Plugin-Ordner."""
    try:
        return time.strftime("%d.%m.%Y", time.localtime(
            max(os.path.getmtime(p) for p in glob.glob(os.path.join(ORDNER, "*.py")))))
    except (OSError, ValueError):
        return "?"


def _gramps_version():
    try:
        from gramps.gen.const import VERSION
        return str(VERSION)
    except Exception:
        return "?"


def angaben(plugin_id):
    """(Name, Beschreibung, [(Bezeichnung, Wert), …]) für das Info-Fenster."""
    data = _anmeldung(plugin_id)
    name = getattr(data, "name", None) or plugin_id
    version = getattr(data, "version", None) or _version_aus_datei(plugin_id)
    authors = getattr(data, "authors", None) or ["Stefan Fleischmann", "Claude (Anthropic)"]
    return str(name), str(getattr(data, "description", None) or ""), [
        (_("Version"), str(version)),
        (_("Dateien vom"), _dateistand()),
        (_("Autoren"), ", ".join(str(a) for a in authors)),
        (_("Lizenz"), _("GNU General Public License (GPL), Version 2 oder später")),
        (_("Ordner"), ORDNER),
        ("Gramps", _gramps_version()),
    ]


def _zeige_text(parent, title, name):
    """Lizenztext oder Anleitung zum Lesen."""
    text = lies(name)
    if text is None:
        text = _("Die Datei %s fehlt.") % name
    dialog = Gtk.Dialog(title=title, transient_for=parent, modal=True)
    dialog.set_default_size(760, 560)
    dialog.add_button(_("Schließen"), Gtk.ResponseType.CLOSE)
    view = Gtk.TextView()
    view.set_editable(False)
    view.set_cursor_visible(False)
    view.set_monospace(True)
    view.set_left_margin(10)
    view.set_right_margin(10)
    view.get_buffer().set_text(text)
    scroll = Gtk.ScrolledWindow()
    scroll.add(view)
    dialog.get_content_area().pack_start(scroll, True, True, 0)
    dialog.show_all()
    dialog.run()
    dialog.destroy()


def baue_info(parent, plugin_id):
    """Das Info-Fenster, noch nicht angezeigt."""
    name, description, rows = angaben(plugin_id)
    dialog = Gtk.Dialog(title=name, transient_for=parent, modal=True)
    dialog.add_button(_("Lizenztext …"), 1)
    if os.path.exists(os.path.join(ORDNER, "LIESMICH.txt")):
        dialog.add_button(_("Anleitung …"), 2)
    dialog.add_button(_("Schließen"), Gtk.ResponseType.CLOSE)
    dialog.set_default_response(Gtk.ResponseType.CLOSE)
    area = dialog.get_content_area()
    area.set_border_width(14)
    area.set_spacing(10)

    def label(text, bold=False):
        widget = Gtk.Label(label=text, xalign=0, yalign=0)
        widget.set_line_wrap(True)
        widget.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        widget.set_max_width_chars(64)
        if bold:
            attrs = Pango.AttrList.new()
            attrs.insert(Pango.attr_weight_new(Pango.Weight.BOLD))
            widget.set_attributes(attrs)
        return widget

    area.pack_start(label(name, bold=True), False, False, 0)
    if description:
        area.pack_start(label(description), False, False, 0)
    grid = Gtk.Grid(column_spacing=14, row_spacing=6)
    for line, (what, value) in enumerate(rows):
        grid.attach(label(what), 0, line, 1, 1)
        shown = label(value)
        shown.set_selectable(True)
        shown.set_can_focus(False)
        grid.attach(shown, 1, line, 1, 1)
    area.pack_start(grid, False, False, 0)
    area.pack_start(label(_(
        "Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. "
        "Es kommt ohne jede Gewährleistung.")), False, False, 0)
    return dialog


def zeige_info(parent, plugin_id):
    """Info-Fenster zeigen, bis es geschlossen wird."""
    dialog = baue_info(parent, plugin_id)
    dialog.show_all()
    try:
        while True:
            answer = dialog.run()
            if answer == 1:
                _zeige_text(dialog, _("Lizenz"), "COPYING")
            elif answer == 2:
                _zeige_text(dialog, dialog.get_title(), "LIESMICH.txt")
            else:
                break
    finally:
        dialog.destroy()


def info_knopf(parent, plugin_id):
    """Knopf „Info …“. parent: Fenster oder Funktion, die es liefert."""
    button = Gtk.Button(label=_("Info …"))
    button.set_tooltip_text(_("Version, Autoren und Lizenz dieses Plugins anzeigen"))
    button.set_valign(Gtk.Align.CENTER)
    button.connect("clicked", lambda _b: zeige_info(parent() if callable(parent) else parent, plugin_id))
    return button
