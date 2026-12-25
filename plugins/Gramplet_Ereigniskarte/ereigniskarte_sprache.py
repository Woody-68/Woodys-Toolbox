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
# Übersetzungen (automatisch erzeugt) – Grundsprache Deutsch.
# Die Sprache richtet sich nach der Spracheinstellung von Gramps.
# Fehlt eine Sprache, wird Englisch verwendet.
# Sprachen: Deutsch, Englisch, Französisch, Niederländisch, Polnisch, Tschechisch,
# Italienisch, Spanisch, Schwedisch, Dänisch, Norwegisch, Finnisch, Isländisch,
# Portugiesisch, Ungarisch, Slowenisch
#
import os

try:
    from gramps.gen.const import GRAMPS_LOCALE as _glocale
except Exception:  # außerhalb von Gramps (Tests)
    _glocale = None

# Norwegisch: Bokmål und Nynorsk verwenden dieselbe Tabelle
_GLEICH = {"nn": "nb", "no": "nb"}


def sprache():
    code = getattr(_glocale, "lang", "") or ""
    if not code:
        code = os.environ.get("LANGUAGE") or os.environ.get("LANG") or "de"
    code = code.split(":")[0][:2].lower()
    return _GLEICH.get(code, code)


def _(text):
    """Übersetzt einen deutschen Text in die Sprache von Gramps."""
    lang = sprache()
    if lang == "de":
        return text
    table = TABELLE.get(lang)
    if table is not None and text in table:
        return table[text]
    return TABELLE["en"].get(text, text)


