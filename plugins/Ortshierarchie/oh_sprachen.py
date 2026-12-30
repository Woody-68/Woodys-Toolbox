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
"""In welchen Sprachen Ortsnamen nach Gramps übernommen werden (ohne GTK)."""

from gramps.gen.const import GRAMPS_LOCALE as glocale

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

ISO = {
    "deu": "de", "ger": "de", "eng": "en", "fra": "fr", "fre": "fr", "pol": "pl",
    "ces": "cs", "cze": "cs", "nld": "nl", "dut": "nl", "dan": "da", "lat": "la",
    "ita": "it", "hun": "hu", "rus": "ru", "lit": "lt", "lav": "lv", "slk": "sk",
    "slo": "sk", "slv": "sl", "swe": "sv", "ron": "ro", "rum": "ro", "hrv": "hr",
    "ukr": "uk", "est": "et", "spa": "es", "nds": "nds", "ltz": "lb",
}  # fmt: skip
ANDERE, OHNE = "andere", "ohne"
SPRACHEN = (
    ("de", _("German")), ("nds", _("Low German")), ("la", _("Latin")), ("cs", _("Czech")),
    ("pl", _("Polish")), ("sk", _("Slovak")), ("hu", _("Hungarian")), ("sl", _("Slovenian")),
    ("hr", _("Croatian")), ("ro", _("Romanian")), ("fr", _("French")), ("lb", _("Luxembourgish")),
    ("nl", _("Dutch")), ("it", _("Italian")), ("en", _("English")), ("es", _("Spanish")),
    ("da", _("Danish")), ("sv", _("Swedish")), ("lt", _("Lithuanian")), ("lv", _("Latvian")),
    ("et", _("Estonian")), ("ru", _("Russian")), ("uk", _("Ukrainian")),
    (ANDERE, _("All other languages")), (OHNE, _("No language given")),
)  # fmt: skip
BEKANNT = [k for k, _name in SPRACHEN]
AUS = set()  # abgewählte Sprachen (Einstellung)


def bereinigt(werte):
    """Liste der abgewählten Sprachen aus gelesenen Einstellungen"""
    aus = werte.get("sprachen_aus")
    return [k for k in BEKANNT if k in aus] if isinstance(aus, list) else []


def anwenden(werte):
    AUS.clear()
    AUS.update(bereinigt(werte))


def erlaubt(sprache):
    """Darf ein Name in dieser Sprache (Kürzel aus dem GOV) übernommen werden?"""
    if not AUS:
        return True
    sprache = (sprache or "").strip().lower()
    kurz = ISO.get(sprache, sprache) or OHNE
    return (kurz if kurz in BEKANNT else ANDERE) not in AUS


def erlaubte(namen):
    """Von [(Name, Sprache, …)] die in angehakten Sprachen"""
    return [n for n in namen if erlaubt(n[1])]
