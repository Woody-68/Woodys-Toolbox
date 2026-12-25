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


TABELLE = {'en': {'Lesezeichen': 'Bookmark',
        'Zoom': 'Zoom',
        'Stammbaum': 'Family Trees',
        'Bearbeiten': 'Edit',
        'Ansicht': 'View',
        'Hilfe': 'Help',
        'Name': 'Name',
        'Geburtsdatum': 'Birth date',
        'Liste': 'List',
        'Liste, gruppiert': 'List, grouped',
        'Zusammenführen': 'Merge',
        'Nicht vertraulich': 'Not private',
        'Schriftart': 'Font',
        'Ganz zeigen': 'Show all',
        'Ganze Breite': 'Full width',
        'Kartennadel': 'Map pin',
        'Kopieren': 'Copy',
        'Einfügen': 'Paste',
        'Suchen': 'Search',
        'Zurück': 'Back',
        'Nach oben': 'Up',
        'Nach unten': 'Down',
        'Neu': 'New',
        'Öffnen': 'Open',
        'Speichern': 'Save',
        'Drucken': 'Print',
        'Hinweis': 'Information',
        'Frage': 'Question',
        'Schlüssel': 'Key',
        'helle Variante': 'light variant',
        'dunkle Variante': 'dark variant',
        'Etikettfarben an Thema anpassen': 'Adapt tag colours to theme',
        'Etikettfarben wiederherstellen': 'Restore tag colours',
        'Personen': 'People',
        'Beziehungen': 'Relationships',
        'Familien': 'Families',
        'Diagramme': 'Charts',
        'Ereignisse': 'Events',
        'Notizen': 'Notes',
        'Themen-Werkstatt': 'Theme workshop',
        'Mein Thema': 'My theme',
        'Ausgangsthema': 'Starting theme',
        'Rundung der Ecken': 'Corner rounding',
        'Zeilenabstand in Listen': 'Row spacing in lists',
        'Schrift': 'Font',
        'Originalsymbole von Gramps': 'Original Gramps icons',
        'Symbole': 'Icons',
        'Abbrechen': 'Cancel',
        'Bilder': 'Images',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d pictures loaded, %d of them assigned right '
                                                          'away.',
        'Zuordnung aufgehoben.': 'Assignment removed.',
        'Aus – ich schalte selbst um': 'Off – I switch myself',
        'Nach Uhrzeit': 'By time of day',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'The operating system setting cannot be '
                                                                 'read.',
        'für helle Themen': 'for light themes',
        'für dunkle Themen': 'for dark themes',
        'Taufe': 'Baptism',
        'Schließen': 'Close',
        'Zurück zum vorherigen Thema': 'Back to previous theme',
        'Systemschrift': 'System font',
        'Thema: %s': 'Theme: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Open Preferences › Theme (theme is '
                                                                 'applied)',
        'Thema einstellen': 'Apply theme',
        'Als Ausgangsthema für ein eigenes Thema': 'Use as starting point for an own theme',
        'Ordner des Themas öffnen': 'Open theme folder',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'The '
                                                                                                     '“Themes” '
                                                                                                     'addon '
                                                                                                     'is not '
                                                                                                     'installed '
                                                                                                     '– '
                                                                                                     'Preferences '
                                                                                                     'has no '
                                                                                                     '“Theme” '
                                                                                                     'tab.',
        'Hintergrund': 'Background',
        'Listen und Felder': 'Lists and fields',
        'Akzent / Auswahl': 'Accent / selection',
        'Menüleiste': 'Menu bar',
        'Thema anlegen und einstellen': 'Create and apply theme',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'The dark variant is calculated '
                                                                          'automatically from the colours.',
        'Thema „%s“ angelegt in %s': 'Theme “%s” created in %s',
        'Passend zum Thema': 'Matching the theme',
        'Symbole: %s': 'Icons: %s',
        'Jetzt': 'Now',
        'Symbol': 'Icon',
        'Eigenes Bild': 'Own picture',
        'Dateiname': 'File name',
        'Bilder laden …': 'Load pictures …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Please choose an icon on the left and a '
                                                              'picture on the right.',
        'Bild zugeordnet: %s': 'Picture assigned: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Please choose an icon with an own picture on the '
                                                           'left.',
        'Bitte rechts ein Bild wählen.': 'Please choose a picture on the right.',
        'Bild entfernt: %s': 'Picture removed: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': "Apply the theme's default font when "
                                                                        'switching themes',
        'Wie das Betriebssystem (%s)': 'Like the operating system (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'The operating system is currently set '
                                                                    'to “dark”.',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'The operating system is currently set to '
                                                                  '“light”.',
        'Die Automatik prüft jede Minute.': 'The automatic mode checks every minute.',
        'Etikett': 'Tag',
        'Vorschlag': 'Suggestion',
        'Etikettfarben anpassen': 'Adapt tag colours',
        'Ursprüngliche Farben wiederherstellen': 'Restore original colours',
        '%d Etikettfarben angepasst.': '%d tag colours adapted.',
        '%d Etikettfarben wiederhergestellt.': '%d tag colours restored.',
        'Themen': 'Themes',
        'Eigenes Thema': 'Own theme',
        'Eigene Symbole': 'Own icons',
        'Automatik': 'Automatic',
        'Etikettfarben': 'Tag colours',
        'Dunkle Variante': 'Dark variant',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Right-click: Preferences › Theme and more',
        'Im Stil von %s': 'In the style of %s',
        'Hell': 'Light',
        'Dunkel': 'Dark',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Each '
                                                                                                                                                                           'theme '
                                                                                                                                                                           'has '
                                                                                                                                                                           'its '
                                                                                                                                                                           'own '
                                                                                                                                                                           'set '
                                                                                                                                                                           'of '
                                                                                                                                                                           'icons, '
                                                                                                                                                                           'which '
                                                                                                                                                                           'changes '
                                                                                                                                                                           'along '
                                                                                                                                                                           'with '
                                                                                                                                                                           'the '
                                                                                                                                                                           'theme. '
                                                                                                                                                                           'Here '
                                                                                                                                                                           'you '
                                                                                                                                                                           'can '
                                                                                                                                                                           'also '
                                                                                                                                                                           'choose '
                                                                                                                                                                           'one '
                                                                                                                                                                           'set '
                                                                                                                                                                           'permanently; '
                                                                                                                                                                           'it '
                                                                                                                                                                           'then '
                                                                                                                                                                           'stays '
                                                                                                                                                                           'the '
                                                                                                                                                                           'same '
                                                                                                                                                                           'for '
                                                                                                                                                                           'every '
                                                                                                                                                                           'theme.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Maps '
                                                                                                      'that '
                                                                                                      'are '
                                                                                                      'already '
                                                                                                      'open '
                                                                                                      'show '
                                                                                                      'the '
                                                                                                      'new '
                                                                                                      'map '
                                                                                                      'pins '
                                                                                                      'only '
                                                                                                      'after '
                                                                                                      'restarting '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Load '
                                                                                                                                                                                                                                                                                   'your '
                                                                                                                                                                                                                                                                                   'own '
                                                                                                                                                                                                                                                                                   'pictures '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'choose '
                                                                                                                                                                                                                                                                                   'one '
                                                                                                                                                                                                                                                                                   'or '
                                                                                                                                                                                                                                                                                   'more '
                                                                                                                                                                                                                                                                                   'icons '
                                                                                                                                                                                                                                                                                   'on '
                                                                                                                                                                                                                                                                                   'the '
                                                                                                                                                                                                                                                                                   'left, '
                                                                                                                                                                                                                                                                                   'click '
                                                                                                                                                                                                                                                                                   'a '
                                                                                                                                                                                                                                                                                   'picture '
                                                                                                                                                                                                                                                                                   'on '
                                                                                                                                                                                                                                                                                   'the '
                                                                                                                                                                                                                                                                                   'right '
                                                                                                                                                                                                                                                                                   'and '
                                                                                                                                                                                                                                                                                   'assign '
                                                                                                                                                                                                                                                                                   'it. '
                                                                                                                                                                                                                                                                                   'Own '
                                                                                                                                                                                                                                                                                   'icons '
                                                                                                                                                                                                                                                                                   'apply '
                                                                                                                                                                                                                                                                                   'to '
                                                                                                                                                                                                                                                                                   'every '
                                                                                                                                                                                                                                                                                   'theme. '
                                                                                                                                                                                                                                                                                   'If '
                                                                                                                                                                                                                                                                                   'a '
                                                                                                                                                                                                                                                                                   'picture '
                                                                                                                                                                                                                                                                                   'file '
                                                                                                                                                                                                                                                                                   'is '
                                                                                                                                                                                                                                                                                   'named '
                                                                                                                                                                                                                                                                                   'like '
                                                                                                                                                                                                                                                                                   'an '
                                                                                                                                                                                                                                                                                   'icon '
                                                                                                                                                                                                                                                                                   '(e.g. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'it '
                                                                                                                                                                                                                                                                                   'is '
                                                                                                                                                                                                                                                                                   'assigned '
                                                                                                                                                                                                                                                                                   'right '
                                                                                                                                                                                                                                                                                   'away '
                                                                                                                                                                                                                                                                                   'when '
                                                                                                                                                                                                                                                                                   'loading.',
        'Bild entfernen': 'Remove picture',
        'Bild den Symbolen zuordnen': 'Assign picture to icons',
        'Zuordnung aufheben': 'Remove assignment',
        'Nicht lesbar: %s': 'Not readable: %s',
        'Hell/Dunkel automatisch umschalten': 'Switch light/dark automatically',
        'Hell ab': 'Light from',
        'Uhr, dunkel ab': "o'clock, dark from",
        'Uhr': "o'clock",
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Tags '
                                                                                                                                                                                                                                                                                                       'colour '
                                                                                                                                                                                                                                                                                                       'the '
                                                                                                                                                                                                                                                                                                       'text '
                                                                                                                                                                                                                                                                                                       'of '
                                                                                                                                                                                                                                                                                                       'rows '
                                                                                                                                                                                                                                                                                                       'in '
                                                                                                                                                                                                                                                                                                       'the '
                                                                                                                                                                                                                                                                                                       'lists. '
                                                                                                                                                                                                                                                                                                       'Dark '
                                                                                                                                                                                                                                                                                                       'tag '
                                                                                                                                                                                                                                                                                                       'colours '
                                                                                                                                                                                                                                                                                                       'are '
                                                                                                                                                                                                                                                                                                       'hard '
                                                                                                                                                                                                                                                                                                       'to '
                                                                                                                                                                                                                                                                                                       'read '
                                                                                                                                                                                                                                                                                                       'in '
                                                                                                                                                                                                                                                                                                       'a '
                                                                                                                                                                                                                                                                                                       'dark '
                                                                                                                                                                                                                                                                                                       'theme, '
                                                                                                                                                                                                                                                                                                       'light '
                                                                                                                                                                                                                                                                                                       'ones '
                                                                                                                                                                                                                                                                                                       'in '
                                                                                                                                                                                                                                                                                                       'a '
                                                                                                                                                                                                                                                                                                       'light '
                                                                                                                                                                                                                                                                                                       'theme. '
                                                                                                                                                                                                                                                                                                       'Here '
                                                                                                                                                                                                                                                                                                       'all '
                                                                                                                                                                                                                                                                                                       'tag '
                                                                                                                                                                                                                                                                                                       'colours '
                                                                                                                                                                                                                                                                                                       'can '
                                                                                                                                                                                                                                                                                                       'be '
                                                                                                                                                                                                                                                                                                       'adapted '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'the '
                                                                                                                                                                                                                                                                                                       'hue '
                                                                                                                                                                                                                                                                                                       'stays, '
                                                                                                                                                                                                                                                                                                       'only '
                                                                                                                                                                                                                                                                                                       'the '
                                                                                                                                                                                                                                                                                                       'brightness '
                                                                                                                                                                                                                                                                                                       'changes. '
                                                                                                                                                                                                                                                                                                       'The '
                                                                                                                                                                                                                                                                                                       'original '
                                                                                                                                                                                                                                                                                                       'colours '
                                                                                                                                                                                                                                                                                                       'are '
                                                                                                                                                                                                                                                                                                       'saved '
                                                                                                                                                                                                                                                                                                       'beforehand.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Clicking a card applies the theme immediately.',
        'Thema nicht angelegt: %s': 'Theme not created: %s',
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
 'fr': {'Lesezeichen': 'Signet',
        'Zoom': 'Zoom',
        'Stammbaum': 'Arbres familiaux',
        'Bearbeiten': 'Éditer',
        'Ansicht': 'Affichage',
        'Hilfe': 'Aide',
        'Name': 'Nom',
        'Geburtsdatum': 'Date de naissance',
        'Liste': 'Liste',
        'Liste, gruppiert': 'Liste groupée',
        'Zusammenführen': 'Fusionner',
        'Nicht vertraulich': 'Non privé',
        'Schriftart': 'Police',
        'Ganz zeigen': 'Tout afficher',
        'Ganze Breite': 'Toute la largeur',
        'Kartennadel': 'Épingle',
        'Kopieren': 'Copier',
        'Einfügen': 'Coller',
        'Suchen': 'Rechercher',
        'Zurück': 'Retour',
        'Nach oben': 'Vers le haut',
        'Nach unten': 'Vers le bas',
        'Neu': 'Nouveau',
        'Öffnen': 'Ouvrir',
        'Speichern': 'Enregistrer',
        'Drucken': 'Imprimer',
        'Hinweis': 'Information',
        'Frage': 'Question',
        'Schlüssel': 'Clé',
        'helle Variante': 'variante claire',
        'dunkle Variante': 'variante sombre',
        'Etikettfarben an Thema anpassen': 'Adapter les couleurs des étiquettes au thème',
        'Etikettfarben wiederherstellen': 'Restaurer les couleurs des étiquettes',
        'Personen': 'Individus',
        'Beziehungen': 'Relations',
        'Familien': 'Familles',
        'Diagramme': 'Graphiques',
        'Ereignisse': 'Événements',
        'Notizen': 'Notes',
        'Themen-Werkstatt': 'Atelier des thèmes',
        'Mein Thema': 'Mon thème',
        'Ausgangsthema': 'Thème de départ',
        'Rundung der Ecken': 'Arrondi des coins',
        'Zeilenabstand in Listen': 'Interligne des listes',
        'Schrift': 'Police',
        'Originalsymbole von Gramps': "Icônes d'origine de Gramps",
        'Symbole': 'Icônes',
        'Abbrechen': 'Annuler',
        'Bilder': 'Images',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d images chargées, dont %d attribuées aussitôt.',
        'Zuordnung aufgehoben.': 'Attribution supprimée.',
        'Aus – ich schalte selbst um': 'Désactivé – je bascule moi-même',
        'Nach Uhrzeit': "Selon l'heure",
        'Die Einstellung des Betriebssystems ist nicht lesbar.': "Le réglage du système d'exploitation est "
                                                                 'illisible.',
        'für helle Themen': 'pour thèmes clairs',
        'für dunkle Themen': 'pour thèmes sombres',
        'Taufe': 'Baptême',
        'Schließen': 'Fermer',
        'Zurück zum vorherigen Thema': 'Revenir au thème précédent',
        'Systemschrift': 'Police système',
        'Thema: %s': 'Thème : %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Ouvrir Préférences › Thème (le thème est '
                                                                 'appliqué)',
        'Thema einstellen': 'Appliquer le thème',
        'Als Ausgangsthema für ein eigenes Thema': "Utiliser comme base d'un thème personnel",
        'Ordner des Themas öffnen': 'Ouvrir le dossier du thème',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': "L'addon "
                                                                                                     '« '
                                                                                                     'Themes '
                                                                                                     '» '
                                                                                                     "n'est "
                                                                                                     'pas '
                                                                                                     'installé '
                                                                                                     '– les '
                                                                                                     'préférences '
                                                                                                     "n'ont "
                                                                                                     'pas '
                                                                                                     "d'onglet "
                                                                                                     '« '
                                                                                                     'Thème '
                                                                                                     '».',
        'Hintergrund': 'Arrière-plan',
        'Listen und Felder': 'Listes et champs',
        'Akzent / Auswahl': 'Accent / sélection',
        'Menüleiste': 'Barre de menus',
        'Thema anlegen und einstellen': 'Créer et appliquer le thème',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'La variante sombre est calculée '
                                                                          'automatiquement à partir des '
                                                                          'couleurs.',
        'Thema „%s“ angelegt in %s': 'Thème « %s » créé dans %s',
        'Passend zum Thema': 'Assorties au thème',
        'Symbole: %s': 'Icônes : %s',
        'Jetzt': 'Actuel',
        'Symbol': 'Icône',
        'Eigenes Bild': 'Image personnelle',
        'Dateiname': 'Nom de fichier',
        'Bilder laden …': 'Charger des images …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Veuillez choisir une icône à gauche et une '
                                                              'image à droite.',
        'Bild zugeordnet: %s': 'Image attribuée : %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Veuillez choisir à gauche une icône ayant une '
                                                           'image personnelle.',
        'Bitte rechts ein Bild wählen.': 'Veuillez choisir une image à droite.',
        'Bild entfernt: %s': 'Image retirée : %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Appliquer la police par défaut du '
                                                                        'thème lors du changement',
        'Wie das Betriebssystem (%s)': "Comme le système d'exploitation (%s)",
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Le système est actuellement réglé sur « '
                                                                    'sombre ».',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Le système est actuellement réglé sur « '
                                                                  'clair ».',
        'Die Automatik prüft jede Minute.': 'Le mode automatique vérifie chaque minute.',
        'Etikett': 'Étiquette',
        'Vorschlag': 'Proposition',
        'Etikettfarben anpassen': 'Adapter les couleurs des étiquettes',
        'Ursprüngliche Farben wiederherstellen': "Restaurer les couleurs d'origine",
        '%d Etikettfarben angepasst.': "%d couleurs d'étiquettes adaptées.",
        '%d Etikettfarben wiederhergestellt.': "%d couleurs d'étiquettes restaurées.",
        'Themen': 'Thèmes',
        'Eigenes Thema': 'Thème personnel',
        'Eigene Symbole': 'Icônes personnelles',
        'Automatik': 'Automatique',
        'Etikettfarben': 'Couleurs des étiquettes',
        'Dunkle Variante': 'Variante sombre',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Clic droit : Préférences › Thème et plus',
        'Im Stil von %s': 'Dans le style de %s',
        'Hell': 'Clair',
        'Dunkel': 'Sombre',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Chaque '
                                                                                                                                                                           'thème '
                                                                                                                                                                           'possède '
                                                                                                                                                                           'son '
                                                                                                                                                                           'propre '
                                                                                                                                                                           'jeu '
                                                                                                                                                                           "d'icônes, "
                                                                                                                                                                           'qui '
                                                                                                                                                                           'change '
                                                                                                                                                                           'avec '
                                                                                                                                                                           'le '
                                                                                                                                                                           'thème. '
                                                                                                                                                                           'Vous '
                                                                                                                                                                           'pouvez '
                                                                                                                                                                           'aussi '
                                                                                                                                                                           'choisir '
                                                                                                                                                                           'ici '
                                                                                                                                                                           'un '
                                                                                                                                                                           'jeu '
                                                                                                                                                                           'fixe, '
                                                                                                                                                                           'conservé '
                                                                                                                                                                           'avec '
                                                                                                                                                                           'tous '
                                                                                                                                                                           'les '
                                                                                                                                                                           'thèmes.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Les '
                                                                                                      'cartes '
                                                                                                      'déjà '
                                                                                                      'ouvertes '
                                                                                                      "n'affichent "
                                                                                                      'les '
                                                                                                      'nouvelles '
                                                                                                      'épingles '
                                                                                                      "qu'après "
                                                                                                      'un '
                                                                                                      'redémarrage '
                                                                                                      'de '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Chargez '
                                                                                                                                                                                                                                                                                   'vos '
                                                                                                                                                                                                                                                                                   'propres '
                                                                                                                                                                                                                                                                                   'images '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'choisissez '
                                                                                                                                                                                                                                                                                   'une '
                                                                                                                                                                                                                                                                                   'ou '
                                                                                                                                                                                                                                                                                   'plusieurs '
                                                                                                                                                                                                                                                                                   'icônes '
                                                                                                                                                                                                                                                                                   'à '
                                                                                                                                                                                                                                                                                   'gauche, '
                                                                                                                                                                                                                                                                                   'cliquez '
                                                                                                                                                                                                                                                                                   'sur '
                                                                                                                                                                                                                                                                                   'une '
                                                                                                                                                                                                                                                                                   'image '
                                                                                                                                                                                                                                                                                   'à '
                                                                                                                                                                                                                                                                                   'droite '
                                                                                                                                                                                                                                                                                   'et '
                                                                                                                                                                                                                                                                                   'attribuez-la. '
                                                                                                                                                                                                                                                                                   'Les '
                                                                                                                                                                                                                                                                                   'icônes '
                                                                                                                                                                                                                                                                                   'personnelles '
                                                                                                                                                                                                                                                                                   'valent '
                                                                                                                                                                                                                                                                                   'pour '
                                                                                                                                                                                                                                                                                   'tous '
                                                                                                                                                                                                                                                                                   'les '
                                                                                                                                                                                                                                                                                   'thèmes. '
                                                                                                                                                                                                                                                                                   'Si '
                                                                                                                                                                                                                                                                                   'un '
                                                                                                                                                                                                                                                                                   'fichier '
                                                                                                                                                                                                                                                                                   'image '
                                                                                                                                                                                                                                                                                   'porte '
                                                                                                                                                                                                                                                                                   'le '
                                                                                                                                                                                                                                                                                   'nom '
                                                                                                                                                                                                                                                                                   "d'une "
                                                                                                                                                                                                                                                                                   'icône '
                                                                                                                                                                                                                                                                                   '(p. '
                                                                                                                                                                                                                                                                                   'ex. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'il '
                                                                                                                                                                                                                                                                                   'est '
                                                                                                                                                                                                                                                                                   'attribué '
                                                                                                                                                                                                                                                                                   'dès '
                                                                                                                                                                                                                                                                                   'le '
                                                                                                                                                                                                                                                                                   'chargement.',
        'Bild entfernen': "Retirer l'image",
        'Bild den Symbolen zuordnen': "Attribuer l'image aux icônes",
        'Zuordnung aufheben': "Supprimer l'attribution",
        'Nicht lesbar: %s': 'Illisible : %s',
        'Hell/Dunkel automatisch umschalten': 'Basculer clair/sombre automatiquement',
        'Hell ab': 'Clair à partir de',
        'Uhr, dunkel ab': 'h, sombre à partir de',
        'Uhr': 'h',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Les '
                                                                                                                                                                                                                                                                                                       'étiquettes '
                                                                                                                                                                                                                                                                                                       'colorent '
                                                                                                                                                                                                                                                                                                       'le '
                                                                                                                                                                                                                                                                                                       'texte '
                                                                                                                                                                                                                                                                                                       'des '
                                                                                                                                                                                                                                                                                                       'lignes '
                                                                                                                                                                                                                                                                                                       'des '
                                                                                                                                                                                                                                                                                                       'listes. '
                                                                                                                                                                                                                                                                                                       'Les '
                                                                                                                                                                                                                                                                                                       'couleurs '
                                                                                                                                                                                                                                                                                                       'sombres '
                                                                                                                                                                                                                                                                                                       'sont '
                                                                                                                                                                                                                                                                                                       'peu '
                                                                                                                                                                                                                                                                                                       'lisibles '
                                                                                                                                                                                                                                                                                                       'avec '
                                                                                                                                                                                                                                                                                                       'un '
                                                                                                                                                                                                                                                                                                       'thème '
                                                                                                                                                                                                                                                                                                       'sombre, '
                                                                                                                                                                                                                                                                                                       'les '
                                                                                                                                                                                                                                                                                                       'claires '
                                                                                                                                                                                                                                                                                                       'avec '
                                                                                                                                                                                                                                                                                                       'un '
                                                                                                                                                                                                                                                                                                       'thème '
                                                                                                                                                                                                                                                                                                       'clair. '
                                                                                                                                                                                                                                                                                                       'Ici, '
                                                                                                                                                                                                                                                                                                       'toutes '
                                                                                                                                                                                                                                                                                                       'les '
                                                                                                                                                                                                                                                                                                       'couleurs '
                                                                                                                                                                                                                                                                                                       "d'étiquettes "
                                                                                                                                                                                                                                                                                                       'peuvent '
                                                                                                                                                                                                                                                                                                       'être '
                                                                                                                                                                                                                                                                                                       'adaptées '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'la '
                                                                                                                                                                                                                                                                                                       'teinte '
                                                                                                                                                                                                                                                                                                       'reste, '
                                                                                                                                                                                                                                                                                                       'seule '
                                                                                                                                                                                                                                                                                                       'la '
                                                                                                                                                                                                                                                                                                       'luminosité '
                                                                                                                                                                                                                                                                                                       'change. '
                                                                                                                                                                                                                                                                                                       'Les '
                                                                                                                                                                                                                                                                                                       'couleurs '
                                                                                                                                                                                                                                                                                                       "d'origine "
                                                                                                                                                                                                                                                                                                       'sont '
                                                                                                                                                                                                                                                                                                       'sauvegardées '
                                                                                                                                                                                                                                                                                                       'auparavant.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Un clic sur une carte applique le thème '
                                                             'immédiatement.',
        'Thema nicht angelegt: %s': 'Thème non créé : %s',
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
 'nl': {'Lesezeichen': 'Bladwijzer',
        'Zoom': 'Zoom',
        'Stammbaum': 'Stambomen',
        'Bearbeiten': 'Bewerken',
        'Ansicht': 'Beeld',
        'Hilfe': 'Hulp',
        'Name': 'Naam',
        'Geburtsdatum': 'Geboortedatum',
        'Liste': 'Lijst',
        'Liste, gruppiert': 'Lijst, gegroepeerd',
        'Zusammenführen': 'Samenvoegen',
        'Nicht vertraulich': 'Niet privé',
        'Schriftart': 'Lettertype',
        'Ganz zeigen': 'Alles tonen',
        'Ganze Breite': 'Volledige breedte',
        'Kartennadel': 'Kaartspeld',
        'Kopieren': 'Kopiëren',
        'Einfügen': 'Plakken',
        'Suchen': 'Zoeken',
        'Zurück': 'Terug',
        'Nach oben': 'Omhoog',
        'Nach unten': 'Omlaag',
        'Neu': 'Nieuw',
        'Öffnen': 'Openen',
        'Speichern': 'Opslaan',
        'Drucken': 'Afdrukken',
        'Hinweis': 'Informatie',
        'Frage': 'Vraag',
        'Schlüssel': 'Sleutel',
        'helle Variante': 'lichte variant',
        'dunkle Variante': 'donkere variant',
        'Etikettfarben an Thema anpassen': 'Labelkleuren aan thema aanpassen',
        'Etikettfarben wiederherstellen': 'Labelkleuren herstellen',
        'Personen': 'Personen',
        'Beziehungen': 'Relaties',
        'Familien': 'Gezinnen',
        'Diagramme': 'Grafieken',
        'Ereignisse': 'Gebeurtenissen',
        'Notizen': 'Notities',
        'Themen-Werkstatt': 'Themawerkplaats',
        'Mein Thema': 'Mijn thema',
        'Ausgangsthema': 'Uitgangsthema',
        'Rundung der Ecken': 'Afronding van de hoeken',
        'Zeilenabstand in Listen': 'Regelafstand in lijsten',
        'Schrift': 'Lettertype',
        'Originalsymbole von Gramps': 'Originele Gramps-pictogrammen',
        'Symbole': 'Pictogrammen',
        'Abbrechen': 'Annuleren',
        'Bilder': 'Afbeeldingen',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d afbeeldingen geladen, waarvan %d meteen '
                                                          'toegewezen.',
        'Zuordnung aufgehoben.': 'Toewijzing opgeheven.',
        'Aus – ich schalte selbst um': 'Uit – ik schakel zelf',
        'Nach Uhrzeit': 'Op tijdstip',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'De instelling van het besturingssysteem is '
                                                                 'niet leesbaar.',
        'für helle Themen': "voor lichte thema's",
        'für dunkle Themen': "voor donkere thema's",
        'Taufe': 'Doop',
        'Schließen': 'Sluiten',
        'Zurück zum vorherigen Thema': 'Terug naar het vorige thema',
        'Systemschrift': 'Systeemlettertype',
        'Thema: %s': 'Thema: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Voorkeuren › Thema openen (thema wordt '
                                                                 'ingesteld)',
        'Thema einstellen': 'Thema instellen',
        'Als Ausgangsthema für ein eigenes Thema': 'Als basis voor een eigen thema',
        'Ordner des Themas öffnen': 'Map van het thema openen',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'De '
                                                                                                     'add-on '
                                                                                                     '‘Themes’ '
                                                                                                     'is '
                                                                                                     'niet '
                                                                                                     'geïnstalleerd '
                                                                                                     '– de '
                                                                                                     'voorkeuren '
                                                                                                     'hebben '
                                                                                                     'geen '
                                                                                                     'tabblad '
                                                                                                     '‘Thema’.',
        'Hintergrund': 'Achtergrond',
        'Listen und Felder': 'Lijsten en velden',
        'Akzent / Auswahl': 'Accent / selectie',
        'Menüleiste': 'Menubalk',
        'Thema anlegen und einstellen': 'Thema aanmaken en instellen',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'De donkere variant wordt '
                                                                          'automatisch uit de kleuren '
                                                                          'berekend.',
        'Thema „%s“ angelegt in %s': 'Thema ‘%s’ aangemaakt in %s',
        'Passend zum Thema': 'Passend bij het thema',
        'Symbole: %s': 'Pictogrammen: %s',
        'Jetzt': 'Nu',
        'Symbol': 'Pictogram',
        'Eigenes Bild': 'Eigen afbeelding',
        'Dateiname': 'Bestandsnaam',
        'Bilder laden …': 'Afbeeldingen laden …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Kies links een pictogram en rechts een '
                                                              'afbeelding.',
        'Bild zugeordnet: %s': 'Afbeelding toegewezen: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Kies links een pictogram met een eigen '
                                                           'afbeelding.',
        'Bitte rechts ein Bild wählen.': 'Kies rechts een afbeelding.',
        'Bild entfernt: %s': 'Afbeelding verwijderd: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Bij themawissel het '
                                                                        'standaardlettertype van het thema '
                                                                        'instellen',
        'Wie das Betriebssystem (%s)': 'Zoals het besturingssysteem (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Het besturingssysteem staat nu op '
                                                                    '‘donker’.',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Het besturingssysteem staat nu op '
                                                                  '‘licht’.',
        'Die Automatik prüft jede Minute.': 'De automatiek controleert elke minuut.',
        'Etikett': 'Label',
        'Vorschlag': 'Voorstel',
        'Etikettfarben anpassen': 'Labelkleuren aanpassen',
        'Ursprüngliche Farben wiederherstellen': 'Oorspronkelijke kleuren herstellen',
        '%d Etikettfarben angepasst.': '%d labelkleuren aangepast.',
        '%d Etikettfarben wiederhergestellt.': '%d labelkleuren hersteld.',
        'Themen': "Thema's",
        'Eigenes Thema': 'Eigen thema',
        'Eigene Symbole': 'Eigen pictogrammen',
        'Automatik': 'Automatiek',
        'Etikettfarben': 'Labelkleuren',
        'Dunkle Variante': 'Donkere variant',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Rechtsklik: Voorkeuren › Thema en meer',
        'Im Stil von %s': 'In de stijl van %s',
        'Hell': 'Licht',
        'Dunkel': 'Donker',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Bij '
                                                                                                                                                                           'elk '
                                                                                                                                                                           'thema '
                                                                                                                                                                           'hoort '
                                                                                                                                                                           'een '
                                                                                                                                                                           'eigen '
                                                                                                                                                                           'set '
                                                                                                                                                                           'pictogrammen, '
                                                                                                                                                                           'die '
                                                                                                                                                                           'met '
                                                                                                                                                                           'het '
                                                                                                                                                                           'thema '
                                                                                                                                                                           'meewisselt. '
                                                                                                                                                                           'Hier '
                                                                                                                                                                           'kunt '
                                                                                                                                                                           'u '
                                                                                                                                                                           'ook '
                                                                                                                                                                           'een '
                                                                                                                                                                           'vaste '
                                                                                                                                                                           'set '
                                                                                                                                                                           'kiezen, '
                                                                                                                                                                           'die '
                                                                                                                                                                           'dan '
                                                                                                                                                                           'bij '
                                                                                                                                                                           'elk '
                                                                                                                                                                           'thema '
                                                                                                                                                                           'blijft.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Al '
                                                                                                      'geopende '
                                                                                                      'kaarten '
                                                                                                      'tonen '
                                                                                                      'nieuwe '
                                                                                                      'kaartspelden '
                                                                                                      'pas '
                                                                                                      'na '
                                                                                                      'een '
                                                                                                      'herstart '
                                                                                                      'van '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Laad '
                                                                                                                                                                                                                                                                                   'eigen '
                                                                                                                                                                                                                                                                                   'afbeeldingen '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'kies '
                                                                                                                                                                                                                                                                                   'links '
                                                                                                                                                                                                                                                                                   'een '
                                                                                                                                                                                                                                                                                   'of '
                                                                                                                                                                                                                                                                                   'meer '
                                                                                                                                                                                                                                                                                   'pictogrammen, '
                                                                                                                                                                                                                                                                                   'klik '
                                                                                                                                                                                                                                                                                   'rechts '
                                                                                                                                                                                                                                                                                   'op '
                                                                                                                                                                                                                                                                                   'een '
                                                                                                                                                                                                                                                                                   'afbeelding '
                                                                                                                                                                                                                                                                                   'en '
                                                                                                                                                                                                                                                                                   'wijs '
                                                                                                                                                                                                                                                                                   'die '
                                                                                                                                                                                                                                                                                   'toe. '
                                                                                                                                                                                                                                                                                   'Eigen '
                                                                                                                                                                                                                                                                                   'pictogrammen '
                                                                                                                                                                                                                                                                                   'gelden '
                                                                                                                                                                                                                                                                                   'bij '
                                                                                                                                                                                                                                                                                   'elk '
                                                                                                                                                                                                                                                                                   'thema. '
                                                                                                                                                                                                                                                                                   'Heet '
                                                                                                                                                                                                                                                                                   'een '
                                                                                                                                                                                                                                                                                   'afbeeldingsbestand '
                                                                                                                                                                                                                                                                                   'net '
                                                                                                                                                                                                                                                                                   'als '
                                                                                                                                                                                                                                                                                   'een '
                                                                                                                                                                                                                                                                                   'pictogram '
                                                                                                                                                                                                                                                                                   '(bijv. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'dan '
                                                                                                                                                                                                                                                                                   'wordt '
                                                                                                                                                                                                                                                                                   'het '
                                                                                                                                                                                                                                                                                   'bij '
                                                                                                                                                                                                                                                                                   'het '
                                                                                                                                                                                                                                                                                   'laden '
                                                                                                                                                                                                                                                                                   'meteen '
                                                                                                                                                                                                                                                                                   'toegewezen.',
        'Bild entfernen': 'Afbeelding verwijderen',
        'Bild den Symbolen zuordnen': 'Afbeelding aan pictogrammen toewijzen',
        'Zuordnung aufheben': 'Toewijzing opheffen',
        'Nicht lesbar: %s': 'Niet leesbaar: %s',
        'Hell/Dunkel automatisch umschalten': 'Licht/donker automatisch wisselen',
        'Hell ab': 'Licht vanaf',
        'Uhr, dunkel ab': 'uur, donker vanaf',
        'Uhr': 'uur',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Labels '
                                                                                                                                                                                                                                                                                                       'kleuren '
                                                                                                                                                                                                                                                                                                       'de '
                                                                                                                                                                                                                                                                                                       'tekst '
                                                                                                                                                                                                                                                                                                       'van '
                                                                                                                                                                                                                                                                                                       'de '
                                                                                                                                                                                                                                                                                                       'regels '
                                                                                                                                                                                                                                                                                                       'in '
                                                                                                                                                                                                                                                                                                       'de '
                                                                                                                                                                                                                                                                                                       'lijsten. '
                                                                                                                                                                                                                                                                                                       'Donkere '
                                                                                                                                                                                                                                                                                                       'labelkleuren '
                                                                                                                                                                                                                                                                                                       'zijn '
                                                                                                                                                                                                                                                                                                       'in '
                                                                                                                                                                                                                                                                                                       'een '
                                                                                                                                                                                                                                                                                                       'donker '
                                                                                                                                                                                                                                                                                                       'thema '
                                                                                                                                                                                                                                                                                                       'slecht '
                                                                                                                                                                                                                                                                                                       'leesbaar, '
                                                                                                                                                                                                                                                                                                       'lichte '
                                                                                                                                                                                                                                                                                                       'in '
                                                                                                                                                                                                                                                                                                       'een '
                                                                                                                                                                                                                                                                                                       'licht '
                                                                                                                                                                                                                                                                                                       'thema. '
                                                                                                                                                                                                                                                                                                       'Hier '
                                                                                                                                                                                                                                                                                                       'kunnen '
                                                                                                                                                                                                                                                                                                       'alle '
                                                                                                                                                                                                                                                                                                       'labelkleuren '
                                                                                                                                                                                                                                                                                                       'passend '
                                                                                                                                                                                                                                                                                                       'worden '
                                                                                                                                                                                                                                                                                                       'gemaakt '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'de '
                                                                                                                                                                                                                                                                                                       'tint '
                                                                                                                                                                                                                                                                                                       'blijft, '
                                                                                                                                                                                                                                                                                                       'alleen '
                                                                                                                                                                                                                                                                                                       'de '
                                                                                                                                                                                                                                                                                                       'helderheid '
                                                                                                                                                                                                                                                                                                       'verandert. '
                                                                                                                                                                                                                                                                                                       'De '
                                                                                                                                                                                                                                                                                                       'oorspronkelijke '
                                                                                                                                                                                                                                                                                                       'kleuren '
                                                                                                                                                                                                                                                                                                       'worden '
                                                                                                                                                                                                                                                                                                       'eerst '
                                                                                                                                                                                                                                                                                                       'bewaard.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Klik op een kaart om het thema meteen in te '
                                                             'stellen.',
        'Thema nicht angelegt: %s': 'Thema niet aangemaakt: %s',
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
 'pl': {'Lesezeichen': 'Zakładka',
        'Zoom': 'Powiększenie',
        'Stammbaum': 'Drzewa',
        'Bearbeiten': 'Edycja',
        'Ansicht': 'Widok',
        'Hilfe': 'Pomoc',
        'Name': 'Nazwisko',
        'Geburtsdatum': 'Data urodzenia',
        'Liste': 'Lista',
        'Liste, gruppiert': 'Lista zgrupowana',
        'Zusammenführen': 'Scal',
        'Nicht vertraulich': 'Nieprywatne',
        'Schriftart': 'Czcionka',
        'Ganz zeigen': 'Pokaż całość',
        'Ganze Breite': 'Cała szerokość',
        'Kartennadel': 'Pinezka',
        'Kopieren': 'Kopiuj',
        'Einfügen': 'Wklej',
        'Suchen': 'Szukaj',
        'Zurück': 'Wstecz',
        'Nach oben': 'W górę',
        'Nach unten': 'W dół',
        'Neu': 'Nowy',
        'Öffnen': 'Otwórz',
        'Speichern': 'Zapisz',
        'Drucken': 'Drukuj',
        'Hinweis': 'Informacja',
        'Frage': 'Pytanie',
        'Schlüssel': 'Klucz',
        'helle Variante': 'wariant jasny',
        'dunkle Variante': 'wariant ciemny',
        'Etikettfarben an Thema anpassen': 'Dopasuj kolory etykiet do motywu',
        'Etikettfarben wiederherstellen': 'Przywróć kolory etykiet',
        'Personen': 'Osoby',
        'Beziehungen': 'Relacje',
        'Familien': 'Rodziny',
        'Diagramme': 'Wykresy',
        'Ereignisse': 'Wydarzenia',
        'Notizen': 'Notatki',
        'Themen-Werkstatt': 'Warsztat motywów',
        'Mein Thema': 'Mój motyw',
        'Ausgangsthema': 'Motyw bazowy',
        'Rundung der Ecken': 'Zaokrąglenie narożników',
        'Zeilenabstand in Listen': 'Odstęp wierszy w listach',
        'Schrift': 'Czcionka',
        'Originalsymbole von Gramps': 'Oryginalne ikony Gramps',
        'Symbole': 'Ikony',
        'Abbrechen': 'Anuluj',
        'Bilder': 'Obrazy',
        '%d Bilder geladen, %d davon gleich zugeordnet.': 'Wczytano obrazów: %d, od razu przypisano: %d.',
        'Zuordnung aufgehoben.': 'Usunięto przypisanie.',
        'Aus – ich schalte selbst um': 'Wyłączone – przełączam sam',
        'Nach Uhrzeit': 'Według godziny',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'Nie można odczytać ustawienia systemu.',
        'für helle Themen': 'dla jasnych motywów',
        'für dunkle Themen': 'dla ciemnych motywów',
        'Taufe': 'Chrzest',
        'Schließen': 'Zamknij',
        'Zurück zum vorherigen Thema': 'Wróć do poprzedniego motywu',
        'Systemschrift': 'Czcionka systemowa',
        'Thema: %s': 'Motyw: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Otwórz Ustawienia › Motyw (motyw zostanie '
                                                                 'ustawiony)',
        'Thema einstellen': 'Ustaw motyw',
        'Als Ausgangsthema für ein eigenes Thema': 'Jako podstawa własnego motywu',
        'Ordner des Themas öffnen': 'Otwórz folder motywu',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'Dodatek '
                                                                                                     '„Themes” '
                                                                                                     'nie '
                                                                                                     'jest '
                                                                                                     'zainstalowany '
                                                                                                     '– '
                                                                                                     'ustawienia '
                                                                                                     'nie '
                                                                                                     'mają '
                                                                                                     'karty '
                                                                                                     '„Motyw”.',
        'Hintergrund': 'Tło',
        'Listen und Felder': 'Listy i pola',
        'Akzent / Auswahl': 'Akcent / zaznaczenie',
        'Menüleiste': 'Pasek menu',
        'Thema anlegen und einstellen': 'Utwórz i ustaw motyw',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'Wariant ciemny jest obliczany '
                                                                          'automatycznie z kolorów.',
        'Thema „%s“ angelegt in %s': 'Motyw „%s” utworzono w %s',
        'Passend zum Thema': 'Dopasowane do motywu',
        'Symbole: %s': 'Ikony: %s',
        'Jetzt': 'Teraz',
        'Symbol': 'Ikona',
        'Eigenes Bild': 'Własny obraz',
        'Dateiname': 'Nazwa pliku',
        'Bilder laden …': 'Wczytaj obrazy …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Wybierz ikonę po lewej i obraz po prawej.',
        'Bild zugeordnet: %s': 'Przypisano obraz: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Wybierz po lewej ikonę z własnym obrazem.',
        'Bitte rechts ein Bild wählen.': 'Wybierz obraz po prawej.',
        'Bild entfernt: %s': 'Usunięto obraz: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Przy zmianie motywu ustaw jego '
                                                                        'domyślną czcionkę',
        'Wie das Betriebssystem (%s)': 'Jak system operacyjny (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'System jest obecnie ustawiony na '
                                                                    '„ciemny”.',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'System jest obecnie ustawiony na „jasny”.',
        'Die Automatik prüft jede Minute.': 'Automatyka sprawdza co minutę.',
        'Etikett': 'Etykieta',
        'Vorschlag': 'Propozycja',
        'Etikettfarben anpassen': 'Dopasuj kolory etykiet',
        'Ursprüngliche Farben wiederherstellen': 'Przywróć oryginalne kolory',
        '%d Etikettfarben angepasst.': 'Dopasowano kolory etykiet: %d.',
        '%d Etikettfarben wiederhergestellt.': 'Przywrócono kolory etykiet: %d.',
        'Themen': 'Motywy',
        'Eigenes Thema': 'Własny motyw',
        'Eigene Symbole': 'Własne ikony',
        'Automatik': 'Automatyka',
        'Etikettfarben': 'Kolory etykiet',
        'Dunkle Variante': 'Wariant ciemny',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Prawy klik: Ustawienia › Motyw i więcej',
        'Im Stil von %s': 'W stylu %s',
        'Hell': 'Jasny',
        'Dunkel': 'Ciemny',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Każdy '
                                                                                                                                                                           'motyw '
                                                                                                                                                                           'ma '
                                                                                                                                                                           'własny '
                                                                                                                                                                           'zestaw '
                                                                                                                                                                           'ikon, '
                                                                                                                                                                           'który '
                                                                                                                                                                           'zmienia '
                                                                                                                                                                           'się '
                                                                                                                                                                           'razem '
                                                                                                                                                                           'z '
                                                                                                                                                                           'motywem. '
                                                                                                                                                                           'Można '
                                                                                                                                                                           'tu '
                                                                                                                                                                           'także '
                                                                                                                                                                           'wybrać '
                                                                                                                                                                           'na '
                                                                                                                                                                           'stałe '
                                                                                                                                                                           'jeden '
                                                                                                                                                                           'zestaw, '
                                                                                                                                                                           'który '
                                                                                                                                                                           'pozostanie '
                                                                                                                                                                           'przy '
                                                                                                                                                                           'każdym '
                                                                                                                                                                           'motywie.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Już '
                                                                                                      'otwarte '
                                                                                                      'mapy '
                                                                                                      'pokażą '
                                                                                                      'nowe '
                                                                                                      'pinezki '
                                                                                                      'dopiero '
                                                                                                      'po '
                                                                                                      'ponownym '
                                                                                                      'uruchomieniu '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Wczytaj '
                                                                                                                                                                                                                                                                                   'własne '
                                                                                                                                                                                                                                                                                   'obrazy '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'wybierz '
                                                                                                                                                                                                                                                                                   'po '
                                                                                                                                                                                                                                                                                   'lewej '
                                                                                                                                                                                                                                                                                   'jedną '
                                                                                                                                                                                                                                                                                   'lub '
                                                                                                                                                                                                                                                                                   'więcej '
                                                                                                                                                                                                                                                                                   'ikon, '
                                                                                                                                                                                                                                                                                   'kliknij '
                                                                                                                                                                                                                                                                                   'obraz '
                                                                                                                                                                                                                                                                                   'po '
                                                                                                                                                                                                                                                                                   'prawej '
                                                                                                                                                                                                                                                                                   'i '
                                                                                                                                                                                                                                                                                   'przypisz '
                                                                                                                                                                                                                                                                                   'go. '
                                                                                                                                                                                                                                                                                   'Własne '
                                                                                                                                                                                                                                                                                   'ikony '
                                                                                                                                                                                                                                                                                   'obowiązują '
                                                                                                                                                                                                                                                                                   'przy '
                                                                                                                                                                                                                                                                                   'każdym '
                                                                                                                                                                                                                                                                                   'motywie. '
                                                                                                                                                                                                                                                                                   'Jeśli '
                                                                                                                                                                                                                                                                                   'plik '
                                                                                                                                                                                                                                                                                   'obrazu '
                                                                                                                                                                                                                                                                                   'nazywa '
                                                                                                                                                                                                                                                                                   'się '
                                                                                                                                                                                                                                                                                   'tak '
                                                                                                                                                                                                                                                                                   'jak '
                                                                                                                                                                                                                                                                                   'ikona '
                                                                                                                                                                                                                                                                                   '(np. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'zostanie '
                                                                                                                                                                                                                                                                                   'przypisany '
                                                                                                                                                                                                                                                                                   'od '
                                                                                                                                                                                                                                                                                   'razu '
                                                                                                                                                                                                                                                                                   'przy '
                                                                                                                                                                                                                                                                                   'wczytaniu.',
        'Bild entfernen': 'Usuń obraz',
        'Bild den Symbolen zuordnen': 'Przypisz obraz do ikon',
        'Zuordnung aufheben': 'Usuń przypisanie',
        'Nicht lesbar: %s': 'Nie można odczytać: %s',
        'Hell/Dunkel automatisch umschalten': 'Automatycznie przełączaj jasny/ciemny',
        'Hell ab': 'Jasny od',
        'Uhr, dunkel ab': 'godz., ciemny od',
        'Uhr': 'godz.',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Etykiety '
                                                                                                                                                                                                                                                                                                       'kolorują '
                                                                                                                                                                                                                                                                                                       'tekst '
                                                                                                                                                                                                                                                                                                       'wierszy '
                                                                                                                                                                                                                                                                                                       'w '
                                                                                                                                                                                                                                                                                                       'listach. '
                                                                                                                                                                                                                                                                                                       'Ciemne '
                                                                                                                                                                                                                                                                                                       'kolory '
                                                                                                                                                                                                                                                                                                       'są '
                                                                                                                                                                                                                                                                                                       'słabo '
                                                                                                                                                                                                                                                                                                       'czytelne '
                                                                                                                                                                                                                                                                                                       'w '
                                                                                                                                                                                                                                                                                                       'ciemnym '
                                                                                                                                                                                                                                                                                                       'motywie, '
                                                                                                                                                                                                                                                                                                       'jasne '
                                                                                                                                                                                                                                                                                                       'w '
                                                                                                                                                                                                                                                                                                       'jasnym. '
                                                                                                                                                                                                                                                                                                       'Tutaj '
                                                                                                                                                                                                                                                                                                       'można '
                                                                                                                                                                                                                                                                                                       'dopasować '
                                                                                                                                                                                                                                                                                                       'wszystkie '
                                                                                                                                                                                                                                                                                                       'kolory '
                                                                                                                                                                                                                                                                                                       'etykiet '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'odcień '
                                                                                                                                                                                                                                                                                                       'pozostaje, '
                                                                                                                                                                                                                                                                                                       'zmienia '
                                                                                                                                                                                                                                                                                                       'się '
                                                                                                                                                                                                                                                                                                       'tylko '
                                                                                                                                                                                                                                                                                                       'jasność. '
                                                                                                                                                                                                                                                                                                       'Oryginalne '
                                                                                                                                                                                                                                                                                                       'kolory '
                                                                                                                                                                                                                                                                                                       'są '
                                                                                                                                                                                                                                                                                                       'wcześniej '
                                                                                                                                                                                                                                                                                                       'zapisywane.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Kliknięcie karty od razu ustawia motyw.',
        'Thema nicht angelegt: %s': 'Nie utworzono motywu: %s',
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
 'cs': {'Lesezeichen': 'Záložka',
        'Zoom': 'Přiblížení',
        'Stammbaum': 'Rodokmeny',
        'Bearbeiten': 'Upravit',
        'Ansicht': 'Zobrazit',
        'Hilfe': 'Nápověda',
        'Name': 'Jméno',
        'Geburtsdatum': 'Datum narození',
        'Liste': 'Seznam',
        'Liste, gruppiert': 'Seskupený seznam',
        'Zusammenführen': 'Sloučit',
        'Nicht vertraulich': 'Není soukromé',
        'Schriftart': 'Písmo',
        'Ganz zeigen': 'Zobrazit vše',
        'Ganze Breite': 'Celá šířka',
        'Kartennadel': 'Špendlík',
        'Kopieren': 'Kopírovat',
        'Einfügen': 'Vložit',
        'Suchen': 'Hledat',
        'Zurück': 'Zpět',
        'Nach oben': 'Nahoru',
        'Nach unten': 'Dolů',
        'Neu': 'Nový',
        'Öffnen': 'Otevřít',
        'Speichern': 'Uložit',
        'Drucken': 'Tisk',
        'Hinweis': 'Informace',
        'Frage': 'Otázka',
        'Schlüssel': 'Klíč',
        'helle Variante': 'světlá varianta',
        'dunkle Variante': 'tmavá varianta',
        'Etikettfarben an Thema anpassen': 'Přizpůsobit barvy štítků motivu',
        'Etikettfarben wiederherstellen': 'Obnovit barvy štítků',
        'Personen': 'Osoby',
        'Beziehungen': 'Vztahy',
        'Familien': 'Rodiny',
        'Diagramme': 'Grafy',
        'Ereignisse': 'Události',
        'Notizen': 'Poznámky',
        'Themen-Werkstatt': 'Dílna motivů',
        'Mein Thema': 'Můj motiv',
        'Ausgangsthema': 'Výchozí motiv',
        'Rundung der Ecken': 'Zaoblení rohů',
        'Zeilenabstand in Listen': 'Řádkování v seznamech',
        'Schrift': 'Písmo',
        'Originalsymbole von Gramps': 'Původní ikony Gramps',
        'Symbole': 'Ikony',
        'Abbrechen': 'Zrušit',
        'Bilder': 'Obrázky',
        '%d Bilder geladen, %d davon gleich zugeordnet.': 'Načteno obrázků: %d, z toho hned přiřazeno: %d.',
        'Zuordnung aufgehoben.': 'Přiřazení zrušeno.',
        'Aus – ich schalte selbst um': 'Vypnuto – přepínám sám',
        'Nach Uhrzeit': 'Podle času',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'Nastavení operačního systému nelze '
                                                                 'přečíst.',
        'für helle Themen': 'pro světlé motivy',
        'für dunkle Themen': 'pro tmavé motivy',
        'Taufe': 'Křest',
        'Schließen': 'Zavřít',
        'Zurück zum vorherigen Thema': 'Zpět na předchozí motiv',
        'Systemschrift': 'Systémové písmo',
        'Thema: %s': 'Motiv: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Otevřít Předvolby › Motiv (motiv se '
                                                                 'nastaví)',
        'Thema einstellen': 'Nastavit motiv',
        'Als Ausgangsthema für ein eigenes Thema': 'Jako výchozí pro vlastní motiv',
        'Ordner des Themas öffnen': 'Otevřít složku motivu',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'Doplněk '
                                                                                                     '„Themes“ '
                                                                                                     'není '
                                                                                                     'nainstalován '
                                                                                                     '– '
                                                                                                     'předvolby '
                                                                                                     'nemají '
                                                                                                     'kartu '
                                                                                                     '„Motiv“.',
        'Hintergrund': 'Pozadí',
        'Listen und Felder': 'Seznamy a pole',
        'Akzent / Auswahl': 'Zvýraznění / výběr',
        'Menüleiste': 'Panel nabídek',
        'Thema anlegen und einstellen': 'Vytvořit a nastavit motiv',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'Tmavá varianta se z barev '
                                                                          'vypočítá automaticky.',
        'Thema „%s“ angelegt in %s': 'Motiv „%s“ vytvořen v %s',
        'Passend zum Thema': 'Podle motivu',
        'Symbole: %s': 'Ikony: %s',
        'Jetzt': 'Nyní',
        'Symbol': 'Ikona',
        'Eigenes Bild': 'Vlastní obrázek',
        'Dateiname': 'Název souboru',
        'Bilder laden …': 'Načíst obrázky …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Vyberte vlevo ikonu a vpravo obrázek.',
        'Bild zugeordnet: %s': 'Obrázek přiřazen: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Vyberte vlevo ikonu s vlastním obrázkem.',
        'Bitte rechts ein Bild wählen.': 'Vyberte vpravo obrázek.',
        'Bild entfernt: %s': 'Obrázek odebrán: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Při změně motivu nastavit jeho '
                                                                        'výchozí písmo',
        'Wie das Betriebssystem (%s)': 'Podle operačního systému (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Operační systém je nyní nastaven na '
                                                                    '„tmavý“.',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Operační systém je nyní nastaven na '
                                                                  '„světlý“.',
        'Die Automatik prüft jede Minute.': 'Automatika kontroluje každou minutu.',
        'Etikett': 'Štítek',
        'Vorschlag': 'Návrh',
        'Etikettfarben anpassen': 'Přizpůsobit barvy štítků',
        'Ursprüngliche Farben wiederherstellen': 'Obnovit původní barvy',
        '%d Etikettfarben angepasst.': 'Upraveno barev štítků: %d.',
        '%d Etikettfarben wiederhergestellt.': 'Obnoveno barev štítků: %d.',
        'Themen': 'Motivy',
        'Eigenes Thema': 'Vlastní motiv',
        'Eigene Symbole': 'Vlastní ikony',
        'Automatik': 'Automatika',
        'Etikettfarben': 'Barvy štítků',
        'Dunkle Variante': 'Tmavá varianta',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Pravý klik: Předvolby › Motiv a další',
        'Im Stil von %s': 'Ve stylu %s',
        'Hell': 'Světlý',
        'Dunkel': 'Tmavý',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Každý '
                                                                                                                                                                           'motiv '
                                                                                                                                                                           'má '
                                                                                                                                                                           'vlastní '
                                                                                                                                                                           'sadu '
                                                                                                                                                                           'ikon, '
                                                                                                                                                                           'která '
                                                                                                                                                                           'se '
                                                                                                                                                                           'mění '
                                                                                                                                                                           'spolu '
                                                                                                                                                                           's '
                                                                                                                                                                           'motivem. '
                                                                                                                                                                           'Zde '
                                                                                                                                                                           'lze '
                                                                                                                                                                           'také '
                                                                                                                                                                           'zvolit '
                                                                                                                                                                           'jednu '
                                                                                                                                                                           'sadu '
                                                                                                                                                                           'napevno, '
                                                                                                                                                                           'která '
                                                                                                                                                                           'pak '
                                                                                                                                                                           'zůstane '
                                                                                                                                                                           'u '
                                                                                                                                                                           'každého '
                                                                                                                                                                           'motivu.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Již '
                                                                                                      'otevřené '
                                                                                                      'mapy '
                                                                                                      'zobrazí '
                                                                                                      'nové '
                                                                                                      'špendlíky '
                                                                                                      'až po '
                                                                                                      'restartu '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Načtěte '
                                                                                                                                                                                                                                                                                   'vlastní '
                                                                                                                                                                                                                                                                                   'obrázky '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'vlevo '
                                                                                                                                                                                                                                                                                   'vyberte '
                                                                                                                                                                                                                                                                                   'jednu '
                                                                                                                                                                                                                                                                                   'nebo '
                                                                                                                                                                                                                                                                                   'více '
                                                                                                                                                                                                                                                                                   'ikon, '
                                                                                                                                                                                                                                                                                   'vpravo '
                                                                                                                                                                                                                                                                                   'klikněte '
                                                                                                                                                                                                                                                                                   'na '
                                                                                                                                                                                                                                                                                   'obrázek '
                                                                                                                                                                                                                                                                                   'a '
                                                                                                                                                                                                                                                                                   'přiřaďte '
                                                                                                                                                                                                                                                                                   'ho. '
                                                                                                                                                                                                                                                                                   'Vlastní '
                                                                                                                                                                                                                                                                                   'ikony '
                                                                                                                                                                                                                                                                                   'platí '
                                                                                                                                                                                                                                                                                   'u '
                                                                                                                                                                                                                                                                                   'každého '
                                                                                                                                                                                                                                                                                   'motivu. '
                                                                                                                                                                                                                                                                                   'Jmenuje-li '
                                                                                                                                                                                                                                                                                   'se '
                                                                                                                                                                                                                                                                                   'soubor '
                                                                                                                                                                                                                                                                                   'obrázku '
                                                                                                                                                                                                                                                                                   'jako '
                                                                                                                                                                                                                                                                                   'ikona '
                                                                                                                                                                                                                                                                                   '(např. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'přiřadí '
                                                                                                                                                                                                                                                                                   'se '
                                                                                                                                                                                                                                                                                   'hned '
                                                                                                                                                                                                                                                                                   'při '
                                                                                                                                                                                                                                                                                   'načtení.',
        'Bild entfernen': 'Odebrat obrázek',
        'Bild den Symbolen zuordnen': 'Přiřadit obrázek ikonám',
        'Zuordnung aufheben': 'Zrušit přiřazení',
        'Nicht lesbar: %s': 'Nelze přečíst: %s',
        'Hell/Dunkel automatisch umschalten': 'Automaticky přepínat světlý/tmavý',
        'Hell ab': 'Světlý od',
        'Uhr, dunkel ab': 'h, tmavý od',
        'Uhr': 'h',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Štítky '
                                                                                                                                                                                                                                                                                                       'obarvují '
                                                                                                                                                                                                                                                                                                       'text '
                                                                                                                                                                                                                                                                                                       'řádků '
                                                                                                                                                                                                                                                                                                       'v '
                                                                                                                                                                                                                                                                                                       'seznamech. '
                                                                                                                                                                                                                                                                                                       'Tmavé '
                                                                                                                                                                                                                                                                                                       'barvy '
                                                                                                                                                                                                                                                                                                       'jsou '
                                                                                                                                                                                                                                                                                                       'v '
                                                                                                                                                                                                                                                                                                       'tmavém '
                                                                                                                                                                                                                                                                                                       'motivu '
                                                                                                                                                                                                                                                                                                       'špatně '
                                                                                                                                                                                                                                                                                                       'čitelné, '
                                                                                                                                                                                                                                                                                                       'světlé '
                                                                                                                                                                                                                                                                                                       've '
                                                                                                                                                                                                                                                                                                       'světlém. '
                                                                                                                                                                                                                                                                                                       'Zde '
                                                                                                                                                                                                                                                                                                       'lze '
                                                                                                                                                                                                                                                                                                       'všechny '
                                                                                                                                                                                                                                                                                                       'barvy '
                                                                                                                                                                                                                                                                                                       'štítků '
                                                                                                                                                                                                                                                                                                       'upravit '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'odstín '
                                                                                                                                                                                                                                                                                                       'zůstane, '
                                                                                                                                                                                                                                                                                                       'změní '
                                                                                                                                                                                                                                                                                                       'se '
                                                                                                                                                                                                                                                                                                       'jen '
                                                                                                                                                                                                                                                                                                       'jas. '
                                                                                                                                                                                                                                                                                                       'Původní '
                                                                                                                                                                                                                                                                                                       'barvy '
                                                                                                                                                                                                                                                                                                       'se '
                                                                                                                                                                                                                                                                                                       'předem '
                                                                                                                                                                                                                                                                                                       'uloží.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Kliknutím na kartu se motiv ihned nastaví.',
        'Thema nicht angelegt: %s': 'Motiv nebyl vytvořen: %s',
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
 'it': {'Lesezeichen': 'Segnalibro',
        'Zoom': 'Zoom',
        'Stammbaum': 'Alberi',
        'Bearbeiten': 'Modifica',
        'Ansicht': 'Visualizza',
        'Hilfe': 'Aiuto',
        'Name': 'Nome',
        'Geburtsdatum': 'Data di nascita',
        'Liste': 'Elenco',
        'Liste, gruppiert': 'Elenco raggruppato',
        'Zusammenführen': 'Unisci',
        'Nicht vertraulich': 'Non privato',
        'Schriftart': 'Carattere',
        'Ganz zeigen': 'Mostra tutto',
        'Ganze Breite': 'Larghezza intera',
        'Kartennadel': 'Segnaposto',
        'Kopieren': 'Copia',
        'Einfügen': 'Incolla',
        'Suchen': 'Cerca',
        'Zurück': 'Indietro',
        'Nach oben': 'Su',
        'Nach unten': 'Giù',
        'Neu': 'Nuovo',
        'Öffnen': 'Apri',
        'Speichern': 'Salva',
        'Drucken': 'Stampa',
        'Hinweis': 'Informazione',
        'Frage': 'Domanda',
        'Schlüssel': 'Chiave',
        'helle Variante': 'variante chiara',
        'dunkle Variante': 'variante scura',
        'Etikettfarben an Thema anpassen': 'Adatta i colori delle etichette al tema',
        'Etikettfarben wiederherstellen': 'Ripristina i colori delle etichette',
        'Personen': 'Persone',
        'Beziehungen': 'Relazioni',
        'Familien': 'Famiglie',
        'Diagramme': 'Grafici',
        'Ereignisse': 'Eventi',
        'Notizen': 'Note',
        'Themen-Werkstatt': 'Laboratorio dei temi',
        'Mein Thema': 'Il mio tema',
        'Ausgangsthema': 'Tema di partenza',
        'Rundung der Ecken': 'Arrotondamento degli angoli',
        'Zeilenabstand in Listen': 'Spaziatura delle righe negli elenchi',
        'Schrift': 'Carattere',
        'Originalsymbole von Gramps': 'Icone originali di Gramps',
        'Symbole': 'Icone',
        'Abbrechen': 'Annulla',
        'Bilder': 'Immagini',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d immagini caricate, %d delle quali assegnate '
                                                          'subito.',
        'Zuordnung aufgehoben.': 'Assegnazione rimossa.',
        'Aus – ich schalte selbst um': 'Disattivato – cambio io',
        'Nach Uhrzeit': "In base all'ora",
        'Die Einstellung des Betriebssystems ist nicht lesbar.': "L'impostazione del sistema operativo non è "
                                                                 'leggibile.',
        'für helle Themen': 'per temi chiari',
        'für dunkle Themen': 'per temi scuri',
        'Taufe': 'Battesimo',
        'Schließen': 'Chiudi',
        'Zurück zum vorherigen Thema': 'Torna al tema precedente',
        'Systemschrift': 'Carattere di sistema',
        'Thema: %s': 'Tema: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Apri Preferenze › Tema (il tema viene '
                                                                 'impostato)',
        'Thema einstellen': 'Imposta il tema',
        'Als Ausgangsthema für ein eigenes Thema': 'Come base per un tema personale',
        'Ordner des Themas öffnen': 'Apri la cartella del tema',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': "L'add-on "
                                                                                                     '«Themes» '
                                                                                                     'non è '
                                                                                                     'installato '
                                                                                                     '– le '
                                                                                                     'preferenze '
                                                                                                     'non '
                                                                                                     'hanno '
                                                                                                     'la '
                                                                                                     'scheda '
                                                                                                     '«Tema».',
        'Hintergrund': 'Sfondo',
        'Listen und Felder': 'Elenchi e campi',
        'Akzent / Auswahl': 'Accento / selezione',
        'Menüleiste': 'Barra dei menu',
        'Thema anlegen und einstellen': 'Crea e imposta il tema',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'La variante scura viene calcolata '
                                                                          'automaticamente dai colori.',
        'Thema „%s“ angelegt in %s': 'Tema «%s» creato in %s',
        'Passend zum Thema': 'Abbinate al tema',
        'Symbole: %s': 'Icone: %s',
        'Jetzt': 'Attuale',
        'Symbol': 'Icona',
        'Eigenes Bild': 'Immagine propria',
        'Dateiname': 'Nome del file',
        'Bilder laden …': 'Carica immagini …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': "Scegliere un'icona a sinistra e un'immagine a "
                                                              'destra.',
        'Bild zugeordnet: %s': 'Immagine assegnata: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': "Scegliere a sinistra un'icona con immagine "
                                                           'propria.',
        'Bitte rechts ein Bild wählen.': "Scegliere un'immagine a destra.",
        'Bild entfernt: %s': 'Immagine rimossa: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Al cambio di tema imposta il '
                                                                        'carattere predefinito del tema',
        'Wie das Betriebssystem (%s)': 'Come il sistema operativo (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Il sistema operativo è attualmente '
                                                                    'impostato su «scuro».',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Il sistema operativo è attualmente '
                                                                  'impostato su «chiaro».',
        'Die Automatik prüft jede Minute.': 'La modalità automatica controlla ogni minuto.',
        'Etikett': 'Etichetta',
        'Vorschlag': 'Proposta',
        'Etikettfarben anpassen': 'Adatta i colori delle etichette',
        'Ursprüngliche Farben wiederherstellen': 'Ripristina i colori originali',
        '%d Etikettfarben angepasst.': '%d colori delle etichette adattati.',
        '%d Etikettfarben wiederhergestellt.': '%d colori delle etichette ripristinati.',
        'Themen': 'Temi',
        'Eigenes Thema': 'Tema personale',
        'Eigene Symbole': 'Icone proprie',
        'Automatik': 'Automatico',
        'Etikettfarben': 'Colori delle etichette',
        'Dunkle Variante': 'Variante scura',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Clic destro: Preferenze › Tema e altro',
        'Im Stil von %s': 'Nello stile di %s',
        'Hell': 'Chiaro',
        'Dunkel': 'Scuro',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Ogni '
                                                                                                                                                                           'tema '
                                                                                                                                                                           'ha '
                                                                                                                                                                           'una '
                                                                                                                                                                           'propria '
                                                                                                                                                                           'serie '
                                                                                                                                                                           'di '
                                                                                                                                                                           'icone, '
                                                                                                                                                                           'che '
                                                                                                                                                                           'cambia '
                                                                                                                                                                           'insieme '
                                                                                                                                                                           'al '
                                                                                                                                                                           'tema. '
                                                                                                                                                                           'Qui '
                                                                                                                                                                           'si '
                                                                                                                                                                           'può '
                                                                                                                                                                           'anche '
                                                                                                                                                                           'scegliere '
                                                                                                                                                                           'una '
                                                                                                                                                                           'serie '
                                                                                                                                                                           'fissa, '
                                                                                                                                                                           'che '
                                                                                                                                                                           'resta '
                                                                                                                                                                           'con '
                                                                                                                                                                           'ogni '
                                                                                                                                                                           'tema.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Le '
                                                                                                      'mappe '
                                                                                                      'già '
                                                                                                      'aperte '
                                                                                                      'mostrano '
                                                                                                      'i '
                                                                                                      'nuovi '
                                                                                                      'segnaposto '
                                                                                                      'solo '
                                                                                                      'dopo '
                                                                                                      'il '
                                                                                                      'riavvio '
                                                                                                      'di '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Caricare '
                                                                                                                                                                                                                                                                                   'immagini '
                                                                                                                                                                                                                                                                                   'proprie '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'scegliere '
                                                                                                                                                                                                                                                                                   'a '
                                                                                                                                                                                                                                                                                   'sinistra '
                                                                                                                                                                                                                                                                                   'una '
                                                                                                                                                                                                                                                                                   'o '
                                                                                                                                                                                                                                                                                   'più '
                                                                                                                                                                                                                                                                                   'icone, '
                                                                                                                                                                                                                                                                                   'fare '
                                                                                                                                                                                                                                                                                   'clic '
                                                                                                                                                                                                                                                                                   'su '
                                                                                                                                                                                                                                                                                   "un'immagine "
                                                                                                                                                                                                                                                                                   'a '
                                                                                                                                                                                                                                                                                   'destra '
                                                                                                                                                                                                                                                                                   'e '
                                                                                                                                                                                                                                                                                   'assegnarla. '
                                                                                                                                                                                                                                                                                   'Le '
                                                                                                                                                                                                                                                                                   'icone '
                                                                                                                                                                                                                                                                                   'proprie '
                                                                                                                                                                                                                                                                                   'valgono '
                                                                                                                                                                                                                                                                                   'per '
                                                                                                                                                                                                                                                                                   'ogni '
                                                                                                                                                                                                                                                                                   'tema. '
                                                                                                                                                                                                                                                                                   'Se '
                                                                                                                                                                                                                                                                                   'un '
                                                                                                                                                                                                                                                                                   'file '
                                                                                                                                                                                                                                                                                   'immagine '
                                                                                                                                                                                                                                                                                   'ha '
                                                                                                                                                                                                                                                                                   'il '
                                                                                                                                                                                                                                                                                   'nome '
                                                                                                                                                                                                                                                                                   'di '
                                                                                                                                                                                                                                                                                   "un'icona "
                                                                                                                                                                                                                                                                                   '(ad '
                                                                                                                                                                                                                                                                                   'es. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'viene '
                                                                                                                                                                                                                                                                                   'assegnato '
                                                                                                                                                                                                                                                                                   'subito '
                                                                                                                                                                                                                                                                                   'al '
                                                                                                                                                                                                                                                                                   'caricamento.',
        'Bild entfernen': 'Rimuovi immagine',
        'Bild den Symbolen zuordnen': "Assegna l'immagine alle icone",
        'Zuordnung aufheben': 'Rimuovi assegnazione',
        'Nicht lesbar: %s': 'Non leggibile: %s',
        'Hell/Dunkel automatisch umschalten': 'Cambia chiaro/scuro automaticamente',
        'Hell ab': 'Chiaro dalle',
        'Uhr, dunkel ab': ', scuro dalle',
        'Uhr': '',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Le '
                                                                                                                                                                                                                                                                                                       'etichette '
                                                                                                                                                                                                                                                                                                       'colorano '
                                                                                                                                                                                                                                                                                                       'il '
                                                                                                                                                                                                                                                                                                       'testo '
                                                                                                                                                                                                                                                                                                       'delle '
                                                                                                                                                                                                                                                                                                       'righe '
                                                                                                                                                                                                                                                                                                       'negli '
                                                                                                                                                                                                                                                                                                       'elenchi. '
                                                                                                                                                                                                                                                                                                       'I '
                                                                                                                                                                                                                                                                                                       'colori '
                                                                                                                                                                                                                                                                                                       'scuri '
                                                                                                                                                                                                                                                                                                       'sono '
                                                                                                                                                                                                                                                                                                       'poco '
                                                                                                                                                                                                                                                                                                       'leggibili '
                                                                                                                                                                                                                                                                                                       'con '
                                                                                                                                                                                                                                                                                                       'un '
                                                                                                                                                                                                                                                                                                       'tema '
                                                                                                                                                                                                                                                                                                       'scuro, '
                                                                                                                                                                                                                                                                                                       'quelli '
                                                                                                                                                                                                                                                                                                       'chiari '
                                                                                                                                                                                                                                                                                                       'con '
                                                                                                                                                                                                                                                                                                       'un '
                                                                                                                                                                                                                                                                                                       'tema '
                                                                                                                                                                                                                                                                                                       'chiaro. '
                                                                                                                                                                                                                                                                                                       'Qui '
                                                                                                                                                                                                                                                                                                       'si '
                                                                                                                                                                                                                                                                                                       'possono '
                                                                                                                                                                                                                                                                                                       'adattare '
                                                                                                                                                                                                                                                                                                       'tutti '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'colori '
                                                                                                                                                                                                                                                                                                       'delle '
                                                                                                                                                                                                                                                                                                       'etichette: '
                                                                                                                                                                                                                                                                                                       'la '
                                                                                                                                                                                                                                                                                                       'tinta '
                                                                                                                                                                                                                                                                                                       'resta, '
                                                                                                                                                                                                                                                                                                       'cambia '
                                                                                                                                                                                                                                                                                                       'solo '
                                                                                                                                                                                                                                                                                                       'la '
                                                                                                                                                                                                                                                                                                       'luminosità. '
                                                                                                                                                                                                                                                                                                       'I '
                                                                                                                                                                                                                                                                                                       'colori '
                                                                                                                                                                                                                                                                                                       'originali '
                                                                                                                                                                                                                                                                                                       'vengono '
                                                                                                                                                                                                                                                                                                       'salvati '
                                                                                                                                                                                                                                                                                                       'prima.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Un clic su una scheda imposta subito il tema.',
        'Thema nicht angelegt: %s': 'Tema non creato: %s',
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
 'es': {'Lesezeichen': 'Marcador',
        'Zoom': 'Zoom',
        'Stammbaum': 'Árboles',
        'Bearbeiten': 'Editar',
        'Ansicht': 'Ver',
        'Hilfe': 'Ayuda',
        'Name': 'Nombre',
        'Geburtsdatum': 'Fecha de nacimiento',
        'Liste': 'Lista',
        'Liste, gruppiert': 'Lista agrupada',
        'Zusammenführen': 'Fusionar',
        'Nicht vertraulich': 'No privado',
        'Schriftart': 'Fuente',
        'Ganz zeigen': 'Mostrar todo',
        'Ganze Breite': 'Ancho completo',
        'Kartennadel': 'Chincheta',
        'Kopieren': 'Copiar',
        'Einfügen': 'Pegar',
        'Suchen': 'Buscar',
        'Zurück': 'Atrás',
        'Nach oben': 'Arriba',
        'Nach unten': 'Abajo',
        'Neu': 'Nuevo',
        'Öffnen': 'Abrir',
        'Speichern': 'Guardar',
        'Drucken': 'Imprimir',
        'Hinweis': 'Información',
        'Frage': 'Pregunta',
        'Schlüssel': 'Llave',
        'helle Variante': 'variante clara',
        'dunkle Variante': 'variante oscura',
        'Etikettfarben an Thema anpassen': 'Adaptar los colores de las etiquetas al tema',
        'Etikettfarben wiederherstellen': 'Restaurar los colores de las etiquetas',
        'Personen': 'Personas',
        'Beziehungen': 'Relaciones',
        'Familien': 'Familias',
        'Diagramme': 'Gráficos',
        'Ereignisse': 'Eventos',
        'Notizen': 'Notas',
        'Themen-Werkstatt': 'Taller de temas',
        'Mein Thema': 'Mi tema',
        'Ausgangsthema': 'Tema de partida',
        'Rundung der Ecken': 'Redondeo de esquinas',
        'Zeilenabstand in Listen': 'Espaciado de filas en listas',
        'Schrift': 'Fuente',
        'Originalsymbole von Gramps': 'Iconos originales de Gramps',
        'Symbole': 'Iconos',
        'Abbrechen': 'Cancelar',
        'Bilder': 'Imágenes',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d imágenes cargadas, %d de ellas asignadas '
                                                          'directamente.',
        'Zuordnung aufgehoben.': 'Asignación eliminada.',
        'Aus – ich schalte selbst um': 'Desactivado: cambio yo mismo',
        'Nach Uhrzeit': 'Según la hora',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'No se puede leer el ajuste del sistema '
                                                                 'operativo.',
        'für helle Themen': 'para temas claros',
        'für dunkle Themen': 'para temas oscuros',
        'Taufe': 'Bautismo',
        'Schließen': 'Cerrar',
        'Zurück zum vorherigen Thema': 'Volver al tema anterior',
        'Systemschrift': 'Fuente del sistema',
        'Thema: %s': 'Tema: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Abrir Preferencias › Tema (se aplica el '
                                                                 'tema)',
        'Thema einstellen': 'Aplicar el tema',
        'Als Ausgangsthema für ein eigenes Thema': 'Como base para un tema propio',
        'Ordner des Themas öffnen': 'Abrir la carpeta del tema',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'El '
                                                                                                     'complemento '
                                                                                                     '«Themes» '
                                                                                                     'no '
                                                                                                     'está '
                                                                                                     'instalado: '
                                                                                                     'las '
                                                                                                     'preferencias '
                                                                                                     'no '
                                                                                                     'tienen '
                                                                                                     'la '
                                                                                                     'pestaña '
                                                                                                     '«Tema».',
        'Hintergrund': 'Fondo',
        'Listen und Felder': 'Listas y campos',
        'Akzent / Auswahl': 'Acento / selección',
        'Menüleiste': 'Barra de menús',
        'Thema anlegen und einstellen': 'Crear y aplicar el tema',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'La variante oscura se calcula '
                                                                          'automáticamente a partir de los '
                                                                          'colores.',
        'Thema „%s“ angelegt in %s': 'Tema «%s» creado en %s',
        'Passend zum Thema': 'A juego con el tema',
        'Symbole: %s': 'Iconos: %s',
        'Jetzt': 'Actual',
        'Symbol': 'Icono',
        'Eigenes Bild': 'Imagen propia',
        'Dateiname': 'Nombre de archivo',
        'Bilder laden …': 'Cargar imágenes …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Elija un icono a la izquierda y una imagen a '
                                                              'la derecha.',
        'Bild zugeordnet: %s': 'Imagen asignada: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Elija a la izquierda un icono con imagen propia.',
        'Bitte rechts ein Bild wählen.': 'Elija una imagen a la derecha.',
        'Bild entfernt: %s': 'Imagen eliminada: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Al cambiar de tema, aplicar su '
                                                                        'fuente predeterminada',
        'Wie das Betriebssystem (%s)': 'Como el sistema operativo (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'El sistema operativo está ahora en '
                                                                    '«oscuro».',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'El sistema operativo está ahora en '
                                                                  '«claro».',
        'Die Automatik prüft jede Minute.': 'El modo automático comprueba cada minuto.',
        'Etikett': 'Etiqueta',
        'Vorschlag': 'Propuesta',
        'Etikettfarben anpassen': 'Adaptar los colores de las etiquetas',
        'Ursprüngliche Farben wiederherstellen': 'Restaurar los colores originales',
        '%d Etikettfarben angepasst.': '%d colores de etiquetas adaptados.',
        '%d Etikettfarben wiederhergestellt.': '%d colores de etiquetas restaurados.',
        'Themen': 'Temas',
        'Eigenes Thema': 'Tema propio',
        'Eigene Symbole': 'Iconos propios',
        'Automatik': 'Automático',
        'Etikettfarben': 'Colores de etiquetas',
        'Dunkle Variante': 'Variante oscura',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Clic derecho: Preferencias › Tema y más',
        'Im Stil von %s': 'Al estilo de %s',
        'Hell': 'Claro',
        'Dunkel': 'Oscuro',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Cada '
                                                                                                                                                                           'tema '
                                                                                                                                                                           'tiene '
                                                                                                                                                                           'su '
                                                                                                                                                                           'propio '
                                                                                                                                                                           'juego '
                                                                                                                                                                           'de '
                                                                                                                                                                           'iconos, '
                                                                                                                                                                           'que '
                                                                                                                                                                           'cambia '
                                                                                                                                                                           'junto '
                                                                                                                                                                           'con '
                                                                                                                                                                           'el '
                                                                                                                                                                           'tema. '
                                                                                                                                                                           'Aquí '
                                                                                                                                                                           'también '
                                                                                                                                                                           'se '
                                                                                                                                                                           'puede '
                                                                                                                                                                           'elegir '
                                                                                                                                                                           'un '
                                                                                                                                                                           'juego '
                                                                                                                                                                           'fijo, '
                                                                                                                                                                           'que '
                                                                                                                                                                           'se '
                                                                                                                                                                           'mantiene '
                                                                                                                                                                           'con '
                                                                                                                                                                           'todos '
                                                                                                                                                                           'los '
                                                                                                                                                                           'temas.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Los '
                                                                                                      'mapas '
                                                                                                      'ya '
                                                                                                      'abiertos '
                                                                                                      'muestran '
                                                                                                      'los '
                                                                                                      'nuevos '
                                                                                                      'marcadores '
                                                                                                      'solo '
                                                                                                      'después '
                                                                                                      'de '
                                                                                                      'reiniciar '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Cargue '
                                                                                                                                                                                                                                                                                   'imágenes '
                                                                                                                                                                                                                                                                                   'propias '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'elija '
                                                                                                                                                                                                                                                                                   'a '
                                                                                                                                                                                                                                                                                   'la '
                                                                                                                                                                                                                                                                                   'izquierda '
                                                                                                                                                                                                                                                                                   'uno '
                                                                                                                                                                                                                                                                                   'o '
                                                                                                                                                                                                                                                                                   'varios '
                                                                                                                                                                                                                                                                                   'iconos, '
                                                                                                                                                                                                                                                                                   'haga '
                                                                                                                                                                                                                                                                                   'clic '
                                                                                                                                                                                                                                                                                   'en '
                                                                                                                                                                                                                                                                                   'una '
                                                                                                                                                                                                                                                                                   'imagen '
                                                                                                                                                                                                                                                                                   'a '
                                                                                                                                                                                                                                                                                   'la '
                                                                                                                                                                                                                                                                                   'derecha '
                                                                                                                                                                                                                                                                                   'y '
                                                                                                                                                                                                                                                                                   'asígnela. '
                                                                                                                                                                                                                                                                                   'Los '
                                                                                                                                                                                                                                                                                   'iconos '
                                                                                                                                                                                                                                                                                   'propios '
                                                                                                                                                                                                                                                                                   'valen '
                                                                                                                                                                                                                                                                                   'para '
                                                                                                                                                                                                                                                                                   'todos '
                                                                                                                                                                                                                                                                                   'los '
                                                                                                                                                                                                                                                                                   'temas. '
                                                                                                                                                                                                                                                                                   'Si '
                                                                                                                                                                                                                                                                                   'un '
                                                                                                                                                                                                                                                                                   'archivo '
                                                                                                                                                                                                                                                                                   'de '
                                                                                                                                                                                                                                                                                   'imagen '
                                                                                                                                                                                                                                                                                   'se '
                                                                                                                                                                                                                                                                                   'llama '
                                                                                                                                                                                                                                                                                   'como '
                                                                                                                                                                                                                                                                                   'un '
                                                                                                                                                                                                                                                                                   'icono '
                                                                                                                                                                                                                                                                                   '(p. '
                                                                                                                                                                                                                                                                                   'ej. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'se '
                                                                                                                                                                                                                                                                                   'asigna '
                                                                                                                                                                                                                                                                                   'directamente '
                                                                                                                                                                                                                                                                                   'al '
                                                                                                                                                                                                                                                                                   'cargarlo.',
        'Bild entfernen': 'Quitar imagen',
        'Bild den Symbolen zuordnen': 'Asignar la imagen a los iconos',
        'Zuordnung aufheben': 'Quitar asignación',
        'Nicht lesbar: %s': 'No se puede leer: %s',
        'Hell/Dunkel automatisch umschalten': 'Cambiar claro/oscuro automáticamente',
        'Hell ab': 'Claro desde las',
        'Uhr, dunkel ab': 'h, oscuro desde las',
        'Uhr': 'h',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Las '
                                                                                                                                                                                                                                                                                                       'etiquetas '
                                                                                                                                                                                                                                                                                                       'colorean '
                                                                                                                                                                                                                                                                                                       'el '
                                                                                                                                                                                                                                                                                                       'texto '
                                                                                                                                                                                                                                                                                                       'de '
                                                                                                                                                                                                                                                                                                       'las '
                                                                                                                                                                                                                                                                                                       'filas '
                                                                                                                                                                                                                                                                                                       'de '
                                                                                                                                                                                                                                                                                                       'las '
                                                                                                                                                                                                                                                                                                       'listas. '
                                                                                                                                                                                                                                                                                                       'Los '
                                                                                                                                                                                                                                                                                                       'colores '
                                                                                                                                                                                                                                                                                                       'oscuros '
                                                                                                                                                                                                                                                                                                       'se '
                                                                                                                                                                                                                                                                                                       'leen '
                                                                                                                                                                                                                                                                                                       'mal '
                                                                                                                                                                                                                                                                                                       'con '
                                                                                                                                                                                                                                                                                                       'un '
                                                                                                                                                                                                                                                                                                       'tema '
                                                                                                                                                                                                                                                                                                       'oscuro '
                                                                                                                                                                                                                                                                                                       'y '
                                                                                                                                                                                                                                                                                                       'los '
                                                                                                                                                                                                                                                                                                       'claros '
                                                                                                                                                                                                                                                                                                       'con '
                                                                                                                                                                                                                                                                                                       'uno '
                                                                                                                                                                                                                                                                                                       'claro. '
                                                                                                                                                                                                                                                                                                       'Aquí '
                                                                                                                                                                                                                                                                                                       'se '
                                                                                                                                                                                                                                                                                                       'pueden '
                                                                                                                                                                                                                                                                                                       'adaptar '
                                                                                                                                                                                                                                                                                                       'todos '
                                                                                                                                                                                                                                                                                                       'los '
                                                                                                                                                                                                                                                                                                       'colores '
                                                                                                                                                                                                                                                                                                       'de '
                                                                                                                                                                                                                                                                                                       'etiquetas: '
                                                                                                                                                                                                                                                                                                       'el '
                                                                                                                                                                                                                                                                                                       'tono '
                                                                                                                                                                                                                                                                                                       'se '
                                                                                                                                                                                                                                                                                                       'mantiene, '
                                                                                                                                                                                                                                                                                                       'solo '
                                                                                                                                                                                                                                                                                                       'cambia '
                                                                                                                                                                                                                                                                                                       'el '
                                                                                                                                                                                                                                                                                                       'brillo. '
                                                                                                                                                                                                                                                                                                       'Los '
                                                                                                                                                                                                                                                                                                       'colores '
                                                                                                                                                                                                                                                                                                       'originales '
                                                                                                                                                                                                                                                                                                       'se '
                                                                                                                                                                                                                                                                                                       'guardan '
                                                                                                                                                                                                                                                                                                       'antes.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Un clic en una tarjeta aplica el tema al '
                                                             'instante.',
        'Thema nicht angelegt: %s': 'Tema no creado: %s',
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
 'sv': {'Lesezeichen': 'Bokmärke',
        'Zoom': 'Zoom',
        'Stammbaum': 'Släktträd',
        'Bearbeiten': 'Redigera',
        'Ansicht': 'Visa',
        'Hilfe': 'Hjälp',
        'Name': 'Namn',
        'Geburtsdatum': 'Födelsedatum',
        'Liste': 'Lista',
        'Liste, gruppiert': 'Lista, grupperad',
        'Zusammenführen': 'Slå samman',
        'Nicht vertraulich': 'Inte privat',
        'Schriftart': 'Typsnitt',
        'Ganz zeigen': 'Visa allt',
        'Ganze Breite': 'Hela bredden',
        'Kartennadel': 'Kartnål',
        'Kopieren': 'Kopiera',
        'Einfügen': 'Klistra in',
        'Suchen': 'Sök',
        'Zurück': 'Tillbaka',
        'Nach oben': 'Uppåt',
        'Nach unten': 'Nedåt',
        'Neu': 'Ny',
        'Öffnen': 'Öppna',
        'Speichern': 'Spara',
        'Drucken': 'Skriv ut',
        'Hinweis': 'Information',
        'Frage': 'Fråga',
        'Schlüssel': 'Nyckel',
        'helle Variante': 'ljus variant',
        'dunkle Variante': 'mörk variant',
        'Etikettfarben an Thema anpassen': 'Anpassa etikettfärger till temat',
        'Etikettfarben wiederherstellen': 'Återställ etikettfärger',
        'Personen': 'Personer',
        'Beziehungen': 'Relationer',
        'Familien': 'Familjer',
        'Diagramme': 'Diagram',
        'Ereignisse': 'Händelser',
        'Notizen': 'Anteckningar',
        'Themen-Werkstatt': 'Temaverkstad',
        'Mein Thema': 'Mitt tema',
        'Ausgangsthema': 'Utgångstema',
        'Rundung der Ecken': 'Hörnens rundning',
        'Zeilenabstand in Listen': 'Radavstånd i listor',
        'Schrift': 'Typsnitt',
        'Originalsymbole von Gramps': 'Gramps originalikoner',
        'Symbole': 'Ikoner',
        'Abbrechen': 'Avbryt',
        'Bilder': 'Bilder',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d bilder inlästa, varav %d tilldelades direkt.',
        'Zuordnung aufgehoben.': 'Tilldelningen har tagits bort.',
        'Aus – ich schalte selbst um': 'Av – jag växlar själv',
        'Nach Uhrzeit': 'Efter klockslag',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'Operativsystemets inställning kan inte '
                                                                 'läsas.',
        'für helle Themen': 'för ljusa teman',
        'für dunkle Themen': 'för mörka teman',
        'Taufe': 'Dop',
        'Schließen': 'Stäng',
        'Zurück zum vorherigen Thema': 'Tillbaka till föregående tema',
        'Systemschrift': 'Systemtypsnitt',
        'Thema: %s': 'Tema: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Öppna Inställningar › Tema (temat används)',
        'Thema einstellen': 'Använd temat',
        'Als Ausgangsthema für ein eigenes Thema': 'Som utgångspunkt för ett eget tema',
        'Ordner des Themas öffnen': 'Öppna temats mapp',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'Tillägget '
                                                                                                     '”Themes” '
                                                                                                     'är '
                                                                                                     'inte '
                                                                                                     'installerat '
                                                                                                     '– '
                                                                                                     'inställningarna '
                                                                                                     'har '
                                                                                                     'ingen '
                                                                                                     'flik '
                                                                                                     '”Tema”.',
        'Hintergrund': 'Bakgrund',
        'Listen und Felder': 'Listor och fält',
        'Akzent / Auswahl': 'Accent / markering',
        'Menüleiste': 'Menyrad',
        'Thema anlegen und einstellen': 'Skapa och använd tema',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'Den mörka varianten beräknas '
                                                                          'automatiskt från färgerna.',
        'Thema „%s“ angelegt in %s': 'Temat ”%s” skapat i %s',
        'Passend zum Thema': 'Matchar temat',
        'Symbole: %s': 'Ikoner: %s',
        'Jetzt': 'Nu',
        'Symbol': 'Ikon',
        'Eigenes Bild': 'Egen bild',
        'Dateiname': 'Filnamn',
        'Bilder laden …': 'Läs in bilder …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Välj en ikon till vänster och en bild till '
                                                              'höger.',
        'Bild zugeordnet: %s': 'Bild tilldelad: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Välj en ikon med egen bild till vänster.',
        'Bitte rechts ein Bild wählen.': 'Välj en bild till höger.',
        'Bild entfernt: %s': 'Bild borttagen: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Använd temats standardtypsnitt vid '
                                                                        'byte av tema',
        'Wie das Betriebssystem (%s)': 'Som operativsystemet (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Operativsystemet är just nu inställt på '
                                                                    '”mörkt”.',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Operativsystemet är just nu inställt på '
                                                                  '”ljust”.',
        'Die Automatik prüft jede Minute.': 'Automatiken kontrollerar varje minut.',
        'Etikett': 'Etikett',
        'Vorschlag': 'Förslag',
        'Etikettfarben anpassen': 'Anpassa etikettfärger',
        'Ursprüngliche Farben wiederherstellen': 'Återställ ursprungliga färger',
        '%d Etikettfarben angepasst.': '%d etikettfärger anpassade.',
        '%d Etikettfarben wiederhergestellt.': '%d etikettfärger återställda.',
        'Themen': 'Teman',
        'Eigenes Thema': 'Eget tema',
        'Eigene Symbole': 'Egna ikoner',
        'Automatik': 'Automatik',
        'Etikettfarben': 'Etikettfärger',
        'Dunkle Variante': 'Mörk variant',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Högerklick: Inställningar › Tema med mera',
        'Im Stil von %s': 'I stil med %s',
        'Hell': 'Ljus',
        'Dunkel': 'Mörk',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Varje '
                                                                                                                                                                           'tema '
                                                                                                                                                                           'har '
                                                                                                                                                                           'en '
                                                                                                                                                                           'egen '
                                                                                                                                                                           'uppsättning '
                                                                                                                                                                           'ikoner '
                                                                                                                                                                           'som '
                                                                                                                                                                           'byts '
                                                                                                                                                                           'tillsammans '
                                                                                                                                                                           'med '
                                                                                                                                                                           'temat. '
                                                                                                                                                                           'Här '
                                                                                                                                                                           'kan '
                                                                                                                                                                           'du '
                                                                                                                                                                           'också '
                                                                                                                                                                           'välja '
                                                                                                                                                                           'en '
                                                                                                                                                                           'fast '
                                                                                                                                                                           'uppsättning '
                                                                                                                                                                           'som '
                                                                                                                                                                           'behålls '
                                                                                                                                                                           'för '
                                                                                                                                                                           'alla '
                                                                                                                                                                           'teman.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Kartor '
                                                                                                      'som '
                                                                                                      'redan '
                                                                                                      'är '
                                                                                                      'öppna '
                                                                                                      'visar '
                                                                                                      'nya '
                                                                                                      'kartnålar '
                                                                                                      'först '
                                                                                                      'efter '
                                                                                                      'att '
                                                                                                      'Gramps '
                                                                                                      'startats '
                                                                                                      'om.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Läs '
                                                                                                                                                                                                                                                                                   'in '
                                                                                                                                                                                                                                                                                   'egna '
                                                                                                                                                                                                                                                                                   'bilder '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'välj '
                                                                                                                                                                                                                                                                                   'en '
                                                                                                                                                                                                                                                                                   'eller '
                                                                                                                                                                                                                                                                                   'flera '
                                                                                                                                                                                                                                                                                   'ikoner '
                                                                                                                                                                                                                                                                                   'till '
                                                                                                                                                                                                                                                                                   'vänster, '
                                                                                                                                                                                                                                                                                   'klicka '
                                                                                                                                                                                                                                                                                   'på '
                                                                                                                                                                                                                                                                                   'en '
                                                                                                                                                                                                                                                                                   'bild '
                                                                                                                                                                                                                                                                                   'till '
                                                                                                                                                                                                                                                                                   'höger '
                                                                                                                                                                                                                                                                                   'och '
                                                                                                                                                                                                                                                                                   'tilldela '
                                                                                                                                                                                                                                                                                   'den. '
                                                                                                                                                                                                                                                                                   'Egna '
                                                                                                                                                                                                                                                                                   'ikoner '
                                                                                                                                                                                                                                                                                   'gäller '
                                                                                                                                                                                                                                                                                   'för '
                                                                                                                                                                                                                                                                                   'alla '
                                                                                                                                                                                                                                                                                   'teman. '
                                                                                                                                                                                                                                                                                   'Om '
                                                                                                                                                                                                                                                                                   'en '
                                                                                                                                                                                                                                                                                   'bildfil '
                                                                                                                                                                                                                                                                                   'heter '
                                                                                                                                                                                                                                                                                   'som '
                                                                                                                                                                                                                                                                                   'en '
                                                                                                                                                                                                                                                                                   'ikon '
                                                                                                                                                                                                                                                                                   '(t.ex. '
                                                                                                                                                                                                                                                                                   'gramps-person.png) '
                                                                                                                                                                                                                                                                                   'tilldelas '
                                                                                                                                                                                                                                                                                   'den '
                                                                                                                                                                                                                                                                                   'direkt '
                                                                                                                                                                                                                                                                                   'vid '
                                                                                                                                                                                                                                                                                   'inläsningen.',
        'Bild entfernen': 'Ta bort bild',
        'Bild den Symbolen zuordnen': 'Tilldela bilden till ikonerna',
        'Zuordnung aufheben': 'Ta bort tilldelning',
        'Nicht lesbar: %s': 'Gick inte att läsa: %s',
        'Hell/Dunkel automatisch umschalten': 'Växla ljust/mörkt automatiskt',
        'Hell ab': 'Ljust från',
        'Uhr, dunkel ab': ', mörkt från',
        'Uhr': '',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Etiketter '
                                                                                                                                                                                                                                                                                                       'färgar '
                                                                                                                                                                                                                                                                                                       'texten '
                                                                                                                                                                                                                                                                                                       'på '
                                                                                                                                                                                                                                                                                                       'raderna '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'listorna. '
                                                                                                                                                                                                                                                                                                       'Mörka '
                                                                                                                                                                                                                                                                                                       'etikettfärger '
                                                                                                                                                                                                                                                                                                       'syns '
                                                                                                                                                                                                                                                                                                       'dåligt '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'ett '
                                                                                                                                                                                                                                                                                                       'mörkt '
                                                                                                                                                                                                                                                                                                       'tema, '
                                                                                                                                                                                                                                                                                                       'ljusa '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'ett '
                                                                                                                                                                                                                                                                                                       'ljust. '
                                                                                                                                                                                                                                                                                                       'Här '
                                                                                                                                                                                                                                                                                                       'kan '
                                                                                                                                                                                                                                                                                                       'alla '
                                                                                                                                                                                                                                                                                                       'etikettfärger '
                                                                                                                                                                                                                                                                                                       'anpassas '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'nyansen '
                                                                                                                                                                                                                                                                                                       'behålls, '
                                                                                                                                                                                                                                                                                                       'bara '
                                                                                                                                                                                                                                                                                                       'ljusheten '
                                                                                                                                                                                                                                                                                                       'ändras. '
                                                                                                                                                                                                                                                                                                       'De '
                                                                                                                                                                                                                                                                                                       'ursprungliga '
                                                                                                                                                                                                                                                                                                       'färgerna '
                                                                                                                                                                                                                                                                                                       'sparas '
                                                                                                                                                                                                                                                                                                       'först.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Klick på ett kort ställer in temat direkt.',
        'Thema nicht angelegt: %s': 'Temat skapades inte: %s',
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
 'da': {'Lesezeichen': 'Bogmærke',
        'Zoom': 'Zoom',
        'Stammbaum': 'Stamtræer',
        'Bearbeiten': 'Rediger',
        'Ansicht': 'Vis',
        'Hilfe': 'Hjælp',
        'Name': 'Navn',
        'Geburtsdatum': 'Fødselsdato',
        'Liste': 'Liste',
        'Liste, gruppiert': 'Liste, grupperet',
        'Zusammenführen': 'Flet',
        'Nicht vertraulich': 'Ikke privat',
        'Schriftart': 'Skrifttype',
        'Ganz zeigen': 'Vis alt',
        'Ganze Breite': 'Hele bredden',
        'Kartennadel': 'Kortnål',
        'Kopieren': 'Kopiér',
        'Einfügen': 'Indsæt',
        'Suchen': 'Søg',
        'Zurück': 'Tilbage',
        'Nach oben': 'Op',
        'Nach unten': 'Ned',
        'Neu': 'Ny',
        'Öffnen': 'Åbn',
        'Speichern': 'Gem',
        'Drucken': 'Udskriv',
        'Hinweis': 'Information',
        'Frage': 'Spørgsmål',
        'Schlüssel': 'Nøgle',
        'helle Variante': 'lys variant',
        'dunkle Variante': 'mørk variant',
        'Etikettfarben an Thema anpassen': 'Tilpas etiketfarver til temaet',
        'Etikettfarben wiederherstellen': 'Gendan etiketfarver',
        'Personen': 'Personer',
        'Beziehungen': 'Relationer',
        'Familien': 'Familier',
        'Diagramme': 'Diagrammer',
        'Ereignisse': 'Begivenheder',
        'Notizen': 'Noter',
        'Themen-Werkstatt': 'Temaværksted',
        'Mein Thema': 'Mit tema',
        'Ausgangsthema': 'Udgangstema',
        'Rundung der Ecken': 'Afrunding af hjørner',
        'Zeilenabstand in Listen': 'Linjeafstand i lister',
        'Schrift': 'Skrifttype',
        'Originalsymbole von Gramps': "Gramps' originale ikoner",
        'Symbole': 'Ikoner',
        'Abbrechen': 'Annuller',
        'Bilder': 'Billeder',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d billeder indlæst, heraf %d tildelt med det '
                                                          'samme.',
        'Zuordnung aufgehoben.': 'Tildelingen er fjernet.',
        'Aus – ich schalte selbst um': 'Fra – jeg skifter selv',
        'Nach Uhrzeit': 'Efter klokkeslæt',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'Styresystemets indstilling kan ikke læses.',
        'für helle Themen': 'til lyse temaer',
        'für dunkle Themen': 'til mørke temaer',
        'Taufe': 'Dåb',
        'Schließen': 'Luk',
        'Zurück zum vorherigen Thema': 'Tilbage til forrige tema',
        'Systemschrift': 'Systemskrifttype',
        'Thema: %s': 'Tema: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Åbn Indstillinger › Tema (temaet anvendes)',
        'Thema einstellen': 'Anvend temaet',
        'Als Ausgangsthema für ein eigenes Thema': 'Som udgangspunkt for et eget tema',
        'Ordner des Themas öffnen': 'Åbn temaets mappe',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'Tilføjelsen '
                                                                                                     '”Themes” '
                                                                                                     'er '
                                                                                                     'ikke '
                                                                                                     'installeret '
                                                                                                     '– '
                                                                                                     'indstillingerne '
                                                                                                     'har '
                                                                                                     'ingen '
                                                                                                     'fane '
                                                                                                     '”Tema”.',
        'Hintergrund': 'Baggrund',
        'Listen und Felder': 'Lister og felter',
        'Akzent / Auswahl': 'Accent / markering',
        'Menüleiste': 'Menulinje',
        'Thema anlegen und einstellen': 'Opret og anvend tema',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'Den mørke variant beregnes '
                                                                          'automatisk ud fra farverne.',
        'Thema „%s“ angelegt in %s': 'Temaet ”%s” oprettet i %s',
        'Passend zum Thema': 'Passer til temaet',
        'Symbole: %s': 'Ikoner: %s',
        'Jetzt': 'Nu',
        'Symbol': 'Ikon',
        'Eigenes Bild': 'Eget billede',
        'Dateiname': 'Filnavn',
        'Bilder laden …': 'Indlæs billeder …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Vælg et ikon til venstre og et billede til '
                                                              'højre.',
        'Bild zugeordnet: %s': 'Billede tildelt: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Vælg et ikon med eget billede til venstre.',
        'Bitte rechts ein Bild wählen.': 'Vælg et billede til højre.',
        'Bild entfernt: %s': 'Billede fjernet: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Anvend temaets standardskrifttype '
                                                                        'ved temaskift',
        'Wie das Betriebssystem (%s)': 'Som styresystemet (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Styresystemet er lige nu indstillet til '
                                                                    '”mørk”.',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Styresystemet er lige nu indstillet til '
                                                                  '”lys”.',
        'Die Automatik prüft jede Minute.': 'Automatikken tjekker hvert minut.',
        'Etikett': 'Etiket',
        'Vorschlag': 'Forslag',
        'Etikettfarben anpassen': 'Tilpas etiketfarver',
        'Ursprüngliche Farben wiederherstellen': 'Gendan oprindelige farver',
        '%d Etikettfarben angepasst.': '%d etiketfarver tilpasset.',
        '%d Etikettfarben wiederhergestellt.': '%d etiketfarver gendannet.',
        'Themen': 'Temaer',
        'Eigenes Thema': 'Eget tema',
        'Eigene Symbole': 'Egne ikoner',
        'Automatik': 'Automatik',
        'Etikettfarben': 'Etiketfarver',
        'Dunkle Variante': 'Mørk variant',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Højreklik: Indstillinger › Tema og mere',
        'Im Stil von %s': 'I stil med %s',
        'Hell': 'Lys',
        'Dunkel': 'Mørk',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Hvert '
                                                                                                                                                                           'tema '
                                                                                                                                                                           'har '
                                                                                                                                                                           'sit '
                                                                                                                                                                           'eget '
                                                                                                                                                                           'sæt '
                                                                                                                                                                           'ikoner, '
                                                                                                                                                                           'som '
                                                                                                                                                                           'skifter '
                                                                                                                                                                           'sammen '
                                                                                                                                                                           'med '
                                                                                                                                                                           'temaet. '
                                                                                                                                                                           'Her '
                                                                                                                                                                           'kan '
                                                                                                                                                                           'du '
                                                                                                                                                                           'også '
                                                                                                                                                                           'vælge '
                                                                                                                                                                           'et '
                                                                                                                                                                           'fast '
                                                                                                                                                                           'sæt, '
                                                                                                                                                                           'som '
                                                                                                                                                                           'så '
                                                                                                                                                                           'bliver '
                                                                                                                                                                           'ved '
                                                                                                                                                                           'alle '
                                                                                                                                                                           'temaer.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Kort, '
                                                                                                      'der '
                                                                                                      'allerede '
                                                                                                      'er '
                                                                                                      'åbne, '
                                                                                                      'viser '
                                                                                                      'først '
                                                                                                      'nye '
                                                                                                      'kortnåle '
                                                                                                      'efter '
                                                                                                      'en '
                                                                                                      'genstart '
                                                                                                      'af '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Indlæs '
                                                                                                                                                                                                                                                                                   'egne '
                                                                                                                                                                                                                                                                                   'billeder '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'vælg '
                                                                                                                                                                                                                                                                                   'et '
                                                                                                                                                                                                                                                                                   'eller '
                                                                                                                                                                                                                                                                                   'flere '
                                                                                                                                                                                                                                                                                   'ikoner '
                                                                                                                                                                                                                                                                                   'til '
                                                                                                                                                                                                                                                                                   'venstre, '
                                                                                                                                                                                                                                                                                   'klik '
                                                                                                                                                                                                                                                                                   'på '
                                                                                                                                                                                                                                                                                   'et '
                                                                                                                                                                                                                                                                                   'billede '
                                                                                                                                                                                                                                                                                   'til '
                                                                                                                                                                                                                                                                                   'højre, '
                                                                                                                                                                                                                                                                                   'og '
                                                                                                                                                                                                                                                                                   'tildel '
                                                                                                                                                                                                                                                                                   'det. '
                                                                                                                                                                                                                                                                                   'Egne '
                                                                                                                                                                                                                                                                                   'ikoner '
                                                                                                                                                                                                                                                                                   'gælder '
                                                                                                                                                                                                                                                                                   'for '
                                                                                                                                                                                                                                                                                   'alle '
                                                                                                                                                                                                                                                                                   'temaer. '
                                                                                                                                                                                                                                                                                   'Hedder '
                                                                                                                                                                                                                                                                                   'en '
                                                                                                                                                                                                                                                                                   'billedfil '
                                                                                                                                                                                                                                                                                   'det '
                                                                                                                                                                                                                                                                                   'samme '
                                                                                                                                                                                                                                                                                   'som '
                                                                                                                                                                                                                                                                                   'et '
                                                                                                                                                                                                                                                                                   'ikon '
                                                                                                                                                                                                                                                                                   '(f.eks. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'tildeles '
                                                                                                                                                                                                                                                                                   'den '
                                                                                                                                                                                                                                                                                   'straks '
                                                                                                                                                                                                                                                                                   'ved '
                                                                                                                                                                                                                                                                                   'indlæsning.',
        'Bild entfernen': 'Fjern billede',
        'Bild den Symbolen zuordnen': 'Tildel billedet til ikonerne',
        'Zuordnung aufheben': 'Fjern tildeling',
        'Nicht lesbar: %s': 'Kan ikke læses: %s',
        'Hell/Dunkel automatisch umschalten': 'Skift lys/mørk automatisk',
        'Hell ab': 'Lys fra',
        'Uhr, dunkel ab': ', mørk fra',
        'Uhr': '',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Etiketter '
                                                                                                                                                                                                                                                                                                       'farver '
                                                                                                                                                                                                                                                                                                       'teksten '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'listernes '
                                                                                                                                                                                                                                                                                                       'rækker. '
                                                                                                                                                                                                                                                                                                       'Mørke '
                                                                                                                                                                                                                                                                                                       'etiketfarver '
                                                                                                                                                                                                                                                                                                       'er '
                                                                                                                                                                                                                                                                                                       'svære '
                                                                                                                                                                                                                                                                                                       'at '
                                                                                                                                                                                                                                                                                                       'læse '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'et '
                                                                                                                                                                                                                                                                                                       'mørkt '
                                                                                                                                                                                                                                                                                                       'tema, '
                                                                                                                                                                                                                                                                                                       'lyse '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'et '
                                                                                                                                                                                                                                                                                                       'lyst. '
                                                                                                                                                                                                                                                                                                       'Her '
                                                                                                                                                                                                                                                                                                       'kan '
                                                                                                                                                                                                                                                                                                       'alle '
                                                                                                                                                                                                                                                                                                       'etiketfarver '
                                                                                                                                                                                                                                                                                                       'tilpasses '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'farvetonen '
                                                                                                                                                                                                                                                                                                       'bevares, '
                                                                                                                                                                                                                                                                                                       'kun '
                                                                                                                                                                                                                                                                                                       'lysstyrken '
                                                                                                                                                                                                                                                                                                       'ændres. '
                                                                                                                                                                                                                                                                                                       'De '
                                                                                                                                                                                                                                                                                                       'oprindelige '
                                                                                                                                                                                                                                                                                                       'farver '
                                                                                                                                                                                                                                                                                                       'gemmes '
                                                                                                                                                                                                                                                                                                       'først.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Klik på et kort indstiller temaet med det '
                                                             'samme.',
        'Thema nicht angelegt: %s': 'Temaet blev ikke oprettet: %s',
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
 'nb': {'Lesezeichen': 'Bokmerke',
        'Zoom': 'Zoom',
        'Stammbaum': 'Slektstrær',
        'Bearbeiten': 'Rediger',
        'Ansicht': 'Vis',
        'Hilfe': 'Hjelp',
        'Name': 'Navn',
        'Geburtsdatum': 'Fødselsdato',
        'Liste': 'Liste',
        'Liste, gruppiert': 'Liste, gruppert',
        'Zusammenführen': 'Slå sammen',
        'Nicht vertraulich': 'Ikke privat',
        'Schriftart': 'Skrifttype',
        'Ganz zeigen': 'Vis alt',
        'Ganze Breite': 'Hele bredden',
        'Kartennadel': 'Kartnål',
        'Kopieren': 'Kopier',
        'Einfügen': 'Lim inn',
        'Suchen': 'Søk',
        'Zurück': 'Tilbake',
        'Nach oben': 'Opp',
        'Nach unten': 'Ned',
        'Neu': 'Ny',
        'Öffnen': 'Åpne',
        'Speichern': 'Lagre',
        'Drucken': 'Skriv ut',
        'Hinweis': 'Informasjon',
        'Frage': 'Spørsmål',
        'Schlüssel': 'Nøkkel',
        'helle Variante': 'lys variant',
        'dunkle Variante': 'mørk variant',
        'Etikettfarben an Thema anpassen': 'Tilpass etikettfarger til temaet',
        'Etikettfarben wiederherstellen': 'Gjenopprett etikettfarger',
        'Personen': 'Personer',
        'Beziehungen': 'Relasjoner',
        'Familien': 'Familier',
        'Diagramme': 'Diagrammer',
        'Ereignisse': 'Hendelser',
        'Notizen': 'Notater',
        'Themen-Werkstatt': 'Temaverksted',
        'Mein Thema': 'Mitt tema',
        'Ausgangsthema': 'Utgangstema',
        'Rundung der Ecken': 'Avrunding av hjørner',
        'Zeilenabstand in Listen': 'Linjeavstand i lister',
        'Schrift': 'Skrift',
        'Originalsymbole von Gramps': "Gramps' originale ikoner",
        'Symbole': 'Ikoner',
        'Abbrechen': 'Avbryt',
        'Bilder': 'Bilder',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d bilder lastet inn, %d av dem tilordnet med en '
                                                          'gang.',
        'Zuordnung aufgehoben.': 'Tilordningen er fjernet.',
        'Aus – ich schalte selbst um': 'Av – jeg bytter selv',
        'Nach Uhrzeit': 'Etter klokkeslett',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'Operativsystemets innstilling kan ikke '
                                                                 'leses.',
        'für helle Themen': 'for lyse temaer',
        'für dunkle Themen': 'for mørke temaer',
        'Taufe': 'Dåp',
        'Schließen': 'Lukk',
        'Zurück zum vorherigen Thema': 'Tilbake til forrige tema',
        'Systemschrift': 'Systemskrift',
        'Thema: %s': 'Tema: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Åpne Innstillinger › Tema (temaet tas i '
                                                                 'bruk)',
        'Thema einstellen': 'Bruk temaet',
        'Als Ausgangsthema für ein eigenes Thema': 'Som utgangspunkt for et eget tema',
        'Ordner des Themas öffnen': 'Åpne temaets mappe',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'Tillegget '
                                                                                                     '«Themes» '
                                                                                                     'er '
                                                                                                     'ikke '
                                                                                                     'installert '
                                                                                                     '– '
                                                                                                     'innstillingene '
                                                                                                     'har '
                                                                                                     'ingen '
                                                                                                     'fane '
                                                                                                     '«Tema».',
        'Hintergrund': 'Bakgrunn',
        'Listen und Felder': 'Lister og felt',
        'Akzent / Auswahl': 'Aksent / markering',
        'Menüleiste': 'Menylinje',
        'Thema anlegen und einstellen': 'Opprett og bruk tema',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'Den mørke varianten beregnes '
                                                                          'automatisk ut fra fargene.',
        'Thema „%s“ angelegt in %s': 'Temaet «%s» opprettet i %s',
        'Passend zum Thema': 'Passer til temaet',
        'Symbole: %s': 'Ikoner: %s',
        'Jetzt': 'Nå',
        'Symbol': 'Ikon',
        'Eigenes Bild': 'Eget bilde',
        'Dateiname': 'Filnavn',
        'Bilder laden …': 'Last inn bilder …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Velg et ikon til venstre og et bilde til '
                                                              'høyre.',
        'Bild zugeordnet: %s': 'Bilde tilordnet: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Velg et ikon med eget bilde til venstre.',
        'Bitte rechts ein Bild wählen.': 'Velg et bilde til høyre.',
        'Bild entfernt: %s': 'Bilde fjernet: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Bruk temaets standardskrift ved '
                                                                        'temabytte',
        'Wie das Betriebssystem (%s)': 'Som operativsystemet (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Operativsystemet er nå satt til «mørk».',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Operativsystemet er nå satt til «lys».',
        'Die Automatik prüft jede Minute.': 'Automatikken sjekker hvert minutt.',
        'Etikett': 'Etikett',
        'Vorschlag': 'Forslag',
        'Etikettfarben anpassen': 'Tilpass etikettfarger',
        'Ursprüngliche Farben wiederherstellen': 'Gjenopprett opprinnelige farger',
        '%d Etikettfarben angepasst.': '%d etikettfarger tilpasset.',
        '%d Etikettfarben wiederhergestellt.': '%d etikettfarger gjenopprettet.',
        'Themen': 'Temaer',
        'Eigenes Thema': 'Eget tema',
        'Eigene Symbole': 'Egne ikoner',
        'Automatik': 'Automatikk',
        'Etikettfarben': 'Etikettfarger',
        'Dunkle Variante': 'Mørk variant',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Høyreklikk: Innstillinger › Tema og mer',
        'Im Stil von %s': 'I stil med %s',
        'Hell': 'Lys',
        'Dunkel': 'Mørk',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Hvert '
                                                                                                                                                                           'tema '
                                                                                                                                                                           'har '
                                                                                                                                                                           'sitt '
                                                                                                                                                                           'eget '
                                                                                                                                                                           'sett '
                                                                                                                                                                           'med '
                                                                                                                                                                           'ikoner, '
                                                                                                                                                                           'som '
                                                                                                                                                                           'byttes '
                                                                                                                                                                           'sammen '
                                                                                                                                                                           'med '
                                                                                                                                                                           'temaet. '
                                                                                                                                                                           'Her '
                                                                                                                                                                           'kan '
                                                                                                                                                                           'du '
                                                                                                                                                                           'også '
                                                                                                                                                                           'velge '
                                                                                                                                                                           'et '
                                                                                                                                                                           'fast '
                                                                                                                                                                           'sett, '
                                                                                                                                                                           'som '
                                                                                                                                                                           'da '
                                                                                                                                                                           'beholdes '
                                                                                                                                                                           'for '
                                                                                                                                                                           'alle '
                                                                                                                                                                           'temaer.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Kart '
                                                                                                      'som '
                                                                                                      'allerede '
                                                                                                      'er '
                                                                                                      'åpne, '
                                                                                                      'viser '
                                                                                                      'nye '
                                                                                                      'kartnåler '
                                                                                                      'først '
                                                                                                      'etter '
                                                                                                      'omstart '
                                                                                                      'av '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Last '
                                                                                                                                                                                                                                                                                   'inn '
                                                                                                                                                                                                                                                                                   'egne '
                                                                                                                                                                                                                                                                                   'bilder '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'velg '
                                                                                                                                                                                                                                                                                   'ett '
                                                                                                                                                                                                                                                                                   'eller '
                                                                                                                                                                                                                                                                                   'flere '
                                                                                                                                                                                                                                                                                   'ikoner '
                                                                                                                                                                                                                                                                                   'til '
                                                                                                                                                                                                                                                                                   'venstre, '
                                                                                                                                                                                                                                                                                   'klikk '
                                                                                                                                                                                                                                                                                   'på '
                                                                                                                                                                                                                                                                                   'et '
                                                                                                                                                                                                                                                                                   'bilde '
                                                                                                                                                                                                                                                                                   'til '
                                                                                                                                                                                                                                                                                   'høyre '
                                                                                                                                                                                                                                                                                   'og '
                                                                                                                                                                                                                                                                                   'tilordne '
                                                                                                                                                                                                                                                                                   'det. '
                                                                                                                                                                                                                                                                                   'Egne '
                                                                                                                                                                                                                                                                                   'ikoner '
                                                                                                                                                                                                                                                                                   'gjelder '
                                                                                                                                                                                                                                                                                   'for '
                                                                                                                                                                                                                                                                                   'alle '
                                                                                                                                                                                                                                                                                   'temaer. '
                                                                                                                                                                                                                                                                                   'Heter '
                                                                                                                                                                                                                                                                                   'en '
                                                                                                                                                                                                                                                                                   'bildefil '
                                                                                                                                                                                                                                                                                   'det '
                                                                                                                                                                                                                                                                                   'samme '
                                                                                                                                                                                                                                                                                   'som '
                                                                                                                                                                                                                                                                                   'et '
                                                                                                                                                                                                                                                                                   'ikon '
                                                                                                                                                                                                                                                                                   '(f.eks. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'tilordnes '
                                                                                                                                                                                                                                                                                   'den '
                                                                                                                                                                                                                                                                                   'med '
                                                                                                                                                                                                                                                                                   'en '
                                                                                                                                                                                                                                                                                   'gang '
                                                                                                                                                                                                                                                                                   'ved '
                                                                                                                                                                                                                                                                                   'innlasting.',
        'Bild entfernen': 'Fjern bilde',
        'Bild den Symbolen zuordnen': 'Tilordne bildet til ikonene',
        'Zuordnung aufheben': 'Fjern tilordning',
        'Nicht lesbar: %s': 'Kan ikke leses: %s',
        'Hell/Dunkel automatisch umschalten': 'Bytt lys/mørk automatisk',
        'Hell ab': 'Lys fra',
        'Uhr, dunkel ab': ', mørk fra',
        'Uhr': '',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Etiketter '
                                                                                                                                                                                                                                                                                                       'farger '
                                                                                                                                                                                                                                                                                                       'teksten '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'radene '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'listene. '
                                                                                                                                                                                                                                                                                                       'Mørke '
                                                                                                                                                                                                                                                                                                       'etikettfarger '
                                                                                                                                                                                                                                                                                                       'er '
                                                                                                                                                                                                                                                                                                       'vanskelige '
                                                                                                                                                                                                                                                                                                       'å '
                                                                                                                                                                                                                                                                                                       'lese '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'et '
                                                                                                                                                                                                                                                                                                       'mørkt '
                                                                                                                                                                                                                                                                                                       'tema, '
                                                                                                                                                                                                                                                                                                       'lyse '
                                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                                       'et '
                                                                                                                                                                                                                                                                                                       'lyst. '
                                                                                                                                                                                                                                                                                                       'Her '
                                                                                                                                                                                                                                                                                                       'kan '
                                                                                                                                                                                                                                                                                                       'alle '
                                                                                                                                                                                                                                                                                                       'etikettfarger '
                                                                                                                                                                                                                                                                                                       'tilpasses '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'fargetonen '
                                                                                                                                                                                                                                                                                                       'beholdes, '
                                                                                                                                                                                                                                                                                                       'bare '
                                                                                                                                                                                                                                                                                                       'lysstyrken '
                                                                                                                                                                                                                                                                                                       'endres. '
                                                                                                                                                                                                                                                                                                       'De '
                                                                                                                                                                                                                                                                                                       'opprinnelige '
                                                                                                                                                                                                                                                                                                       'fargene '
                                                                                                                                                                                                                                                                                                       'lagres '
                                                                                                                                                                                                                                                                                                       'først.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Klikk på et kort stiller inn temaet med en '
                                                             'gang.',
        'Thema nicht angelegt: %s': 'Temaet ble ikke opprettet: %s',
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
 'fi': {'Lesezeichen': 'Kirjanmerkki',
        'Zoom': 'Zoomaus',
        'Stammbaum': 'Sukupuut',
        'Bearbeiten': 'Muokkaa',
        'Ansicht': 'Näytä',
        'Hilfe': 'Ohje',
        'Name': 'Nimi',
        'Geburtsdatum': 'Syntymäaika',
        'Liste': 'Luettelo',
        'Liste, gruppiert': 'Luettelo, ryhmitelty',
        'Zusammenführen': 'Yhdistä',
        'Nicht vertraulich': 'Ei yksityinen',
        'Schriftart': 'Fontti',
        'Ganz zeigen': 'Näytä kaikki',
        'Ganze Breite': 'Koko leveys',
        'Kartennadel': 'Karttaneula',
        'Kopieren': 'Kopioi',
        'Einfügen': 'Liitä',
        'Suchen': 'Etsi',
        'Zurück': 'Takaisin',
        'Nach oben': 'Ylös',
        'Nach unten': 'Alas',
        'Neu': 'Uusi',
        'Öffnen': 'Avaa',
        'Speichern': 'Tallenna',
        'Drucken': 'Tulosta',
        'Hinweis': 'Tieto',
        'Frage': 'Kysymys',
        'Schlüssel': 'Avain',
        'helle Variante': 'vaalea versio',
        'dunkle Variante': 'tumma versio',
        'Etikettfarben an Thema anpassen': 'Sovita tunnisteiden värit teemaan',
        'Etikettfarben wiederherstellen': 'Palauta tunnisteiden värit',
        'Personen': 'Henkilöt',
        'Beziehungen': 'Suhteet',
        'Familien': 'Perheet',
        'Diagramme': 'Kaaviot',
        'Ereignisse': 'Tapahtumat',
        'Notizen': 'Lisätiedot',
        'Themen-Werkstatt': 'Teemapaja',
        'Mein Thema': 'Oma teema',
        'Ausgangsthema': 'Lähtöteema',
        'Rundung der Ecken': 'Kulmien pyöristys',
        'Zeilenabstand in Listen': 'Rivinväli luetteloissa',
        'Schrift': 'Fontti',
        'Originalsymbole von Gramps': 'Grampsin alkuperäiset kuvakkeet',
        'Symbole': 'Kuvakkeet',
        'Abbrechen': 'Peruuta',
        'Bilder': 'Kuvat',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d kuvaa ladattu, joista %d liitettiin heti.',
        'Zuordnung aufgehoben.': 'Liitos poistettu.',
        'Aus – ich schalte selbst um': 'Pois – vaihdan itse',
        'Nach Uhrzeit': 'Kellonajan mukaan',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'Käyttöjärjestelmän asetusta ei voi lukea.',
        'für helle Themen': 'vaaleille teemoille',
        'für dunkle Themen': 'tummille teemoille',
        'Taufe': 'Kaste',
        'Schließen': 'Sulje',
        'Zurück zum vorherigen Thema': 'Takaisin edelliseen teemaan',
        'Systemschrift': 'Järjestelmäfontti',
        'Thema: %s': 'Teema: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Avaa Asetukset › Teema (teema otetaan '
                                                                 'käyttöön)',
        'Thema einstellen': 'Ota teema käyttöön',
        'Als Ausgangsthema für ein eigenes Thema': 'Oman teeman pohjaksi',
        'Ordner des Themas öffnen': 'Avaa teeman kansio',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'Lisäosaa '
                                                                                                     '”Themes” '
                                                                                                     'ei ole '
                                                                                                     'asennettu '
                                                                                                     '– '
                                                                                                     'asetuksissa '
                                                                                                     'ei ole '
                                                                                                     'välilehteä '
                                                                                                     '”Teema”.',
        'Hintergrund': 'Tausta',
        'Listen und Felder': 'Luettelot ja kentät',
        'Akzent / Auswahl': 'Korostus / valinta',
        'Menüleiste': 'Valikkopalkki',
        'Thema anlegen und einstellen': 'Luo ja ota teema käyttöön',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'Tumma versio lasketaan väreistä '
                                                                          'automaattisesti.',
        'Thema „%s“ angelegt in %s': 'Teema ”%s” luotu kansioon %s',
        'Passend zum Thema': 'Teeman mukaan',
        'Symbole: %s': 'Kuvakkeet: %s',
        'Jetzt': 'Nyt',
        'Symbol': 'Kuvake',
        'Eigenes Bild': 'Oma kuva',
        'Dateiname': 'Tiedostonimi',
        'Bilder laden …': 'Lataa kuvia …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Valitse vasemmalta kuvake ja oikealta kuva.',
        'Bild zugeordnet: %s': 'Kuva liitetty: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Valitse vasemmalta kuvake, jolla on oma kuva.',
        'Bitte rechts ein Bild wählen.': 'Valitse oikealta kuva.',
        'Bild entfernt: %s': 'Kuva poistettu: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Ota teeman oletusfontti käyttöön '
                                                                        'teemaa vaihdettaessa',
        'Wie das Betriebssystem (%s)': 'Kuten käyttöjärjestelmä (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Käyttöjärjestelmä on nyt asetettu '
                                                                    'tilaan ”tumma”.',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Käyttöjärjestelmä on nyt asetettu tilaan '
                                                                  '”vaalea”.',
        'Die Automatik prüft jede Minute.': 'Automatiikka tarkistaa joka minuutti.',
        'Etikett': 'Tunniste',
        'Vorschlag': 'Ehdotus',
        'Etikettfarben anpassen': 'Sovita tunnisteiden värit',
        'Ursprüngliche Farben wiederherstellen': 'Palauta alkuperäiset värit',
        '%d Etikettfarben angepasst.': '%d tunnisteen väriä sovitettu.',
        '%d Etikettfarben wiederhergestellt.': '%d tunnisteen väriä palautettu.',
        'Themen': 'Teemat',
        'Eigenes Thema': 'Oma teema',
        'Eigene Symbole': 'Omat kuvakkeet',
        'Automatik': 'Automatiikka',
        'Etikettfarben': 'Tunnisteiden värit',
        'Dunkle Variante': 'Tumma versio',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Oikea napsautus: Asetukset › Teema ja muuta',
        'Im Stil von %s': 'Tyyli: %s',
        'Hell': 'Vaalea',
        'Dunkel': 'Tumma',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Jokaisella '
                                                                                                                                                                           'teemalla '
                                                                                                                                                                           'on '
                                                                                                                                                                           'oma '
                                                                                                                                                                           'kuvakesarja, '
                                                                                                                                                                           'joka '
                                                                                                                                                                           'vaihtuu '
                                                                                                                                                                           'teeman '
                                                                                                                                                                           'mukana. '
                                                                                                                                                                           'Täällä '
                                                                                                                                                                           'voi '
                                                                                                                                                                           'myös '
                                                                                                                                                                           'valita '
                                                                                                                                                                           'kiinteän '
                                                                                                                                                                           'sarjan, '
                                                                                                                                                                           'joka '
                                                                                                                                                                           'säilyy '
                                                                                                                                                                           'kaikissa '
                                                                                                                                                                           'teemoissa.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Jo '
                                                                                                      'avatut '
                                                                                                      'kartat '
                                                                                                      'näyttävät '
                                                                                                      'uudet '
                                                                                                      'karttaneulat '
                                                                                                      'vasta '
                                                                                                      'Grampsin '
                                                                                                      'uudelleenkäynnistyksen '
                                                                                                      'jälkeen.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Lataa '
                                                                                                                                                                                                                                                                                   'omia '
                                                                                                                                                                                                                                                                                   'kuvia '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'valitse '
                                                                                                                                                                                                                                                                                   'vasemmalta '
                                                                                                                                                                                                                                                                                   'yksi '
                                                                                                                                                                                                                                                                                   'tai '
                                                                                                                                                                                                                                                                                   'useampi '
                                                                                                                                                                                                                                                                                   'kuvake, '
                                                                                                                                                                                                                                                                                   'napsauta '
                                                                                                                                                                                                                                                                                   'oikealla '
                                                                                                                                                                                                                                                                                   'kuvaa '
                                                                                                                                                                                                                                                                                   'ja '
                                                                                                                                                                                                                                                                                   'liitä '
                                                                                                                                                                                                                                                                                   'se. '
                                                                                                                                                                                                                                                                                   'Omat '
                                                                                                                                                                                                                                                                                   'kuvakkeet '
                                                                                                                                                                                                                                                                                   'ovat '
                                                                                                                                                                                                                                                                                   'käytössä '
                                                                                                                                                                                                                                                                                   'kaikissa '
                                                                                                                                                                                                                                                                                   'teemoissa. '
                                                                                                                                                                                                                                                                                   'Jos '
                                                                                                                                                                                                                                                                                   'kuvatiedoston '
                                                                                                                                                                                                                                                                                   'nimi '
                                                                                                                                                                                                                                                                                   'on '
                                                                                                                                                                                                                                                                                   'sama '
                                                                                                                                                                                                                                                                                   'kuin '
                                                                                                                                                                                                                                                                                   'kuvakkeen '
                                                                                                                                                                                                                                                                                   '(esim. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'se '
                                                                                                                                                                                                                                                                                   'liitetään '
                                                                                                                                                                                                                                                                                   'heti '
                                                                                                                                                                                                                                                                                   'latauksessa.',
        'Bild entfernen': 'Poista kuva',
        'Bild den Symbolen zuordnen': 'Liitä kuva kuvakkeisiin',
        'Zuordnung aufheben': 'Poista liitos',
        'Nicht lesbar: %s': 'Ei luettavissa: %s',
        'Hell/Dunkel automatisch umschalten': 'Vaihda vaalea/tumma automaattisesti',
        'Hell ab': 'Vaalea klo',
        'Uhr, dunkel ab': ', tumma klo',
        'Uhr': '',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Tunnisteet '
                                                                                                                                                                                                                                                                                                       'värittävät '
                                                                                                                                                                                                                                                                                                       'luetteloiden '
                                                                                                                                                                                                                                                                                                       'rivien '
                                                                                                                                                                                                                                                                                                       'tekstin. '
                                                                                                                                                                                                                                                                                                       'Tummat '
                                                                                                                                                                                                                                                                                                       'värit '
                                                                                                                                                                                                                                                                                                       'näkyvät '
                                                                                                                                                                                                                                                                                                       'huonosti '
                                                                                                                                                                                                                                                                                                       'tummassa '
                                                                                                                                                                                                                                                                                                       'teemassa, '
                                                                                                                                                                                                                                                                                                       'vaaleat '
                                                                                                                                                                                                                                                                                                       'vaaleassa. '
                                                                                                                                                                                                                                                                                                       'Täällä '
                                                                                                                                                                                                                                                                                                       'kaikki '
                                                                                                                                                                                                                                                                                                       'tunnisteiden '
                                                                                                                                                                                                                                                                                                       'värit '
                                                                                                                                                                                                                                                                                                       'voi '
                                                                                                                                                                                                                                                                                                       'sovittaa '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'sävy '
                                                                                                                                                                                                                                                                                                       'säilyy, '
                                                                                                                                                                                                                                                                                                       'vain '
                                                                                                                                                                                                                                                                                                       'kirkkaus '
                                                                                                                                                                                                                                                                                                       'muuttuu. '
                                                                                                                                                                                                                                                                                                       'Alkuperäiset '
                                                                                                                                                                                                                                                                                                       'värit '
                                                                                                                                                                                                                                                                                                       'tallennetaan '
                                                                                                                                                                                                                                                                                                       'ensin.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Kortin napsautus ottaa teeman heti käyttöön.',
        'Thema nicht angelegt: %s': 'Teemaa ei luotu: %s',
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
 'is': {'Lesezeichen': 'Bókamerki',
        'Zoom': 'Aðdráttur',
        'Stammbaum': 'Ættartré',
        'Bearbeiten': 'Breyta',
        'Ansicht': 'Skoða',
        'Hilfe': 'Hjálp',
        'Name': 'Nafn',
        'Geburtsdatum': 'Fæðingardagur',
        'Liste': 'Listi',
        'Liste, gruppiert': 'Listi, flokkaður',
        'Zusammenführen': 'Sameina',
        'Nicht vertraulich': 'Ekki einkamál',
        'Schriftart': 'Leturgerð',
        'Ganz zeigen': 'Sýna allt',
        'Ganze Breite': 'Full breidd',
        'Kartennadel': 'Kortapinni',
        'Kopieren': 'Afrita',
        'Einfügen': 'Líma',
        'Suchen': 'Leita',
        'Zurück': 'Til baka',
        'Nach oben': 'Upp',
        'Nach unten': 'Niður',
        'Neu': 'Nýtt',
        'Öffnen': 'Opna',
        'Speichern': 'Vista',
        'Drucken': 'Prenta',
        'Hinweis': 'Upplýsingar',
        'Frage': 'Spurning',
        'Schlüssel': 'Lykill',
        'helle Variante': 'ljós útgáfa',
        'dunkle Variante': 'dökk útgáfa',
        'Etikettfarben an Thema anpassen': 'Laga liti merkja að þema',
        'Etikettfarben wiederherstellen': 'Endurheimta liti merkja',
        'Personen': 'Einstaklingar',
        'Beziehungen': 'Tengsl',
        'Familien': 'Fjölskyldur',
        'Diagramme': 'Gröf',
        'Ereignisse': 'Atburðir',
        'Notizen': 'Athugasemdir',
        'Themen-Werkstatt': 'Þemasmiðja',
        'Mein Thema': 'Mitt þema',
        'Ausgangsthema': 'Upphafsþema',
        'Rundung der Ecken': 'Rúnun horna',
        'Zeilenabstand in Listen': 'Línubil í listum',
        'Schrift': 'Letur',
        'Originalsymbole von Gramps': 'Upprunaleg tákn Gramps',
        'Symbole': 'Tákn',
        'Abbrechen': 'Hætta við',
        'Bilder': 'Myndir',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d myndir hlaðnar, þar af %d úthlutað strax.',
        'Zuordnung aufgehoben.': 'Úthlutun fjarlægð.',
        'Aus – ich schalte selbst um': 'Af – ég skipti sjálf(ur)',
        'Nach Uhrzeit': 'Eftir tíma dags',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'Ekki er hægt að lesa stillingu '
                                                                 'stýrikerfisins.',
        'für helle Themen': 'fyrir ljós þemu',
        'für dunkle Themen': 'fyrir dökk þemu',
        'Taufe': 'Skírn',
        'Schließen': 'Loka',
        'Zurück zum vorherigen Thema': 'Aftur í fyrra þema',
        'Systemschrift': 'Kerfisletur',
        'Thema: %s': 'Þema: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Opna Stillingar › Þema (þemað er virkjað)',
        'Thema einstellen': 'Virkja þema',
        'Als Ausgangsthema für ein eigenes Thema': 'Sem grunnur að eigin þema',
        'Ordner des Themas öffnen': 'Opna möppu þemans',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'Viðbótin '
                                                                                                     '„Themes“ '
                                                                                                     'er '
                                                                                                     'ekki '
                                                                                                     'uppsett '
                                                                                                     '– '
                                                                                                     'stillingarnar '
                                                                                                     'hafa '
                                                                                                     'engan '
                                                                                                     'flipa '
                                                                                                     '„Þema“.',
        'Hintergrund': 'Bakgrunnur',
        'Listen und Felder': 'Listar og reitir',
        'Akzent / Auswahl': 'Áherslulitur / val',
        'Menüleiste': 'Valmyndastika',
        'Thema anlegen und einstellen': 'Búa til og virkja þema',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'Dökka útgáfan er reiknuð '
                                                                          'sjálfkrafa út frá litunum.',
        'Thema „%s“ angelegt in %s': 'Þemað „%s“ búið til í %s',
        'Passend zum Thema': 'Í samræmi við þemað',
        'Symbole: %s': 'Tákn: %s',
        'Jetzt': 'Núna',
        'Symbol': 'Tákn',
        'Eigenes Bild': 'Eigin mynd',
        'Dateiname': 'Skráarheiti',
        'Bilder laden …': 'Hlaða myndum …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Veldu tákn til vinstri og mynd til hægri.',
        'Bild zugeordnet: %s': 'Mynd úthlutað: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Veldu tákn með eigin mynd til vinstri.',
        'Bitte rechts ein Bild wählen.': 'Veldu mynd til hægri.',
        'Bild entfernt: %s': 'Mynd fjarlægð: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Nota sjálfgefið letur þemans þegar '
                                                                        'skipt er um þema',
        'Wie das Betriebssystem (%s)': 'Eins og stýrikerfið (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Stýrikerfið er nú stillt á „dökkt“.',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Stýrikerfið er nú stillt á „ljóst“.',
        'Die Automatik prüft jede Minute.': 'Sjálfvirknin athugar á hverri mínútu.',
        'Etikett': 'Merki',
        'Vorschlag': 'Tillaga',
        'Etikettfarben anpassen': 'Laga liti merkja',
        'Ursprüngliche Farben wiederherstellen': 'Endurheimta upprunalega liti',
        '%d Etikettfarben angepasst.': '%d merkjalitir lagaðir.',
        '%d Etikettfarben wiederhergestellt.': '%d merkjalitir endurheimtir.',
        'Themen': 'Þemu',
        'Eigenes Thema': 'Eigið þema',
        'Eigene Symbole': 'Eigin tákn',
        'Automatik': 'Sjálfvirkni',
        'Etikettfarben': 'Litir merkja',
        'Dunkle Variante': 'Dökk útgáfa',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Hægrismella: Stillingar › Þema og fleira',
        'Im Stil von %s': 'Í stíl við %s',
        'Hell': 'Ljóst',
        'Dunkel': 'Dökkt',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Hverju '
                                                                                                                                                                           'þema '
                                                                                                                                                                           'fylgir '
                                                                                                                                                                           'eigið '
                                                                                                                                                                           'táknasett '
                                                                                                                                                                           'sem '
                                                                                                                                                                           'skiptist '
                                                                                                                                                                           'með '
                                                                                                                                                                           'þemanu. '
                                                                                                                                                                           'Hér '
                                                                                                                                                                           'má '
                                                                                                                                                                           'einnig '
                                                                                                                                                                           'velja '
                                                                                                                                                                           'fast '
                                                                                                                                                                           'sett '
                                                                                                                                                                           'sem '
                                                                                                                                                                           'helst '
                                                                                                                                                                           'þá '
                                                                                                                                                                           'með '
                                                                                                                                                                           'öllum '
                                                                                                                                                                           'þemum.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Kort '
                                                                                                      'sem '
                                                                                                      'þegar '
                                                                                                      'eru '
                                                                                                      'opin '
                                                                                                      'sýna '
                                                                                                      'nýja '
                                                                                                      'kortapinna '
                                                                                                      'fyrst '
                                                                                                      'eftir '
                                                                                                      'endurræsingu '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Hladdu '
                                                                                                                                                                                                                                                                                   'eigin '
                                                                                                                                                                                                                                                                                   'myndum '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'veldu '
                                                                                                                                                                                                                                                                                   'eitt '
                                                                                                                                                                                                                                                                                   'eða '
                                                                                                                                                                                                                                                                                   'fleiri '
                                                                                                                                                                                                                                                                                   'tákn '
                                                                                                                                                                                                                                                                                   'til '
                                                                                                                                                                                                                                                                                   'vinstri, '
                                                                                                                                                                                                                                                                                   'smelltu '
                                                                                                                                                                                                                                                                                   'á '
                                                                                                                                                                                                                                                                                   'mynd '
                                                                                                                                                                                                                                                                                   'til '
                                                                                                                                                                                                                                                                                   'hægri '
                                                                                                                                                                                                                                                                                   'og '
                                                                                                                                                                                                                                                                                   'úthlutaðu '
                                                                                                                                                                                                                                                                                   'henni. '
                                                                                                                                                                                                                                                                                   'Eigin '
                                                                                                                                                                                                                                                                                   'tákn '
                                                                                                                                                                                                                                                                                   'gilda '
                                                                                                                                                                                                                                                                                   'með '
                                                                                                                                                                                                                                                                                   'öllum '
                                                                                                                                                                                                                                                                                   'þemum. '
                                                                                                                                                                                                                                                                                   'Ef '
                                                                                                                                                                                                                                                                                   'myndskrá '
                                                                                                                                                                                                                                                                                   'heitir '
                                                                                                                                                                                                                                                                                   'eins '
                                                                                                                                                                                                                                                                                   'og '
                                                                                                                                                                                                                                                                                   'tákn '
                                                                                                                                                                                                                                                                                   '(t.d. '
                                                                                                                                                                                                                                                                                   'gramps-person.png) '
                                                                                                                                                                                                                                                                                   'er '
                                                                                                                                                                                                                                                                                   'henni '
                                                                                                                                                                                                                                                                                   'úthlutað '
                                                                                                                                                                                                                                                                                   'strax '
                                                                                                                                                                                                                                                                                   'við '
                                                                                                                                                                                                                                                                                   'hleðslu.',
        'Bild entfernen': 'Fjarlægja mynd',
        'Bild den Symbolen zuordnen': 'Úthluta táknunum mynd',
        'Zuordnung aufheben': 'Fjarlægja úthlutun',
        'Nicht lesbar: %s': 'Ólæsilegt: %s',
        'Hell/Dunkel automatisch umschalten': 'Skipta sjálfkrafa milli ljóss og dökks',
        'Hell ab': 'Ljóst frá',
        'Uhr, dunkel ab': ', dökkt frá',
        'Uhr': '',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Merki '
                                                                                                                                                                                                                                                                                                       'lita '
                                                                                                                                                                                                                                                                                                       'textann '
                                                                                                                                                                                                                                                                                                       'í '
                                                                                                                                                                                                                                                                                                       'línum '
                                                                                                                                                                                                                                                                                                       'listanna. '
                                                                                                                                                                                                                                                                                                       'Dökkir '
                                                                                                                                                                                                                                                                                                       'litir '
                                                                                                                                                                                                                                                                                                       'sjást '
                                                                                                                                                                                                                                                                                                       'illa '
                                                                                                                                                                                                                                                                                                       'í '
                                                                                                                                                                                                                                                                                                       'dökku '
                                                                                                                                                                                                                                                                                                       'þema '
                                                                                                                                                                                                                                                                                                       'og '
                                                                                                                                                                                                                                                                                                       'ljósir '
                                                                                                                                                                                                                                                                                                       'í '
                                                                                                                                                                                                                                                                                                       'ljósu. '
                                                                                                                                                                                                                                                                                                       'Hér '
                                                                                                                                                                                                                                                                                                       'má '
                                                                                                                                                                                                                                                                                                       'laga '
                                                                                                                                                                                                                                                                                                       'alla '
                                                                                                                                                                                                                                                                                                       'liti '
                                                                                                                                                                                                                                                                                                       'merkja '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'blærinn '
                                                                                                                                                                                                                                                                                                       'helst, '
                                                                                                                                                                                                                                                                                                       'aðeins '
                                                                                                                                                                                                                                                                                                       'birtan '
                                                                                                                                                                                                                                                                                                       'breytist. '
                                                                                                                                                                                                                                                                                                       'Upprunalegu '
                                                                                                                                                                                                                                                                                                       'litirnir '
                                                                                                                                                                                                                                                                                                       'eru '
                                                                                                                                                                                                                                                                                                       'vistaðir '
                                                                                                                                                                                                                                                                                                       'fyrst.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Smelltu á spjald til að virkja þemað strax.',
        'Thema nicht angelegt: %s': 'Þemað var ekki búið til: %s',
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
 'pt': {'Lesezeichen': 'Marcador',
        'Zoom': 'Zoom',
        'Stammbaum': 'Árvores',
        'Bearbeiten': 'Editar',
        'Ansicht': 'Ver',
        'Hilfe': 'Ajuda',
        'Name': 'Nome',
        'Geburtsdatum': 'Data de nascimento',
        'Liste': 'Lista',
        'Liste, gruppiert': 'Lista agrupada',
        'Zusammenführen': 'Fundir',
        'Nicht vertraulich': 'Não privado',
        'Schriftart': 'Tipo de letra',
        'Ganz zeigen': 'Mostrar tudo',
        'Ganze Breite': 'Largura total',
        'Kartennadel': 'Alfinete',
        'Kopieren': 'Copiar',
        'Einfügen': 'Colar',
        'Suchen': 'Procurar',
        'Zurück': 'Voltar',
        'Nach oben': 'Para cima',
        'Nach unten': 'Para baixo',
        'Neu': 'Novo',
        'Öffnen': 'Abrir',
        'Speichern': 'Guardar',
        'Drucken': 'Imprimir',
        'Hinweis': 'Informação',
        'Frage': 'Pergunta',
        'Schlüssel': 'Chave',
        'helle Variante': 'variante clara',
        'dunkle Variante': 'variante escura',
        'Etikettfarben an Thema anpassen': 'Adaptar as cores das etiquetas ao tema',
        'Etikettfarben wiederherstellen': 'Restaurar as cores das etiquetas',
        'Personen': 'Pessoas',
        'Beziehungen': 'Relações',
        'Familien': 'Famílias',
        'Diagramme': 'Gráficos',
        'Ereignisse': 'Eventos',
        'Notizen': 'Notas',
        'Themen-Werkstatt': 'Oficina de temas',
        'Mein Thema': 'O meu tema',
        'Ausgangsthema': 'Tema de partida',
        'Rundung der Ecken': 'Arredondamento dos cantos',
        'Zeilenabstand in Listen': 'Espaçamento das linhas nas listas',
        'Schrift': 'Letra',
        'Originalsymbole von Gramps': 'Ícones originais do Gramps',
        'Symbole': 'Ícones',
        'Abbrechen': 'Cancelar',
        'Bilder': 'Imagens',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d imagens carregadas, %d das quais atribuídas de '
                                                          'imediato.',
        'Zuordnung aufgehoben.': 'Atribuição removida.',
        'Aus – ich schalte selbst um': 'Desligado – mudo eu próprio',
        'Nach Uhrzeit': 'Pela hora do dia',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'Não é possível ler a definição do sistema '
                                                                 'operativo.',
        'für helle Themen': 'para temas claros',
        'für dunkle Themen': 'para temas escuros',
        'Taufe': 'Batismo',
        'Schließen': 'Fechar',
        'Zurück zum vorherigen Thema': 'Voltar ao tema anterior',
        'Systemschrift': 'Letra do sistema',
        'Thema: %s': 'Tema: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Abrir Preferências › Tema (o tema é '
                                                                 'aplicado)',
        'Thema einstellen': 'Aplicar tema',
        'Als Ausgangsthema für ein eigenes Thema': 'Usar como base para um tema próprio',
        'Ordner des Themas öffnen': 'Abrir a pasta do tema',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'O '
                                                                                                     'complemento '
                                                                                                     '«Themes» '
                                                                                                     'não '
                                                                                                     'está '
                                                                                                     'instalado '
                                                                                                     '– as '
                                                                                                     'Preferências '
                                                                                                     'não '
                                                                                                     'têm o '
                                                                                                     'separador '
                                                                                                     '«Tema».',
        'Hintergrund': 'Fundo',
        'Listen und Felder': 'Listas e campos',
        'Akzent / Auswahl': 'Destaque / seleção',
        'Menüleiste': 'Barra de menus',
        'Thema anlegen und einstellen': 'Criar e aplicar tema',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'A variante escura é calculada '
                                                                          'automaticamente a partir das '
                                                                          'cores.',
        'Thema „%s“ angelegt in %s': 'Tema «%s» criado em %s',
        'Passend zum Thema': 'A condizer com o tema',
        'Symbole: %s': 'Ícones: %s',
        'Jetzt': 'Agora',
        'Symbol': 'Ícone',
        'Eigenes Bild': 'Imagem própria',
        'Dateiname': 'Nome do ficheiro',
        'Bilder laden …': 'Carregar imagens …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Escolha um ícone à esquerda e uma imagem à '
                                                              'direita.',
        'Bild zugeordnet: %s': 'Imagem atribuída: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Escolha à esquerda um ícone com imagem própria.',
        'Bitte rechts ein Bild wählen.': 'Escolha uma imagem à direita.',
        'Bild entfernt: %s': 'Imagem removida: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Ao mudar de tema, aplicar a letra '
                                                                        'predefinida do tema',
        'Wie das Betriebssystem (%s)': 'Como o sistema operativo (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'O sistema operativo está atualmente em '
                                                                    '«escuro».',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'O sistema operativo está atualmente em '
                                                                  '«claro».',
        'Die Automatik prüft jede Minute.': 'O modo automático verifica a cada minuto.',
        'Etikett': 'Etiqueta',
        'Vorschlag': 'Sugestão',
        'Etikettfarben anpassen': 'Adaptar cores das etiquetas',
        'Ursprüngliche Farben wiederherstellen': 'Restaurar as cores originais',
        '%d Etikettfarben angepasst.': '%d cores de etiquetas adaptadas.',
        '%d Etikettfarben wiederhergestellt.': '%d cores de etiquetas restauradas.',
        'Themen': 'Temas',
        'Eigenes Thema': 'Tema próprio',
        'Eigene Symbole': 'Ícones próprios',
        'Automatik': 'Automático',
        'Etikettfarben': 'Cores das etiquetas',
        'Dunkle Variante': 'Variante escura',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Clique direito: Preferências › Tema e mais',
        'Im Stil von %s': 'Ao estilo de %s',
        'Hell': 'Claro',
        'Dunkel': 'Escuro',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Cada '
                                                                                                                                                                           'tema '
                                                                                                                                                                           'tem '
                                                                                                                                                                           'o '
                                                                                                                                                                           'seu '
                                                                                                                                                                           'próprio '
                                                                                                                                                                           'conjunto '
                                                                                                                                                                           'de '
                                                                                                                                                                           'ícones, '
                                                                                                                                                                           'que '
                                                                                                                                                                           'muda '
                                                                                                                                                                           'com '
                                                                                                                                                                           'o '
                                                                                                                                                                           'tema. '
                                                                                                                                                                           'Aqui '
                                                                                                                                                                           'também '
                                                                                                                                                                           'se '
                                                                                                                                                                           'pode '
                                                                                                                                                                           'escolher '
                                                                                                                                                                           'um '
                                                                                                                                                                           'conjunto '
                                                                                                                                                                           'fixo, '
                                                                                                                                                                           'que '
                                                                                                                                                                           'se '
                                                                                                                                                                           'mantém '
                                                                                                                                                                           'em '
                                                                                                                                                                           'todos '
                                                                                                                                                                           'os '
                                                                                                                                                                           'temas.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Os '
                                                                                                      'mapas '
                                                                                                      'já '
                                                                                                      'abertos '
                                                                                                      'só '
                                                                                                      'mostram '
                                                                                                      'os '
                                                                                                      'novos '
                                                                                                      'marcadores '
                                                                                                      'depois '
                                                                                                      'de '
                                                                                                      'reiniciar '
                                                                                                      'o '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Carregue '
                                                                                                                                                                                                                                                                                   'imagens '
                                                                                                                                                                                                                                                                                   'próprias '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'escolha '
                                                                                                                                                                                                                                                                                   'à '
                                                                                                                                                                                                                                                                                   'esquerda '
                                                                                                                                                                                                                                                                                   'um '
                                                                                                                                                                                                                                                                                   'ou '
                                                                                                                                                                                                                                                                                   'mais '
                                                                                                                                                                                                                                                                                   'ícones, '
                                                                                                                                                                                                                                                                                   'clique '
                                                                                                                                                                                                                                                                                   'numa '
                                                                                                                                                                                                                                                                                   'imagem '
                                                                                                                                                                                                                                                                                   'à '
                                                                                                                                                                                                                                                                                   'direita '
                                                                                                                                                                                                                                                                                   'e '
                                                                                                                                                                                                                                                                                   'atribua-a. '
                                                                                                                                                                                                                                                                                   'Os '
                                                                                                                                                                                                                                                                                   'ícones '
                                                                                                                                                                                                                                                                                   'próprios '
                                                                                                                                                                                                                                                                                   'aplicam-se '
                                                                                                                                                                                                                                                                                   'a '
                                                                                                                                                                                                                                                                                   'todos '
                                                                                                                                                                                                                                                                                   'os '
                                                                                                                                                                                                                                                                                   'temas. '
                                                                                                                                                                                                                                                                                   'Se '
                                                                                                                                                                                                                                                                                   'um '
                                                                                                                                                                                                                                                                                   'ficheiro '
                                                                                                                                                                                                                                                                                   'de '
                                                                                                                                                                                                                                                                                   'imagem '
                                                                                                                                                                                                                                                                                   'tiver '
                                                                                                                                                                                                                                                                                   'o '
                                                                                                                                                                                                                                                                                   'nome '
                                                                                                                                                                                                                                                                                   'de '
                                                                                                                                                                                                                                                                                   'um '
                                                                                                                                                                                                                                                                                   'ícone '
                                                                                                                                                                                                                                                                                   '(p. '
                                                                                                                                                                                                                                                                                   'ex. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'é '
                                                                                                                                                                                                                                                                                   'atribuído '
                                                                                                                                                                                                                                                                                   'logo '
                                                                                                                                                                                                                                                                                   'ao '
                                                                                                                                                                                                                                                                                   'carregar.',
        'Bild entfernen': 'Remover imagem',
        'Bild den Symbolen zuordnen': 'Atribuir a imagem aos ícones',
        'Zuordnung aufheben': 'Remover atribuição',
        'Nicht lesbar: %s': 'Ilegível: %s',
        'Hell/Dunkel automatisch umschalten': 'Alternar claro/escuro automaticamente',
        'Hell ab': 'Claro a partir das',
        'Uhr, dunkel ab': 'h, escuro a partir das',
        'Uhr': 'h',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'As '
                                                                                                                                                                                                                                                                                                       'etiquetas '
                                                                                                                                                                                                                                                                                                       'colorem '
                                                                                                                                                                                                                                                                                                       'o '
                                                                                                                                                                                                                                                                                                       'texto '
                                                                                                                                                                                                                                                                                                       'das '
                                                                                                                                                                                                                                                                                                       'linhas '
                                                                                                                                                                                                                                                                                                       'nas '
                                                                                                                                                                                                                                                                                                       'listas. '
                                                                                                                                                                                                                                                                                                       'Cores '
                                                                                                                                                                                                                                                                                                       'escuras '
                                                                                                                                                                                                                                                                                                       'quase '
                                                                                                                                                                                                                                                                                                       'não '
                                                                                                                                                                                                                                                                                                       'se '
                                                                                                                                                                                                                                                                                                       'leem '
                                                                                                                                                                                                                                                                                                       'num '
                                                                                                                                                                                                                                                                                                       'tema '
                                                                                                                                                                                                                                                                                                       'escuro, '
                                                                                                                                                                                                                                                                                                       'cores '
                                                                                                                                                                                                                                                                                                       'claras '
                                                                                                                                                                                                                                                                                                       'num '
                                                                                                                                                                                                                                                                                                       'tema '
                                                                                                                                                                                                                                                                                                       'claro. '
                                                                                                                                                                                                                                                                                                       'Aqui '
                                                                                                                                                                                                                                                                                                       'todas '
                                                                                                                                                                                                                                                                                                       'as '
                                                                                                                                                                                                                                                                                                       'cores '
                                                                                                                                                                                                                                                                                                       'podem '
                                                                                                                                                                                                                                                                                                       'ser '
                                                                                                                                                                                                                                                                                                       'adaptadas '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'o '
                                                                                                                                                                                                                                                                                                       'tom '
                                                                                                                                                                                                                                                                                                       'mantém-se, '
                                                                                                                                                                                                                                                                                                       'só '
                                                                                                                                                                                                                                                                                                       'muda '
                                                                                                                                                                                                                                                                                                       'a '
                                                                                                                                                                                                                                                                                                       'luminosidade. '
                                                                                                                                                                                                                                                                                                       'As '
                                                                                                                                                                                                                                                                                                       'cores '
                                                                                                                                                                                                                                                                                                       'originais '
                                                                                                                                                                                                                                                                                                       'são '
                                                                                                                                                                                                                                                                                                       'guardadas '
                                                                                                                                                                                                                                                                                                       'antes.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Clicar num cartão aplica o tema de imediato.',
        'Thema nicht angelegt: %s': 'Tema não criado: %s',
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
 'hu': {'Lesezeichen': 'Könyvjelző',
        'Zoom': 'Nagyítás',
        'Stammbaum': 'Családfák',
        'Bearbeiten': 'Szerkesztés',
        'Ansicht': 'Nézet',
        'Hilfe': 'Súgó',
        'Name': 'Név',
        'Geburtsdatum': 'Születési dátum',
        'Liste': 'Lista',
        'Liste, gruppiert': 'Csoportosított lista',
        'Zusammenführen': 'Egyesítés',
        'Nicht vertraulich': 'Nem bizalmas',
        'Schriftart': 'Betűtípus',
        'Ganz zeigen': 'Teljes nézet',
        'Ganze Breite': 'Teljes szélesség',
        'Kartennadel': 'Térképtű',
        'Kopieren': 'Másolás',
        'Einfügen': 'Beillesztés',
        'Suchen': 'Keresés',
        'Zurück': 'Vissza',
        'Nach oben': 'Fel',
        'Nach unten': 'Le',
        'Neu': 'Új',
        'Öffnen': 'Megnyitás',
        'Speichern': 'Mentés',
        'Drucken': 'Nyomtatás',
        'Hinweis': 'Információ',
        'Frage': 'Kérdés',
        'Schlüssel': 'Kulcs',
        'helle Variante': 'világos változat',
        'dunkle Variante': 'sötét változat',
        'Etikettfarben an Thema anpassen': 'Címkeszínek igazítása a témához',
        'Etikettfarben wiederherstellen': 'Címkeszínek visszaállítása',
        'Personen': 'Személyek',
        'Beziehungen': 'Kapcsolatok',
        'Familien': 'Családok',
        'Diagramme': 'Diagramok',
        'Ereignisse': 'Események',
        'Notizen': 'Jegyzetek',
        'Themen-Werkstatt': 'Témaműhely',
        'Mein Thema': 'Saját téma',
        'Ausgangsthema': 'Kiinduló téma',
        'Rundung der Ecken': 'Sarkok kerekítése',
        'Zeilenabstand in Listen': 'Sortávolság a listákban',
        'Schrift': 'Betűtípus',
        'Originalsymbole von Gramps': 'A Gramps eredeti ikonjai',
        'Symbole': 'Ikonok',
        'Abbrechen': 'Mégse',
        'Bilder': 'Képek',
        '%d Bilder geladen, %d davon gleich zugeordnet.': '%d kép betöltve, ebből %d azonnal hozzárendelve.',
        'Zuordnung aufgehoben.': 'Hozzárendelés törölve.',
        'Aus – ich schalte selbst um': 'Ki – magam váltok',
        'Nach Uhrzeit': 'Napszak szerint',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'Az operációs rendszer beállítása nem '
                                                                 'olvasható.',
        'für helle Themen': 'világos témákhoz',
        'für dunkle Themen': 'sötét témákhoz',
        'Taufe': 'Keresztelő',
        'Schließen': 'Bezárás',
        'Zurück zum vorherigen Thema': 'Vissza az előző témához',
        'Systemschrift': 'Rendszer betűtípusa',
        'Thema: %s': 'Téma: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Beállítások › Téma megnyitása (a téma '
                                                                 'beállításra kerül)',
        'Thema einstellen': 'Téma beállítása',
        'Als Ausgangsthema für ein eigenes Thema': 'Kiindulópont saját témához',
        'Ordner des Themas öffnen': 'A téma mappájának megnyitása',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'A '
                                                                                                     '„Themes” '
                                                                                                     'bővítmény '
                                                                                                     'nincs '
                                                                                                     'telepítve '
                                                                                                     '– a '
                                                                                                     'Beállításokban '
                                                                                                     'nincs '
                                                                                                     '„Téma” '
                                                                                                     'lap.',
        'Hintergrund': 'Háttér',
        'Listen und Felder': 'Listák és mezők',
        'Akzent / Auswahl': 'Kiemelés / kijelölés',
        'Menüleiste': 'Menüsor',
        'Thema anlegen und einstellen': 'Téma létrehozása és beállítása',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'A sötét változat automatikusan '
                                                                          'készül a színekből.',
        'Thema „%s“ angelegt in %s': '„%s” téma létrehozva itt: %s',
        'Passend zum Thema': 'A témához illő',
        'Symbole: %s': 'Ikonok: %s',
        'Jetzt': 'Most',
        'Symbol': 'Ikon',
        'Eigenes Bild': 'Saját kép',
        'Dateiname': 'Fájlnév',
        'Bilder laden …': 'Képek betöltése …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Válasszon bal oldalt egy ikont, jobb oldalt '
                                                              'egy képet.',
        'Bild zugeordnet: %s': 'Kép hozzárendelve: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Válasszon bal oldalt egy saját képpel rendelkező '
                                                           'ikont.',
        'Bitte rechts ein Bild wählen.': 'Válasszon jobb oldalt egy képet.',
        'Bild entfernt: %s': 'Kép eltávolítva: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Témaváltáskor a téma '
                                                                        'alapértelmezett betűtípusának '
                                                                        'beállítása',
        'Wie das Betriebssystem (%s)': 'Mint az operációs rendszer (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Az operációs rendszer jelenleg „sötét” '
                                                                    'beállításon van.',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Az operációs rendszer jelenleg „világos” '
                                                                  'beállításon van.',
        'Die Automatik prüft jede Minute.': 'Az automatika percenként ellenőriz.',
        'Etikett': 'Címke',
        'Vorschlag': 'Javaslat',
        'Etikettfarben anpassen': 'Címkeszínek igazítása',
        'Ursprüngliche Farben wiederherstellen': 'Eredeti színek visszaállítása',
        '%d Etikettfarben angepasst.': '%d címkeszín igazítva.',
        '%d Etikettfarben wiederhergestellt.': '%d címkeszín visszaállítva.',
        'Themen': 'Témák',
        'Eigenes Thema': 'Saját téma',
        'Eigene Symbole': 'Saját ikonok',
        'Automatik': 'Automatika',
        'Etikettfarben': 'Címkeszínek',
        'Dunkle Variante': 'Sötét változat',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Jobb kattintás: Beállítások › Téma és egyebek',
        'Im Stil von %s': 'Stílus: %s',
        'Hell': 'Világos',
        'Dunkel': 'Sötét',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Minden '
                                                                                                                                                                           'témához '
                                                                                                                                                                           'saját '
                                                                                                                                                                           'ikonkészlet '
                                                                                                                                                                           'tartozik, '
                                                                                                                                                                           'amely '
                                                                                                                                                                           'a '
                                                                                                                                                                           'témával '
                                                                                                                                                                           'együtt '
                                                                                                                                                                           'vált. '
                                                                                                                                                                           'Itt '
                                                                                                                                                                           'egy '
                                                                                                                                                                           'készlet '
                                                                                                                                                                           'rögzítve '
                                                                                                                                                                           'is '
                                                                                                                                                                           'választható, '
                                                                                                                                                                           'amely '
                                                                                                                                                                           'minden '
                                                                                                                                                                           'témánál '
                                                                                                                                                                           'megmarad.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'A már '
                                                                                                      'megnyitott '
                                                                                                      'térképek '
                                                                                                      'az új '
                                                                                                      'térképtűket '
                                                                                                      'csak '
                                                                                                      'a '
                                                                                                      'Gramps '
                                                                                                      'újraindítása '
                                                                                                      'után '
                                                                                                      'mutatják.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Töltsön '
                                                                                                                                                                                                                                                                                   'be '
                                                                                                                                                                                                                                                                                   'saját '
                                                                                                                                                                                                                                                                                   'képeket '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'bal '
                                                                                                                                                                                                                                                                                   'oldalt '
                                                                                                                                                                                                                                                                                   'válasszon '
                                                                                                                                                                                                                                                                                   'egy '
                                                                                                                                                                                                                                                                                   'vagy '
                                                                                                                                                                                                                                                                                   'több '
                                                                                                                                                                                                                                                                                   'ikont, '
                                                                                                                                                                                                                                                                                   'jobb '
                                                                                                                                                                                                                                                                                   'oldalt '
                                                                                                                                                                                                                                                                                   'kattintson '
                                                                                                                                                                                                                                                                                   'egy '
                                                                                                                                                                                                                                                                                   'képre, '
                                                                                                                                                                                                                                                                                   'és '
                                                                                                                                                                                                                                                                                   'rendelje '
                                                                                                                                                                                                                                                                                   'hozzá. '
                                                                                                                                                                                                                                                                                   'A '
                                                                                                                                                                                                                                                                                   'saját '
                                                                                                                                                                                                                                                                                   'ikonok '
                                                                                                                                                                                                                                                                                   'minden '
                                                                                                                                                                                                                                                                                   'témánál '
                                                                                                                                                                                                                                                                                   'érvényesek. '
                                                                                                                                                                                                                                                                                   'Ha '
                                                                                                                                                                                                                                                                                   'egy '
                                                                                                                                                                                                                                                                                   'képfájl '
                                                                                                                                                                                                                                                                                   'neve '
                                                                                                                                                                                                                                                                                   'megegyezik '
                                                                                                                                                                                                                                                                                   'egy '
                                                                                                                                                                                                                                                                                   'ikonéval '
                                                                                                                                                                                                                                                                                   '(pl. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'betöltéskor '
                                                                                                                                                                                                                                                                                   'azonnal '
                                                                                                                                                                                                                                                                                   'hozzárendelődik.',
        'Bild entfernen': 'Kép eltávolítása',
        'Bild den Symbolen zuordnen': 'Kép hozzárendelése az ikonokhoz',
        'Zuordnung aufheben': 'Hozzárendelés törlése',
        'Nicht lesbar: %s': 'Nem olvasható: %s',
        'Hell/Dunkel automatisch umschalten': 'Világos/sötét automatikus váltása',
        'Hell ab': 'Világos ettől:',
        'Uhr, dunkel ab': 'óra, sötét ettől:',
        'Uhr': 'óra',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'A '
                                                                                                                                                                                                                                                                                                       'címkék '
                                                                                                                                                                                                                                                                                                       'színezik '
                                                                                                                                                                                                                                                                                                       'a '
                                                                                                                                                                                                                                                                                                       'sorok '
                                                                                                                                                                                                                                                                                                       'szövegét '
                                                                                                                                                                                                                                                                                                       'a '
                                                                                                                                                                                                                                                                                                       'listákban. '
                                                                                                                                                                                                                                                                                                       'A '
                                                                                                                                                                                                                                                                                                       'sötét '
                                                                                                                                                                                                                                                                                                       'címkeszínek '
                                                                                                                                                                                                                                                                                                       'sötét '
                                                                                                                                                                                                                                                                                                       'témában '
                                                                                                                                                                                                                                                                                                       'alig '
                                                                                                                                                                                                                                                                                                       'olvashatók, '
                                                                                                                                                                                                                                                                                                       'a '
                                                                                                                                                                                                                                                                                                       'világosak '
                                                                                                                                                                                                                                                                                                       'világosban. '
                                                                                                                                                                                                                                                                                                       'Itt '
                                                                                                                                                                                                                                                                                                       'minden '
                                                                                                                                                                                                                                                                                                       'címkeszín '
                                                                                                                                                                                                                                                                                                       'igazítható '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'az '
                                                                                                                                                                                                                                                                                                       'árnyalat '
                                                                                                                                                                                                                                                                                                       'marad, '
                                                                                                                                                                                                                                                                                                       'csak '
                                                                                                                                                                                                                                                                                                       'a '
                                                                                                                                                                                                                                                                                                       'világosság '
                                                                                                                                                                                                                                                                                                       'változik. '
                                                                                                                                                                                                                                                                                                       'Az '
                                                                                                                                                                                                                                                                                                       'eredeti '
                                                                                                                                                                                                                                                                                                       'színek '
                                                                                                                                                                                                                                                                                                       'előbb '
                                                                                                                                                                                                                                                                                                       'mentésre '
                                                                                                                                                                                                                                                                                                       'kerülnek.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Egy kártyára kattintva a téma azonnal beáll.',
        'Thema nicht angelegt: %s': 'A téma nem jött létre: %s',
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
 'sl': {'Lesezeichen': 'Zaznamek',
        'Zoom': 'Povečava',
        'Stammbaum': 'Rodovniki',
        'Bearbeiten': 'Uredi',
        'Ansicht': 'Pogled',
        'Hilfe': 'Pomoč',
        'Name': 'Ime',
        'Geburtsdatum': 'Datum rojstva',
        'Liste': 'Seznam',
        'Liste, gruppiert': 'Združen seznam',
        'Zusammenführen': 'Združi',
        'Nicht vertraulich': 'Ni zasebno',
        'Schriftart': 'Pisava',
        'Ganz zeigen': 'Pokaži vse',
        'Ganze Breite': 'Celotna širina',
        'Kartennadel': 'Bucika',
        'Kopieren': 'Kopiraj',
        'Einfügen': 'Prilepi',
        'Suchen': 'Išči',
        'Zurück': 'Nazaj',
        'Nach oben': 'Gor',
        'Nach unten': 'Dol',
        'Neu': 'Novo',
        'Öffnen': 'Odpri',
        'Speichern': 'Shrani',
        'Drucken': 'Natisni',
        'Hinweis': 'Obvestilo',
        'Frage': 'Vprašanje',
        'Schlüssel': 'Ključ',
        'helle Variante': 'svetla različica',
        'dunkle Variante': 'temna različica',
        'Etikettfarben an Thema anpassen': 'Prilagodi barve oznak temi',
        'Etikettfarben wiederherstellen': 'Obnovi barve oznak',
        'Personen': 'Osebe',
        'Beziehungen': 'Sorodstva',
        'Familien': 'Družine',
        'Diagramme': 'Grafikoni',
        'Ereignisse': 'Dogodki',
        'Notizen': 'Opombe',
        'Themen-Werkstatt': 'Delavnica tem',
        'Mein Thema': 'Moja tema',
        'Ausgangsthema': 'Izhodiščna tema',
        'Rundung der Ecken': 'Zaobljenost kotov',
        'Zeilenabstand in Listen': 'Razmik vrstic v seznamih',
        'Schrift': 'Pisava',
        'Originalsymbole von Gramps': 'Izvirne ikone Gramps',
        'Symbole': 'Ikone',
        'Abbrechen': 'Prekliči',
        'Bilder': 'Slike',
        '%d Bilder geladen, %d davon gleich zugeordnet.': 'Naloženih slik: %d, od tega takoj dodeljenih: %d.',
        'Zuordnung aufgehoben.': 'Dodelitev odstranjena.',
        'Aus – ich schalte selbst um': 'Izklopljeno – preklapljam sam',
        'Nach Uhrzeit': 'Po uri',
        'Die Einstellung des Betriebssystems ist nicht lesbar.': 'Nastavitve operacijskega sistema ni mogoče '
                                                                 'prebrati.',
        'für helle Themen': 'za svetle teme',
        'für dunkle Themen': 'za temne teme',
        'Taufe': 'Krst',
        'Schließen': 'Zapri',
        'Zurück zum vorherigen Thema': 'Nazaj na prejšnjo temo',
        'Systemschrift': 'Sistemska pisava',
        'Thema: %s': 'Tema: %s',
        'Einstellungen › Thema öffnen (Thema wird eingestellt)': 'Odpri Nastavitve › Tema (tema se uporabi)',
        'Thema einstellen': 'Uporabi temo',
        'Als Ausgangsthema für ein eigenes Thema': 'Kot izhodišče za lastno temo',
        'Ordner des Themas öffnen': 'Odpri mapo teme',
        'Das Addon „Themes“ ist nicht installiert – die Einstellungen haben keinen Reiter „Thema“.': 'Dodatek '
                                                                                                     '»Themes« '
                                                                                                     'ni '
                                                                                                     'nameščen '
                                                                                                     '– '
                                                                                                     'Nastavitve '
                                                                                                     'nimajo '
                                                                                                     'zavihka '
                                                                                                     '»Tema«.',
        'Hintergrund': 'Ozadje',
        'Listen und Felder': 'Seznami in polja',
        'Akzent / Auswahl': 'Poudarek / izbira',
        'Menüleiste': 'Menijska vrstica',
        'Thema anlegen und einstellen': 'Ustvari in uporabi temo',
        'Die dunkle Variante wird aus den Farben automatisch berechnet.': 'Temna različica se samodejno '
                                                                          'izračuna iz barv.',
        'Thema „%s“ angelegt in %s': 'Tema »%s« ustvarjena v %s',
        'Passend zum Thema': 'Skladno s temo',
        'Symbole: %s': 'Ikone: %s',
        'Jetzt': 'Zdaj',
        'Symbol': 'Ikona',
        'Eigenes Bild': 'Lastna slika',
        'Dateiname': 'Ime datoteke',
        'Bilder laden …': 'Naloži slike …',
        'Bitte links ein Symbol und rechts ein Bild wählen.': 'Izberite ikono na levi in sliko na desni.',
        'Bild zugeordnet: %s': 'Slika dodeljena: %s',
        'Bitte links ein Symbol mit eigenem Bild wählen.': 'Na levi izberite ikono z lastno sliko.',
        'Bitte rechts ein Bild wählen.': 'Izberite sliko na desni.',
        'Bild entfernt: %s': 'Slika odstranjena: %s',
        'Beim Themenwechsel die Standardschrift des Themas einstellen': 'Ob menjavi teme uporabi privzeto '
                                                                        'pisavo teme',
        'Wie das Betriebssystem (%s)': 'Kot operacijski sistem (%s)',
        'Das Betriebssystem ist zurzeit auf „dunkel“ eingestellt.': 'Operacijski sistem je trenutno '
                                                                    'nastavljen na »temno«.',
        'Das Betriebssystem ist zurzeit auf „hell“ eingestellt.': 'Operacijski sistem je trenutno nastavljen '
                                                                  'na »svetlo«.',
        'Die Automatik prüft jede Minute.': 'Samodejni način preverja vsako minuto.',
        'Etikett': 'Oznaka',
        'Vorschlag': 'Predlog',
        'Etikettfarben anpassen': 'Prilagodi barve oznak',
        'Ursprüngliche Farben wiederherstellen': 'Obnovi izvirne barve',
        '%d Etikettfarben angepasst.': 'Prilagojenih barv oznak: %d.',
        '%d Etikettfarben wiederhergestellt.': 'Obnovljenih barv oznak: %d.',
        'Themen': 'Teme',
        'Eigenes Thema': 'Lastna tema',
        'Eigene Symbole': 'Lastne ikone',
        'Automatik': 'Samodejno',
        'Etikettfarben': 'Barve oznak',
        'Dunkle Variante': 'Temna različica',
        'Rechtsklick: Einstellungen › Thema und mehr': 'Desni klik: Nastavitve › Tema in več',
        'Im Stil von %s': 'V slogu %s',
        'Hell': 'Svetlo',
        'Dunkel': 'Temno',
        'Zu jedem Thema gehört ein eigener Satz Symbole, der beim Themenwechsel mitwechselt. Hier lässt sich auch ein Satz fest wählen, der dann bei jedem Thema bleibt.': 'Vsaka '
                                                                                                                                                                           'tema '
                                                                                                                                                                           'ima '
                                                                                                                                                                           'svoj '
                                                                                                                                                                           'nabor '
                                                                                                                                                                           'ikon, '
                                                                                                                                                                           'ki '
                                                                                                                                                                           'se '
                                                                                                                                                                           'zamenja '
                                                                                                                                                                           'skupaj '
                                                                                                                                                                           's '
                                                                                                                                                                           'temo. '
                                                                                                                                                                           'Tu '
                                                                                                                                                                           'lahko '
                                                                                                                                                                           'izberete '
                                                                                                                                                                           'tudi '
                                                                                                                                                                           'stalen '
                                                                                                                                                                           'nabor, '
                                                                                                                                                                           'ki '
                                                                                                                                                                           'ostane '
                                                                                                                                                                           'pri '
                                                                                                                                                                           'vsaki '
                                                                                                                                                                           'temi.',
        'Bereits geöffnete Landkarten zeigen neue Kartennadeln erst nach einem Neustart von Gramps.': 'Že '
                                                                                                      'odprti '
                                                                                                      'zemljevidi '
                                                                                                      'pokažejo '
                                                                                                      'nove '
                                                                                                      'bucike '
                                                                                                      'šele '
                                                                                                      'po '
                                                                                                      'ponovnem '
                                                                                                      'zagonu '
                                                                                                      'programa '
                                                                                                      'Gramps.',
        'Eigene Bilder laden (PNG, SVG, JPG, ICO …), links ein oder mehrere Symbole wählen, rechts ein Bild anklicken und zuordnen. Eigene Symbole gelten bei jedem Thema. Heißt eine Bilddatei wie ein Symbol (z. B. gramps-person.png), wird sie beim Laden gleich zugeordnet.': 'Naložite '
                                                                                                                                                                                                                                                                                   'lastne '
                                                                                                                                                                                                                                                                                   'slike '
                                                                                                                                                                                                                                                                                   '(PNG, '
                                                                                                                                                                                                                                                                                   'SVG, '
                                                                                                                                                                                                                                                                                   'JPG, '
                                                                                                                                                                                                                                                                                   'ICO '
                                                                                                                                                                                                                                                                                   '…), '
                                                                                                                                                                                                                                                                                   'na '
                                                                                                                                                                                                                                                                                   'levi '
                                                                                                                                                                                                                                                                                   'izberite '
                                                                                                                                                                                                                                                                                   'eno '
                                                                                                                                                                                                                                                                                   'ali '
                                                                                                                                                                                                                                                                                   'več '
                                                                                                                                                                                                                                                                                   'ikon, '
                                                                                                                                                                                                                                                                                   'na '
                                                                                                                                                                                                                                                                                   'desni '
                                                                                                                                                                                                                                                                                   'kliknite '
                                                                                                                                                                                                                                                                                   'sliko '
                                                                                                                                                                                                                                                                                   'in '
                                                                                                                                                                                                                                                                                   'jo '
                                                                                                                                                                                                                                                                                   'dodelite. '
                                                                                                                                                                                                                                                                                   'Lastne '
                                                                                                                                                                                                                                                                                   'ikone '
                                                                                                                                                                                                                                                                                   'veljajo '
                                                                                                                                                                                                                                                                                   'pri '
                                                                                                                                                                                                                                                                                   'vsaki '
                                                                                                                                                                                                                                                                                   'temi. '
                                                                                                                                                                                                                                                                                   'Če '
                                                                                                                                                                                                                                                                                   'se '
                                                                                                                                                                                                                                                                                   'slikovna '
                                                                                                                                                                                                                                                                                   'datoteka '
                                                                                                                                                                                                                                                                                   'imenuje '
                                                                                                                                                                                                                                                                                   'enako '
                                                                                                                                                                                                                                                                                   'kot '
                                                                                                                                                                                                                                                                                   'ikona '
                                                                                                                                                                                                                                                                                   '(npr. '
                                                                                                                                                                                                                                                                                   'gramps-person.png), '
                                                                                                                                                                                                                                                                                   'se '
                                                                                                                                                                                                                                                                                   'dodeli '
                                                                                                                                                                                                                                                                                   'takoj '
                                                                                                                                                                                                                                                                                   'ob '
                                                                                                                                                                                                                                                                                   'nalaganju.',
        'Bild entfernen': 'Odstrani sliko',
        'Bild den Symbolen zuordnen': 'Dodeli sliko ikonam',
        'Zuordnung aufheben': 'Odstrani dodelitev',
        'Nicht lesbar: %s': 'Ni berljivo: %s',
        'Hell/Dunkel automatisch umschalten': 'Samodejno preklapljaj svetlo/temno',
        'Hell ab': 'Svetlo od',
        'Uhr, dunkel ab': 'h, temno od',
        'Uhr': 'h',
        'Etiketten färben die Schrift der Zeilen in den Listen. Dunkle Etikettfarben sind im dunklen Thema kaum lesbar, helle im hellen. Hier lassen sich alle Etikettfarben passend machen – der Farbton bleibt, nur die Helligkeit ändert sich. Die ursprünglichen Farben werden vorher gesichert.': 'Oznake '
                                                                                                                                                                                                                                                                                                       'obarvajo '
                                                                                                                                                                                                                                                                                                       'besedilo '
                                                                                                                                                                                                                                                                                                       'vrstic '
                                                                                                                                                                                                                                                                                                       'v '
                                                                                                                                                                                                                                                                                                       'seznamih. '
                                                                                                                                                                                                                                                                                                       'Temne '
                                                                                                                                                                                                                                                                                                       'barve '
                                                                                                                                                                                                                                                                                                       'oznak '
                                                                                                                                                                                                                                                                                                       'so '
                                                                                                                                                                                                                                                                                                       'v '
                                                                                                                                                                                                                                                                                                       'temni '
                                                                                                                                                                                                                                                                                                       'temi '
                                                                                                                                                                                                                                                                                                       'slabo '
                                                                                                                                                                                                                                                                                                       'berljive, '
                                                                                                                                                                                                                                                                                                       'svetle '
                                                                                                                                                                                                                                                                                                       'v '
                                                                                                                                                                                                                                                                                                       'svetli. '
                                                                                                                                                                                                                                                                                                       'Tukaj '
                                                                                                                                                                                                                                                                                                       'lahko '
                                                                                                                                                                                                                                                                                                       'vse '
                                                                                                                                                                                                                                                                                                       'barve '
                                                                                                                                                                                                                                                                                                       'oznak '
                                                                                                                                                                                                                                                                                                       'prilagodite '
                                                                                                                                                                                                                                                                                                       '– '
                                                                                                                                                                                                                                                                                                       'odtenek '
                                                                                                                                                                                                                                                                                                       'ostane, '
                                                                                                                                                                                                                                                                                                       'spremeni '
                                                                                                                                                                                                                                                                                                       'se '
                                                                                                                                                                                                                                                                                                       'le '
                                                                                                                                                                                                                                                                                                       'svetlost. '
                                                                                                                                                                                                                                                                                                       'Izvirne '
                                                                                                                                                                                                                                                                                                       'barve '
                                                                                                                                                                                                                                                                                                       'se '
                                                                                                                                                                                                                                                                                                       'prej '
                                                                                                                                                                                                                                                                                                       'shranijo.',
        'Klick auf eine Karte stellt das Thema sofort ein.': 'Klik na kartico takoj uporabi temo.',
        'Thema nicht angelegt: %s': 'Tema ni bila ustvarjena: %s',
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
