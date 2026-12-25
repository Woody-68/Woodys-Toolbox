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


TABELLE = {'en': {'Kind von': 'child of',
        'Vater/Mutter von': 'parent of',
        'verheiratet mit': 'married to',
        'keine Verbindung gefunden': 'no connection found',
        'Paten suchen': 'Searching godparents',
        'Patenverbindungen: Notiz': 'Godparent connections: note',
        'Patenverbindungen: Etikett': 'Godparent connections: tag',
        'Patenschaften sammeln': 'Collecting godparenthoods',
        'ohne eigene Familie': 'no family of their own',
        'ohne Jahr': 'no year',
        'Paten und Trauzeugen': 'Godparents and witnesses',
        'nur Paten': 'godparents only',
        'nur Trauzeugen/Zeugen': 'witnesses only',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Maximum number '
                                                                                             'of steps '
                                                                                             '(parents, '
                                                                                             'children, '
                                                                                             'marriages) in '
                                                                                             'a connection',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Lists everyone who '
                                                                                        'was godparent or '
                                                                                        'witness for at '
                                                                                        'least two families',
        'Hinweise': 'Hints',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Saves the '
                                                                                            'connection and '
                                                                                            'hints for this '
                                                                                            'pair as a '
                                                                                            'research note '
                                                                                            'on the '
                                                                                            'godparent',
        'Patenverbindungen': 'Godparent connections',
        'Pate oder Zeuge wählen': 'Choose godparent or witness',
        'Abbrechen': 'Cancel',
        'Speichern': 'Save',
        'Patenverbindung': 'Godparent link',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Enclosed places (hamlets, farms, '
                                                                          'church …) are included',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Only families that provided '
                                                                               'godparents or witnesses for '
                                                                               'each other',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Reads all godparenthoods and '
                                                                      'witnesses again from the database',
        'Doppelklick öffnet das Ereignis': 'Double-click opens the event',
        'Blutsverwandt: %s (Schritte: %d)': 'Blood relatives: %s (steps: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Related by marriage (steps: %d)',
        'Aktive Person': 'Active person',
        'Person wählen …': 'Choose person …',
        'Alle Paten durchsuchen': 'Search all godparents',
        'Pate / Zeuge': 'Godparent / witness',
        'Familien': 'Families',
        'Familie A': 'Family A',
        'Familie B': 'Family B',
        'Verbindung': 'Connection',
        'Als Notiz an den Paten': 'Note on the godparent',
        'Familien markieren': 'Tag families',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Adds the tag “%s” to both families and '
                                                                  'the godparent',
        'Als Bild speichern …': 'Save as image …',
        'Schließen': 'Close',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d people were godparent or '
                                                                           'witness for at least two '
                                                                           'families.',
        'Verbindungen suchen': 'Searching connections',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Families: %d, pairs: %d, connected: %d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Tag “%s” added to %d objects.',
        'nur gegenseitige': 'mutual only',
        'Neu einlesen': 'Reload',
        'Jahr': 'Year',
        'Rolle': 'Role',
        'aus Familie': 'from family',
        'bei Familie': 'for family',
        'alle Orte (%d)': 'all places (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'No godparents or '
                                                                                      'witnesses between '
                                                                                      'different families '
                                                                                      'found.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d families, %d connections, %d of them '
                                                               'mutual.',
        'Pate ist mit Familie %s verbunden: %s': 'Godparent is connected to family %s: %s',
        'Mutter': 'Mother',
        'Vater': 'Father',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Common places: %s – neighbours or '
                                                                 'relatives in the place?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': '%s was also godparent/witness for both families.',
        'Keine Person gewählt': 'No person selected',
        'Suchtiefe': 'Search depth',
        'Ein Pate oder Zeuge': 'One godparent or witness',
        'Patennetz eines Ortes': 'Godparent network of a place',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s was '
                                                                                                 'godparent/witness '
                                                                                                 'for only '
                                                                                                 '%d '
                                                                                                 'family(ies) '
                                                                                                 '– at least '
                                                                                                 'two are '
                                                                                                 'needed to '
                                                                                                 'compare.',
        'Gespeichert: %s': 'Saved: %s',
        'Notiz bei %s angelegt.': 'Note added to %s.',
        'Notiz bei %s aktualisiert.': 'Note updated for %s.',
        'Ort': 'Place',
        'von': 'from',
        'bis': 'to',
        'verwandt': 'related',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Godparent (*%d) about the '
                                                                                 'same age as %s – siblings '
                                                                                 'or cousins possible.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Godparent (*%d) a '
                                                                                          'generation older '
                                                                                          'than %s – '
                                                                                          'uncle/aunt or '
                                                                                          'grandparent '
                                                                                          'possible.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (family A) was %s at family B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (family B) was %s at family A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Godparent '
                                                                                                         '%s '
                                                                                                         'has '
                                                                                                         'the '
                                                                                                         'name '
                                                                                                         '%s '
                                                                                                         'like '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'in '
                                                                                                         'family '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'perhaps '
                                                                                                         'siblings '
                                                                                                         'or '
                                                                                                         'uncle/aunt.',
        ' (Taufe um %d suchen)': ' (look for a baptism around %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Same name %s: %s – perhaps siblings.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Same name %s: %s – perhaps related.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Parents of %s (family %s) are not recorded%s.',
        'Pate aus dieser Familie': 'godparent from this family',
        'Trauzeuge': 'Wedding witness',
        'gegenseitig': 'mutual',
        'Person ohne eigene Familie': 'person without own family',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Click: highlight family · double-click: '
                                                                'edit',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Similar sounding names %s / %s: %s – '
                                                                   'spelling variants?',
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
 'fr': {'Kind von': 'enfant de',
        'Vater/Mutter von': 'parent de',
        'verheiratet mit': 'marié(e) à',
        'keine Verbindung gefunden': 'aucun lien trouvé',
        'Paten suchen': 'Recherche des parrains',
        'Patenverbindungen: Notiz': 'Liens par les parrains : note',
        'Patenverbindungen: Etikett': 'Liens par les parrains : étiquette',
        'Patenschaften sammeln': 'Collecte des parrainages',
        'ohne eigene Familie': 'sans famille propre',
        'ohne Jahr': 'sans année',
        'Paten und Trauzeugen': 'Parrains et témoins',
        'nur Paten': 'parrains seulement',
        'nur Trauzeugen/Zeugen': 'témoins seulement',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Nombre maximal '
                                                                                             "d'étapes "
                                                                                             '(parents, '
                                                                                             'enfants, '
                                                                                             "mariages) d'un "
                                                                                             'lien',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Liste toutes les '
                                                                                        'personnes parrain '
                                                                                        "ou témoin d'au "
                                                                                        'moins deux familles',
        'Hinweise': 'Indices',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Enregistre le '
                                                                                            'lien et les '
                                                                                            'indices de '
                                                                                            'cette paire '
                                                                                            'comme note '
                                                                                            '(recherche) du '
                                                                                            'parrain',
        'Patenverbindungen': 'Liens par les parrains',
        'Pate oder Zeuge wählen': 'Choisir parrain ou témoin',
        'Abbrechen': 'Annuler',
        'Speichern': 'Enregistrer',
        'Patenverbindung': 'Lien parrain',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Les lieux inclus (hameaux, '
                                                                          'fermes, église …) sont comptés',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Seulement les familles qui '
                                                                               'se sont mutuellement fourni '
                                                                               'parrains ou témoins',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Relit tous les parrainages et '
                                                                      'témoignages dans la base',
        'Doppelklick öffnet das Ereignis': "Double-clic ouvre l'événement",
        'Blutsverwandt: %s (Schritte: %d)': 'Parents par le sang : %s (étapes : %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Alliés par mariage (étapes : %d)',
        'Aktive Person': 'Personne active',
        'Person wählen …': 'Choisir une personne …',
        'Alle Paten durchsuchen': 'Parcourir tous les parrains',
        'Pate / Zeuge': 'Parrain / témoin',
        'Familien': 'Familles',
        'Familie A': 'Famille A',
        'Familie B': 'Famille B',
        'Verbindung': 'Lien',
        'Als Notiz an den Paten': 'Note au parrain',
        'Familien markieren': 'Marquer les familles',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': "Ajoute l'étiquette « %s » aux deux "
                                                                  'familles et au parrain',
        'Als Bild speichern …': 'Enregistrer comme image …',
        'Schließen': 'Fermer',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d personnes ont été parrain ou '
                                                                           "témoin d'au moins deux familles.",
        'Verbindungen suchen': 'Recherche des liens',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Familles : %d, paires : %d, dont liées : %d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Étiquette « %s » ajoutée à %d objets.',
        'nur gegenseitige': 'réciproques seulement',
        'Neu einlesen': 'Recharger',
        'Jahr': 'Année',
        'Rolle': 'Rôle',
        'aus Familie': 'de la famille',
        'bei Familie': 'pour la famille',
        'alle Orte (%d)': 'tous les lieux (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Aucun parrain ou '
                                                                                      'témoin entre familles '
                                                                                      'différentes trouvé.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d familles, %d liens, dont %d réciproques.',
        'Pate ist mit Familie %s verbunden: %s': 'Le parrain est lié à la famille %s : %s',
        'Mutter': 'Mère',
        'Vater': 'Père',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Lieux communs : %s – voisins ou parents '
                                                                 'sur place ?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': '%s a aussi été parrain/témoin des deux familles.',
        'Keine Person gewählt': 'Aucune personne choisie',
        'Suchtiefe': 'Profondeur',
        'Ein Pate oder Zeuge': 'Un parrain ou témoin',
        'Patennetz eines Ortes': "Réseau de parrains d'un lieu",
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': "%s n'a été "
                                                                                                 'parrain/témoin '
                                                                                                 'que pour '
                                                                                                 '%d '
                                                                                                 'famille(s) '
                                                                                                 '– il en '
                                                                                                 'faut au '
                                                                                                 'moins '
                                                                                                 'deux.',
        'Gespeichert: %s': 'Enregistré : %s',
        'Notiz bei %s angelegt.': 'Note ajoutée à %s.',
        'Notiz bei %s aktualisiert.': 'Note de %s mise à jour.',
        'Ort': 'Lieu',
        'von': 'de',
        'bis': 'à',
        'verwandt': 'apparentés',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Parrain (*%d) à peu près '
                                                                                 'du même âge que %s – '
                                                                                 'frères/sœurs ou cousins '
                                                                                 'possibles.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Parrain (*%d) '
                                                                                          "d'une génération "
                                                                                          'plus âgé que %s – '
                                                                                          'oncle/tante ou '
                                                                                          'grand-parent '
                                                                                          'possible.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (famille A) a été %s dans la famille B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (famille B) a été %s dans la famille A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Le '
                                                                                                         'parrain '
                                                                                                         '%s '
                                                                                                         'porte '
                                                                                                         'le '
                                                                                                         'nom '
                                                                                                         '%s '
                                                                                                         'comme '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'de '
                                                                                                         'la '
                                                                                                         'famille '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'peut-être '
                                                                                                         'frère/sœur '
                                                                                                         'ou '
                                                                                                         'oncle/tante.',
        ' (Taufe um %d suchen)': ' (chercher un baptême vers %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Même nom %s : %s – peut-être frère et sœur.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Même nom %s : %s – peut-être apparentés.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Les parents de %s (famille %s) ne sont pas '
                                                            'saisis%s.',
        'Pate aus dieser Familie': 'parrain issu de cette famille',
        'Trauzeuge': 'Témoin de mariage',
        'gegenseitig': 'réciproque',
        'Person ohne eigene Familie': 'personne sans famille propre',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Clic : mettre en évidence · double-clic : '
                                                                'modifier',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Noms à consonance proche %s / %s : %s – '
                                                                   "variantes d'orthographe ?",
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
 'nl': {'Kind von': 'kind van',
        'Vater/Mutter von': 'ouder van',
        'verheiratet mit': 'gehuwd met',
        'keine Verbindung gefunden': 'geen verbinding gevonden',
        'Paten suchen': 'Peetouders zoeken',
        'Patenverbindungen: Notiz': 'Peetoudersverbanden: notitie',
        'Patenverbindungen: Etikett': 'Peetoudersverbanden: label',
        'Patenschaften sammeln': 'Peetouderschappen verzamelen',
        'ohne eigene Familie': 'zonder eigen gezin',
        'ohne Jahr': 'zonder jaar',
        'Paten und Trauzeugen': 'Peetouders en getuigen',
        'nur Paten': 'alleen peetouders',
        'nur Trauzeugen/Zeugen': 'alleen getuigen',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Hoeveel '
                                                                                             'stappen '
                                                                                             '(ouders, '
                                                                                             'kinderen, '
                                                                                             'huwelijken) '
                                                                                             'een verbinding '
                                                                                             'maximaal mag '
                                                                                             'hebben',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Toont iedereen die '
                                                                                        'bij minstens twee '
                                                                                        'gezinnen peetouder '
                                                                                        'of getuige was',
        'Hinweise': 'Aanwijzingen',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Slaat '
                                                                                            'verbinding en '
                                                                                            'aanwijzingen '
                                                                                            'van dit paar op '
                                                                                            'als notitie '
                                                                                            '(onderzoek) bij '
                                                                                            'de peetouder',
        'Patenverbindungen': 'Peetoudersverbanden',
        'Pate oder Zeuge wählen': 'Peetouder of getuige kiezen',
        'Abbrechen': 'Annuleren',
        'Speichern': 'Opslaan',
        'Patenverbindung': 'Peetouderverband',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Onderliggende plaatsen '
                                                                          '(gehuchten, hoeven, kerk …) '
                                                                          'tellen mee',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Alleen gezinnen die elkaar '
                                                                               'peetouders of getuigen '
                                                                               'leverden',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Leest alle peetouderschappen en '
                                                                      'getuigen opnieuw uit de database',
        'Doppelklick öffnet das Ereignis': 'Dubbelklik opent de gebeurtenis',
        'Blutsverwandt: %s (Schritte: %d)': 'Bloedverwant: %s (stappen: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Aangetrouwd (stappen: %d, ook via huwelijken)',
        'Aktive Person': 'Actieve persoon',
        'Person wählen …': 'Persoon kiezen …',
        'Alle Paten durchsuchen': 'Alle peetouders doorzoeken',
        'Pate / Zeuge': 'Peetouder / getuige',
        'Familien': 'Gezinnen',
        'Familie A': 'Gezin A',
        'Familie B': 'Gezin B',
        'Verbindung': 'Verbinding',
        'Als Notiz an den Paten': 'Notitie bij peetouder',
        'Familien markieren': 'Gezinnen labelen',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Zet het label „%s” op beide gezinnen en '
                                                                  'de peetouder',
        'Als Bild speichern …': 'Opslaan als afbeelding …',
        'Schließen': 'Sluiten',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d personen waren bij minstens '
                                                                           'twee gezinnen peetouder of '
                                                                           'getuige.',
        'Verbindungen suchen': 'Verbindingen zoeken',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Gezinnen: %d, paren: %d, waarvan verbonden: '
                                                              '%d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Label „%s” op %d objecten gezet.',
        'nur gegenseitige': 'alleen wederzijds',
        'Neu einlesen': 'Opnieuw inlezen',
        'Jahr': 'Jaar',
        'Rolle': 'Rol',
        'aus Familie': 'uit gezin',
        'bei Familie': 'bij gezin',
        'alle Orte (%d)': 'alle plaatsen (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Geen peetouders of '
                                                                                      'getuigen tussen '
                                                                                      'verschillende '
                                                                                      'gezinnen gevonden.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d gezinnen, %d verbindingen, waarvan %d '
                                                               'wederzijds.',
        'Pate ist mit Familie %s verbunden: %s': 'Peetouder is verbonden met gezin %s: %s',
        'Mutter': 'Moeder',
        'Vater': 'Vader',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Gemeenschappelijke plaatsen: %s – buren of '
                                                                 'verwanten ter plaatse?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': 'Ook %s was bij beide gezinnen peetouder/getuige.',
        'Keine Person gewählt': 'Geen persoon gekozen',
        'Suchtiefe': 'Zoekdiepte',
        'Ein Pate oder Zeuge': 'Eén peetouder of getuige',
        'Patennetz eines Ortes': 'Peetoudernetwerk van een plaats',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s was '
                                                                                                 'slechts '
                                                                                                 'bij %d '
                                                                                                 'gezin(nen) '
                                                                                                 'peetouder/getuige '
                                                                                                 '– er zijn '
                                                                                                 'er '
                                                                                                 'minstens '
                                                                                                 'twee '
                                                                                                 'nodig.',
        'Gespeichert: %s': 'Opgeslagen: %s',
        'Notiz bei %s angelegt.': 'Notitie toegevoegd bij %s.',
        'Notiz bei %s aktualisiert.': 'Notitie bij %s bijgewerkt.',
        'Ort': 'Plaats',
        'von': 'van',
        'bis': 'tot',
        'verwandt': 'verwant',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Peetouder (*%d) ongeveer '
                                                                                 'even oud als %s – '
                                                                                 'broers/zussen of neven '
                                                                                 'mogelijk.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Peetouder (*%d) '
                                                                                          'een generatie '
                                                                                          'ouder dan %s – '
                                                                                          'oom/tante of '
                                                                                          'grootouder '
                                                                                          'mogelijk.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (gezin A) was zelf %s bij gezin B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (gezin B) was zelf %s bij gezin A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Peetouder '
                                                                                                         '%s '
                                                                                                         'heet '
                                                                                                         '%s '
                                                                                                         'net '
                                                                                                         'als '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'in '
                                                                                                         'gezin '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'misschien '
                                                                                                         'broer/zus '
                                                                                                         'of '
                                                                                                         'oom/tante.',
        ' (Taufe um %d suchen)': ' (doop rond %d zoeken)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Zelfde naam %s: %s – misschien broer en zus.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Zelfde naam %s: %s – misschien verwant.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Ouders van %s (gezin %s) zijn niet ingevoerd%s.',
        'Pate aus dieser Familie': 'peetouder uit dit gezin',
        'Trauzeuge': 'Huwelijksgetuige',
        'gegenseitig': 'wederzijds',
        'Person ohne eigene Familie': 'persoon zonder eigen gezin',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Klik: gezin markeren · dubbelklik: bewerken',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Gelijkklinkende namen %s / %s: %s – '
                                                                   'spellingsvarianten?',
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
 'pl': {'Kind von': 'dziecko',
        'Vater/Mutter von': 'rodzic',
        'verheiratet mit': 'małżonek',
        'keine Verbindung gefunden': 'nie znaleziono powiązania',
        'Paten suchen': 'Szukanie chrzestnych',
        'Patenverbindungen: Notiz': 'Powiązania przez chrzestnych: notatka',
        'Patenverbindungen: Etikett': 'Powiązania przez chrzestnych: etykieta',
        'Patenschaften sammeln': 'Zbieranie chrztów',
        'ohne eigene Familie': 'bez własnej rodziny',
        'ohne Jahr': 'bez roku',
        'Paten und Trauzeugen': 'Chrzestni i świadkowie',
        'nur Paten': 'tylko chrzestni',
        'nur Trauzeugen/Zeugen': 'tylko świadkowie',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Maksymalna '
                                                                                             'liczba kroków '
                                                                                             '(rodzice, '
                                                                                             'dzieci, '
                                                                                             'małżeństwa) w '
                                                                                             'powiązaniu',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Wyświetla osoby, '
                                                                                        'które były '
                                                                                        'chrzestnymi lub '
                                                                                        'świadkami w co '
                                                                                        'najmniej dwóch '
                                                                                        'rodzinach',
        'Hinweise': 'Wskazówki',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Zapisuje '
                                                                                            'powiązanie i '
                                                                                            'wskazówki tej '
                                                                                            'pary jako '
                                                                                            'notatkę '
                                                                                            '(badania) przy '
                                                                                            'chrzestnym',
        'Patenverbindungen': 'Powiązania przez chrzestnych',
        'Pate oder Zeuge wählen': 'Wybierz chrzestnego lub świadka',
        'Abbrechen': 'Anuluj',
        'Speichern': 'Zapisz',
        'Patenverbindung': 'Powiązanie chrzestne',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Miejsca podrzędne (przysiółki, '
                                                                          'gospodarstwa, kościół …) są '
                                                                          'wliczane',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Tylko rodziny, które '
                                                                               'wzajemnie dawały sobie '
                                                                               'chrzestnych lub świadków',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Ponownie wczytuje wszystkich '
                                                                      'chrzestnych i świadków z bazy',
        'Doppelklick öffnet das Ereignis': 'Dwuklik otwiera zdarzenie',
        'Blutsverwandt: %s (Schritte: %d)': 'Krewni: %s (kroki: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Spowinowaceni (kroki: %d, także przez małżeństwa)',
        'Aktive Person': 'Aktywna osoba',
        'Person wählen …': 'Wybierz osobę …',
        'Alle Paten durchsuchen': 'Przeszukaj wszystkich chrzestnych',
        'Pate / Zeuge': 'Chrzestny / świadek',
        'Familien': 'Rodziny',
        'Familie A': 'Rodzina A',
        'Familie B': 'Rodzina B',
        'Verbindung': 'Powiązanie',
        'Als Notiz an den Paten': 'Notatka u chrzestnego',
        'Familien markieren': 'Oznacz rodziny',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Dodaje etykietę „%s” do obu rodzin i '
                                                                  'chrzestnego',
        'Als Bild speichern …': 'Zapisz jako obraz …',
        'Schließen': 'Zamknij',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': 'Osób będących chrzestnymi lub '
                                                                           'świadkami w co najmniej dwóch '
                                                                           'rodzinach: %d.',
        'Verbindungen suchen': 'Szukanie powiązań',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Rodzin: %d, par: %d, powiązanych: %d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Etykietę „%s” dodano do %d obiektów.',
        'nur gegenseitige': 'tylko wzajemne',
        'Neu einlesen': 'Wczytaj ponownie',
        'Jahr': 'Rok',
        'Rolle': 'Rola',
        'aus Familie': 'z rodziny',
        'bei Familie': 'w rodzinie',
        'alle Orte (%d)': 'wszystkie miejsca (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Nie znaleziono '
                                                                                      'chrzestnych ani '
                                                                                      'świadków między '
                                                                                      'różnymi rodzinami.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d rodzin, %d powiązań, w tym %d wzajemnych.',
        'Pate ist mit Familie %s verbunden: %s': 'Chrzestny jest powiązany z rodziną %s: %s',
        'Mutter': 'Matka',
        'Vater': 'Ojciec',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Wspólne miejsca: %s – sąsiedzi lub krewni '
                                                                 'na miejscu?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': '%s również był(a) chrzestnym/świadkiem w obu '
                                                       'rodzinach.',
        'Keine Person gewählt': 'Nie wybrano osoby',
        'Suchtiefe': 'Głębokość',
        'Ein Pate oder Zeuge': 'Jeden chrzestny lub świadek',
        'Patennetz eines Ortes': 'Sieć chrzestnych miejscowości',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s był(a) '
                                                                                                 'chrzestnym/świadkiem '
                                                                                                 'tylko w %d '
                                                                                                 'rodzinie/rodzinach '
                                                                                                 '– potrzeba '
                                                                                                 'co '
                                                                                                 'najmniej '
                                                                                                 'dwóch.',
        'Gespeichert: %s': 'Zapisano: %s',
        'Notiz bei %s angelegt.': 'Dodano notatkę u %s.',
        'Notiz bei %s aktualisiert.': 'Zaktualizowano notatkę u %s.',
        'Ort': 'Miejsce',
        'von': 'od',
        'bis': 'do',
        'verwandt': 'spokrewnieni',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Chrzestny (*%d) w podobnym '
                                                                                 'wieku jak %s – możliwe '
                                                                                 'rodzeństwo lub kuzynostwo.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Chrzestny (*%d) o '
                                                                                          'pokolenie starszy '
                                                                                          'niż %s – możliwy '
                                                                                          'wujek/ciocia lub '
                                                                                          'dziadek.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (rodzina A) był(a) %s w rodzinie B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (rodzina B) był(a) %s w rodzinie A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Chrzestny '
                                                                                                         '%s '
                                                                                                         'nosi '
                                                                                                         'nazwisko '
                                                                                                         '%s '
                                                                                                         'jak '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'w '
                                                                                                         'rodzinie '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'może '
                                                                                                         'rodzeństwo '
                                                                                                         'lub '
                                                                                                         'wujek/ciocia.',
        ' (Taufe um %d suchen)': ' (szukać chrztu ok. %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'To samo nazwisko %s: %s – może rodzeństwo.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'To samo nazwisko %s: %s – może spokrewnieni.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Rodzice %s (rodzina %s) nie są wpisani%s.',
        'Pate aus dieser Familie': 'chrzestny z tej rodziny',
        'Trauzeuge': 'Świadek ślubu',
        'gegenseitig': 'wzajemnie',
        'Person ohne eigene Familie': 'osoba bez własnej rodziny',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Klik: wyróżnij rodzinę · dwuklik: edytuj',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Podobnie brzmiące nazwiska %s / %s: %s – '
                                                                   'warianty pisowni?',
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
 'cs': {'Kind von': 'dítě',
        'Vater/Mutter von': 'rodič',
        'verheiratet mit': 'manžel(ka)',
        'keine Verbindung gefunden': 'žádné spojení nenalezeno',
        'Paten suchen': 'Hledání kmotrů',
        'Patenverbindungen: Notiz': 'Spojení přes kmotry: poznámka',
        'Patenverbindungen: Etikett': 'Spojení přes kmotry: štítek',
        'Patenschaften sammeln': 'Shromažďování kmotrovství',
        'ohne eigene Familie': 'bez vlastní rodiny',
        'ohne Jahr': 'bez roku',
        'Paten und Trauzeugen': 'Kmotři a svědci',
        'nur Paten': 'jen kmotři',
        'nur Trauzeugen/Zeugen': 'jen svědci',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Nejvyšší počet '
                                                                                             'kroků (rodiče, '
                                                                                             'děti, sňatky) '
                                                                                             've spojení',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Vypíše všechny, kdo '
                                                                                        'byli kmotrem nebo '
                                                                                        'svědkem alespoň ve '
                                                                                        'dvou rodinách',
        'Hinweise': 'Vodítka',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Uloží spojení a '
                                                                                            'vodítka této '
                                                                                            'dvojice jako '
                                                                                            'poznámku '
                                                                                            '(výzkum) u '
                                                                                            'kmotra',
        'Patenverbindungen': 'Spojení přes kmotry',
        'Pate oder Zeuge wählen': 'Vyberte kmotra nebo svědka',
        'Abbrechen': 'Zrušit',
        'Speichern': 'Uložit',
        'Patenverbindung': 'Kmotrovské spojení',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Podřízená místa (osady, statky, '
                                                                          'kostel …) se započítávají',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Jen rodiny, které si '
                                                                               'navzájem dělaly kmotry nebo '
                                                                               'svědky',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Znovu načte všechna kmotrovství a '
                                                                      'svědectví z databáze',
        'Doppelklick öffnet das Ereignis': 'Dvojklik otevře událost',
        'Blutsverwandt: %s (Schritte: %d)': 'Pokrevní příbuzní: %s (kroky: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Sešvagření (kroky: %d, i přes sňatky)',
        'Aktive Person': 'Aktivní osoba',
        'Person wählen …': 'Vybrat osobu …',
        'Alle Paten durchsuchen': 'Prohledat všechny kmotry',
        'Pate / Zeuge': 'Kmotr / svědek',
        'Familien': 'Rodiny',
        'Familie A': 'Rodina A',
        'Familie B': 'Rodina B',
        'Verbindung': 'Spojení',
        'Als Notiz an den Paten': 'Poznámka ke kmotrovi',
        'Familien markieren': 'Označit rodiny',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Přidá štítek „%s“ oběma rodinám a '
                                                                  'kmotrovi',
        'Als Bild speichern …': 'Uložit jako obrázek …',
        'Schließen': 'Zavřít',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': 'Osob, které byly kmotrem nebo '
                                                                           'svědkem alespoň ve dvou '
                                                                           'rodinách: %d.',
        'Verbindungen suchen': 'Hledání spojení',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Rodin: %d, párů: %d, se spojením: %d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Štítek „%s“ přidán k %d objektům.',
        'nur gegenseitige': 'jen vzájemné',
        'Neu einlesen': 'Znovu načíst',
        'Jahr': 'Rok',
        'Rolle': 'Role',
        'aus Familie': 'z rodiny',
        'bei Familie': 'u rodiny',
        'alle Orte (%d)': 'všechna místa (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Mezi různými rodinami '
                                                                                      'nebyli nalezeni '
                                                                                      'kmotři ani svědci.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d rodin, %d spojení, z toho %d vzájemných.',
        'Pate ist mit Familie %s verbunden: %s': 'Kmotr je spojen s rodinou %s: %s',
        'Mutter': 'Matka',
        'Vater': 'Otec',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Společná místa: %s – sousedé nebo příbuzní '
                                                                 'v místě?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': 'Také %s byl(a) kmotrem/svědkem v obou rodinách.',
        'Keine Person gewählt': 'Není vybrána osoba',
        'Suchtiefe': 'Hloubka hledání',
        'Ein Pate oder Zeuge': 'Jeden kmotr nebo svědek',
        'Patennetz eines Ortes': 'Kmotrovská síť místa',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s byl(a) '
                                                                                                 'kmotrem/svědkem '
                                                                                                 'jen v %d '
                                                                                                 'rodině/rodinách '
                                                                                                 '– k '
                                                                                                 'porovnání '
                                                                                                 'jsou třeba '
                                                                                                 'alespoň '
                                                                                                 'dvě.',
        'Gespeichert: %s': 'Uloženo: %s',
        'Notiz bei %s angelegt.': 'Poznámka přidána k %s.',
        'Notiz bei %s aktualisiert.': 'Poznámka u %s aktualizována.',
        'Ort': 'Místo',
        'von': 'od',
        'bis': 'do',
        'verwandt': 'příbuzní',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Kmotr (*%d) zhruba stejně '
                                                                                 'starý jako %s – možní '
                                                                                 'sourozenci nebo bratranci.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Kmotr (*%d) o '
                                                                                          'generaci starší '
                                                                                          'než %s – možný '
                                                                                          'strýc/teta nebo '
                                                                                          'prarodič.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (rodina A) byl(a) %s v rodině B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (rodina B) byl(a) %s v rodině A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Kmotr '
                                                                                                         '%s '
                                                                                                         'nese '
                                                                                                         'jméno '
                                                                                                         '%s '
                                                                                                         'jako '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'v '
                                                                                                         'rodině '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'možná '
                                                                                                         'sourozenec '
                                                                                                         'nebo '
                                                                                                         'strýc/teta.',
        ' (Taufe um %d suchen)': ' (hledat křest kolem roku %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Stejné jméno %s: %s – možná sourozenci.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Stejné jméno %s: %s – možná příbuzní.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Rodiče %s (rodina %s) nejsou zapsáni%s.',
        'Pate aus dieser Familie': 'kmotr z této rodiny',
        'Trauzeuge': 'Svědek na svatbě',
        'gegenseitig': 'vzájemně',
        'Person ohne eigene Familie': 'osoba bez vlastní rodiny',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Klik: zvýraznit rodinu · dvojklik: upravit',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Podobně znějící jména %s / %s: %s – '
                                                                   'varianty pravopisu?',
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
 'it': {'Kind von': 'figlio/a di',
        'Vater/Mutter von': 'genitore di',
        'verheiratet mit': 'sposato/a con',
        'keine Verbindung gefunden': 'nessun collegamento trovato',
        'Paten suchen': 'Ricerca dei padrini',
        'Patenverbindungen: Notiz': 'Collegamenti tramite padrini: nota',
        'Patenverbindungen: Etikett': 'Collegamenti tramite padrini: etichetta',
        'Patenschaften sammeln': 'Raccolta dei padrinaggi',
        'ohne eigene Familie': 'senza famiglia propria',
        'ohne Jahr': 'senza anno',
        'Paten und Trauzeugen': 'Padrini e testimoni',
        'nur Paten': 'solo padrini',
        'nur Trauzeugen/Zeugen': 'solo testimoni',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Numero massimo '
                                                                                             'di passi '
                                                                                             '(genitori, '
                                                                                             'figli, '
                                                                                             'matrimoni) di '
                                                                                             'un '
                                                                                             'collegamento',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Elenca chi è stato '
                                                                                        'padrino o testimone '
                                                                                        'in almeno due '
                                                                                        'famiglie',
        'Hinweise': 'Indizi',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Salva '
                                                                                            'collegamento e '
                                                                                            'indizi di '
                                                                                            'questa coppia '
                                                                                            'come nota '
                                                                                            '(ricerca) del '
                                                                                            'padrino',
        'Patenverbindungen': 'Collegamenti tramite padrini',
        'Pate oder Zeuge wählen': 'Scegli padrino o testimone',
        'Abbrechen': 'Annulla',
        'Speichern': 'Salva',
        'Patenverbindung': 'Legame padrino',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'I luoghi inclusi (frazioni, masi, '
                                                                          'chiesa …) sono contati',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Solo famiglie che si sono '
                                                                               'date a vicenda padrini o '
                                                                               'testimoni',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Rilegge tutti i padrinaggi e '
                                                                      'testimoni dal database',
        'Doppelklick öffnet das Ereignis': "Doppio clic apre l'evento",
        'Blutsverwandt: %s (Schritte: %d)': 'Consanguinei: %s (passi: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Affini (passi: %d, anche tramite matrimoni)',
        'Aktive Person': 'Persona attiva',
        'Person wählen …': 'Scegli persona …',
        'Alle Paten durchsuchen': 'Cerca tutti i padrini',
        'Pate / Zeuge': 'Padrino / testimone',
        'Familien': 'Famiglie',
        'Familie A': 'Famiglia A',
        'Familie B': 'Famiglia B',
        'Verbindung': 'Collegamento',
        'Als Notiz an den Paten': 'Nota al padrino',
        'Familien markieren': 'Etichetta famiglie',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': "Aggiunge l'etichetta «%s» a entrambe le "
                                                                  'famiglie e al padrino',
        'Als Bild speichern …': 'Salva come immagine …',
        'Schließen': 'Chiudi',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d persone sono state padrino o '
                                                                           'testimone in almeno due '
                                                                           'famiglie.',
        'Verbindungen suchen': 'Ricerca dei collegamenti',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Famiglie: %d, coppie: %d, di cui collegate: '
                                                              '%d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Etichetta «%s» aggiunta a %d oggetti.',
        'nur gegenseitige': 'solo reciproci',
        'Neu einlesen': 'Ricarica',
        'Jahr': 'Anno',
        'Rolle': 'Ruolo',
        'aus Familie': 'dalla famiglia',
        'bei Familie': 'presso la famiglia',
        'alle Orte (%d)': 'tutti i luoghi (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Nessun padrino o '
                                                                                      'testimone tra '
                                                                                      'famiglie diverse '
                                                                                      'trovato.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d famiglie, %d collegamenti, di cui %d '
                                                               'reciproci.',
        'Pate ist mit Familie %s verbunden: %s': 'Il padrino è collegato alla famiglia %s: %s',
        'Mutter': 'Madre',
        'Vater': 'Padre',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Luoghi comuni: %s – vicini o parenti del '
                                                                 'luogo?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': 'Anche %s è stato padrino/testimone in entrambe le '
                                                       'famiglie.',
        'Keine Person gewählt': 'Nessuna persona scelta',
        'Suchtiefe': 'Profondità',
        'Ein Pate oder Zeuge': 'Un padrino o testimone',
        'Patennetz eines Ortes': 'Rete dei padrini di un luogo',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s è stato '
                                                                                                 'padrino/testimone '
                                                                                                 'solo in %d '
                                                                                                 'famiglia/e '
                                                                                                 '– ne '
                                                                                                 'servono '
                                                                                                 'almeno '
                                                                                                 'due.',
        'Gespeichert: %s': 'Salvato: %s',
        'Notiz bei %s angelegt.': 'Nota aggiunta a %s.',
        'Notiz bei %s aktualisiert.': 'Nota di %s aggiornata.',
        'Ort': 'Luogo',
        'von': 'da',
        'bis': 'a',
        'verwandt': 'imparentati',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Padrino (*%d) circa '
                                                                                 'coetaneo di %s – possibili '
                                                                                 'fratelli o cugini.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Padrino (*%d) di '
                                                                                          'una generazione '
                                                                                          'più anziano di %s '
                                                                                          '– possibile '
                                                                                          'zio/zia o nonno.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (famiglia A) è stato %s nella famiglia B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (famiglia B) è stato %s nella famiglia A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Il '
                                                                                                         'padrino '
                                                                                                         '%s '
                                                                                                         'porta '
                                                                                                         'il '
                                                                                                         'cognome '
                                                                                                         '%s '
                                                                                                         'come '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'nella '
                                                                                                         'famiglia '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'forse '
                                                                                                         'fratelli '
                                                                                                         'o '
                                                                                                         'zio/zia.',
        ' (Taufe um %d suchen)': ' (cercare un battesimo verso il %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Stesso cognome %s: %s – forse fratelli.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Stesso cognome %s: %s – forse parenti.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'I genitori di %s (famiglia %s) non sono '
                                                            'registrati%s.',
        'Pate aus dieser Familie': 'padrino da questa famiglia',
        'Trauzeuge': 'Testimone di nozze',
        'gegenseitig': 'reciproco',
        'Person ohne eigene Familie': 'persona senza famiglia propria',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Clic: evidenzia famiglia · doppio clic: '
                                                                'modifica',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Cognomi simili %s / %s: %s – varianti '
                                                                   'grafiche?',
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
 'es': {'Kind von': 'hijo/a de',
        'Vater/Mutter von': 'padre/madre de',
        'verheiratet mit': 'casado/a con',
        'keine Verbindung gefunden': 'no se encontró conexión',
        'Paten suchen': 'Buscando padrinos',
        'Patenverbindungen: Notiz': 'Conexiones por padrinos: nota',
        'Patenverbindungen: Etikett': 'Conexiones por padrinos: etiqueta',
        'Patenschaften sammeln': 'Recopilando padrinazgos',
        'ohne eigene Familie': 'sin familia propia',
        'ohne Jahr': 'sin año',
        'Paten und Trauzeugen': 'Padrinos y testigos',
        'nur Paten': 'solo padrinos',
        'nur Trauzeugen/Zeugen': 'solo testigos',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Número máximo '
                                                                                             'de pasos '
                                                                                             '(padres, '
                                                                                             'hijos, '
                                                                                             'matrimonios) '
                                                                                             'de una '
                                                                                             'conexión',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Muestra a quienes '
                                                                                        'fueron padrinos o '
                                                                                        'testigos de al '
                                                                                        'menos dos familias',
        'Hinweise': 'Pistas',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Guarda la '
                                                                                            'conexión y las '
                                                                                            'pistas de este '
                                                                                            'par como nota '
                                                                                            '(investigación) '
                                                                                            'del padrino',
        'Patenverbindungen': 'Conexiones por padrinos',
        'Pate oder Zeuge wählen': 'Elegir padrino o testigo',
        'Abbrechen': 'Cancelar',
        'Speichern': 'Guardar',
        'Patenverbindung': 'Vínculo de padrinos',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Se incluyen los lugares '
                                                                          'subordinados (aldeas, granjas, '
                                                                          'iglesia …)',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Solo familias que se dieron '
                                                                               'padrinos o testigos '
                                                                               'mutuamente',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Vuelve a leer todos los padrinazgos y '
                                                                      'testigos de la base de datos',
        'Doppelklick öffnet das Ereignis': 'Doble clic abre el evento',
        'Blutsverwandt: %s (Schritte: %d)': 'Consanguíneos: %s (pasos: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Afines (pasos: %d, también por matrimonios)',
        'Aktive Person': 'Persona activa',
        'Person wählen …': 'Elegir persona …',
        'Alle Paten durchsuchen': 'Buscar todos los padrinos',
        'Pate / Zeuge': 'Padrino / testigo',
        'Familien': 'Familias',
        'Familie A': 'Familia A',
        'Familie B': 'Familia B',
        'Verbindung': 'Conexión',
        'Als Notiz an den Paten': 'Nota al padrino',
        'Familien markieren': 'Marcar familias',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Añade la etiqueta «%s» a ambas familias y '
                                                                  'al padrino',
        'Als Bild speichern …': 'Guardar como imagen …',
        'Schließen': 'Cerrar',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d personas fueron padrinos o '
                                                                           'testigos de al menos dos '
                                                                           'familias.',
        'Verbindungen suchen': 'Buscando conexiones',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Familias: %d, pares: %d, conectados: %d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Etiqueta «%s» añadida a %d objetos.',
        'nur gegenseitige': 'solo mutuos',
        'Neu einlesen': 'Recargar',
        'Jahr': 'Año',
        'Rolle': 'Función',
        'aus Familie': 'de la familia',
        'bei Familie': 'en la familia',
        'alle Orte (%d)': 'todos los lugares (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'No se encontraron '
                                                                                      'padrinos ni testigos '
                                                                                      'entre familias '
                                                                                      'distintas.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d familias, %d conexiones, %d de ellas '
                                                               'mutuas.',
        'Pate ist mit Familie %s verbunden: %s': 'El padrino está conectado con la familia %s: %s',
        'Mutter': 'Madre',
        'Vater': 'Padre',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Lugares comunes: %s – ¿vecinos o parientes '
                                                                 'del lugar?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': 'También %s fue padrino/testigo en ambas familias.',
        'Keine Person gewählt': 'Ninguna persona elegida',
        'Suchtiefe': 'Profundidad',
        'Ein Pate oder Zeuge': 'Un padrino o testigo',
        'Patennetz eines Ortes': 'Red de padrinos de un lugar',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s solo '
                                                                                                 'fue '
                                                                                                 'padrino/testigo '
                                                                                                 'en %d '
                                                                                                 'familia(s): '
                                                                                                 'se '
                                                                                                 'necesitan '
                                                                                                 'al menos '
                                                                                                 'dos.',
        'Gespeichert: %s': 'Guardado: %s',
        'Notiz bei %s angelegt.': 'Nota añadida a %s.',
        'Notiz bei %s aktualisiert.': 'Nota de %s actualizada.',
        'Ort': 'Lugar',
        'von': 'desde',
        'bis': 'hasta',
        'verwandt': 'emparentados',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Padrino (*%d) de edad '
                                                                                 'similar a %s: posibles '
                                                                                 'hermanos o primos.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Padrino (*%d) una '
                                                                                          'generación mayor '
                                                                                          'que %s: posible '
                                                                                          'tío/tía o abuelo.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (familia A) fue %s en la familia B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (familia B) fue %s en la familia A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'El '
                                                                                                         'padrino '
                                                                                                         '%s '
                                                                                                         'lleva '
                                                                                                         'el '
                                                                                                         'apellido '
                                                                                                         '%s '
                                                                                                         'como '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'en '
                                                                                                         'la '
                                                                                                         'familia '
                                                                                                         '%s: '
                                                                                                         'quizá '
                                                                                                         'hermanos '
                                                                                                         'o '
                                                                                                         'tío/tía.',
        ' (Taufe um %d suchen)': ' (buscar un bautizo hacia %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Mismo apellido %s: %s: quizá hermanos.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Mismo apellido %s: %s: quizá parientes.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Los padres de %s (familia %s) no están '
                                                            'registrados%s.',
        'Pate aus dieser Familie': 'padrino de esta familia',
        'Trauzeuge': 'Testigo de boda',
        'gegenseitig': 'mutuo',
        'Person ohne eigene Familie': 'persona sin familia propia',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Clic: resaltar familia · doble clic: editar',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Apellidos parecidos %s / %s: %s: '
                                                                   '¿variantes ortográficas?',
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
 'sv': {'Kind von': 'barn till',
        'Vater/Mutter von': 'förälder till',
        'verheiratet mit': 'gift med',
        'keine Verbindung gefunden': 'ingen koppling hittades',
        'Paten suchen': 'Söker faddrar',
        'Patenverbindungen: Notiz': 'Fadderkopplingar: anteckning',
        'Patenverbindungen: Etikett': 'Fadderkopplingar: etikett',
        'Patenschaften sammeln': 'Samlar fadderskap',
        'ohne eigene Familie': 'utan egen familj',
        'ohne Jahr': 'utan år',
        'Paten und Trauzeugen': 'Faddrar och vittnen',
        'nur Paten': 'endast faddrar',
        'nur Trauzeugen/Zeugen': 'endast vittnen',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Högsta antal '
                                                                                             'steg '
                                                                                             '(föräldrar, '
                                                                                             'barn, '
                                                                                             'äktenskap) i '
                                                                                             'en koppling',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Listar alla som var '
                                                                                        'fadder eller vittne '
                                                                                        'i minst två '
                                                                                        'familjer',
        'Hinweise': 'Ledtrådar',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Sparar '
                                                                                            'kopplingen och '
                                                                                            'ledtrådarna för '
                                                                                            'paret som '
                                                                                            'anteckning '
                                                                                            '(forskning) hos '
                                                                                            'faddern',
        'Patenverbindungen': 'Fadderkopplingar',
        'Pate oder Zeuge wählen': 'Välj fadder eller vittne',
        'Abbrechen': 'Avbryt',
        'Speichern': 'Spara',
        'Patenverbindung': 'Fadderkoppling',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Underordnade platser (byar, '
                                                                          'gårdar, kyrka …) räknas med',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Endast familjer som ställt '
                                                                               'faddrar eller vittnen åt '
                                                                               'varandra',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Läser in alla fadderskap och vittnen '
                                                                      'på nytt från databasen',
        'Doppelklick öffnet das Ereignis': 'Dubbelklick öppnar händelsen',
        'Blutsverwandt: %s (Schritte: %d)': 'Blodsfrände: %s (steg: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Besvågrade (steg: %d, även via äktenskap)',
        'Aktive Person': 'Aktiv person',
        'Person wählen …': 'Välj person …',
        'Alle Paten durchsuchen': 'Sök alla faddrar',
        'Pate / Zeuge': 'Fadder / vittne',
        'Familien': 'Familjer',
        'Familie A': 'Familj A',
        'Familie B': 'Familj B',
        'Verbindung': 'Koppling',
        'Als Notiz an den Paten': 'Anteckning hos faddern',
        'Familien markieren': 'Märk familjer',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Sätter etiketten ”%s” på båda familjerna '
                                                                  'och faddern',
        'Als Bild speichern …': 'Spara som bild …',
        'Schließen': 'Stäng',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d personer var fadder eller '
                                                                           'vittne i minst två familjer.',
        'Verbindungen suchen': 'Söker kopplingar',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Familjer: %d, par: %d, varav med koppling: '
                                                              '%d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Etiketten ”%s” satt på %d objekt.',
        'nur gegenseitige': 'endast ömsesidiga',
        'Neu einlesen': 'Läs in igen',
        'Jahr': 'År',
        'Rolle': 'Roll',
        'aus Familie': 'från familj',
        'bei Familie': 'hos familj',
        'alle Orte (%d)': 'alla platser (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Inga faddrar eller '
                                                                                      'vittnen mellan olika '
                                                                                      'familjer hittades.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d familjer, %d kopplingar, varav %d '
                                                               'ömsesidiga.',
        'Pate ist mit Familie %s verbunden: %s': 'Faddern är kopplad till familj %s: %s',
        'Mutter': 'Mor',
        'Vater': 'Far',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Gemensamma orter: %s – grannar eller '
                                                                 'släktingar på orten?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': 'Även %s var fadder/vittne i båda familjerna.',
        'Keine Person gewählt': 'Ingen person vald',
        'Suchtiefe': 'Sökdjup',
        'Ein Pate oder Zeuge': 'En fadder eller ett vittne',
        'Patennetz eines Ortes': 'Faddernätverk för en ort',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s var '
                                                                                                 'fadder/vittne '
                                                                                                 'i bara %d '
                                                                                                 'familj(er) '
                                                                                                 '– minst '
                                                                                                 'två behövs '
                                                                                                 'för att '
                                                                                                 'jämföra.',
        'Gespeichert: %s': 'Sparat: %s',
        'Notiz bei %s angelegt.': 'Anteckning tillagd hos %s.',
        'Notiz bei %s aktualisiert.': 'Anteckningen hos %s uppdaterad.',
        'Ort': 'Ort',
        'von': 'från',
        'bis': 'till',
        'verwandt': 'släkt',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Fadder (*%d) ungefär lika '
                                                                                 'gammal som %s – syskon '
                                                                                 'eller kusiner möjliga.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Fadder (*%d) en '
                                                                                          'generation äldre '
                                                                                          'än %s – '
                                                                                          'farbror/faster '
                                                                                          'eller '
                                                                                          'far-/morförälder '
                                                                                          'möjlig.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (familj A) var själv %s i familj B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (familj B) var själv %s i familj A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Faddern '
                                                                                                         '%s '
                                                                                                         'heter '
                                                                                                         '%s '
                                                                                                         'precis '
                                                                                                         'som '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'i '
                                                                                                         'familj '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'kanske '
                                                                                                         'syskon '
                                                                                                         'eller '
                                                                                                         'farbror/faster.',
        ' (Taufe um %d suchen)': ' (sök dop omkring %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Samma namn %s: %s – kanske syskon.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Samma namn %s: %s – kanske släkt.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Föräldrarna till %s (familj %s) är inte '
                                                            'registrerade%s.',
        'Pate aus dieser Familie': 'fadder från denna familj',
        'Trauzeuge': 'Bröllopsvittne',
        'gegenseitig': 'ömsesidigt',
        'Person ohne eigene Familie': 'person utan egen familj',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Klick: markera familj · dubbelklick: '
                                                                'redigera',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Liknande namn %s / %s: %s – '
                                                                   'stavningsvarianter?',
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
 'da': {'Kind von': 'barn af',
        'Vater/Mutter von': 'forælder til',
        'verheiratet mit': 'gift med',
        'keine Verbindung gefunden': 'ingen forbindelse fundet',
        'Paten suchen': 'Søger faddere',
        'Patenverbindungen: Notiz': 'Fadderforbindelser: note',
        'Patenverbindungen: Etikett': 'Fadderforbindelser: mærke',
        'Patenschaften sammeln': 'Samler fadderskaber',
        'ohne eigene Familie': 'uden egen familie',
        'ohne Jahr': 'uden år',
        'Paten und Trauzeugen': 'Faddere og vidner',
        'nur Paten': 'kun faddere',
        'nur Trauzeugen/Zeugen': 'kun vidner',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Største antal '
                                                                                             'trin '
                                                                                             '(forældre, '
                                                                                             'børn, '
                                                                                             'ægteskaber) i '
                                                                                             'en forbindelse',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Viser alle, der var '
                                                                                        'fadder eller vidne '
                                                                                        'i mindst to '
                                                                                        'familier',
        'Hinweise': 'Spor',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Gemmer '
                                                                                            'forbindelse og '
                                                                                            'spor for parret '
                                                                                            'som note '
                                                                                            '(forskning) hos '
                                                                                            'fadderen',
        'Patenverbindungen': 'Fadderforbindelser',
        'Pate oder Zeuge wählen': 'Vælg fadder eller vidne',
        'Abbrechen': 'Annuller',
        'Speichern': 'Gem',
        'Patenverbindung': 'Fadderforbindelse',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Underordnede steder (landsbyer, '
                                                                          'gårde, kirke …) tælles med',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Kun familier, der har '
                                                                               'stillet faddere eller vidner '
                                                                               'for hinanden',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Indlæser alle fadderskaber og vidner '
                                                                      'igen fra databasen',
        'Doppelklick öffnet das Ereignis': 'Dobbeltklik åbner begivenheden',
        'Blutsverwandt: %s (Schritte: %d)': 'Blodsbeslægtede: %s (trin: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Besvogrede (trin: %d, også via ægteskaber)',
        'Aktive Person': 'Aktiv person',
        'Person wählen …': 'Vælg person …',
        'Alle Paten durchsuchen': 'Gennemsøg alle faddere',
        'Pate / Zeuge': 'Fadder / vidne',
        'Familien': 'Familier',
        'Familie A': 'Familie A',
        'Familie B': 'Familie B',
        'Verbindung': 'Forbindelse',
        'Als Notiz an den Paten': 'Note hos fadderen',
        'Familien markieren': 'Mærk familier',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Sætter mærket »%s« på begge familier og '
                                                                  'fadderen',
        'Als Bild speichern …': 'Gem som billede …',
        'Schließen': 'Luk',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d personer var fadder eller '
                                                                           'vidne i mindst to familier.',
        'Verbindungen suchen': 'Søger forbindelser',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Familier: %d, par: %d, heraf med forbindelse: '
                                                              '%d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Mærket »%s« sat på %d objekter.',
        'nur gegenseitige': 'kun gensidige',
        'Neu einlesen': 'Indlæs igen',
        'Jahr': 'År',
        'Rolle': 'Rolle',
        'aus Familie': 'fra familie',
        'bei Familie': 'hos familie',
        'alle Orte (%d)': 'alle steder (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Ingen faddere eller '
                                                                                      'vidner mellem '
                                                                                      'forskellige familier '
                                                                                      'fundet.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d familier, %d forbindelser, heraf %d '
                                                               'gensidige.',
        'Pate ist mit Familie %s verbunden: %s': 'Fadderen er forbundet med familie %s: %s',
        'Mutter': 'Mor',
        'Vater': 'Far',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Fælles steder: %s – naboer eller '
                                                                 'slægtninge på stedet?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': 'Også %s var fadder/vidne i begge familier.',
        'Keine Person gewählt': 'Ingen person valgt',
        'Suchtiefe': 'Søgedybde',
        'Ein Pate oder Zeuge': 'Én fadder eller ét vidne',
        'Patennetz eines Ortes': 'Faddernetværk for et sted',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s var kun '
                                                                                                 'fadder/vidne '
                                                                                                 'i %d '
                                                                                                 'familie(r) '
                                                                                                 '– der skal '
                                                                                                 'mindst to '
                                                                                                 'til at '
                                                                                                 'sammenligne.',
        'Gespeichert: %s': 'Gemt: %s',
        'Notiz bei %s angelegt.': 'Note tilføjet hos %s.',
        'Notiz bei %s aktualisiert.': 'Note hos %s opdateret.',
        'Ort': 'Sted',
        'von': 'fra',
        'bis': 'til',
        'verwandt': 'beslægtet',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Fadder (*%d) omtrent '
                                                                                 'jævnaldrende med %s – '
                                                                                 'søskende eller fætre '
                                                                                 'mulige.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Fadder (*%d) en '
                                                                                          'generation ældre '
                                                                                          'end %s – '
                                                                                          'onkel/tante eller '
                                                                                          'bedsteforælder '
                                                                                          'mulig.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (familie A) var selv %s i familie B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (familie B) var selv %s i familie A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Fadderen '
                                                                                                         '%s '
                                                                                                         'hedder '
                                                                                                         '%s '
                                                                                                         'ligesom '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'i '
                                                                                                         'familie '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'måske '
                                                                                                         'søskende '
                                                                                                         'eller '
                                                                                                         'onkel/tante.',
        ' (Taufe um %d suchen)': ' (søg dåb omkring %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Samme navn %s: %s – måske søskende.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Samme navn %s: %s – måske beslægtet.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Forældrene til %s (familie %s) er ikke '
                                                            'registreret%s.',
        'Pate aus dieser Familie': 'fadder fra denne familie',
        'Trauzeuge': 'Forlover',
        'gegenseitig': 'gensidigt',
        'Person ohne eigene Familie': 'person uden egen familie',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Klik: fremhæv familie · dobbeltklik: '
                                                                'rediger',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Lignende navne %s / %s: %s – '
                                                                   'stavevarianter?',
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
 'nb': {'Kind von': 'barn av',
        'Vater/Mutter von': 'forelder til',
        'verheiratet mit': 'gift med',
        'keine Verbindung gefunden': 'ingen forbindelse funnet',
        'Paten suchen': 'Søker faddere',
        'Patenverbindungen: Notiz': 'Fadderforbindelser: notat',
        'Patenverbindungen: Etikett': 'Fadderforbindelser: etikett',
        'Patenschaften sammeln': 'Samler fadderskap',
        'ohne eigene Familie': 'uten egen familie',
        'ohne Jahr': 'uten år',
        'Paten und Trauzeugen': 'Faddere og vitner',
        'nur Paten': 'bare faddere',
        'nur Trauzeugen/Zeugen': 'bare vitner',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Største antall '
                                                                                             'steg '
                                                                                             '(foreldre, '
                                                                                             'barn, '
                                                                                             'ekteskap) i en '
                                                                                             'forbindelse',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Viser alle som var '
                                                                                        'fadder eller vitne '
                                                                                        'i minst to familier',
        'Hinweise': 'Spor',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Lagrer '
                                                                                            'forbindelse og '
                                                                                            'spor for paret '
                                                                                            'som notat '
                                                                                            '(forskning) hos '
                                                                                            'fadderen',
        'Patenverbindungen': 'Fadderforbindelser',
        'Pate oder Zeuge wählen': 'Velg fadder eller vitne',
        'Abbrechen': 'Avbryt',
        'Speichern': 'Lagre',
        'Patenverbindung': 'Fadderforbindelse',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Underordnede steder (grender, '
                                                                          'gårder, kirke …) telles med',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Bare familier som har stilt '
                                                                               'faddere eller vitner for '
                                                                               'hverandre',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Leser inn alle fadderskap og vitner '
                                                                      'på nytt fra databasen',
        'Doppelklick öffnet das Ereignis': 'Dobbeltklikk åpner hendelsen',
        'Blutsverwandt: %s (Schritte: %d)': 'Blodsbeslektet: %s (steg: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Besvogret (steg: %d, også via ekteskap)',
        'Aktive Person': 'Aktiv person',
        'Person wählen …': 'Velg person …',
        'Alle Paten durchsuchen': 'Søk gjennom alle faddere',
        'Pate / Zeuge': 'Fadder / vitne',
        'Familien': 'Familier',
        'Familie A': 'Familie A',
        'Familie B': 'Familie B',
        'Verbindung': 'Forbindelse',
        'Als Notiz an den Paten': 'Notat hos fadderen',
        'Familien markieren': 'Merk familier',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Setter etiketten «%s» på begge familiene '
                                                                  'og fadderen',
        'Als Bild speichern …': 'Lagre som bilde …',
        'Schließen': 'Lukk',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d personer var fadder eller '
                                                                           'vitne i minst to familier.',
        'Verbindungen suchen': 'Søker forbindelser',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Familier: %d, par: %d, derav med forbindelse: '
                                                              '%d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Etiketten «%s» satt på %d objekter.',
        'nur gegenseitige': 'bare gjensidige',
        'Neu einlesen': 'Les inn på nytt',
        'Jahr': 'År',
        'Rolle': 'Rolle',
        'aus Familie': 'fra familie',
        'bei Familie': 'hos familie',
        'alle Orte (%d)': 'alle steder (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Ingen faddere eller '
                                                                                      'vitner mellom ulike '
                                                                                      'familier funnet.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d familier, %d forbindelser, hvorav %d '
                                                               'gjensidige.',
        'Pate ist mit Familie %s verbunden: %s': 'Fadderen er forbundet med familie %s: %s',
        'Mutter': 'Mor',
        'Vater': 'Far',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Felles steder: %s – naboer eller '
                                                                 'slektninger på stedet?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': 'Også %s var fadder/vitne i begge familiene.',
        'Keine Person gewählt': 'Ingen person valgt',
        'Suchtiefe': 'Søkedybde',
        'Ein Pate oder Zeuge': 'Én fadder eller ett vitne',
        'Patennetz eines Ortes': 'Faddernettverk for et sted',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s var '
                                                                                                 'bare '
                                                                                                 'fadder/vitne '
                                                                                                 'i %d '
                                                                                                 'familie(r) '
                                                                                                 '– minst to '
                                                                                                 'trengs for '
                                                                                                 'å '
                                                                                                 'sammenligne.',
        'Gespeichert: %s': 'Lagret: %s',
        'Notiz bei %s angelegt.': 'Notat lagt til hos %s.',
        'Notiz bei %s aktualisiert.': 'Notat hos %s oppdatert.',
        'Ort': 'Sted',
        'von': 'fra',
        'bis': 'til',
        'verwandt': 'i slekt',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Fadder (*%d) omtrent '
                                                                                 'jevngammel med %s – søsken '
                                                                                 'eller fettere mulig.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Fadder (*%d) en '
                                                                                          'generasjon eldre '
                                                                                          'enn %s – '
                                                                                          'onkel/tante eller '
                                                                                          'besteforelder '
                                                                                          'mulig.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (familie A) var selv %s i familie B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (familie B) var selv %s i familie A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Fadderen '
                                                                                                         '%s '
                                                                                                         'heter '
                                                                                                         '%s '
                                                                                                         'som '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'i '
                                                                                                         'familie '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'kanskje '
                                                                                                         'søsken '
                                                                                                         'eller '
                                                                                                         'onkel/tante.',
        ' (Taufe um %d suchen)': ' (søk dåp rundt %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Samme navn %s: %s – kanskje søsken.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Samme navn %s: %s – kanskje i slekt.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Foreldrene til %s (familie %s) er ikke '
                                                            'registrert%s.',
        'Pate aus dieser Familie': 'fadder fra denne familien',
        'Trauzeuge': 'Forlover',
        'gegenseitig': 'gjensidig',
        'Person ohne eigene Familie': 'person uten egen familie',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Klikk: fremhev familie · dobbeltklikk: '
                                                                'rediger',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Lignende navn %s / %s: %s – '
                                                                   'stavevarianter?',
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
 'fi': {'Kind von': 'lapsi:',
        'Vater/Mutter von': 'vanhempi:',
        'verheiratet mit': 'naimisissa:',
        'keine Verbindung gefunden': 'yhteyttä ei löytynyt',
        'Paten suchen': 'Etsitään kummeja',
        'Patenverbindungen: Notiz': 'Kummiyhteydet: muistiinpano',
        'Patenverbindungen: Etikett': 'Kummiyhteydet: tunniste',
        'Patenschaften sammeln': 'Kerätään kummiuksia',
        'ohne eigene Familie': 'ei omaa perhettä',
        'ohne Jahr': 'ei vuotta',
        'Paten und Trauzeugen': 'Kummit ja todistajat',
        'nur Paten': 'vain kummit',
        'nur Trauzeugen/Zeugen': 'vain todistajat',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Yhteyden '
                                                                                             'enimmäispituus '
                                                                                             'askelina '
                                                                                             '(vanhemmat, '
                                                                                             'lapset, '
                                                                                             'avioliitot)',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Luettelee kaikki, '
                                                                                        'jotka olivat '
                                                                                        'kummeina tai '
                                                                                        'todistajina '
                                                                                        'vähintään kahdessa '
                                                                                        'perheessä',
        'Hinweise': 'Vihjeet',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Tallentaa parin '
                                                                                            'yhteyden ja '
                                                                                            'vihjeet kummin '
                                                                                            'muistiinpanoksi '
                                                                                            '(tutkimus)',
        'Patenverbindungen': 'Kummiyhteydet',
        'Pate oder Zeuge wählen': 'Valitse kummi tai todistaja',
        'Abbrechen': 'Peruuta',
        'Speichern': 'Tallenna',
        'Patenverbindung': 'Kummiyhteys',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Alemmat paikat (kylät, tilat, '
                                                                          'kirkko …) lasketaan mukaan',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Vain perheet, jotka olivat '
                                                                               'toistensa kummeina tai '
                                                                               'todistajina',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Lukee kaikki kummiudet ja todistajat '
                                                                      'uudelleen tietokannasta',
        'Doppelklick öffnet das Ereignis': 'Kaksoisnapsautus avaa tapahtuman',
        'Blutsverwandt: %s (Schritte: %d)': 'Verisukulaiset: %s (askelia: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Lankoutuneet (askelia: %d, myös avioliittojen '
                                                       'kautta)',
        'Aktive Person': 'Aktiivinen henkilö',
        'Person wählen …': 'Valitse henkilö …',
        'Alle Paten durchsuchen': 'Etsi kaikki kummit',
        'Pate / Zeuge': 'Kummi / todistaja',
        'Familien': 'Perheet',
        'Familie A': 'Perhe A',
        'Familie B': 'Perhe B',
        'Verbindung': 'Yhteys',
        'Als Notiz an den Paten': 'Muistiinpano kummille',
        'Familien markieren': 'Merkitse perheet',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Lisää tunnisteen ”%s” molemmille '
                                                                  'perheille ja kummille',
        'Als Bild speichern …': 'Tallenna kuvana …',
        'Schließen': 'Sulje',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d henkilöä oli kummina tai '
                                                                           'todistajana vähintään kahdessa '
                                                                           'perheessä.',
        'Verbindungen suchen': 'Etsitään yhteyksiä',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Perheitä: %d, pareja: %d, joista yhteydessä: '
                                                              '%d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Tunniste ”%s” lisätty %d kohteeseen.',
        'nur gegenseitige': 'vain molemminpuoliset',
        'Neu einlesen': 'Lataa uudelleen',
        'Jahr': 'Vuosi',
        'Rolle': 'Rooli',
        'aus Familie': 'perheestä',
        'bei Familie': 'perheelle',
        'alle Orte (%d)': 'kaikki paikat (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Eri perheiden välillä '
                                                                                      'ei löytynyt kummeja '
                                                                                      'eikä todistajia.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d perhettä, %d yhteyttä, joista %d '
                                                               'molemminpuolisia.',
        'Pate ist mit Familie %s verbunden: %s': 'Kummi on yhteydessä perheeseen %s: %s',
        'Mutter': 'Äiti',
        'Vater': 'Isä',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Yhteiset paikat: %s – naapureita tai '
                                                                 'sukulaisia paikkakunnalla?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': 'Myös %s oli kummina/todistajana molemmissa '
                                                       'perheissä.',
        'Keine Person gewählt': 'Henkilöä ei ole valittu',
        'Suchtiefe': 'Hakusyvyys',
        'Ein Pate oder Zeuge': 'Yksi kummi tai todistaja',
        'Patennetz eines Ortes': 'Paikkakunnan kummiverkosto',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s oli '
                                                                                                 'kummina/todistajana '
                                                                                                 'vain %d '
                                                                                                 'perheessä '
                                                                                                 '– '
                                                                                                 'vertailuun '
                                                                                                 'tarvitaan '
                                                                                                 'vähintään '
                                                                                                 'kaksi.',
        'Gespeichert: %s': 'Tallennettu: %s',
        'Notiz bei %s angelegt.': 'Muistiinpano lisätty: %s.',
        'Notiz bei %s aktualisiert.': 'Muistiinpano päivitetty: %s.',
        'Ort': 'Paikka',
        'von': 'alkaen',
        'bis': 'asti',
        'verwandt': 'sukua',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Kummi (*%d) suunnilleen '
                                                                                 'saman ikäinen kuin %s – '
                                                                                 'sisarukset tai serkut '
                                                                                 'mahdollisia.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Kummi (*%d) '
                                                                                          'sukupolven '
                                                                                          'vanhempi kuin %s '
                                                                                          '– setä/täti tai '
                                                                                          'isovanhempi '
                                                                                          'mahdollinen.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (perhe A) oli itse %s perheessä B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (perhe B) oli itse %s perheessä A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Kummi '
                                                                                                         '%s '
                                                                                                         'on '
                                                                                                         'nimeltään '
                                                                                                         '%s '
                                                                                                         'kuten '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'perheessä '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'ehkä '
                                                                                                         'sisarukset '
                                                                                                         'tai '
                                                                                                         'setä/täti.',
        ' (Taufe um %d suchen)': ' (etsi kastetta noin vuodelta %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Sama nimi %s: %s – ehkä sisarukset.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Sama nimi %s: %s – ehkä sukua.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Henkilön %s (perhe %s) vanhempia ei ole '
                                                            'kirjattu%s.',
        'Pate aus dieser Familie': 'kummi tästä perheestä',
        'Trauzeuge': 'Vihkitodistaja',
        'gegenseitig': 'molemminpuolinen',
        'Person ohne eigene Familie': 'henkilö ilman omaa perhettä',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Napsautus: korosta perhe · '
                                                                'kaksoisnapsautus: muokkaa',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Samankaltaiset nimet %s / %s: %s – '
                                                                   'kirjoitusasuja?',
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
 'is': {'Kind von': 'barn',
        'Vater/Mutter von': 'foreldri',
        'verheiratet mit': 'gift',
        'keine Verbindung gefunden': 'engin tengsl fundust',
        'Paten suchen': 'Leitað að guðforeldrum',
        'Patenverbindungen: Notiz': 'Tengsl um guðforeldra: athugasemd',
        'Patenverbindungen: Etikett': 'Tengsl um guðforeldra: merki',
        'Patenschaften sammeln': 'Safna guðforeldratengslum',
        'ohne eigene Familie': 'án eigin fjölskyldu',
        'ohne Jahr': 'án árs',
        'Paten und Trauzeugen': 'Guðforeldrar og vottar',
        'nur Paten': 'aðeins guðforeldrar',
        'nur Trauzeugen/Zeugen': 'aðeins vottar',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Hámarksfjöldi '
                                                                                             'skrefa '
                                                                                             '(foreldrar, '
                                                                                             'börn, '
                                                                                             'hjónabönd) í '
                                                                                             'tengslum',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Sýnir alla sem voru '
                                                                                        'guðforeldrar eða '
                                                                                        'vottar hjá minnst '
                                                                                        'tveimur fjölskyldum',
        'Hinweise': 'Vísbendingar',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Vistar tengsl '
                                                                                            'og vísbendingar '
                                                                                            'parsins sem '
                                                                                            'athugasemd '
                                                                                            '(rannsókn) hjá '
                                                                                            'guðforeldrinu',
        'Patenverbindungen': 'Tengsl um guðforeldra',
        'Pate oder Zeuge wählen': 'Veldu guðforeldri eða vott',
        'Abbrechen': 'Hætta við',
        'Speichern': 'Vista',
        'Patenverbindung': 'Guðforeldratengsl',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Undirstaðir (þorp, bæir, kirkja '
                                                                          '…) eru taldir með',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Aðeins fjölskyldur sem lögðu '
                                                                               'hvor annarri til guðforeldra '
                                                                               'eða votta',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Les öll guðforeldra- og vottatengsl '
                                                                      'aftur úr gagnagrunninum',
        'Doppelklick öffnet das Ereignis': 'Tvísmellur opnar atburðinn',
        'Blutsverwandt: %s (Schritte: %d)': 'Blóðskyld: %s (skref: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Tengd með mægðum (skref: %d)',
        'Aktive Person': 'Virkur einstaklingur',
        'Person wählen …': 'Veldu einstakling …',
        'Alle Paten durchsuchen': 'Leita að öllum guðforeldrum',
        'Pate / Zeuge': 'Guðforeldri / vottur',
        'Familien': 'Fjölskyldur',
        'Familie A': 'Fjölskylda A',
        'Familie B': 'Fjölskylda B',
        'Verbindung': 'Tengsl',
        'Als Notiz an den Paten': 'Athugasemd hjá guðforeldri',
        'Familien markieren': 'Merkja fjölskyldur',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Setur merkið „%s“ á báðar fjölskyldur og '
                                                                  'guðforeldrið',
        'Als Bild speichern …': 'Vista sem mynd …',
        'Schließen': 'Loka',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d einstaklingar voru '
                                                                           'guðforeldrar eða vottar hjá '
                                                                           'minnst tveimur fjölskyldum.',
        'Verbindungen suchen': 'Leitað að tengslum',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Fjölskyldur: %d, pör: %d, þar af tengd: %d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Merkið „%s“ sett á %d hluti.',
        'nur gegenseitige': 'aðeins gagnkvæm',
        'Neu einlesen': 'Lesa aftur',
        'Jahr': 'Ár',
        'Rolle': 'Hlutverk',
        'aus Familie': 'úr fjölskyldu',
        'bei Familie': 'hjá fjölskyldu',
        'alle Orte (%d)': 'allir staðir (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Engin guðforeldri eða '
                                                                                      'vottar fundust milli '
                                                                                      'ólíkra fjölskyldna.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d fjölskyldur, %d tengsl, þar af %d '
                                                               'gagnkvæm.',
        'Pate ist mit Familie %s verbunden: %s': 'Guðforeldrið tengist fjölskyldu %s: %s',
        'Mutter': 'Móðir',
        'Vater': 'Faðir',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Sameiginlegir staðir: %s – nágrannar eða '
                                                                 'ættingjar á staðnum?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': '%s var einnig guðforeldri/vottur hjá báðum '
                                                       'fjölskyldum.',
        'Keine Person gewählt': 'Enginn einstaklingur valinn',
        'Suchtiefe': 'Leitardýpt',
        'Ein Pate oder Zeuge': 'Eitt guðforeldri eða vottur',
        'Patennetz eines Ortes': 'Guðforeldranet staðar',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s var '
                                                                                                 'aðeins '
                                                                                                 'guðforeldri/vottur '
                                                                                                 'hjá %d '
                                                                                                 'fjölskyldu(m) '
                                                                                                 '– minnst '
                                                                                                 'tvær þarf '
                                                                                                 'til '
                                                                                                 'samanburðar.',
        'Gespeichert: %s': 'Vistað: %s',
        'Notiz bei %s angelegt.': 'Athugasemd bætt við hjá %s.',
        'Notiz bei %s aktualisiert.': 'Athugasemd hjá %s uppfærð.',
        'Ort': 'Staður',
        'von': 'frá',
        'bis': 'til',
        'verwandt': 'skyld',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Guðforeldri (*%d) á '
                                                                                 'svipuðum aldri og %s – '
                                                                                 'systkini eða frændsystkini '
                                                                                 'möguleg.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Guðforeldri (*%d) '
                                                                                          'kynslóð eldra en '
                                                                                          '%s – '
                                                                                          'frændi/frænka eða '
                                                                                          'afi/amma möguleg.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (fjölskylda A) var sjálf(ur) %s hjá fjölskyldu B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (fjölskylda B) var sjálf(ur) %s hjá fjölskyldu A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Guðforeldrið '
                                                                                                         '%s '
                                                                                                         'ber '
                                                                                                         'nafnið '
                                                                                                         '%s '
                                                                                                         'eins '
                                                                                                         'og '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'í '
                                                                                                         'fjölskyldu '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'kannski '
                                                                                                         'systkini '
                                                                                                         'eða '
                                                                                                         'frændi/frænka.',
        ' (Taufe um %d suchen)': ' (leitið að skírn um %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Sama nafn %s: %s – kannski systkini.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Sama nafn %s: %s – kannski skyld.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Foreldrar %s (fjölskylda %s) eru ekki '
                                                            'skráðir%s.',
        'Pate aus dieser Familie': 'guðforeldri úr þessari fjölskyldu',
        'Trauzeuge': 'Svaramaður',
        'gegenseitig': 'gagnkvæmt',
        'Person ohne eigene Familie': 'einstaklingur án eigin fjölskyldu',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Smellur: auðkenna fjölskyldu · tvísmellur: '
                                                                'breyta',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Lík nöfn %s / %s: %s – '
                                                                   'stafsetningarafbrigði?',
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
 'pt': {'Kind von': 'filho/a de',
        'Vater/Mutter von': 'pai/mãe de',
        'verheiratet mit': 'casado/a com',
        'keine Verbindung gefunden': 'nenhuma ligação encontrada',
        'Paten suchen': 'A procurar padrinhos',
        'Patenverbindungen: Notiz': 'Ligações por padrinhos: nota',
        'Patenverbindungen: Etikett': 'Ligações por padrinhos: etiqueta',
        'Patenschaften sammeln': 'A recolher apadrinhamentos',
        'ohne eigene Familie': 'sem família própria',
        'ohne Jahr': 'sem ano',
        'Paten und Trauzeugen': 'Padrinhos e testemunhas',
        'nur Paten': 'só padrinhos',
        'nur Trauzeugen/Zeugen': 'só testemunhas',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Número máximo '
                                                                                             'de passos '
                                                                                             '(pais, filhos, '
                                                                                             'casamentos) de '
                                                                                             'uma ligação',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Lista todas as '
                                                                                        'pessoas que foram '
                                                                                        'padrinho ou '
                                                                                        'testemunha em pelo '
                                                                                        'menos duas famílias',
        'Hinweise': 'Pistas',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Guarda a '
                                                                                            'ligação e as '
                                                                                            'pistas deste '
                                                                                            'par como nota '
                                                                                            '(pesquisa) no '
                                                                                            'padrinho',
        'Patenverbindungen': 'Ligações por padrinhos',
        'Pate oder Zeuge wählen': 'Escolher padrinho ou testemunha',
        'Abbrechen': 'Cancelar',
        'Speichern': 'Guardar',
        'Patenverbindung': 'Ligação por padrinho',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Os lugares incluídos (aldeias, '
                                                                          'quintas, igreja …) também contam',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Só famílias que foram '
                                                                               'padrinhos ou testemunhas '
                                                                               'umas das outras',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Volta a ler da base de dados todos os '
                                                                      'padrinhos e testemunhas',
        'Doppelklick öffnet das Ereignis': 'Duplo clique abre o evento',
        'Blutsverwandt: %s (Schritte: %d)': 'Parentes de sangue: %s (passos: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Parentes por afinidade (passos: %d, também por '
                                                       'casamentos)',
        'Aktive Person': 'Pessoa ativa',
        'Person wählen …': 'Escolher pessoa …',
        'Alle Paten durchsuchen': 'Procurar todos os padrinhos',
        'Pate / Zeuge': 'Padrinho / testemunha',
        'Familien': 'Famílias',
        'Familie A': 'Família A',
        'Familie B': 'Família B',
        'Verbindung': 'Ligação',
        'Als Notiz an den Paten': 'Nota no padrinho',
        'Familien markieren': 'Etiquetar famílias',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Coloca a etiqueta «%s» nas duas famílias '
                                                                  'e no padrinho',
        'Als Bild speichern …': 'Guardar como imagem …',
        'Schließen': 'Fechar',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d pessoas foram padrinho ou '
                                                                           'testemunha em pelo menos duas '
                                                                           'famílias.',
        'Verbindungen suchen': 'A procurar ligações',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Famílias: %d, pares: %d, com ligação: %d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Etiqueta «%s» colocada em %d objetos.',
        'nur gegenseitige': 'só recíprocas',
        'Neu einlesen': 'Recarregar',
        'Jahr': 'Ano',
        'Rolle': 'Papel',
        'aus Familie': 'da família',
        'bei Familie': 'na família',
        'alle Orte (%d)': 'todos os lugares (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Não foram encontrados '
                                                                                      'padrinhos nem '
                                                                                      'testemunhas entre '
                                                                                      'famílias diferentes.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d famílias, %d ligações, %d delas '
                                                               'recíprocas.',
        'Pate ist mit Familie %s verbunden: %s': 'O padrinho está ligado à família %s: %s',
        'Mutter': 'Mãe',
        'Vater': 'Pai',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Lugares em comum: %s – vizinhos ou '
                                                                 'parentes no lugar?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': '%s também foi padrinho/testemunha nas duas famílias.',
        'Keine Person gewählt': 'Nenhuma pessoa escolhida',
        'Suchtiefe': 'Profundidade da pesquisa',
        'Ein Pate oder Zeuge': 'Um padrinho ou testemunha',
        'Patennetz eines Ortes': 'Rede de padrinhos de um lugar',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s só foi '
                                                                                                 'padrinho/testemunha '
                                                                                                 'em %d '
                                                                                                 'família(s) '
                                                                                                 '– para '
                                                                                                 'comparar '
                                                                                                 'são '
                                                                                                 'precisas '
                                                                                                 'pelo menos '
                                                                                                 'duas.',
        'Gespeichert: %s': 'Guardado: %s',
        'Notiz bei %s angelegt.': 'Nota criada em %s.',
        'Notiz bei %s aktualisiert.': 'Nota atualizada em %s.',
        'Ort': 'Lugar',
        'von': 'de',
        'bis': 'até',
        'verwandt': 'aparentados',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Padrinho (*%d) com idade '
                                                                                 'semelhante a %s – '
                                                                                 'possíveis irmãos ou '
                                                                                 'primos.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Padrinho (*%d) '
                                                                                          'uma geração mais '
                                                                                          'velho que %s – '
                                                                                          'possível tio/tia '
                                                                                          'ou avô/avó.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (família A) foi também %s na família B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (família B) foi também %s na família A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'O '
                                                                                                         'padrinho '
                                                                                                         '%s '
                                                                                                         'tem '
                                                                                                         'o '
                                                                                                         'nome '
                                                                                                         '%s, '
                                                                                                         'como '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'na '
                                                                                                         'família '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'talvez '
                                                                                                         'irmãos '
                                                                                                         'ou '
                                                                                                         'tio/tia.',
        ' (Taufe um %d suchen)': ' (procurar batismo por volta de %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Mesmo nome %s: %s – talvez irmãos.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Mesmo nome %s: %s – talvez parentes.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Os pais de %s (família %s) não estão '
                                                            'registados%s.',
        'Pate aus dieser Familie': 'padrinho desta família',
        'Trauzeuge': 'Testemunha de casamento',
        'gegenseitig': 'recíproco',
        'Person ohne eigene Familie': 'pessoa sem família própria',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Clique: destacar família · duplo clique: '
                                                                'editar',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Nomes de som semelhante %s / %s: %s – '
                                                                   'variantes de grafia?',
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
 'hu': {'Kind von': 'gyermeke:',
        'Vater/Mutter von': 'szülője:',
        'verheiratet mit': 'házastársa:',
        'keine Verbindung gefunden': 'nem található kapcsolat',
        'Paten suchen': 'Keresztszülők keresése',
        'Patenverbindungen: Notiz': 'Keresztszülői kapcsolatok: jegyzet',
        'Patenverbindungen: Etikett': 'Keresztszülői kapcsolatok: címke',
        'Patenschaften sammeln': 'Keresztszülőségek gyűjtése',
        'ohne eigene Familie': 'saját család nélkül',
        'ohne Jahr': 'évszám nélkül',
        'Paten und Trauzeugen': 'Keresztszülők és tanúk',
        'nur Paten': 'csak keresztszülők',
        'nur Trauzeugen/Zeugen': 'csak tanúk',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Legfeljebb '
                                                                                             'hány lépés '
                                                                                             '(szülők, '
                                                                                             'gyermekek, '
                                                                                             'házasságok) '
                                                                                             'lehet egy '
                                                                                             'kapcsolat',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Felsorolja azokat, '
                                                                                        'akik legalább két '
                                                                                        'családnál voltak '
                                                                                        'keresztszülők vagy '
                                                                                        'tanúk',
        'Hinweise': 'Támpontok',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Elmenti e pár '
                                                                                            'kapcsolatát és '
                                                                                            'támpontjait '
                                                                                            'jegyzetként '
                                                                                            '(kutatás) a '
                                                                                            'keresztszülőnél',
        'Patenverbindungen': 'Keresztszülői kapcsolatok',
        'Pate oder Zeuge wählen': 'Keresztszülő vagy tanú kiválasztása',
        'Abbrechen': 'Mégse',
        'Speichern': 'Mentés',
        'Patenverbindung': 'Keresztszülői kapcsolat',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Az alárendelt helyek (tanyák, '
                                                                          'majorok, templom …) is '
                                                                          'beleszámítanak',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Csak azok a családok, '
                                                                               'amelyek kölcsönösen '
                                                                               'keresztszülőt vagy tanút '
                                                                               'adtak egymásnak',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Újra beolvassa az adatbázisból az '
                                                                      'összes keresztszülőséget és tanúságot',
        'Doppelklick öffnet das Ereignis': 'Dupla kattintás megnyitja az eseményt',
        'Blutsverwandt: %s (Schritte: %d)': 'Vérrokonok: %s (lépések: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Sógorság (lépések: %d, házasságokon át is)',
        'Aktive Person': 'Aktív személy',
        'Person wählen …': 'Személy kiválasztása …',
        'Alle Paten durchsuchen': 'Összes keresztszülő átkutatása',
        'Pate / Zeuge': 'Keresztszülő / tanú',
        'Familien': 'Családok',
        'Familie A': 'A család',
        'Familie B': 'B család',
        'Verbindung': 'Kapcsolat',
        'Als Notiz an den Paten': 'Jegyzet a keresztszülőhöz',
        'Familien markieren': 'Családok megcímkézése',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'A(z) „%s” címkét ráteszi mindkét családra '
                                                                  'és a keresztszülőre',
        'Als Bild speichern …': 'Mentés képként …',
        'Schließen': 'Bezárás',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d személy volt legalább két '
                                                                           'családnál keresztszülő vagy '
                                                                           'tanú.',
        'Verbindungen suchen': 'Kapcsolatok keresése',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Családok: %d, párok: %d, ebből kapcsolattal: '
                                                              '%d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'A(z) „%s” címke %d objektumra került.',
        'nur gegenseitige': 'csak kölcsönös',
        'Neu einlesen': 'Újraolvasás',
        'Jahr': 'Év',
        'Rolle': 'Szerep',
        'aus Familie': 'családból',
        'bei Familie': 'családnál',
        'alle Orte (%d)': 'minden hely (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Különböző családok '
                                                                                      'között nem található '
                                                                                      'keresztszülő vagy '
                                                                                      'tanú.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d család, %d kapcsolat, ebből %d kölcsönös.',
        'Pate ist mit Familie %s verbunden: %s': 'A keresztszülő kapcsolódik a(z) %s családhoz: %s',
        'Mutter': 'Anya',
        'Vater': 'Apa',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Közös helyek: %s – szomszédok vagy '
                                                                 'helybeli rokonok?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': '%s is keresztszülő/tanú volt mindkét családnál.',
        'Keine Person gewählt': 'Nincs kiválasztott személy',
        'Suchtiefe': 'Keresési mélység',
        'Ein Pate oder Zeuge': 'Egy keresztszülő vagy tanú',
        'Patennetz eines Ortes': 'Egy hely keresztszülői hálója',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s csak %d '
                                                                                                 'családnál '
                                                                                                 'volt '
                                                                                                 'keresztszülő/tanú '
                                                                                                 '– az '
                                                                                                 'összehasonlításhoz '
                                                                                                 'legalább '
                                                                                                 'kettő '
                                                                                                 'kell.',
        'Gespeichert: %s': 'Mentve: %s',
        'Notiz bei %s angelegt.': 'Jegyzet létrehozva: %s.',
        'Notiz bei %s aktualisiert.': 'Jegyzet frissítve: %s.',
        'Ort': 'Hely',
        'von': 'ettől',
        'bis': 'eddig',
        'verwandt': 'rokonok',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Keresztszülő (*%d) '
                                                                                 'nagyjából egyidős ezzel: '
                                                                                 '%s – testvérek vagy '
                                                                                 'unokatestvérek lehetnek.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Keresztszülő '
                                                                                          '(*%d) egy '
                                                                                          'nemzedékkel '
                                                                                          'idősebb, mint %s '
                                                                                          '– '
                                                                                          'nagybácsi/nagynéni '
                                                                                          'vagy nagyszülő '
                                                                                          'lehet.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (A család) maga is %s volt a B családnál.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (B család) maga is %s volt az A családnál.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'A '
                                                                                                         'keresztszülő '
                                                                                                         '(%s) '
                                                                                                         'neve '
                                                                                                         '%s, '
                                                                                                         'akárcsak '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'nevéé '
                                                                                                         'a(z) '
                                                                                                         '%s '
                                                                                                         'családban '
                                                                                                         '– '
                                                                                                         'talán '
                                                                                                         'testvérek '
                                                                                                         'vagy '
                                                                                                         'nagybácsi/nagynéni.',
        ' (Taufe um %d suchen)': ' (keresztelőt %d körül keresni)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Azonos név (%s): %s – talán testvérek.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Azonos név (%s): %s – talán rokonok.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': '%s szülei (%s család) nincsenek rögzítve%s.',
        'Pate aus dieser Familie': 'keresztszülő ebből a családból',
        'Trauzeuge': 'Esküvői tanú',
        'gegenseitig': 'kölcsönös',
        'Person ohne eigene Familie': 'saját család nélküli személy',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Kattintás: család kiemelése · dupla '
                                                                'kattintás: szerkesztés',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Hasonló hangzású nevek %s / %s: %s – '
                                                                   'írásváltozatok?',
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
 'sl': {'Kind von': 'otrok od',
        'Vater/Mutter von': 'starš od',
        'verheiratet mit': 'poročen/a z',
        'keine Verbindung gefunden': 'povezave ni bilo mogoče najti',
        'Paten suchen': 'Iskanje botrov',
        'Patenverbindungen: Notiz': 'Botrske povezave: opomba',
        'Patenverbindungen: Etikett': 'Botrske povezave: oznaka',
        'Patenschaften sammeln': 'Zbiranje botrstev',
        'ohne eigene Familie': 'brez lastne družine',
        'ohne Jahr': 'brez letnice',
        'Paten und Trauzeugen': 'Botri in priče',
        'nur Paten': 'samo botri',
        'nur Trauzeugen/Zeugen': 'samo priče',
        'Wie viele Schritte (Eltern, Kinder, Ehen) die Verbindung höchstens lang sein darf': 'Največje '
                                                                                             'število '
                                                                                             'korakov '
                                                                                             '(starši, '
                                                                                             'otroci, '
                                                                                             'zakoni) v '
                                                                                             'povezavi',
        'Listet alle Personen, die bei mindestens zwei Familien Pate oder Zeuge waren': 'Navede vse, ki so '
                                                                                        'bili botri ali '
                                                                                        'priče pri vsaj dveh '
                                                                                        'družinah',
        'Hinweise': 'Namigi',
        'Speichert Verbindung und Hinweise dieses Paares als Notiz (Recherche) beim Paten': 'Shrani povezavo '
                                                                                            'in namige tega '
                                                                                            'para kot opombo '
                                                                                            '(raziskava) pri '
                                                                                            'botru',
        'Patenverbindungen': 'Botrske povezave',
        'Pate oder Zeuge wählen': 'Izberite botra ali pričo',
        'Abbrechen': 'Prekliči',
        'Speichern': 'Shrani',
        'Patenverbindung': 'Botrska povezava',
        'Untergeordnete Orte (Weiler, Höfe, Kirche …) werden mitgezählt': 'Podrejeni kraji (zaselki, '
                                                                          'kmetije, cerkev …) se štejejo '
                                                                          'zraven',
        'Nur Familien, die sich gegenseitig Paten oder Zeugen gestellt haben': 'Samo družine, ki so si '
                                                                               'medsebojno dale botre ali '
                                                                               'priče',
        'Liest alle Paten- und Zeugenschaften neu aus der Datenbank': 'Znova prebere vsa botrstva in '
                                                                      'pričevanja iz zbirke podatkov',
        'Doppelklick öffnet das Ereignis': 'Dvoklik odpre dogodek',
        'Blutsverwandt: %s (Schritte: %d)': 'Krvno sorodstvo: %s (koraki: %d)',
        'Verschwägert (Schritte: %d, auch über Ehen)': 'Svaštvo (koraki: %d, tudi prek zakonov)',
        'Aktive Person': 'Aktivna oseba',
        'Person wählen …': 'Izberi osebo …',
        'Alle Paten durchsuchen': 'Preišči vse botre',
        'Pate / Zeuge': 'Boter / priča',
        'Familien': 'Družine',
        'Familie A': 'Družina A',
        'Familie B': 'Družina B',
        'Verbindung': 'Povezava',
        'Als Notiz an den Paten': 'Opomba pri botru',
        'Familien markieren': 'Označi družini',
        'Setzt das Etikett „%s“ an beide Familien und den Paten': 'Doda oznako »%s« obema družinama in botru',
        'Als Bild speichern …': 'Shrani kot sliko …',
        'Schließen': 'Zapri',
        '%d Personen waren bei mindestens zwei Familien Pate oder Zeuge.': '%d oseb je bilo botrov ali prič '
                                                                           'pri vsaj dveh družinah.',
        'Verbindungen suchen': 'Iskanje povezav',
        'Familien: %d, Paare: %d, davon mit Verbindung: %d.': 'Družine: %d, pari: %d, od tega s povezavo: '
                                                              '%d.',
        'Etikett „%s“ an %d Objekte gesetzt.': 'Oznaka »%s« dodana %d predmetom.',
        'nur gegenseitige': 'samo vzajemne',
        'Neu einlesen': 'Znova preberi',
        'Jahr': 'Leto',
        'Rolle': 'Vloga',
        'aus Familie': 'iz družine',
        'bei Familie': 'pri družini',
        'alle Orte (%d)': 'vsi kraji (%d)',
        'Keine Paten- oder Zeugenschaften zwischen verschiedenen Familien gefunden.': 'Med različnimi '
                                                                                      'družinami ni bilo '
                                                                                      'najdenih botrov ali '
                                                                                      'prič.',
        '%d Familien, %d Verbindungen, davon %d gegenseitig.': '%d družin, %d povezav, od tega %d vzajemnih.',
        'Pate ist mit Familie %s verbunden: %s': 'Boter je povezan z družino %s: %s',
        'Mutter': 'Mati',
        'Vater': 'Oče',
        'Gemeinsame Orte: %s – Nachbarn oder Verwandte am Ort?': 'Skupni kraji: %s – sosedje ali sorodniki v '
                                                                 'kraju?',
        'Auch %s war bei beiden Familien Pate/Zeuge.': 'Tudi %s je bil boter/priča pri obeh družinah.',
        'Keine Person gewählt': 'Nobena oseba ni izbrana',
        'Suchtiefe': 'Globina iskanja',
        'Ein Pate oder Zeuge': 'En boter ali priča',
        'Patennetz eines Ortes': 'Botrska mreža kraja',
        '%s war nur bei %d Familie(n) Pate/Zeuge – zum Vergleichen braucht es mindestens zwei.': '%s je bil '
                                                                                                 'boter/priča '
                                                                                                 'le pri %d '
                                                                                                 'družini(ah) '
                                                                                                 '– za '
                                                                                                 'primerjavo '
                                                                                                 'sta '
                                                                                                 'potrebni '
                                                                                                 'vsaj dve.',
        'Gespeichert: %s': 'Shranjeno: %s',
        'Notiz bei %s angelegt.': 'Opomba dodana pri %s.',
        'Notiz bei %s aktualisiert.': 'Opomba posodobljena pri %s.',
        'Ort': 'Kraj',
        'von': 'od',
        'bis': 'do',
        'verwandt': 'v sorodu',
        'Pate (*%d) etwa gleich alt wie %s – Geschwister oder Vettern möglich.': 'Boter (*%d) približno '
                                                                                 'enako star kot %s – možni '
                                                                                 'bratje/sestre ali '
                                                                                 'bratranci.',
        'Pate (*%d) eine Generation älter als %s – Onkel/Tante oder Großeltern möglich.': 'Boter (*%d) '
                                                                                          'generacijo '
                                                                                          'starejši od %s – '
                                                                                          'možen stric/teta '
                                                                                          'ali stari starš.',
        '%s (Familie A) war selbst %s bei Familie B.': '%s (družina A) je bil sam %s pri družini B.',
        '%s (Familie B) war selbst %s bei Familie A.': '%s (družina B) je bil sam %s pri družini A.',
        'Pate %s trägt den Namen %s wie %s %s in Familie %s – vielleicht Geschwister oder Onkel/Tante.': 'Boter '
                                                                                                         '%s '
                                                                                                         'nosi '
                                                                                                         'ime '
                                                                                                         '%s '
                                                                                                         'kot '
                                                                                                         '%s '
                                                                                                         '%s '
                                                                                                         'v '
                                                                                                         'družini '
                                                                                                         '%s '
                                                                                                         '– '
                                                                                                         'morda '
                                                                                                         'brat/sestra '
                                                                                                         'ali '
                                                                                                         'stric/teta.',
        ' (Taufe um %d suchen)': ' (iščite krst okoli leta %d)',
        'Gleicher Name %s: %s – vielleicht Geschwister.': 'Enako ime %s: %s – morda brat in sestra.',
        'Gleicher Name %s: %s – vielleicht verwandt.': 'Enako ime %s: %s – morda v sorodu.',
        'Eltern von %s (Familie %s) sind nicht erfasst%s.': 'Starši osebe %s (družina %s) niso vneseni%s.',
        'Pate aus dieser Familie': 'boter iz te družine',
        'Trauzeuge': 'Poročna priča',
        'gegenseitig': 'vzajemno',
        'Person ohne eigene Familie': 'oseba brez lastne družine',
        'Klick: Familie hervorheben · Doppelklick: bearbeiten': 'Klik: poudari družino · dvoklik: uredi',
        'Ähnlich klingende Namen %s / %s: %s – Schreibvarianten?': 'Podobno zveneča imena %s / %s: %s – '
                                                                   'različice zapisa?',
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
