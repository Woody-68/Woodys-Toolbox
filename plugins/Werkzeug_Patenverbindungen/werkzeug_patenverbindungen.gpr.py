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
# (Name und Beschreibung in der Sprache von Gramps)
#

from gramps.gen.const import GRAMPS_LOCALE as _pv_locale

_pv_texts = {'de': ('Patenverbindungen',
        'Findet Familien mit demselben Paten oder Trauzeugen und sucht Verbindungen zwischen ihnen über '
        'Vorfahren, Nachkommen und Ehen – mit Hinweisen und Stammbaum.'),
 'en': ('Godparent connections',
        'Finds families sharing a godparent or witness and searches connections between them via ancestors, '
        'descendants and marriages – with hints and a tree.'),
 'fr': ('Liens par les parrains',
        'Trouve les familles ayant le même parrain ou témoin et cherche des liens entre elles par ancêtres, '
        'descendants et mariages – avec indices et arbre.'),
 'nl': ('Peetoudersverbanden',
        'Vindt gezinnen met dezelfde peetouder of getuige en zoekt verbanden via voorouders, nakomelingen en '
        'huwelijken – met aanwijzingen en stamboom.'),
 'pl': ('Powiązania przez chrzestnych',
        'Znajduje rodziny z tym samym chrzestnym lub świadkiem i szuka powiązań przez przodków, potomków i '
        'małżeństwa – ze wskazówkami i drzewem.'),
 'cs': ('Spojení přes kmotry',
        'Najde rodiny se stejným kmotrem nebo svědkem a hledá mezi nimi spojení přes předky, potomky a '
        'sňatky – s vodítky a rodokmenem.'),
 'it': ('Collegamenti tramite padrini',
        'Trova famiglie con lo stesso padrino o testimone e cerca collegamenti tramite antenati, discendenti '
        'e matrimoni – con indizi e albero.'),
 'es': ('Conexiones por padrinos',
        'Encuentra familias con el mismo padrino o testigo y busca conexiones por antepasados, descendientes '
        'y matrimonios, con pistas y árbol.'),
 'sv': ('Fadderkopplingar',
        'Hittar familjer med samma fadder eller vittne och söker kopplingar via förfäder, ättlingar och '
        'äktenskap – med ledtrådar och träd.'),
 'da': ('Fadderforbindelser',
        'Finder familier med samme fadder eller vidne og søger forbindelser via aner, efterkommere og '
        'ægteskaber – med spor og stamtræ.'),
 'nb': ('Fadderforbindelser',
        'Finner familier med samme fadder eller vitne og søker forbindelser via aner, etterkommere og '
        'ekteskap – med spor og slektstre.'),
 'fi': ('Kummiyhteydet',
        'Etsii perheet, joilla on sama kummi tai todistaja, ja hakee yhteyksiä esivanhempien, jälkeläisten '
        'ja avioliittojen kautta – vihjeineen ja sukupuineen.'),
 'is': ('Tengsl um guðforeldra',
        'Finnur fjölskyldur með sama guðforeldri eða vott og leitar tengsla um forfeður, afkomendur og '
        'hjónabönd – með vísbendingum og ættartré.'),
 'pt': ('Ligações por padrinhos',
        'Encontra famílias com o mesmo padrinho ou testemunha e procura ligações entre elas por antepassados, '
        'descendentes e casamentos – com pistas e árvore.'),
 'hu': ('Keresztszülői kapcsolatok',
        'Megkeresi az azonos keresztszülővel vagy tanúval rendelkező családokat, és kapcsolatot keres köztük '
        'felmenők, leszármazottak és házasságok útján – támpontokkal és családfával.'),
 'sl': ('Botrske povezave',
        'Najde družine z istim botrom ali pričo in išče povezave med njimi prek prednikov, potomcev in '
        'zakonov – z namigi in rodovnikom.')}

_pv_lang = (getattr(_pv_locale, "lang", "") or "de")[:2].lower()
_pv_lang = {"nn": "nb", "no": "nb"}.get(_pv_lang, _pv_lang)
_pv = _pv_texts.get(_pv_lang, _pv_texts["en"])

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
    name=_pv[0],
    description=_pv[1],
    version="1.2.2",
    gramps_target_version=_pv_target,
    status=STABLE,
    fname="werkzeug_patenverbindungen.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    category=_pv_category,
    toolclass="PatenTool",
    optionclass="PatenToolOptions",
    tool_modes=[TOOL_MODE_GUI],
)
