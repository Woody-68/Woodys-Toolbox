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
#
# Ortshierarchie - Anmeldung bei Gramps 5.2 und 6.x

# Passende Gramps-Version (6.0, 6.1 ...)
try:
    import gramps.version as _oh_gv

    _oh_ziel = getattr(_oh_gv, "major_version", "") or ".".join(
        _oh_gv.VERSION.split(".")[:2]
    )
except Exception:
    _oh_ziel = "6.0"
if not _oh_ziel.startswith(("5.2", "6.")):
    _oh_ziel = "6.0"

# Eigenes Untermenü "Woodys Toolbox" unter Werkzeuge, sonst "Hilfsmittel"
_oh_kategorie = TOOL_UTILS
try:
    if uistate:
        from gramps.gui.plug import tool as _oh_tool

        _oh_tool.tool_categories["WoodysToolbox"] = ("WoodysToolbox", "Woodys Toolbox")
        _oh_kategorie = "WoodysToolbox"
except Exception:
    _oh_kategorie = TOOL_UTILS

register(
    TOOL,
    id="ortshierarchie",
    name=_("Place Hierarchy"),
    description=_(
        "Builds the historically correct hierarchy of a place from GOV, Wikipedia and Ariadne, "
        "checks existing hierarchies and finds duplicate places. "
        "Existing data is not overwritten."
    ),
    version="1.39.0",
    gramps_target_version=_oh_ziel,
    status=STABLE,
    fname="ortshierarchie.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    category=_oh_kategorie,
    toolclass="Ortshierarchie",
    optionclass="OrtshierarchieOptions",
    tool_modes=[TOOL_MODE_GUI],
)

# Eintrag im Rechtsklick-Menü der Orte
register(
    GENERAL,
    id="ortshierarchie_menue",
    name=_("Place Hierarchy (context menu)"),
    description=_("Starts Place Hierarchy with a right-click on a place."),
    version="1.39.0",
    gramps_target_version=_oh_ziel,
    status=STABLE,
    fname="oh_menue.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    load_on_reg=True,
)