TABELLE = {'en': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Zoom the map so that all events are '
                                                                   'visible',
        '%d Ereignisse auf der Karte': '%d events on the map',
        'Familie einbeziehen': 'Include family',
        'Alle Ereignisse zeigen': 'Show all events',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'The '
                                                                                                            'map '
                                                                                                            'library '
                                                                                                            '(osmgpsmap) '
                                                                                                            'is '
                                                                                                            'not '
                                                                                                            'installed.\n'
                                                                                                            'It '
                                                                                                            'is '
                                                                                                            'part '
                                                                                                            'of '
                                                                                                            'the '
                                                                                                            'Gramps '
                                                                                                            'Geography '
                                                                                                            'view.',
        'Keine aktive Person.': 'No active person.',
        '%d ohne Koordinaten': '%d without coordinates',
        '(ohne Koordinaten)': '(no coordinates)',
        'Schließen': 'Close',
        'Lizenztext …': 'Licence text …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Show version, authors and licence of this '
                                                               'plugin',
        'Die Datei %s fehlt.': 'The file %s is missing.',
        'Anleitung …': 'Manual (German) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'This '
                                                                                                                                   'plugin '
                                                                                                                                   'is '
                                                                                                                                   'free '
                                                                                                                                   'software: '
                                                                                                                                   'you '
                                                                                                                                   'may '
                                                                                                                                   'use, '
                                                                                                                                   'share '
                                                                                                                                   'and '
                                                                                                                                   'change '
                                                                                                                                   'it. '
                                                                                                                                   'It '
                                                                                                                                   'comes '
                                                                                                                                   'without '
                                                                                                                                   'any '
                                                                                                                                   'warranty.',
        'Info …': 'About …',
        'Version': 'Version',
        'Dateien vom': 'Files dated',
        'Autoren': 'Authors',
        'Lizenz': 'Licence',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), '
                                                                   'version 2 or later',
        'Ordner': 'Folder'},
 'fr': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Ajuster la carte pour voir tous les '
                                                                   'événements',
        '%d Ereignisse auf der Karte': '%d événements sur la carte',
        'Familie einbeziehen': 'Inclure la famille',
        'Alle Ereignisse zeigen': 'Afficher tous les événements',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'La '
                                                                                                            'bibliothèque '
                                                                                                            'cartographique '
                                                                                                            '(osmgpsmap) '
                                                                                                            "n'est "
                                                                                                            'pas '
                                                                                                            'installée.\n'
                                                                                                            'Elle '
                                                                                                            'fait '
                                                                                                            'partie '
                                                                                                            'de '
                                                                                                            'la '
                                                                                                            'vue '
                                                                                                            'Géographie '
                                                                                                            'de '
                                                                                                            'Gramps.',
        'Keine aktive Person.': 'Aucune personne active.',
        '%d ohne Koordinaten': '%d sans coordonnées',
        '(ohne Koordinaten)': '(sans coordonnées)',
        'Schließen': 'Fermer',
        'Lizenztext …': 'Texte de la licence …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Afficher la version, les auteurs et la '
                                                               'licence de ce greffon',
        'Die Datei %s fehlt.': 'Le fichier %s est introuvable.',
        'Anleitung …': 'Mode d’emploi (en allemand) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Ce '
                                                                                                                                   'greffon '
                                                                                                                                   'est '
                                                                                                                                   'un '
                                                                                                                                   'logiciel '
                                                                                                                                   'libre '
                                                                                                                                   ': '
                                                                                                                                   'vous '
                                                                                                                                   'pouvez '
                                                                                                                                   'l’utiliser, '
                                                                                                                                   'le '
                                                                                                                                   'partager '
                                                                                                                                   'et '
                                                                                                                                   'le '
                                                                                                                                   'modifier. '
                                                                                                                                   'Il '
                                                                                                                                   'est '
                                                                                                                                   'fourni '
                                                                                                                                   'sans '
                                                                                                                                   'aucune '
                                                                                                                                   'garantie.',
        'Info …': 'À propos …',
        'Version': 'Version',
        'Dateien vom': 'Fichiers du',
        'Autoren': 'Auteurs',
        'Lizenz': 'Licence',
        'GNU General Public License (GPL), Version 2 oder später': 'Licence publique générale GNU (GPL), '
                                                                   'version 2 ou ultérieure',
        'Ordner': 'Dossier'},
 'nl': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Kaart zo instellen dat alle '
                                                                   'gebeurtenissen zichtbaar zijn',
        '%d Ereignisse auf der Karte': '%d gebeurtenissen op de kaart',
        'Familie einbeziehen': 'Gezin meenemen',
        'Alle Ereignisse zeigen': 'Alle gebeurtenissen tonen',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'De '
                                                                                                            'kaartbibliotheek '
                                                                                                            '(osmgpsmap) '
                                                                                                            'is '
                                                                                                            'niet '
                                                                                                            'geïnstalleerd.\n'
                                                                                                            'Ze '
                                                                                                            'hoort '
                                                                                                            'bij '
                                                                                                            'de '
                                                                                                            'Gramps-weergave '
                                                                                                            'Geografie.',
        'Keine aktive Person.': 'Geen actieve persoon.',
        '%d ohne Koordinaten': '%d zonder coördinaten',
        '(ohne Koordinaten)': '(zonder coördinaten)',
        'Schließen': 'Sluiten',
        'Lizenztext …': 'Licentietekst …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Versie, auteurs en licentie van deze plug-in '
                                                               'tonen',
        'Die Datei %s fehlt.': 'Het bestand %s ontbreekt.',
        'Anleitung …': 'Handleiding (Duits) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Deze '
                                                                                                                                   'plug-in '
                                                                                                                                   'is '
                                                                                                                                   'vrije '
                                                                                                                                   'software: '
                                                                                                                                   'u '
                                                                                                                                   'mag '
                                                                                                                                   'hem '
                                                                                                                                   'gebruiken, '
                                                                                                                                   'delen '
                                                                                                                                   'en '
                                                                                                                                   'wijzigen. '
                                                                                                                                   'Er '
                                                                                                                                   'wordt '
                                                                                                                                   'geen '
                                                                                                                                   'enkele '
                                                                                                                                   'garantie '
                                                                                                                                   'gegeven.',
        'Info …': 'Info …',
        'Version': 'Versie',
        'Dateien vom': 'Bestanden van',
        'Autoren': 'Auteurs',
        'Lizenz': 'Licentie',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), versie '
                                                                   '2 of later',
        'Ordner': 'Map'},
 'pl': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Dopasuj mapę, aby widać było wszystkie '
                                                                   'wydarzenia',
        '%d Ereignisse auf der Karte': 'Wydarzenia na mapie: %d',
        'Familie einbeziehen': 'Uwzględnij rodzinę',
        'Alle Ereignisse zeigen': 'Pokaż wszystkie wydarzenia',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'Biblioteka '
                                                                                                            'map '
                                                                                                            '(osmgpsmap) '
                                                                                                            'nie '
                                                                                                            'jest '
                                                                                                            'zainstalowana.\n'
                                                                                                            'Należy '
                                                                                                            'do '
                                                                                                            'widoku '
                                                                                                            'Geografia '
                                                                                                            'w '
                                                                                                            'Gramps.',
        'Keine aktive Person.': 'Brak aktywnej osoby.',
        '%d ohne Koordinaten': 'bez współrzędnych: %d',
        '(ohne Koordinaten)': '(bez współrzędnych)',
        'Schließen': 'Zamknij',
        'Lizenztext …': 'Tekst licencji …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Pokaż wersję, autorów i licencję tej wtyczki',
        'Die Datei %s fehlt.': 'Brak pliku %s.',
        'Anleitung …': 'Instrukcja (po niemiecku) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Ta '
                                                                                                                                   'wtyczka '
                                                                                                                                   'jest '
                                                                                                                                   'wolnym '
                                                                                                                                   'oprogramowaniem: '
                                                                                                                                   'można '
                                                                                                                                   'jej '
                                                                                                                                   'używać, '
                                                                                                                                   'udostępniać '
                                                                                                                                   'ją '
                                                                                                                                   'i '
                                                                                                                                   'zmieniać. '
                                                                                                                                   'Nie '
                                                                                                                                   'jest '
                                                                                                                                   'objęta '
                                                                                                                                   'żadną '
                                                                                                                                   'gwarancją.',
        'Info …': 'Informacje …',
        'Version': 'Wersja',
        'Dateien vom': 'Pliki z dnia',
        'Autoren': 'Autorzy',
        'Lizenz': 'Licencja',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), wersja '
                                                                   '2 lub nowsza',
        'Ordner': 'Folder'},
 'cs': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Nastavit mapu tak, aby byly vidět '
                                                                   'všechny události',
        '%d Ereignisse auf der Karte': 'Události na mapě: %d',
        'Familie einbeziehen': 'Zahrnout rodinu',
        'Alle Ereignisse zeigen': 'Zobrazit všechny události',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'Knihovna '
                                                                                                            'map '
                                                                                                            '(osmgpsmap) '
                                                                                                            'není '
                                                                                                            'nainstalována.\n'
                                                                                                            'Patří '
                                                                                                            'k '
                                                                                                            'pohledu '
                                                                                                            'Geografie '
                                                                                                            'v '
                                                                                                            'Gramps.',
        'Keine aktive Person.': 'Žádná aktivní osoba.',
        '%d ohne Koordinaten': 'bez souřadnic: %d',
        '(ohne Koordinaten)': '(bez souřadnic)',
        'Schließen': 'Zavřít',
        'Lizenztext …': 'Text licence …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Zobrazit verzi, autory a licenci tohoto '
                                                               'doplňku',
        'Die Datei %s fehlt.': 'Soubor %s chybí.',
        'Anleitung …': 'Návod (německy) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Tento '
                                                                                                                                   'doplněk '
                                                                                                                                   'je '
                                                                                                                                   'svobodný '
                                                                                                                                   'software: '
                                                                                                                                   'smíte '
                                                                                                                                   'jej '
                                                                                                                                   'používat, '
                                                                                                                                   'šířit '
                                                                                                                                   'a '
                                                                                                                                   'upravovat. '
                                                                                                                                   'Je '
                                                                                                                                   'poskytován '
                                                                                                                                   'bez '
                                                                                                                                   'jakékoli '
                                                                                                                                   'záruky.',
        'Info …': 'O doplňku …',
        'Version': 'Verze',
        'Dateien vom': 'Soubory ze dne',
        'Autoren': 'Autoři',
        'Lizenz': 'Licence',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), verze '
                                                                   '2 nebo novější',
        'Ordner': 'Složka'},
 'it': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Imposta la mappa in modo che tutti gli '
                                                                   'eventi siano visibili',
        '%d Ereignisse auf der Karte': '%d eventi sulla mappa',
        'Familie einbeziehen': 'Includi famiglia',
        'Alle Ereignisse zeigen': 'Mostra tutti gli eventi',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'La '
                                                                                                            'libreria '
                                                                                                            'delle '
                                                                                                            'mappe '
                                                                                                            '(osmgpsmap) '
                                                                                                            'non '
                                                                                                            'è '
                                                                                                            'installata.\n'
                                                                                                            'Fa '
                                                                                                            'parte '
                                                                                                            'della '
                                                                                                            'vista '
                                                                                                            'Geografia '
                                                                                                            'di '
                                                                                                            'Gramps.',
        'Keine aktive Person.': 'Nessuna persona attiva.',
        '%d ohne Koordinaten': '%d senza coordinate',
        '(ohne Koordinaten)': '(senza coordinate)',
        'Schließen': 'Chiudi',
        'Lizenztext …': 'Testo della licenza …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Mostra versione, autori e licenza di questo '
                                                               'plugin',
        'Die Datei %s fehlt.': 'Manca il file %s.',
        'Anleitung …': 'Istruzioni (in tedesco) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Questo '
                                                                                                                                   'plugin '
                                                                                                                                   'è '
                                                                                                                                   'software '
                                                                                                                                   'libero: '
                                                                                                                                   'potete '
                                                                                                                                   'usarlo, '
                                                                                                                                   'condividerlo '
                                                                                                                                   'e '
                                                                                                                                   'modificarlo. '
                                                                                                                                   'Viene '
                                                                                                                                   'fornito '
                                                                                                                                   'senza '
                                                                                                                                   'alcuna '
                                                                                                                                   'garanzia.',
        'Info …': 'Informazioni …',
        'Version': 'Versione',
        'Dateien vom': 'File del',
        'Autoren': 'Autori',
        'Lizenz': 'Licenza',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), '
                                                                   'versione 2 o successiva',
        'Ordner': 'Cartella'},
 'es': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Ajustar el mapa para que se vean todos '
                                                                   'los eventos',
        '%d Ereignisse auf der Karte': '%d eventos en el mapa',
        'Familie einbeziehen': 'Incluir familia',
        'Alle Ereignisse zeigen': 'Mostrar todos los eventos',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'La '
                                                                                                            'biblioteca '
                                                                                                            'de '
                                                                                                            'mapas '
                                                                                                            '(osmgpsmap) '
                                                                                                            'no '
                                                                                                            'está '
                                                                                                            'instalada.\n'
                                                                                                            'Forma '
                                                                                                            'parte '
                                                                                                            'de '
                                                                                                            'la '
                                                                                                            'vista '
                                                                                                            'Geografía '
                                                                                                            'de '
                                                                                                            'Gramps.',
        'Keine aktive Person.': 'Ninguna persona activa.',
        '%d ohne Koordinaten': '%d sin coordenadas',
        '(ohne Koordinaten)': '(sin coordenadas)',
        'Schließen': 'Cerrar',
        'Lizenztext …': 'Texto de la licencia …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Mostrar versión, autores y licencia de este '
                                                               'complemento',
        'Die Datei %s fehlt.': 'Falta el archivo %s.',
        'Anleitung …': 'Instrucciones (en alemán) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Este '
                                                                                                                                   'complemento '
                                                                                                                                   'es '
                                                                                                                                   'software '
                                                                                                                                   'libre: '
                                                                                                                                   'puede '
                                                                                                                                   'usarlo, '
                                                                                                                                   'compartirlo '
                                                                                                                                   'y '
                                                                                                                                   'modificarlo. '
                                                                                                                                   'Se '
                                                                                                                                   'ofrece '
                                                                                                                                   'sin '
                                                                                                                                   'ninguna '
                                                                                                                                   'garantía.',
        'Info …': 'Acerca de …',
        'Version': 'Versión',
        'Dateien vom': 'Archivos del',
        'Autoren': 'Autores',
        'Lizenz': 'Licencia',
        'GNU General Public License (GPL), Version 2 oder später': 'Licencia Pública General de GNU (GPL), '
                                                                   'versión 2 o posterior',
        'Ordner': 'Carpeta'},
 'sv': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Ställ in kartan så att alla händelser '
                                                                   'syns',
        '%d Ereignisse auf der Karte': '%d händelser på kartan',
        'Familie einbeziehen': 'Ta med familjen',
        'Alle Ereignisse zeigen': 'Visa alla händelser',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'Kartbiblioteket '
                                                                                                            '(osmgpsmap) '
                                                                                                            'är '
                                                                                                            'inte '
                                                                                                            'installerat.\n'
                                                                                                            'Det '
                                                                                                            'hör '
                                                                                                            'till '
                                                                                                            'Gramps '
                                                                                                            'geografivy.',
        'Keine aktive Person.': 'Ingen aktiv person.',
        '%d ohne Koordinaten': '%d utan koordinater',
        '(ohne Koordinaten)': '(utan koordinater)',
        'Schließen': 'Stäng',
        'Lizenztext …': 'Licenstext …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Visa version, upphovspersoner och licens för '
                                                               'insticksmodulen',
        'Die Datei %s fehlt.': 'Filen %s saknas.',
        'Anleitung …': 'Bruksanvisning (på tyska) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Insticksmodulen '
                                                                                                                                   'är '
                                                                                                                                   'fri '
                                                                                                                                   'programvara: '
                                                                                                                                   'du '
                                                                                                                                   'får '
                                                                                                                                   'använda, '
                                                                                                                                   'dela '
                                                                                                                                   'och '
                                                                                                                                   'ändra '
                                                                                                                                   'den. '
                                                                                                                                   'Den '
                                                                                                                                   'levereras '
                                                                                                                                   'utan '
                                                                                                                                   'någon '
                                                                                                                                   'garanti.',
        'Info …': 'Om …',
        'Version': 'Version',
        'Dateien vom': 'Filer från',
        'Autoren': 'Upphovspersoner',
        'Lizenz': 'Licens',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), '
                                                                   'version 2 eller senare',
        'Ordner': 'Mapp'},
 'da': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Indstil kortet, så alle begivenheder er '
                                                                   'synlige',
        '%d Ereignisse auf der Karte': '%d begivenheder på kortet',
        'Familie einbeziehen': 'Medtag familien',
        'Alle Ereignisse zeigen': 'Vis alle begivenheder',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'Kortbiblioteket '
                                                                                                            '(osmgpsmap) '
                                                                                                            'er '
                                                                                                            'ikke '
                                                                                                            'installeret.\n'
                                                                                                            'Det '
                                                                                                            'hører '
                                                                                                            'til '
                                                                                                            "Gramps' "
                                                                                                            'geografivisning.',
        'Keine aktive Person.': 'Ingen aktiv person.',
        '%d ohne Koordinaten': '%d uden koordinater',
        '(ohne Koordinaten)': '(uden koordinater)',
        'Schließen': 'Luk',
        'Lizenztext …': 'Licenstekst …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Vis version, forfattere og licens for dette '
                                                               'plugin',
        'Die Datei %s fehlt.': 'Filen %s mangler.',
        'Anleitung …': 'Vejledning (på tysk) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Dette '
                                                                                                                                   'plugin '
                                                                                                                                   'er '
                                                                                                                                   'fri '
                                                                                                                                   'software: '
                                                                                                                                   'du '
                                                                                                                                   'må '
                                                                                                                                   'bruge, '
                                                                                                                                   'dele '
                                                                                                                                   'og '
                                                                                                                                   'ændre '
                                                                                                                                   'det. '
                                                                                                                                   'Det '
                                                                                                                                   'leveres '
                                                                                                                                   'uden '
                                                                                                                                   'nogen '
                                                                                                                                   'garanti.',
        'Info …': 'Om …',
        'Version': 'Version',
        'Dateien vom': 'Filer fra',
        'Autoren': 'Forfattere',
        'Lizenz': 'Licens',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), '
                                                                   'version 2 eller nyere',
        'Ordner': 'Mappe'},
 'nb': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Still inn kartet slik at alle hendelser '
                                                                   'er synlige',
        '%d Ereignisse auf der Karte': '%d hendelser på kartet',
        'Familie einbeziehen': 'Ta med familien',
        'Alle Ereignisse zeigen': 'Vis alle hendelser',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'Kartbiblioteket '
                                                                                                            '(osmgpsmap) '
                                                                                                            'er '
                                                                                                            'ikke '
                                                                                                            'installert.\n'
                                                                                                            'Det '
                                                                                                            'hører '
                                                                                                            'til '
                                                                                                            "Gramps' "
                                                                                                            'geografivisning.',
        'Keine aktive Person.': 'Ingen aktiv person.',
        '%d ohne Koordinaten': '%d uten koordinater',
        '(ohne Koordinaten)': '(uten koordinater)',
        'Schließen': 'Lukk',
        'Lizenztext …': 'Lisenstekst …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Vis versjon, forfattere og lisens for dette '
                                                               'tillegget',
        'Die Datei %s fehlt.': 'Filen %s mangler.',
        'Anleitung …': 'Veiledning (på tysk) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Dette '
                                                                                                                                   'tillegget '
                                                                                                                                   'er '
                                                                                                                                   'fri '
                                                                                                                                   'programvare: '
                                                                                                                                   'du '
                                                                                                                                   'kan '
                                                                                                                                   'bruke, '
                                                                                                                                   'dele '
                                                                                                                                   'og '
                                                                                                                                   'endre '
                                                                                                                                   'det. '
                                                                                                                                   'Det '
                                                                                                                                   'leveres '
                                                                                                                                   'uten '
                                                                                                                                   'noen '
                                                                                                                                   'garanti.',
        'Info …': 'Om …',
        'Version': 'Versjon',
        'Dateien vom': 'Filer fra',
        'Autoren': 'Forfattere',
        'Lizenz': 'Lisens',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), '
                                                                   'versjon 2 eller nyere',
        'Ordner': 'Mappe'},
 'fi': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Säädä kartta niin, että kaikki '
                                                                   'tapahtumat näkyvät',
        '%d Ereignisse auf der Karte': '%d tapahtumaa kartalla',
        'Familie einbeziehen': 'Ota perhe mukaan',
        'Alle Ereignisse zeigen': 'Näytä kaikki tapahtumat',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'Karttakirjastoa '
                                                                                                            '(osmgpsmap) '
                                                                                                            'ei '
                                                                                                            'ole '
                                                                                                            'asennettu.\n'
                                                                                                            'Se '
                                                                                                            'kuuluu '
                                                                                                            'Grampsin '
                                                                                                            'maantiedenäkymään.',
        'Keine aktive Person.': 'Ei aktiivista henkilöä.',
        '%d ohne Koordinaten': '%d ilman koordinaatteja',
        '(ohne Koordinaten)': '(ilman koordinaatteja)',
        'Schließen': 'Sulje',
        'Lizenztext …': 'Lisenssiteksti …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Näytä tämän liitännäisen versio, tekijät ja '
                                                               'lisenssi',
        'Die Datei %s fehlt.': 'Tiedosto %s puuttuu.',
        'Anleitung …': 'Ohje (saksaksi) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Tämä '
                                                                                                                                   'liitännäinen '
                                                                                                                                   'on '
                                                                                                                                   'vapaa '
                                                                                                                                   'ohjelma: '
                                                                                                                                   'saat '
                                                                                                                                   'käyttää, '
                                                                                                                                   'jakaa '
                                                                                                                                   'ja '
                                                                                                                                   'muuttaa '
                                                                                                                                   'sitä. '
                                                                                                                                   'Sillä '
                                                                                                                                   'ei '
                                                                                                                                   'ole '
                                                                                                                                   'mitään '
                                                                                                                                   'takuuta.',
        'Info …': 'Tietoja …',
        'Version': 'Versio',
        'Dateien vom': 'Tiedostojen päiväys',
        'Autoren': 'Tekijät',
        'Lizenz': 'Lisenssi',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), versio '
                                                                   '2 tai uudempi',
        'Ordner': 'Kansio'},
 'is': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Stilla kortið svo allir atburðir sjáist',
        '%d Ereignisse auf der Karte': '%d atburðir á kortinu',
        'Familie einbeziehen': 'Taka fjölskylduna með',
        'Alle Ereignisse zeigen': 'Sýna alla atburði',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'Kortasafnið '
                                                                                                            '(osmgpsmap) '
                                                                                                            'er '
                                                                                                            'ekki '
                                                                                                            'uppsett.\n'
                                                                                                            'Það '
                                                                                                            'tilheyrir '
                                                                                                            'landfræðisýn '
                                                                                                            'Gramps.',
        'Keine aktive Person.': 'Enginn virkur einstaklingur.',
        '%d ohne Koordinaten': '%d án hnita',
        '(ohne Koordinaten)': '(án hnita)',
        'Schließen': 'Loka',
        'Lizenztext …': 'Leyfistexti …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Sýna útgáfu, höfunda og leyfi þessarar '
                                                               'viðbótar',
        'Die Datei %s fehlt.': 'Skrána %s vantar.',
        'Anleitung …': 'Leiðbeiningar (á þýsku) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Þessi '
                                                                                                                                   'viðbót '
                                                                                                                                   'er '
                                                                                                                                   'frjáls '
                                                                                                                                   'hugbúnaður: '
                                                                                                                                   'þú '
                                                                                                                                   'mátt '
                                                                                                                                   'nota '
                                                                                                                                   'hana, '
                                                                                                                                   'deila '
                                                                                                                                   'henni '
                                                                                                                                   'og '
                                                                                                                                   'breyta. '
                                                                                                                                   'Henni '
                                                                                                                                   'fylgir '
                                                                                                                                   'engin '
                                                                                                                                   'ábyrgð.',
        'Info …': 'Um viðbótina …',
        'Version': 'Útgáfa',
        'Dateien vom': 'Skrár frá',
        'Autoren': 'Höfundar',
        'Lizenz': 'Leyfi',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), útgáfa '
                                                                   '2 eða nýrri',
        'Ordner': 'Mappa'},
 'pt': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Ajustar o mapa para mostrar todos os '
                                                                   'eventos',
        '%d Ereignisse auf der Karte': '%d eventos no mapa',
        'Familie einbeziehen': 'Incluir família',
        'Alle Ereignisse zeigen': 'Mostrar todos os eventos',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'A '
                                                                                                            'biblioteca '
                                                                                                            'de '
                                                                                                            'mapas '
                                                                                                            '(osmgpsmap) '
                                                                                                            'não '
                                                                                                            'está '
                                                                                                            'instalada.\n'
                                                                                                            'Faz '
                                                                                                            'parte '
                                                                                                            'da '
                                                                                                            'vista '
                                                                                                            'Geografia '
                                                                                                            'do '
                                                                                                            'Gramps.',
        'Keine aktive Person.': 'Nenhuma pessoa ativa.',
        '%d ohne Koordinaten': '%d sem coordenadas',
        '(ohne Koordinaten)': '(sem coordenadas)',
        'Schließen': 'Fechar',
        'Lizenztext …': 'Texto da licença …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Mostrar versão, autores e licença deste '
                                                               'plugin',
        'Die Datei %s fehlt.': 'Falta o ficheiro %s.',
        'Anleitung …': 'Instruções (em alemão) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Este '
                                                                                                                                   'plugin '
                                                                                                                                   'é '
                                                                                                                                   'software '
                                                                                                                                   'livre: '
                                                                                                                                   'pode '
                                                                                                                                   'usá-lo, '
                                                                                                                                   'partilhá-lo '
                                                                                                                                   'e '
                                                                                                                                   'alterá-lo. '
                                                                                                                                   'É '
                                                                                                                                   'fornecido '
                                                                                                                                   'sem '
                                                                                                                                   'qualquer '
                                                                                                                                   'garantia.',
        'Info …': 'Sobre …',
        'Version': 'Versão',
        'Dateien vom': 'Ficheiros de',
        'Autoren': 'Autores',
        'Lizenz': 'Licença',
        'GNU General Public License (GPL), Version 2 oder später': 'Licença Pública Geral GNU (GPL), versão '
                                                                   '2 ou posterior',
        'Ordner': 'Pasta'},
 'hu': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'A térkép beállítása, hogy minden esemény '
                                                                   'látsszon',
        '%d Ereignisse auf der Karte': '%d esemény a térképen',
        'Familie einbeziehen': 'Család bevonása',
        'Alle Ereignisse zeigen': 'Minden esemény megjelenítése',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'A '
                                                                                                            'térképkönyvtár '
                                                                                                            '(osmgpsmap) '
                                                                                                            'nincs '
                                                                                                            'telepítve.\n'
                                                                                                            'A '
                                                                                                            'Gramps '
                                                                                                            'Földrajz '
                                                                                                            'nézetéhez '
                                                                                                            'tartozik.',
        'Keine aktive Person.': 'Nincs aktív személy.',
        '%d ohne Koordinaten': '%d koordináták nélkül',
        '(ohne Koordinaten)': '(koordináták nélkül)',
        'Schließen': 'Bezárás',
        'Lizenztext …': 'Licenc szövege …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'A bővítmény verziójának, szerzőinek és '
                                                               'licencének megjelenítése',
        'Die Datei %s fehlt.': 'A(z) %s fájl hiányzik.',
        'Anleitung …': 'Útmutató (németül) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Ez '
                                                                                                                                   'a '
                                                                                                                                   'bővítmény '
                                                                                                                                   'szabad '
                                                                                                                                   'szoftver: '
                                                                                                                                   'használhatja, '
                                                                                                                                   'megoszthatja '
                                                                                                                                   'és '
                                                                                                                                   'módosíthatja. '
                                                                                                                                   'Semmilyen '
                                                                                                                                   'garancia '
                                                                                                                                   'nem '
                                                                                                                                   'jár '
                                                                                                                                   'hozzá.',
        'Info …': 'Névjegy …',
        'Version': 'Verzió',
        'Dateien vom': 'Fájlok dátuma',
        'Autoren': 'Szerzők',
        'Lizenz': 'Licenc',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), 2-es '
                                                                   'vagy újabb verzió',
        'Ordner': 'Mappa'},
 'sl': {'Karte so einstellen, dass alle Ereignisse zu sehen sind': 'Nastavi zemljevid, da so vidni vsi '
                                                                   'dogodki',
        '%d Ereignisse auf der Karte': '%d dogodkov na zemljevidu',
        'Familie einbeziehen': 'Vključi družino',
        'Alle Ereignisse zeigen': 'Pokaži vse dogodke',
        'Die Kartenbibliothek (osmgpsmap) ist nicht installiert.\nSie gehört zur Gramps-Geografieansicht.': 'Knjižnica '
                                                                                                            'zemljevidov '
                                                                                                            '(osmgpsmap) '
                                                                                                            'ni '
                                                                                                            'nameščena.\n'
                                                                                                            'Spada '
                                                                                                            'k '
                                                                                                            'pogledu '
                                                                                                            'Geografija '
                                                                                                            'v '
                                                                                                            'Gramps.',
        'Keine aktive Person.': 'Ni aktivne osebe.',
        '%d ohne Koordinaten': '%d brez koordinat',
        '(ohne Koordinaten)': '(brez koordinat)',
        'Schließen': 'Zapri',
        'Lizenztext …': 'Besedilo licence …',
        'Version, Autoren und Lizenz dieses Plugins anzeigen': 'Pokaži različico, avtorje in licenco tega '
                                                               'vtičnika',
        'Die Datei %s fehlt.': 'Datoteka %s manjka.',
        'Anleitung …': 'Navodila (v nemščini) …',
        'Dieses Plugin ist freie Software: Sie dürfen es benutzen, weitergeben und verändern. Es kommt ohne jede Gewährleistung.': 'Ta '
                                                                                                                                   'vtičnik '
                                                                                                                                   'je '
                                                                                                                                   'prosto '
                                                                                                                                   'programje: '
                                                                                                                                   'lahko '
                                                                                                                                   'ga '
                                                                                                                                   'uporabljate, '
                                                                                                                                   'delite '
                                                                                                                                   'in '
                                                                                                                                   'spreminjate. '
                                                                                                                                   'Na '
                                                                                                                                   'voljo '
                                                                                                                                   'je '
                                                                                                                                   'brez '
                                                                                                                                   'kakršnega '
                                                                                                                                   'koli '
                                                                                                                                   'jamstva.',
        'Info …': 'O vtičniku …',
        'Version': 'Različica',
        'Dateien vom': 'Datoteke z dne',
        'Autoren': 'Avtorji',
        'Lizenz': 'Licenca',
        'GNU General Public License (GPL), Version 2 oder später': 'GNU General Public License (GPL), '
                                                                   'različica 2 ali novejša',
        'Ordner': 'Mapa'}}
