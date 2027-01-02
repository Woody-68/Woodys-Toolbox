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
# Stammbaum – Registrierung für Gramps 5.2 und 6.x (Ansicht unter Diagramme)
# (Name und Beschreibung übersetzt Gramps mit locale/<Sprache>/LC_MESSAGES/addon.mo)
#

# Passende Gramps-Version (6.0, 6.1, …)
try:
    import gramps.version as _gv
    _eb_target = getattr(_gv, "major_version", "") or ".".join(_gv.VERSION.split(".")[:2])
except Exception:
    _eb_target = "6.0"
if not _eb_target.startswith(("5.2", "6.")):
    _eb_target = "6.0"

register(
    VIEW,
    id="eichenbaum_view",
    name=_("Family tree"),
    description=_("Classic family tree drawn as an old oak: male line from the progenitor to a chosen descendant, "
                  "siblings with partners and descendants on the branches, banner with the surname."),
    version="0.3.9",
    gramps_target_version=_eb_target,
    status=STABLE,
    fname="eichenbaum_ansicht.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    category=("Ancestry", _("Charts")),
    viewclass="EichenbaumView",
    stock_icon="gramps-pedigree",
)

# Zusätzlich im Menü Werkzeuge › Woodys Toolbox: öffnet die Ansicht.
_eb_category = TOOL_ANAL
try:
    if uistate:
        from gramps.gui.plug import tool as _eb_tool
        _eb_tool.tool_categories["WoodysToolbox"] = ("WoodysToolbox", "Woodys Toolbox")
        _eb_category = "WoodysToolbox"
except Exception:
    _eb_category = TOOL_ANAL

register(
    TOOL,
    id="eichenbaum_tool",
    name=_("Family tree"),
    description=_("Classic family tree drawn as an old oak: male line from the progenitor to a chosen descendant, "
                  "siblings with partners and descendants on the branches, banner with the surname."),
    version="0.3.9",
    gramps_target_version=_eb_target,
    status=STABLE,
    fname="eichenbaum_werkzeug.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    category=_eb_category,
    toolclass="EichenbaumOeffnen",
    optionclass="EichenbaumOeffnenOptions",
    tool_modes=[TOOL_MODE_GUI],
)
