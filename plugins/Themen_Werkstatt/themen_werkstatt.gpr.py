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
# Themen-Werkstatt – Registrierung für Gramps 5.2 und 6.x
# (Namen und Beschreibungen übersetzt Gramps mit locale/<Sprache>/LC_MESSAGES/addon.mo)
#

# Passende Gramps-Version (6.0, 6.1, …): so lädt das Plugin in jeder 6.x-Version
try:
    import gramps.version as _gv
    _tw_target = getattr(_gv, "major_version", "") or ".".join(_gv.VERSION.split(".")[:2])
except Exception:
    _tw_target = "6.0"
if not _tw_target.startswith(("5.2", "6.")):
    _tw_target = "6.0"

# Eigenes Untermenü "Woodys Toolbox" unter Werkzeuge. Klappt das nicht (andere
# Gramps-Version, Gramps ohne Oberfläche), bleibt es beim üblichen Untermenü.
_tw_category = TOOL_UTILS
try:
    if uistate:
        from gramps.gui.plug import tool as _tw_tool
        _tw_tool.tool_categories["WoodysToolbox"] = ("WoodysToolbox", "Woodys Toolbox")
        _tw_category = "WoodysToolbox"
except Exception:
    _tw_category = TOOL_UTILS

register(
    GENERAL,
    id="themenwerkstatt_auto",
    name=_("Theme workshop (automatic)"),
    description=_("Applies the theme's default font when switching themes and optionally switches light/dark following "
                  "the operating system or the time of day."),
    version="1.8.0",
    gramps_target_version=_tw_target,
    status=STABLE,
    fname="themen_werkstatt.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    load_on_reg=True,
)

register(
    TOOL,
    id="themenwerkstatt_tool",
    name=_("Theme workshop"),
    description=_("Choose themes with preview, build your own theme, light/dark automatic, adapt tag colours, icons "
                  "matching the theme."),
    version="1.8.0",
    gramps_target_version=_tw_target,
    status=STABLE,
    fname="themen_werkstatt.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    category=_tw_category,
    toolclass="WerkstattTool",
    optionclass="WerkstattToolOptions",
    tool_modes=[TOOL_MODE_GUI],
)
