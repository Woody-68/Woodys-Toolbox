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
# Beziehungsansicht Modern – Registrierung für Gramps 5.2 und 6.x
# (Namen und Beschreibungen übersetzt Gramps mit locale/<Sprache>/LC_MESSAGES/addon.mo)
#

# Passende Gramps-Version (6.0, 6.1, …): so lädt das Plugin in jeder 6.x-Version
try:
    import gramps.version as _gv
    _bm_target = getattr(_gv, "major_version", "") or ".".join(_gv.VERSION.split(".")[:2])
except Exception:
    _bm_target = "6.0"
if not _bm_target.startswith(("5.2", "6.")):
    _bm_target = "6.0"

# Die Kennung (id) bleibt wie bei "Gramps Modern", damit Gramps die
# gespeicherten Einstellungen der Ansicht weiter findet.
register(
    VIEW,
    id="grampsmodern_relview",
    name="Modern view",
    description=_("Relationship view in three styles: cards (grandparents, parents, family, children), "
                  "network and a rotatable sphere with all connections. Events, godparents and sources on "
                  "the right."),
    version="0.36.0",
    gramps_target_version=_bm_target,
    status=STABLE,
    fname="beziehungsansicht_modern.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    category=("Relationships", _("Relationships")),
    viewclass="ModernRelationshipView",
    stock_icon="gramps-family",
)

# Netz und Kugel zusätzlich als eigene Ansicht "Sphere" unter Diagramme
register(
    VIEW,
    id="beziehungsansicht_sphere",
    name="Sphere",
    description=_("Relationship network and rotatable relationship sphere around the active person."),
    version="0.36.0",
    gramps_target_version=_bm_target,
    status=STABLE,
    fname="beziehungsansicht_modern.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    category=("Ancestry", _("Charts")),
    viewclass="SphereView",
    stock_icon="gramps-pedigree",
)

# Rechtsklick "Netzdiagramm öffnen" in den Referenzen-Listen von Gramps
register(
    GENERAL,
    id="beziehungsansicht_referenzen",
    name="Modern view – %s" % _("References"),
    description=_("Relationship view in three styles: cards (grandparents, parents, family, children), "
                  "network and a rotatable sphere with all connections. Events, godparents and sources on "
                  "the right."),
    version="0.36.0",
    gramps_target_version=_bm_target,
    status=STABLE,
    fname="beziehungsansicht_referenzen.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    load_on_reg=True,
)

# Lebensereignisse, Paten, Quellen … als Gramplet; "Modern view" legt es in die rechte Leiste
register(
    GRAMPLET,
    id="beziehungsansicht_personendaten",
    name=_("Events and sources"),
    description=_("Life events, godparents and witnesses, other names, attributes, associations and sources of "
                  "the active person. Part of Modern view."),
    version="0.36.0",
    gramps_target_version=_bm_target,
    status=STABLE,
    fname="beziehungsansicht_leiste.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    help_url="https://gramps.discourse.group/t/10442",
    height=400,
    expand=True,
    gramplet="InfoGramplet",
    gramplet_title=_("Events and sources"),
    navtypes=["Person"],
)
