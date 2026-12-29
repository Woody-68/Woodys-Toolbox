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
# (Name und Beschreibung in der Sprache von Gramps)
#

from gramps.gen.const import GRAMPS_LOCALE as _eb_locale

# In fr, nl, cs, fi und hu heißt schon die Gramps-Ansicht „Pedigree“ so wie
# „Stammbaum“; dort „Gemalter Stammbaum“, denn Ansichten brauchen eigene Namen.
_eb_texts = {
 'de': ('Stammbaum', 'Klassischer Stammbaum als alte Eiche: Mannesstamm vom Stammvater bis zur '
        'Endperson, Geschwister mit Partnern und Nachkommen auf den Ästen, Banner mit dem Familiennamen.'),
 'en': ('Family tree', 'Classic family tree drawn as an old oak: male line from the progenitor to a '
        'chosen descendant, siblings with partners and descendants on the branches, banner with the surname.'),
 'fr': ('Arbre généalogique illustré', 'Arbre généalogique classique en forme de vieux chêne : lignée masculine de l’ancêtre '
        'au descendant choisi, frères et sœurs avec conjoints et descendants sur les branches, bannière au nom de famille.'),
 'nl': ('Geschilderde stamboom', 'Klassieke stamboom als oude eik: mannelijke lijn van stamvader tot gekozen '
        'nakomeling, broers en zussen met partners en nakomelingen op de takken, banier met de familienaam.'),
 'pl': ('Drzewo genealogiczne', 'Klasyczne drzewo genealogiczne jako stary dąb: linia męska od protoplasty do wybranego '
        'potomka, rodzeństwo z małżonkami i potomkami na gałęziach, wstęga z nazwiskiem.'),
 'cs': ('Malovaný rodokmen', 'Klasický rodokmen jako starý dub: mužská linie od praotce po zvoleného potomka, '
        'sourozenci s partnery a potomky na větvích, stuha s příjmením.'),
 'it': ('Albero genealogico', 'Albero genealogico classico come una vecchia quercia: linea maschile dal '
        'capostipite al discendente scelto, fratelli con coniugi e discendenti sui rami, cartiglio con il cognome.'),
 'es': ('Árbol genealógico', 'Árbol genealógico clásico como un viejo roble: línea masculina desde el tronco '
        'familiar hasta el descendiente elegido, hermanos con cónyuges y descendientes en las ramas, estandarte con el apellido.'),
 'sv': ('Släktträd', 'Klassiskt släktträd som en gammal ek: manslinjen från stamfadern till en vald ättling, '
        'syskon med partner och ättlingar på grenarna, banderoll med släktnamnet.'),
 'da': ('Stamtræ', 'Klassisk stamtræ som en gammel eg: mandslinjen fra stamfaderen til en valgt '
        'efterkommer, søskende med partnere og efterkommere på grenene, banner med slægtsnavnet.'),
 'nb': ('Slektstre', 'Klassisk slektstre som en gammel eik: mannslinjen fra stamfaren til en valgt '
        'etterkommer, søsken med partnere og etterkommere på grenene, banner med slektsnavnet.'),
 'fi': ('Maalattu sukupuu', 'Perinteinen sukupuu vanhana tammena: miehinen linja kantaisästä valittuun '
        'jälkeläiseen, sisarukset puolisoineen ja jälkeläisineen oksilla, nauha sukunimellä.'),
 'is': ('Ættartré', 'Hefðbundið ættartré sem gamalt eikartré: karllegg frá ættföður til valins '
        'afkomanda, systkini með mökum og afkomendum á greinunum, borði með ættarnafninu.'),
 'pt': ('Árvore genealógica', 'Árvore genealógica clássica como um velho carvalho: linha masculina do patriarca '
        'até ao descendente escolhido, irmãos com cônjuges e descendentes nos ramos, faixa com o apelido.'),
 'hu': ('Festett családfa', 'Klasszikus családfa öreg tölgyként: férfiág az ősatyától a választott '
        'leszármazottig, testvérek házastársakkal és leszármazottakkal az ágakon, szalag a családnévvel.'),
 'sl': ('Rodovnik', 'Klasični rodovnik kot star hrast: moška linija od praočeta do izbranega potomca, '
        'bratje in sestre s partnerji in potomci na vejah, trak s priimkom.'),
}

_eb_lang = (getattr(_eb_locale, "lang", "") or "de")[:2].lower()
_eb_lang = {"nn": "nb", "no": "nb"}.get(_eb_lang, _eb_lang)
_eb = _eb_texts.get(_eb_lang, _eb_texts["en"])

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
    name=_eb[0],
    description=_eb[1],
    version="0.3.4",
    gramps_target_version=_eb_target,
    status=STABLE,
    fname="eichenbaum_ansicht.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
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
    name=_eb[0],
    description=_eb[1],
    version="0.3.4",
    gramps_target_version=_eb_target,
    status=STABLE,
    fname="eichenbaum_werkzeug.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    category=_eb_category,
    toolclass="EichenbaumOeffnen",
    optionclass="EichenbaumOeffnenOptions",
    tool_modes=[TOOL_MODE_GUI],
)
