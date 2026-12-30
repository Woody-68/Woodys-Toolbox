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
# Kirchenbuch Assistent - Registrierung für Gramps 5.2 und 6.x (getestet gegen die Schnittstellen von 6.0; 6.1 wird mit demselben Code geladen)
#
# Gramps lädt ein Plugin nur, wenn gramps_target_version genau der laufenden Version (Haupt.Neben, z. B. "6.0" oder "6.1")
# entspricht. Damit nicht bei jeder Gramps-Version die Datei geändert werden muss, wird sie hier aus der laufenden
# Gramps-Version gebildet. Läuft eine Gramps-Version, die weder 5.2 noch 6.x ist, bleibt es bei "6.0" (Plugin wird nicht geladen).
def _target_version():
    try:
        from gramps.gen.const import VERSION
        import re
        parts = re.search(r"(\d+)\.(\d+)", str(VERSION)).groups()      # auch "AIO64-6.1.0-beta2-1" (Windows-Paket)
        if parts[0] == "6" or parts == ("5", "2"):
            return "%s.%s" % parts
    except Exception:
        pass
    return "6.0"


GRAMPS_TARGET = _target_version()

# Eigenes Untermenü "Woodys Toolbox" unter Werkzeuge, gemeinsam mit den Werkzeugen aus Woodys Toolbox (gleicher
# Schlüssel "WoodysToolbox"). Klappt das nicht (andere Gramps-Version, Gramps ohne Oberfläche), bleibt es bei den üblichen.
_assistent_category, _doppelte_category = TOOL_DBPROC, TOOL_UTILS
try:
    if uistate:
        from gramps.gui.plug import tool as _gui_tool
        _gui_tool.tool_categories["WoodysToolbox"] = ("WoodysToolbox", "Woodys Toolbox")
        _assistent_category = _doppelte_category = "WoodysToolbox"
except Exception:
    _assistent_category, _doppelte_category = TOOL_DBPROC, TOOL_UTILS

register(
    TOOL,
    id="kirchenbucherfassung",
    name=_("Parish Register Assistant"),
    description=_("Captures church register tables (CSV/Excel) with the book page as an image: baptisms, marriages "
                  "and deaths, with person and family matching"),
    version = "0.47.0",
    gramps_target_version=GRAMPS_TARGET,
    status=STABLE,
    fname="Kirchenbuch_Assistent.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    category=_assistent_category,
    toolclass="KirchenbuchErfassungTool",
    optionclass="KirchenbuchErfassungOptions",
    tool_modes=[TOOL_MODE_GUI],
)

# Zweiter Menüeintrag im selben Plugin: Suche nach doppelten Personen in der geöffneten Gramps-Datenbank
register(
    TOOL,
    id="kirchenbuchdoppelte",
    name=_("Find duplicate people"),
    description=_("Searches the open Gramps database for duplicate people, compares the facts of both and merges "
                  "them with the Gramps dialog"),
    version = "0.47.0",
    gramps_target_version=GRAMPS_TARGET,
    status=STABLE,
    fname="Kirchenbuch_Assistent.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    category=_doppelte_category,
    toolclass="DoppelteSuchenTool",
    optionclass="DoppelteSuchenOptions",
    tool_modes=[TOOL_MODE_GUI],
)

# "Häuserbuch einlesen" (haeuserbuch_fenster.py) hat bewusst keinen eigenen Menüeintrag: zu öffnen nur im Kirchenbuch Assistenten
