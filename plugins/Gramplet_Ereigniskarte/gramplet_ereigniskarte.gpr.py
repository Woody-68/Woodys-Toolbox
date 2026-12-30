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
# Gramplet Ereigniskarte – Registrierung für Gramps 5.2 und 6.x
# (Namen und Beschreibungen übersetzt Gramps mit locale/<Sprache>/LC_MESSAGES/addon.mo)
#

# Passende Gramps-Version (6.0, 6.1, …): so lädt das Plugin in jeder 6.x-Version
try:
    import gramps.version as _gv
    _ek_target = getattr(_gv, "major_version", "") or ".".join(_gv.VERSION.split(".")[:2])
except Exception:
    _ek_target = "6.0"
if not _ek_target.startswith(("5.2", "6.")):
    _ek_target = "6.0"

# Die Kennung (id) bleibt wie bisher, damit das Gramplet an seinem Platz bleibt.
register(
    GRAMPLET,
    id="grampsmodern_eventmap",
    name=_("Event map"),
    description=_("Map with all events of the active person (optionally with family), connected as a life "
                  "path."),
    version="0.31.0",
    gramps_target_version=_ek_target,
    status=STABLE,
    fname="gramplet_ereigniskarte.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    height=320,
    expand=True,
    gramplet="EventMapGramplet",
    gramplet_title=_("Event map"),
    navtypes=["Person"],
)
