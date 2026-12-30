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
# Werkzeug Patenverbindungen – Registrierung für Gramps 5.2 und 6.x
# (Namen und Beschreibungen übersetzt Gramps mit locale/<Sprache>/LC_MESSAGES/addon.mo)
#

# Passende Gramps-Version (6.0, 6.1, …)
try:
    import gramps.version as _gv
    _pv_target = getattr(_gv, "major_version", "") or ".".join(_gv.VERSION.split(".")[:2])
except Exception:
    _pv_target = "6.0"
if not _pv_target.startswith(("5.2", "6.")):
    _pv_target = "6.0"

# Eigenes Untermenü "Woodys Toolbox" unter Werkzeuge. Klappt das nicht (andere
# Gramps-Version, Gramps ohne Oberfläche), bleibt es beim üblichen Untermenü.
_pv_category = TOOL_ANAL
try:
    if uistate:
        from gramps.gui.plug import tool as _pv_tool
        _pv_tool.tool_categories["WoodysToolbox"] = ("WoodysToolbox", "Woodys Toolbox")
        _pv_category = "WoodysToolbox"
except Exception:
    _pv_category = TOOL_ANAL

register(
    TOOL,
    id="werkzeug_patenverbindungen",
    name=_("Godparent connections"),
    description=_("Finds families sharing a godparent or witness and searches connections between them via "
                  "ancestors, descendants and marriages – with hints and a tree."),
    version="1.3.0",
    gramps_target_version=_pv_target,
    status=STABLE,
    fname="werkzeug_patenverbindungen.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    category=_pv_category,
    toolclass="PatenTool",
    optionclass="PatenToolOptions",
    tool_modes=[TOOL_MODE_GUI],
)
