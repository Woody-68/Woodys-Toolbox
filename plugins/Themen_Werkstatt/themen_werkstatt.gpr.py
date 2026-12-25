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
# (Namen und Beschreibungen in der Sprache von Gramps)
#

from gramps.gen.const import GRAMPS_LOCALE as _tw_locale

_tw_lang = (getattr(_tw_locale, "lang", "") or "de")[:2].lower()
_tw_lang = {"nn": "nb", "no": "nb"}.get(_tw_lang, _tw_lang)

# (Hintergrund-Name, Hintergrund-Beschreibung, Werkzeug-Name, Werkzeug-Beschreibung)
_tw_texts = {
    "de": ("Themen-Werkstatt (Automatik)",
           "Stellt beim Themenwechsel die Standardschrift des Themas ein und schaltet auf Wunsch Hell/Dunkel nach Betriebssystem oder Uhrzeit um.",
           "Themen-Werkstatt",
           "Themen mit Vorschau wählen, eigenes Thema zusammenstellen, Hell/Dunkel-Automatik, Etikettfarben anpassen, Symbole passend zum Thema."),
    "en": ("Theme workshop (automatic)",
           "Applies the theme's default font when switching themes and optionally switches light/dark following the operating system or the time of day.",
           "Theme workshop",
           "Choose themes with preview, build your own theme, light/dark automatic, adapt tag colours, icons matching the theme."),
    "fr": ("Atelier des thèmes (automatique)",
           "Applique la police par défaut du thème lors du changement et bascule au choix clair/sombre selon le système ou l'heure.",
           "Atelier des thèmes",
           "Choisir des thèmes avec aperçu, créer son propre thème, clair/sombre automatique, adapter les couleurs des étiquettes, icônes assorties au thème."),
    "nl": ("Themawerkplaats (automatisch)",
           "Stelt bij themawissel het standaardlettertype van het thema in en wisselt desgewenst licht/donker volgens het besturingssysteem of de tijd.",
           "Themawerkplaats",
           "Thema's kiezen met voorbeeld, eigen thema samenstellen, licht/donker-automatiek, labelkleuren aanpassen, pictogrammen passend bij het thema."),
    "pl": ("Warsztat motywów (automatyka)",
           "Przy zmianie motywu ustawia jego domyślną czcionkę i opcjonalnie przełącza jasny/ciemny według systemu lub godziny.",
           "Warsztat motywów",
           "Wybór motywów z podglądem, własny motyw, automatyka jasny/ciemny, dopasowanie kolorów etykiet, ikony dopasowane do motywu."),
    "cs": ("Dílna motivů (automatika)",
           "Při změně motivu nastaví jeho výchozí písmo a volitelně přepíná světlý/tmavý podle systému nebo času.",
           "Dílna motivů",
           "Výběr motivů s náhledem, vlastní motiv, automatika světlý/tmavý, úprava barev štítků, ikony podle motivu."),
    "it": ("Laboratorio dei temi (automatico)",
           "Al cambio di tema imposta il carattere predefinito del tema e, a scelta, passa da chiaro a scuro secondo il sistema operativo o l'ora.",
           "Laboratorio dei temi",
           "Scegliere temi con anteprima, creare un tema proprio, chiaro/scuro automatico, adattare i colori delle etichette, icone abbinate al tema."),
    "es": ("Taller de temas (automático)",
           "Al cambiar de tema aplica su fuente predeterminada y, si se desea, cambia claro/oscuro según el sistema operativo o la hora.",
           "Taller de temas",
           "Elegir temas con vista previa, crear un tema propio, claro/oscuro automático, adaptar los colores de las etiquetas, iconos a juego con el tema."),
    "sv": ("Temaverkstad (automatik)",
           "Använder temats standardtypsnitt vid temabyte och växlar vid behov ljust/mörkt efter operativsystemet eller klockslaget.",
           "Temaverkstad",
           "Välj teman med förhandsvisning, skapa ett eget tema, ljust/mörkt automatiskt, anpassa etikettfärger, ikoner som matchar temat."),
    "da": ("Temaværksted (automatik)",
           "Anvender temaets standardskrifttype ved temaskift og skifter efter ønske lys/mørk efter styresystemet eller klokkeslættet.",
           "Temaværksted",
           "Vælg temaer med forhåndsvisning, lav dit eget tema, lys/mørk automatisk, tilpas etiketfarver, ikoner, der passer til temaet."),
    "nb": ("Temaverksted (automatikk)",
           "Bruker temaets standardskrift ved temabytte og bytter ved behov lys/mørk etter operativsystemet eller klokkeslettet.",
           "Temaverksted",
           "Velg temaer med forhåndsvisning, lag ditt eget tema, lys/mørk automatisk, tilpass etikettfarger, ikoner som passer til temaet."),
    "fi": ("Teemapaja (automatiikka)",
           "Ottaa teeman oletusfontin käyttöön teemaa vaihdettaessa ja vaihtaa halutessa vaalean ja tumman välillä käyttöjärjestelmän tai kellonajan mukaan.",
           "Teemapaja",
           "Valitse teemoja esikatselulla, luo oma teema, vaalea/tumma automaattisesti, sovita tunnisteiden värit, teemaan sopivat kuvakkeet."),
    "is": ("Þemasmiðja (sjálfvirkni)",
           "Notar sjálfgefið letur þemans þegar skipt er um þema og skiptir ef vill milli ljóss og dökks eftir stýrikerfi eða tíma dags.",
           "Þemasmiðja",
           "Veldu þemu með forskoðun, búðu til eigið þema, ljóst/dökkt sjálfkrafa, lagaðu liti merkja, tákn í samræmi við þemað."),
    "pt": ("Oficina de temas (automático)",
           "Ao mudar de tema aplica a letra predefinida do tema e, se desejado, alterna claro/escuro conforme o sistema operativo ou a hora.",
           "Oficina de temas",
           "Escolher temas com pré-visualização, criar um tema próprio, claro/escuro automático, adaptar as cores das etiquetas, ícones a condizer com o tema."),
    "hu": ("Témaműhely (automatika)",
           "Témaváltáskor beállítja a téma alapértelmezett betűtípusát, és igény szerint világos/sötét között vált az operációs rendszer vagy a napszak szerint.",
           "Témaműhely",
           "Témák választása előnézettel, saját téma készítése, világos/sötét automatika, címkeszínek igazítása, a témához illő ikonok."),
    "sl": ("Delavnica tem (samodejno)",
           "Ob menjavi teme uporabi privzeto pisavo teme in po želji preklaplja svetlo/temno glede na operacijski sistem ali uro.",
           "Delavnica tem",
           "Izbira tem s predogledom, lastna tema, samodejno svetlo/temno, prilagoditev barv oznak, ikone, skladne s temo."),
}
_tw = _tw_texts.get(_tw_lang, _tw_texts["en"])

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
    name=_tw[0],
    description=_tw[1],
    version="1.7.1",
    gramps_target_version=_tw_target,
    status=STABLE,
    fname="themen_werkstatt.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    load_on_reg=True,
)

register(
    TOOL,
    id="themenwerkstatt_tool",
    name=_tw[2],
    description=_tw[3],
    version="1.7.1",
    gramps_target_version=_tw_target,
    status=STABLE,
    fname="themen_werkstatt.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    category=_tw_category,
    toolclass="WerkstattTool",
    optionclass="WerkstattToolOptions",
    tool_modes=[TOOL_MODE_GUI],
)
