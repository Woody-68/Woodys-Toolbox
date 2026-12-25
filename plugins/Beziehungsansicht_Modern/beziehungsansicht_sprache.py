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


TABELLE = {'en': {'Zur Mitte (aktive Person)': 'Move to centre (active person)',
        'Zur Mitte': 'Move to centre',
        'Großansicht schließen und wieder in Gramps zeigen': 'Close full screen and show it in Gramps again',
        'Beim Öffnen groß zeigen': 'Show full screen when opening',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Show the '
                                                                                            'network and '
                                                                                            'Sphere on the '
                                                                                            'whole screen '
                                                                                            'right away when '
                                                                                            'the view opens',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Show on the whole '
                                                                                      'screen (Esc closes, + '
                                                                                      'and − change the '
                                                                                      'size)',
        'Schrift- und Kästchengröße': 'Font and box size',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'How many levels of '
                                                                                   'connections the sphere '
                                                                                   'shows (3 in front, the '
                                                                                   'rest behind)',
        'Zur vorherigen Hauptperson der Kugel': 'Back to the previous main person of the sphere',
        'Kugel wieder auf die Person ausrichten': 'Turn the sphere back to the person',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Simple '
                                                                                                                                                      'display '
                                                                                                                                                      'for '
                                                                                                                                                      'less '
                                                                                                                                                      'powerful '
                                                                                                                                                      'PCs: '
                                                                                                                                                      'no '
                                                                                                                                                      'grid, '
                                                                                                                                                      'blur '
                                                                                                                                                      'or '
                                                                                                                                                      'photos. '
                                                                                                                                                      'While '
                                                                                                                                                      'rotating, '
                                                                                                                                                      'the '
                                                                                                                                                      'sphere '
                                                                                                                                                      'switches '
                                                                                                                                                      'to '
                                                                                                                                                      'it '
                                                                                                                                                      'automatically '
                                                                                                                                                      'if '
                                                                                                                                                      'needed.',
        '%s von %s': '%s of %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Automatically fit the network to the visible '
                                                               'area',
        'Größe zurücksetzen auf 100 %': 'Reset size to 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Choose which links the network and Sphere '
                                                              'show',
        'Verbindungen': 'Links',
        'Ehefrau': 'Wife',
        'Doppelklick: Ereignis bearbeiten': 'Double-click: edit event',
        'Doppelklick: Familie bearbeiten': 'Double-click: edit family',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Click: move to centre · Double-click: edit '
                                                             'person',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Switch to the relationship '
                                                                                 'view and show this '
                                                                                 "person's network there",
        'Einpassen': 'Fit',
        'Mit Standardprogramm öffnen': 'Open with default application',
        'Schließen (Esc)': 'Close (Esc)',
        'Wieder hier zeigen': 'Show here again',
        'Großeltern': 'Grandparents',
        'Karten': 'Cards',
        'Ansicht 1: Familie als Karten': 'View 1: family as cards',
        'Netz': 'Network',
        'Ansicht 2: Beziehungsnetz um die Person': 'View 2: relationship network around the person',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'View 3: relationship sphere – drag '
                                                                        'with the mouse button to rotate',
        'Klein': 'Small',
        'Mittel': 'Medium',
        'Groß': 'Large',
        'Stufen': 'Levels',
        'Ausrichten': 'Realign',
        'Einfach': 'Simple',
        'Onkel': 'Uncle',
        'Tante': 'Aunt',
        'Neffe': 'Nephew',
        'Nichte': 'Niece',
        'Schwiegervater': 'Father-in-law',
        'Schwiegermutter': 'Mother-in-law',
        'Schwiegersohn': 'Son-in-law',
        'Schwiegertochter': 'Daughter-in-law',
        'Schwager': 'Brother-in-law',
        'Schwägerin': 'Sister-in-law',
        'Cousin': 'Cousin',
        'Cousine': 'Cousin',
        'aktive Person': 'active person',
        'Vorfahren': 'Ancestors',
        'Nachkommen': 'Descendants',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Number of generations shown in the network '
                                                               '(at most 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Show or hide brothers and sisters',
        'Paten': 'Godparents',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Show or hide godparents (in both '
                                                                           'directions)',
        'Zeugen': 'Witnesses',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Show or hide marriage witnesses and other '
                                                               'witnesses',
        'Weitere': 'Others',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Show or hide priest, '
                                                                                    'midwife, other roles '
                                                                                    'and associations',
        'Vater': 'Father',
        'Mutter': 'Mother',
        'Großvater': 'Grandfather',
        'Großmutter': 'Grandmother',
        'Urgroßvater': 'Great-grandfather',
        'Urgroßmutter': 'Great-grandmother',
        'Ururgroßvater': '2x great-grandfather',
        'Ururgroßmutter': '2x great-grandmother',
        'Vorfahr': 'Ancestor',
        'Vorfahrin': 'Ancestor',
        'Enkel': 'Grandson',
        'Enkelin': 'Granddaughter',
        'Urenkel': 'Great-grandson',
        'Urenkelin': 'Great-granddaughter',
        'Ururenkel': '2x great-grandson',
        'Ururenkelin': '2x great-granddaughter',
        'Nachkomme': 'Descendant',
        'verknüpft': 'associated',
        'Schwester': 'Sister',
        'Tochter': 'Daughter',
        'Ehemann': 'Husband',
        'Partner': 'Partner',
        'Lebensereignisse': 'Life events',
        'Beteiligte an eigenen Ereignissen': 'Participants in own events',
        'Weitere Namen': 'Other names',
        'Attribute': 'Attributes',
        'Verknüpfungen': 'Associations',
        'Verknüpft von anderen': 'Associated by others',
        'Notizen': 'Notes',
        'Galerie': 'Gallery',
        'Quellenangaben': 'Source Citations',
        'Kirchenbuchseite anzeigen': 'Show parish register page',
        'Klick: alle Einträge zeigen': 'Click: show all entries',
        'unbekannt': 'unknown',
        'Person bearbeiten …': 'Edit person …',
        'Patenverbindungen dieser Person …': 'Godparent connections of this person …',
        'Diese Person war nirgends Pate oder Zeuge': 'This person was never a godparent or witness',
        'Patenverbindungen': 'Godparent connections',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'The '
                                                                                                                                    'tool '
                                                                                                                                    '“Godparent '
                                                                                                                                    'connections” '
                                                                                                                                    'is '
                                                                                                                                    'not '
                                                                                                                                    'installed. '
                                                                                                                                    'It '
                                                                                                                                    'is '
                                                                                                                                    'part '
                                                                                                                                    'of '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(folder '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Show in Gramps',
        'kein Bild: mit Standardprogramm öffnen': 'not an image: open with default application',
        'Großansicht': 'Full screen',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'The picture is open in full '
                                                                                'screen.',
        'Keine aktive Person ausgewählt.': 'No active person selected.',
        'Eltern': 'Parents',
        '+ Eltern hinzufügen': '+ Add parents',
        'Familie': 'Family',
        '+ Partner hinzufügen': '+ Add partner',
        '+ Kind': '+ Child',
        '%d weitere Geschwister': '%d more siblings',
        '%d weitere Vorfahren': '%d more ancestors',
        '%d weitere Nachkommen': '%d more descendants',
        '%d weitere Verbindungen': '%d more connections',
        'Zurück': 'Back',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Mouse wheel: change size · drag '
                                                                        'with mouse button: move',
        'Bruder': 'Brother',
        'Geschwister': 'Sibling',
        'Sohn': 'Son',
        'Kind': 'Child',
        'Beteiligt bei anderen': 'Involved in events of others',
        'Quellen': 'Sources',
        'Notizen %d': 'Notes %d',
        'Medien %d': 'Media %d',
        'Fundstellen %d': 'Citations %d',
        'und %d weitere – anklicken für alle': 'and %d more – click to show all',
        'Quelle': 'Source',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Click: move to centre · Double-click: edit',
        'Netzdiagramm': 'Network diagram',
        'Kirchenbuchseite': 'Parish register page',
        'Weitere Eltern': 'Other parents',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Drag: '
                                                                                                                                              'rotate '
                                                                                                                                              'sphere '
                                                                                                                                              '· '
                                                                                                                                              'Release: '
                                                                                                                                              'front '
                                                                                                                                              'person '
                                                                                                                                              'snaps '
                                                                                                                                              'in '
                                                                                                                                              '· '
                                                                                                                                              'Click: '
                                                                                                                                              'bring '
                                                                                                                                              'person '
                                                                                                                                              'to '
                                                                                                                                              'front '
                                                                                                                                              '· '
                                                                                                                                              'Double-click: '
                                                                                                                                              'edit '
                                                                                                                                              '· '
                                                                                                                                              'Wheel: '
                                                                                                                                              'size',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Double-click: edit person (Names tab)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Double-click: edit person (Attributes tab)',
        'Doppelklick: Fundstelle bearbeiten': 'Double-click: edit citation',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Double-click: edit person (%s tab)',
        'Bild nicht ladbar': 'image cannot be loaded',
        'Geschwister:': 'Siblings:',
        'Ehe': 'Marriage',
        'Paten, Zeugen, Pfarrer': 'Godparents, witnesses, priest',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '“Godparent → Baptism” = the active '
                                                                     "person was godparent at this person's "
                                                                     'event',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Godparents, witnesses, priest, associations',
        'Tasten + − 0, Esc schließt': 'Keys + − 0, Esc closes',
        'Verbindungen|Geschwister': 'Siblings',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Double-click: edit person (Associations '
                                                                 'tab)',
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
        'Ordner': 'Folder',
        'Netzdiagramm öffnen': 'Open network diagram',
        'Netzdiagramm von %s öffnen': 'Open network diagram of %s',
        '%d weitere nicht gezeigt': '%d more not shown',
        'Moderne Beziehungen': 'Modern Relationships'},
 'fr': {'Zur Mitte (aktive Person)': 'Placer au centre (personne active)',
        'Zur Mitte': 'Placer au centre',
        'Großansicht schließen und wieder in Gramps zeigen': 'Quitter le plein écran et réafficher dans '
                                                             'Gramps',
        'Beim Öffnen groß zeigen': "Afficher en plein écran à l'ouverture",
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Afficher le '
                                                                                            'réseau et '
                                                                                            'Sphere sur tout '
                                                                                            "l'écran dès "
                                                                                            "l'ouverture de "
                                                                                            'la vue',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Afficher sur tout '
                                                                                      "l'écran (Échap ferme, "
                                                                                      '+ et − changent la '
                                                                                      'taille)',
        'Schrift- und Kästchengröße': 'Taille du texte et des cases',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Nombre de niveaux de '
                                                                                   'liens affichés (3 '
                                                                                   'devant, le reste '
                                                                                   'derrière)',
        'Zur vorherigen Hauptperson der Kugel': 'Revenir à la personne principale précédente de la sphère',
        'Kugel wieder auf die Person ausrichten': 'Ramener la sphère sur la personne',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Affichage '
                                                                                                                                                      'simple '
                                                                                                                                                      'pour '
                                                                                                                                                      'les '
                                                                                                                                                      'PC '
                                                                                                                                                      'moins '
                                                                                                                                                      'puissants '
                                                                                                                                                      ': '
                                                                                                                                                      'sans '
                                                                                                                                                      'grille, '
                                                                                                                                                      'flou '
                                                                                                                                                      'ni '
                                                                                                                                                      'photos. '
                                                                                                                                                      'En '
                                                                                                                                                      'tournant, '
                                                                                                                                                      'la '
                                                                                                                                                      'sphère '
                                                                                                                                                      'y '
                                                                                                                                                      'passe '
                                                                                                                                                      'automatiquement '
                                                                                                                                                      'si '
                                                                                                                                                      'nécessaire.',
        '%s von %s': '%s de %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Ajuster automatiquement le réseau à la zone '
                                                               'visible',
        'Größe zurücksetzen auf 100 %': 'Rétablir la taille à 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Choisir les liens affichés par le réseau et '
                                                              'Sphere',
        'Verbindungen': 'Liens',
        'Ehefrau': 'Épouse',
        'Doppelklick: Ereignis bearbeiten': "Double-clic : modifier l'événement",
        'Doppelklick: Familie bearbeiten': 'Double-clic : modifier la famille',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Clic : placer au centre · Double-clic : '
                                                             'modifier la personne',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Passer à la vue des '
                                                                                 'relations et y afficher le '
                                                                                 'réseau de cette personne',
        'Einpassen': 'Ajuster',
        'Mit Standardprogramm öffnen': "Ouvrir avec l'application par défaut",
        'Schließen (Esc)': 'Fermer (Échap)',
        'Wieder hier zeigen': 'Réafficher ici',
        'Großeltern': 'Grands-parents',
        'Karten': 'Cartes',
        'Ansicht 1: Familie als Karten': 'Vue 1 : la famille en cartes',
        'Netz': 'Réseau',
        'Ansicht 2: Beziehungsnetz um die Person': 'Vue 2 : réseau de relations autour de la personne',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Vue 3 : sphère des relations – '
                                                                        'faire tourner en maintenant le '
                                                                        'bouton de la souris',
        'Klein': 'Petit',
        'Mittel': 'Moyen',
        'Groß': 'Grand',
        'Stufen': 'Niveaux',
        'Ausrichten': 'Réaligner',
        'Einfach': 'Simple',
        'Onkel': 'Oncle',
        'Tante': 'Tante',
        'Neffe': 'Neveu',
        'Nichte': 'Nièce',
        'Schwiegervater': 'Beau-père',
        'Schwiegermutter': 'Belle-mère',
        'Schwiegersohn': 'Gendre',
        'Schwiegertochter': 'Belle-fille',
        'Schwager': 'Beau-frère',
        'Schwägerin': 'Belle-sœur',
        'Cousin': 'Cousin',
        'Cousine': 'Cousine',
        'aktive Person': 'personne active',
        'Vorfahren': 'Ancêtres',
        'Nachkommen': 'Descendants',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Nombre de générations affichées dans le '
                                                               'réseau (10 au maximum)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Afficher ou masquer frères et sœurs',
        'Paten': 'Parrains',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Afficher ou masquer parrains et '
                                                                           'marraines (dans les deux sens)',
        'Zeugen': 'Témoins',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Afficher ou masquer les témoins de mariage '
                                                               'et autres témoins',
        'Weitere': 'Autres',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Afficher ou masquer '
                                                                                    'prêtre, sage-femme, '
                                                                                    'autres rôles et '
                                                                                    'associations',
        'Vater': 'Père',
        'Mutter': 'Mère',
        'Großvater': 'Grand-père',
        'Großmutter': 'Grand-mère',
        'Urgroßvater': 'Arrière-grand-père',
        'Urgroßmutter': 'Arrière-grand-mère',
        'Ururgroßvater': 'Arrière-arrière-grand-père',
        'Ururgroßmutter': 'Arrière-arrière-grand-mère',
        'Vorfahr': 'Ancêtre',
        'Vorfahrin': 'Ancêtre',
        'Enkel': 'Petit-fils',
        'Enkelin': 'Petite-fille',
        'Urenkel': 'Arrière-petit-fils',
        'Urenkelin': 'Arrière-petite-fille',
        'Ururenkel': 'Arrière-arrière-petit-fils',
        'Ururenkelin': 'Arrière-arrière-petite-fille',
        'Nachkomme': 'Descendant',
        'verknüpft': 'associé',
        'Schwester': 'Sœur',
        'Tochter': 'Fille',
        'Ehemann': 'Époux',
        'Partner': 'Conjoint',
        'Lebensereignisse': 'Événements de la vie',
        'Beteiligte an eigenen Ereignissen': 'Participants à ses propres événements',
        'Weitere Namen': 'Autres noms',
        'Attribute': 'Attributs',
        'Verknüpfungen': 'Associations',
        'Verknüpft von anderen': "Associé par d'autres",
        'Notizen': 'Notes',
        'Galerie': 'Galerie',
        'Quellenangaben': 'Citations de source',
        'Kirchenbuchseite anzeigen': 'Afficher la page du registre paroissial',
        'Klick: alle Einträge zeigen': 'Clic : afficher toutes les entrées',
        'unbekannt': 'inconnu',
        'Person bearbeiten …': 'Modifier la personne …',
        'Patenverbindungen dieser Person …': 'Liens par les parrains de cette personne …',
        'Diese Person war nirgends Pate oder Zeuge': "Cette personne n'a jamais été parrain ou témoin",
        'Patenverbindungen': 'Liens par les parrains',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': "L'outil "
                                                                                                                                    '« '
                                                                                                                                    'Liens '
                                                                                                                                    'par '
                                                                                                                                    'les '
                                                                                                                                    'parrains '
                                                                                                                                    '» '
                                                                                                                                    "n'est "
                                                                                                                                    'pas '
                                                                                                                                    'installé. '
                                                                                                                                    'Il '
                                                                                                                                    'fait '
                                                                                                                                    'partie '
                                                                                                                                    'de '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(dossier '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Afficher dans Gramps',
        'kein Bild: mit Standardprogramm öffnen': "pas une image : ouvrir avec l'application par défaut",
        'Großansicht': 'Plein écran',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': "L'image est ouverte en "
                                                                                'plein écran.',
        'Keine aktive Person ausgewählt.': 'Aucune personne active sélectionnée.',
        'Eltern': 'Parents',
        '+ Eltern hinzufügen': '+ Ajouter les parents',
        'Familie': 'Famille',
        '+ Partner hinzufügen': '+ Ajouter un conjoint',
        '+ Kind': '+ Enfant',
        '%d weitere Geschwister': '%d autres frères et sœurs',
        '%d weitere Vorfahren': '%d autres ancêtres',
        '%d weitere Nachkommen': '%d autres descendants',
        '%d weitere Verbindungen': '%d autres liens',
        'Zurück': 'Retour',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Molette : changer la taille · '
                                                                        'glisser avec le bouton : déplacer',
        'Bruder': 'Frère',
        'Geschwister': 'Frère ou sœur',
        'Sohn': 'Fils',
        'Kind': 'Enfant',
        'Beteiligt bei anderen': "Participation aux événements d'autres",
        'Quellen': 'Sources',
        'Notizen %d': 'Notes %d',
        'Medien %d': 'Médias %d',
        'Fundstellen %d': 'Citations %d',
        'und %d weitere – anklicken für alle': 'et %d autres – cliquer pour tout afficher',
        'Quelle': 'Source',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Clic : placer au centre · Double-clic : modifier',
        'Netzdiagramm': 'Diagramme en réseau',
        'Kirchenbuchseite': 'Page du registre paroissial',
        'Weitere Eltern': 'Autres parents',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Glisser '
                                                                                                                                              ': '
                                                                                                                                              'tourner '
                                                                                                                                              'la '
                                                                                                                                              'sphère '
                                                                                                                                              '· '
                                                                                                                                              'Relâcher '
                                                                                                                                              ': '
                                                                                                                                              'la '
                                                                                                                                              'personne '
                                                                                                                                              'devant '
                                                                                                                                              "s'enclenche "
                                                                                                                                              '· '
                                                                                                                                              'Clic '
                                                                                                                                              ': '
                                                                                                                                              'personne '
                                                                                                                                              'au '
                                                                                                                                              'premier '
                                                                                                                                              'plan '
                                                                                                                                              '· '
                                                                                                                                              'Double-clic '
                                                                                                                                              ': '
                                                                                                                                              'modifier '
                                                                                                                                              '· '
                                                                                                                                              'Molette '
                                                                                                                                              ': '
                                                                                                                                              'taille',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Double-clic : modifier la personne (onglet Noms)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Double-clic : modifier la personne (onglet '
                                                             'Attributs)',
        'Doppelklick: Fundstelle bearbeiten': 'Double-clic : modifier la citation',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Double-clic : modifier la personne (onglet %s)',
        'Bild nicht ladbar': 'image illisible',
        'Geschwister:': 'Frères et sœurs :',
        'Ehe': 'Mariage',
        'Paten, Zeugen, Pfarrer': 'Parrains, témoins, prêtre',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '« Parrain → Baptême » = la personne '
                                                                     'active était parrain lors de cet '
                                                                     'événement',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Parrains, témoins, prêtre, liens',
        'Tasten + − 0, Esc schließt': 'Touches + − 0, Échap ferme',
        'Verbindungen|Geschwister': 'Frères et sœurs',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Double-clic : modifier la personne (onglet '
                                                                 'Associations)',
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
        'Ordner': 'Dossier',
        'Netzdiagramm öffnen': 'Ouvrir le diagramme en réseau',
        'Netzdiagramm von %s öffnen': 'Ouvrir le diagramme en réseau de %s',
        '%d weitere nicht gezeigt': '%d autres non affichés',
        'Moderne Beziehungen': 'Relations modernes'},
 'nl': {'Zur Mitte (aktive Person)': 'Naar het midden (actieve persoon)',
        'Zur Mitte': 'Naar het midden',
        'Großansicht schließen und wieder in Gramps zeigen': 'Volledig scherm sluiten en weer in Gramps '
                                                             'tonen',
        'Beim Öffnen groß zeigen': 'Bij openen volledig scherm tonen',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Netwerk en '
                                                                                            'Sphere bij het '
                                                                                            'openen van de '
                                                                                            'weergave meteen '
                                                                                            'over het hele '
                                                                                            'scherm tonen',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Over het hele scherm '
                                                                                      'tonen (Esc sluit, + '
                                                                                      'en − wijzigen de '
                                                                                      'grootte)',
        'Schrift- und Kästchengröße': 'Grootte van tekst en vakjes',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Hoeveel '
                                                                                   'verbindingsniveaus de '
                                                                                   'bol toont (3 vooraan, de '
                                                                                   'rest erachter)',
        'Zur vorherigen Hauptperson der Kugel': 'Terug naar de vorige hoofdpersoon van de bol',
        'Kugel wieder auf die Person ausrichten': 'Bol weer op de persoon richten',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Eenvoudige '
                                                                                                                                                      'weergave '
                                                                                                                                                      'voor '
                                                                                                                                                      'minder '
                                                                                                                                                      'krachtige '
                                                                                                                                                      "pc's: "
                                                                                                                                                      'zonder '
                                                                                                                                                      'raster, '
                                                                                                                                                      'vervaging '
                                                                                                                                                      'en '
                                                                                                                                                      "foto's. "
                                                                                                                                                      'Bij '
                                                                                                                                                      'het '
                                                                                                                                                      'draaien '
                                                                                                                                                      'schakelt '
                                                                                                                                                      'de '
                                                                                                                                                      'bol '
                                                                                                                                                      'er '
                                                                                                                                                      'zo '
                                                                                                                                                      'nodig '
                                                                                                                                                      'vanzelf '
                                                                                                                                                      'naar '
                                                                                                                                                      'over.',
        '%s von %s': '%s van %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Netwerk automatisch aan het zichtbare gebied '
                                                               'aanpassen',
        'Größe zurücksetzen auf 100 %': 'Grootte terugzetten op 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Kiezen welke verbindingen netwerk en Sphere '
                                                              'tonen',
        'Verbindungen': 'Verbindingen',
        'Ehefrau': 'Echtgenote',
        'Doppelklick: Ereignis bearbeiten': 'Dubbelklik: gebeurtenis bewerken',
        'Doppelklick: Familie bearbeiten': 'Dubbelklik: gezin bewerken',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Klik: naar het midden · Dubbelklik: persoon '
                                                             'bewerken',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Naar de relatieweergave '
                                                                                 'gaan en daar het netwerk '
                                                                                 'van deze persoon tonen',
        'Einpassen': 'Passend maken',
        'Mit Standardprogramm öffnen': 'Openen met standaardprogramma',
        'Schließen (Esc)': 'Sluiten (Esc)',
        'Wieder hier zeigen': 'Weer hier tonen',
        'Großeltern': 'Grootouders',
        'Karten': 'Kaarten',
        'Ansicht 1: Familie als Karten': 'Weergave 1: gezin als kaarten',
        'Netz': 'Netwerk',
        'Ansicht 2: Beziehungsnetz um die Person': 'Weergave 2: relatienetwerk rond de persoon',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Weergave 3: relatiebol – draaien '
                                                                        'met ingedrukte muisknop',
        'Klein': 'Klein',
        'Mittel': 'Middel',
        'Groß': 'Groot',
        'Stufen': 'Niveaus',
        'Ausrichten': 'Uitlijnen',
        'Einfach': 'Eenvoudig',
        'Onkel': 'Oom',
        'Tante': 'Tante',
        'Neffe': 'Neef',
        'Nichte': 'Nicht',
        'Schwiegervater': 'Schoonvader',
        'Schwiegermutter': 'Schoonmoeder',
        'Schwiegersohn': 'Schoonzoon',
        'Schwiegertochter': 'Schoondochter',
        'Schwager': 'Zwager',
        'Schwägerin': 'Schoonzus',
        'Cousin': 'Neef',
        'Cousine': 'Nicht',
        'aktive Person': 'actieve persoon',
        'Vorfahren': 'Voorouders',
        'Nachkommen': 'Nakomelingen',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Aantal generaties dat het netwerk toont '
                                                               '(hoogstens 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Broers en zussen tonen of verbergen',
        'Paten': 'Peetouders',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Peetouders tonen of verbergen '
                                                                           '(in beide richtingen)',
        'Zeugen': 'Getuigen',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Huwelijksgetuigen en andere getuigen tonen '
                                                               'of verbergen',
        'Weitere': 'Overige',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Pastoor, vroedvrouw, '
                                                                                    'andere rollen en '
                                                                                    'koppelingen tonen of '
                                                                                    'verbergen',
        'Vater': 'Vader',
        'Mutter': 'Moeder',
        'Großvater': 'Grootvader',
        'Großmutter': 'Grootmoeder',
        'Urgroßvater': 'Overgrootvader',
        'Urgroßmutter': 'Overgrootmoeder',
        'Ururgroßvater': 'Betovergrootvader',
        'Ururgroßmutter': 'Betovergrootmoeder',
        'Vorfahr': 'Voorouder',
        'Vorfahrin': 'Voorouder',
        'Enkel': 'Kleinzoon',
        'Enkelin': 'Kleindochter',
        'Urenkel': 'Achterkleinzoon',
        'Urenkelin': 'Achterkleindochter',
        'Ururenkel': 'Achterachterkleinzoon',
        'Ururenkelin': 'Achterachterkleindochter',
        'Nachkomme': 'Nakomeling',
        'verknüpft': 'gekoppeld',
        'Schwester': 'Zus',
        'Tochter': 'Dochter',
        'Ehemann': 'Echtgenoot',
        'Partner': 'Partner',
        'Lebensereignisse': 'Levensgebeurtenissen',
        'Beteiligte an eigenen Ereignissen': 'Betrokkenen bij eigen gebeurtenissen',
        'Weitere Namen': 'Andere namen',
        'Attribute': 'Kenmerken',
        'Verknüpfungen': 'Relaties',
        'Verknüpft von anderen': 'Gekoppeld door anderen',
        'Notizen': 'Notities',
        'Galerie': 'Galerij',
        'Quellenangaben': 'Bronvermeldingen',
        'Kirchenbuchseite anzeigen': 'Pagina uit het kerkboek tonen',
        'Klick: alle Einträge zeigen': 'Klik: alle items tonen',
        'unbekannt': 'onbekend',
        'Person bearbeiten …': 'Persoon bewerken …',
        'Patenverbindungen dieser Person …': 'Peetoudersverbanden van deze persoon …',
        'Diese Person war nirgends Pate oder Zeuge': 'Deze persoon was nergens peetouder of getuige',
        'Patenverbindungen': 'Peetoudersverbanden',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'Het '
                                                                                                                                    'hulpmiddel '
                                                                                                                                    '„Peetoudersverbanden” '
                                                                                                                                    'is '
                                                                                                                                    'niet '
                                                                                                                                    'geïnstalleerd. '
                                                                                                                                    'Het '
                                                                                                                                    'hoort '
                                                                                                                                    'bij '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(map '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'In Gramps tonen',
        'kein Bild: mit Standardprogramm öffnen': 'geen afbeelding: openen met standaardprogramma',
        'Großansicht': 'Volledig scherm',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'De afbeelding is geopend op '
                                                                                'volledig scherm.',
        'Keine aktive Person ausgewählt.': 'Geen actieve persoon geselecteerd.',
        'Eltern': 'Ouders',
        '+ Eltern hinzufügen': '+ Ouders toevoegen',
        'Familie': 'Gezin',
        '+ Partner hinzufügen': '+ Partner toevoegen',
        '+ Kind': '+ Kind',
        '%d weitere Geschwister': 'nog %d broers en zussen',
        '%d weitere Vorfahren': 'nog %d voorouders',
        '%d weitere Nachkommen': 'nog %d nakomelingen',
        '%d weitere Verbindungen': 'nog %d verbindingen',
        'Zurück': 'Terug',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Muiswiel: grootte wijzigen · slepen '
                                                                        'met muisknop: verschuiven',
        'Bruder': 'Broer',
        'Geschwister': 'Broer of zus',
        'Sohn': 'Zoon',
        'Kind': 'Kind',
        'Beteiligt bei anderen': 'Betrokken bij gebeurtenissen van anderen',
        'Quellen': 'Bronnen',
        'Notizen %d': 'Notities %d',
        'Medien %d': 'Media %d',
        'Fundstellen %d': 'Citaten %d',
        'und %d weitere – anklicken für alle': 'en nog %d – klik om alles te tonen',
        'Quelle': 'Bron',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Klik: naar het midden · Dubbelklik: bewerken',
        'Netzdiagramm': 'Netwerkdiagram',
        'Kirchenbuchseite': 'Kerkboekpagina',
        'Weitere Eltern': 'Andere ouders',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Slepen: '
                                                                                                                                              'bol '
                                                                                                                                              'draaien '
                                                                                                                                              '· '
                                                                                                                                              'Loslaten: '
                                                                                                                                              'voorste '
                                                                                                                                              'persoon '
                                                                                                                                              'klikt '
                                                                                                                                              'vast '
                                                                                                                                              '· '
                                                                                                                                              'Klik: '
                                                                                                                                              'persoon '
                                                                                                                                              'naar '
                                                                                                                                              'voren '
                                                                                                                                              '· '
                                                                                                                                              'Dubbelklik: '
                                                                                                                                              'bewerken '
                                                                                                                                              '· '
                                                                                                                                              'Muiswiel: '
                                                                                                                                              'grootte',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Dubbelklik: persoon bewerken (tabblad Namen)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Dubbelklik: persoon bewerken (tabblad '
                                                             'Kenmerken)',
        'Doppelklick: Fundstelle bearbeiten': 'Dubbelklik: citaat bewerken',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Dubbelklik: persoon bewerken (tabblad %s)',
        'Bild nicht ladbar': 'afbeelding niet te laden',
        'Geschwister:': 'Broers en zussen:',
        'Ehe': 'Huwelijk',
        'Paten, Zeugen, Pfarrer': 'Peetouders, getuigen, pastoor',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '„Peter → Doop” = de actieve persoon '
                                                                     'was peter bij deze persoon',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Peetouders, getuigen, pastoor, koppelingen',
        'Tasten + − 0, Esc schließt': 'Toetsen + − 0, Esc sluit',
        'Verbindungen|Geschwister': 'Broers en zussen',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Dubbelklik: persoon bewerken (tabblad '
                                                                 'Relaties)',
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
        'Ordner': 'Map',
        'Netzdiagramm öffnen': 'Netwerkdiagram openen',
        'Netzdiagramm von %s öffnen': 'Netwerkdiagram van %s openen',
        '%d weitere nicht gezeigt': '%d andere niet getoond',
        'Moderne Beziehungen': 'Moderne relaties'},
 'pl': {'Zur Mitte (aktive Person)': 'Na środek (aktywna osoba)',
        'Zur Mitte': 'Na środek',
        'Großansicht schließen und wieder in Gramps zeigen': 'Zamknij pełny ekran i pokaż ponownie w Gramps',
        'Beim Öffnen groß zeigen': 'Pokazuj na pełnym ekranie przy otwarciu',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Po otwarciu '
                                                                                            'widoku od razu '
                                                                                            'pokazuj sieć i '
                                                                                            'Sphere na całym '
                                                                                            'ekranie',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Pokaż na całym '
                                                                                      'ekranie (Esc zamyka, '
                                                                                      '+ i − zmieniają '
                                                                                      'rozmiar)',
        'Schrift- und Kästchengröße': 'Rozmiar czcionki i pól',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Ile poziomów powiązań '
                                                                                   'pokazuje kula (3 z '
                                                                                   'przodu, reszta z tyłu)',
        'Zur vorherigen Hauptperson der Kugel': 'Wróć do poprzedniej osoby głównej kuli',
        'Kugel wieder auf die Person ausrichten': 'Obróć kulę z powrotem do osoby',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Prosty '
                                                                                                                                                      'widok '
                                                                                                                                                      'dla '
                                                                                                                                                      'słabszych '
                                                                                                                                                      'komputerów: '
                                                                                                                                                      'bez '
                                                                                                                                                      'siatki, '
                                                                                                                                                      'rozmycia '
                                                                                                                                                      'i '
                                                                                                                                                      'zdjęć. '
                                                                                                                                                      'Podczas '
                                                                                                                                                      'obracania '
                                                                                                                                                      'kula '
                                                                                                                                                      'w '
                                                                                                                                                      'razie '
                                                                                                                                                      'potrzeby '
                                                                                                                                                      'przełącza '
                                                                                                                                                      'się '
                                                                                                                                                      'sama.',
        '%s von %s': '%s – %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Automatycznie dopasuj sieć do widocznego '
                                                               'obszaru',
        'Größe zurücksetzen auf 100 %': 'Przywróć rozmiar 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Wybierz, które powiązania pokazują sieć i '
                                                              'Sphere',
        'Verbindungen': 'Powiązania',
        'Ehefrau': 'Żona',
        'Doppelklick: Ereignis bearbeiten': 'Dwuklik: edytuj wydarzenie',
        'Doppelklick: Familie bearbeiten': 'Dwuklik: edytuj rodzinę',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Klik: na środek · Dwuklik: edytuj osobę',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Przejdź do widoku relacji '
                                                                                 'i pokaż tam sieć tej osoby',
        'Einpassen': 'Dopasuj',
        'Mit Standardprogramm öffnen': 'Otwórz w domyślnym programie',
        'Schließen (Esc)': 'Zamknij (Esc)',
        'Wieder hier zeigen': 'Pokaż tutaj ponownie',
        'Großeltern': 'Dziadkowie',
        'Karten': 'Karty',
        'Ansicht 1: Familie als Karten': 'Widok 1: rodzina jako karty',
        'Netz': 'Sieć',
        'Ansicht 2: Beziehungsnetz um die Person': 'Widok 2: sieć powiązań wokół osoby',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Widok 3: kula powiązań – obracaj z '
                                                                        'wciśniętym przyciskiem myszy',
        'Klein': 'Mały',
        'Mittel': 'Średni',
        'Groß': 'Duży',
        'Stufen': 'Poziomy',
        'Ausrichten': 'Wyrównaj',
        'Einfach': 'Prosty',
        'Onkel': 'Wujek',
        'Tante': 'Ciocia',
        'Neffe': 'Bratanek/siostrzeniec',
        'Nichte': 'Bratanica/siostrzenica',
        'Schwiegervater': 'Teść',
        'Schwiegermutter': 'Teściowa',
        'Schwiegersohn': 'Zięć',
        'Schwiegertochter': 'Synowa',
        'Schwager': 'Szwagier',
        'Schwägerin': 'Szwagierka',
        'Cousin': 'Kuzyn',
        'Cousine': 'Kuzynka',
        'aktive Person': 'aktywna osoba',
        'Vorfahren': 'Przodkowie',
        'Nachkommen': 'Potomkowie',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Liczba pokoleń pokazywanych w sieci '
                                                               '(najwyżej 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Pokaż lub ukryj braci i siostry',
        'Paten': 'Chrzestni',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Pokaż lub ukryj chrzestnych (w '
                                                                           'obie strony)',
        'Zeugen': 'Świadkowie',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Pokaż lub ukryj świadków ślubu i innych '
                                                               'świadków',
        'Weitere': 'Inne',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Pokaż lub ukryj '
                                                                                    'księdza, akuszerkę, '
                                                                                    'inne role i powiązania',
        'Vater': 'Ojciec',
        'Mutter': 'Matka',
        'Großvater': 'Dziadek',
        'Großmutter': 'Babcia',
        'Urgroßvater': 'Pradziadek',
        'Urgroßmutter': 'Prababcia',
        'Ururgroßvater': 'Prapradziadek',
        'Ururgroßmutter': 'Praprababcia',
        'Vorfahr': 'Przodek',
        'Vorfahrin': 'Przodkini',
        'Enkel': 'Wnuk',
        'Enkelin': 'Wnuczka',
        'Urenkel': 'Prawnuk',
        'Urenkelin': 'Prawnuczka',
        'Ururenkel': 'Praprawnuk',
        'Ururenkelin': 'Praprawnuczka',
        'Nachkomme': 'Potomek',
        'verknüpft': 'powiązany',
        'Schwester': 'Siostra',
        'Tochter': 'Córka',
        'Ehemann': 'Mąż',
        'Partner': 'Partner',
        'Lebensereignisse': 'Wydarzenia z życia',
        'Beteiligte an eigenen Ereignissen': 'Uczestnicy własnych wydarzeń',
        'Weitere Namen': 'Inne nazwiska',
        'Attribute': 'Atrybuty',
        'Verknüpfungen': 'Powiązania',
        'Verknüpft von anderen': 'Powiązany przez innych',
        'Notizen': 'Notatki',
        'Galerie': 'Galeria',
        'Quellenangaben': 'Cytaty źródłowe',
        'Kirchenbuchseite anzeigen': 'Pokaż stronę księgi parafialnej',
        'Klick: alle Einträge zeigen': 'Klik: pokaż wszystkie wpisy',
        'unbekannt': 'nieznany',
        'Person bearbeiten …': 'Edytuj osobę …',
        'Patenverbindungen dieser Person …': 'Powiązania przez chrzestnych tej osoby …',
        'Diese Person war nirgends Pate oder Zeuge': 'Ta osoba nigdy nie była chrzestnym ani świadkiem',
        'Patenverbindungen': 'Powiązania przez chrzestnych',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'Narzędzie '
                                                                                                                                    '„Powiązania '
                                                                                                                                    'przez '
                                                                                                                                    'chrzestnych” '
                                                                                                                                    'nie '
                                                                                                                                    'jest '
                                                                                                                                    'zainstalowane. '
                                                                                                                                    'Należy '
                                                                                                                                    'do '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(folder '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Pokaż w Gramps',
        'kein Bild: mit Standardprogramm öffnen': 'to nie obraz: otwórz w domyślnym programie',
        'Großansicht': 'Pełny ekran',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'Obraz jest otwarty na '
                                                                                'pełnym ekranie.',
        'Keine aktive Person ausgewählt.': 'Nie wybrano aktywnej osoby.',
        'Eltern': 'Rodzice',
        '+ Eltern hinzufügen': '+ Dodaj rodziców',
        'Familie': 'Rodzina',
        '+ Partner hinzufügen': '+ Dodaj partnera',
        '+ Kind': '+ Dziecko',
        '%d weitere Geschwister': 'rodzeństwo: jeszcze %d',
        '%d weitere Vorfahren': 'przodkowie: jeszcze %d',
        '%d weitere Nachkommen': 'potomkowie: jeszcze %d',
        '%d weitere Verbindungen': 'powiązania: jeszcze %d',
        'Zurück': 'Wstecz',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Kółko myszy: zmiana rozmiaru · '
                                                                        'przeciąganie z wciśniętym '
                                                                        'przyciskiem: przesuwanie',
        'Bruder': 'Brat',
        'Geschwister': 'Rodzeństwo',
        'Sohn': 'Syn',
        'Kind': 'Dziecko',
        'Beteiligt bei anderen': 'Udział w wydarzeniach innych osób',
        'Quellen': 'Źródła',
        'Notizen %d': 'Notatki %d',
        'Medien %d': 'Media %d',
        'Fundstellen %d': 'Cytaty %d',
        'und %d weitere – anklicken für alle': 'i jeszcze %d – kliknij, aby pokazać wszystkie',
        'Quelle': 'Źródło',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Klik: na środek · Dwuklik: edytuj',
        'Netzdiagramm': 'Diagram sieci',
        'Kirchenbuchseite': 'Strona księgi parafialnej',
        'Weitere Eltern': 'Inni rodzice',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Przeciągnij: '
                                                                                                                                              'obróć '
                                                                                                                                              'kulę '
                                                                                                                                              '· '
                                                                                                                                              'Puść: '
                                                                                                                                              'osoba '
                                                                                                                                              'z '
                                                                                                                                              'przodu '
                                                                                                                                              'się '
                                                                                                                                              'zatrzaskuje '
                                                                                                                                              '· '
                                                                                                                                              'Klik: '
                                                                                                                                              'osoba '
                                                                                                                                              'do '
                                                                                                                                              'przodu '
                                                                                                                                              '· '
                                                                                                                                              'Dwuklik: '
                                                                                                                                              'edytuj '
                                                                                                                                              '· '
                                                                                                                                              'Kółko: '
                                                                                                                                              'rozmiar',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Dwuklik: edytuj osobę (karta Nazwiska)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Dwuklik: edytuj osobę (karta Atrybuty)',
        'Doppelklick: Fundstelle bearbeiten': 'Dwuklik: edytuj cytat',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Dwuklik: edytuj osobę (karta %s)',
        'Bild nicht ladbar': 'nie można wczytać obrazu',
        'Geschwister:': 'Rodzeństwo:',
        'Ehe': 'Małżeństwo',
        'Paten, Zeugen, Pfarrer': 'Chrzestni, świadkowie, proboszcz',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '„Chrzestny → Chrzest” = aktywna osoba '
                                                                     'była chrzestnym tej osoby',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Chrzestni, świadkowie, ksiądz, powiązania',
        'Tasten + − 0, Esc schließt': 'Klawisze + − 0, Esc zamyka',
        'Verbindungen|Geschwister': 'Rodzeństwo',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Dwuklik: edytuj osobę (karta Powiązania)',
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
        'Ordner': 'Folder',
        'Netzdiagramm öffnen': 'Otwórz diagram sieci',
        'Netzdiagramm von %s öffnen': 'Otwórz diagram sieci: %s',
        '%d weitere nicht gezeigt': '%d kolejnych nie pokazano',
        'Moderne Beziehungen': 'Nowoczesne relacje'},
 'cs': {'Zur Mitte (aktive Person)': 'Do středu (aktivní osoba)',
        'Zur Mitte': 'Do středu',
        'Großansicht schließen und wieder in Gramps zeigen': 'Zavřít celou obrazovku a znovu zobrazit v '
                                                             'Gramps',
        'Beim Öffnen groß zeigen': 'Při otevření zobrazit přes celou obrazovku',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Při otevření '
                                                                                            'pohledu hned '
                                                                                            'zobrazit síť a '
                                                                                            'Sphere přes '
                                                                                            'celou obrazovku',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Zobrazit přes celou '
                                                                                      'obrazovku (Esc zavře, '
                                                                                      '+ a − mění velikost)',
        'Schrift- und Kästchengröße': 'Velikost písma a polí',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Kolik úrovní vztahů '
                                                                                   'koule ukazuje (3 vpředu, '
                                                                                   'zbytek vzadu)',
        'Zur vorherigen Hauptperson der Kugel': 'Zpět na předchozí hlavní osobu koule',
        'Kugel wieder auf die Person ausrichten': 'Natočit kouli zpět na osobu',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Jednoduché '
                                                                                                                                                      'zobrazení '
                                                                                                                                                      'pro '
                                                                                                                                                      'slabší '
                                                                                                                                                      'počítače: '
                                                                                                                                                      'bez '
                                                                                                                                                      'mřížky, '
                                                                                                                                                      'rozmazání '
                                                                                                                                                      'a '
                                                                                                                                                      'fotografií. '
                                                                                                                                                      'Při '
                                                                                                                                                      'otáčení '
                                                                                                                                                      'se '
                                                                                                                                                      'koule '
                                                                                                                                                      'v '
                                                                                                                                                      'případě '
                                                                                                                                                      'potřeby '
                                                                                                                                                      'přepne '
                                                                                                                                                      'sama.',
        '%s von %s': '%s – %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Automaticky přizpůsobit síť viditelné '
                                                               'oblasti',
        'Größe zurücksetzen auf 100 %': 'Obnovit velikost na 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Vyberte, které vazby síť a Sphere zobrazí',
        'Verbindungen': 'Vazby',
        'Ehefrau': 'Manželka',
        'Doppelklick: Ereignis bearbeiten': 'Dvojklik: upravit událost',
        'Doppelklick: Familie bearbeiten': 'Dvojklik: upravit rodinu',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Klik: do středu · Dvojklik: upravit osobu',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Přejít do zobrazení vztahů '
                                                                                 'a ukázat tam síť této '
                                                                                 'osoby',
        'Einpassen': 'Přizpůsobit',
        'Mit Standardprogramm öffnen': 'Otevřít ve výchozím programu',
        'Schließen (Esc)': 'Zavřít (Esc)',
        'Wieder hier zeigen': 'Znovu zobrazit zde',
        'Großeltern': 'Prarodiče',
        'Karten': 'Karty',
        'Ansicht 1: Familie als Karten': 'Pohled 1: rodina jako karty',
        'Netz': 'Síť',
        'Ansicht 2: Beziehungsnetz um die Person': 'Pohled 2: síť vztahů kolem osoby',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Pohled 3: koule vztahů – otáčejte '
                                                                        'se stisknutým tlačítkem myši',
        'Klein': 'Malá',
        'Mittel': 'Střední',
        'Groß': 'Velká',
        'Stufen': 'Úrovně',
        'Ausrichten': 'Zarovnat',
        'Einfach': 'Jednoduchý',
        'Onkel': 'Strýc',
        'Tante': 'Teta',
        'Neffe': 'Synovec',
        'Nichte': 'Neteř',
        'Schwiegervater': 'Tchán',
        'Schwiegermutter': 'Tchyně',
        'Schwiegersohn': 'Zeť',
        'Schwiegertochter': 'Snacha',
        'Schwager': 'Švagr',
        'Schwägerin': 'Švagrová',
        'Cousin': 'Bratranec',
        'Cousine': 'Sestřenice',
        'aktive Person': 'aktivní osoba',
        'Vorfahren': 'Předkové',
        'Nachkommen': 'Potomci',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Počet generací zobrazených v síti (nejvýše '
                                                               '10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Zobrazit nebo skrýt bratry a sestry',
        'Paten': 'Kmotři',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Zobrazit nebo skrýt kmotry '
                                                                           '(oběma směry)',
        'Zeugen': 'Svědci',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Zobrazit nebo skrýt svědky na svatbě a další '
                                                               'svědky',
        'Weitere': 'Další',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Zobrazit nebo skrýt '
                                                                                    'faráře, porodní bábu, '
                                                                                    'další role a přidružení',
        'Vater': 'Otec',
        'Mutter': 'Matka',
        'Großvater': 'Dědeček',
        'Großmutter': 'Babička',
        'Urgroßvater': 'Pradědeček',
        'Urgroßmutter': 'Prababička',
        'Ururgroßvater': 'Prapradědeček',
        'Ururgroßmutter': 'Praprababička',
        'Vorfahr': 'Předek',
        'Vorfahrin': 'Předkyně',
        'Enkel': 'Vnuk',
        'Enkelin': 'Vnučka',
        'Urenkel': 'Pravnuk',
        'Urenkelin': 'Pravnučka',
        'Ururenkel': 'Prapravnuk',
        'Ururenkelin': 'Prapravnučka',
        'Nachkomme': 'Potomek',
        'verknüpft': 'propojeno',
        'Schwester': 'Sestra',
        'Tochter': 'Dcera',
        'Ehemann': 'Manžel',
        'Partner': 'Partner',
        'Lebensereignisse': 'Životní události',
        'Beteiligte an eigenen Ereignissen': 'Účastníci vlastních událostí',
        'Weitere Namen': 'Další jména',
        'Attribute': 'Atributy',
        'Verknüpfungen': 'Asociace',
        'Verknüpft von anderen': 'Propojeno od jiných',
        'Notizen': 'Poznámky',
        'Galerie': 'Galerie',
        'Quellenangaben': 'Citace pramenů',
        'Kirchenbuchseite anzeigen': 'Zobrazit stránku matriky',
        'Klick: alle Einträge zeigen': 'Klik: zobrazit všechny položky',
        'unbekannt': 'neznámý',
        'Person bearbeiten …': 'Upravit osobu …',
        'Patenverbindungen dieser Person …': 'Spojení přes kmotry této osoby …',
        'Diese Person war nirgends Pate oder Zeuge': 'Tato osoba nikdy nebyla kmotrem ani svědkem',
        'Patenverbindungen': 'Spojení přes kmotry',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'Nástroj '
                                                                                                                                    '„Spojení '
                                                                                                                                    'přes '
                                                                                                                                    'kmotry“ '
                                                                                                                                    'není '
                                                                                                                                    'nainstalován. '
                                                                                                                                    'Patří '
                                                                                                                                    'do '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(složka '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Zobrazit v Gramps',
        'kein Bild: mit Standardprogramm öffnen': 'není obrázek: otevřít ve výchozím programu',
        'Großansicht': 'Celá obrazovka',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'Obrázek je otevřen přes '
                                                                                'celou obrazovku.',
        'Keine aktive Person ausgewählt.': 'Není vybrána žádná aktivní osoba.',
        'Eltern': 'Rodiče',
        '+ Eltern hinzufügen': '+ Přidat rodiče',
        'Familie': 'Rodina',
        '+ Partner hinzufügen': '+ Přidat partnera',
        '+ Kind': '+ Dítě',
        '%d weitere Geschwister': 'další sourozenci: %d',
        '%d weitere Vorfahren': 'další předkové: %d',
        '%d weitere Nachkommen': 'další potomci: %d',
        '%d weitere Verbindungen': 'další vazby: %d',
        'Zurück': 'Zpět',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Kolečko myši: změna velikosti · '
                                                                        'tažení se stisknutým tlačítkem: '
                                                                        'posun',
        'Bruder': 'Bratr',
        'Geschwister': 'Sourozenec',
        'Sohn': 'Syn',
        'Kind': 'Dítě',
        'Beteiligt bei anderen': 'Účast na událostech jiných',
        'Quellen': 'Prameny',
        'Notizen %d': 'Poznámky %d',
        'Medien %d': 'Média %d',
        'Fundstellen %d': 'Citace %d',
        'und %d weitere – anklicken für alle': 'a dalších %d – kliknutím zobrazit vše',
        'Quelle': 'Pramen',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Klik: do středu · Dvojklik: upravit',
        'Netzdiagramm': 'Síťový diagram',
        'Kirchenbuchseite': 'Stránka matriky',
        'Weitere Eltern': 'Další rodiče',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Tažení: '
                                                                                                                                              'otáčet '
                                                                                                                                              'koulí '
                                                                                                                                              '· '
                                                                                                                                              'Puštění: '
                                                                                                                                              'přední '
                                                                                                                                              'osoba '
                                                                                                                                              'zapadne '
                                                                                                                                              '· '
                                                                                                                                              'Klik: '
                                                                                                                                              'osoba '
                                                                                                                                              'dopředu '
                                                                                                                                              '· '
                                                                                                                                              'Dvojklik: '
                                                                                                                                              'upravit '
                                                                                                                                              '· '
                                                                                                                                              'Kolečko: '
                                                                                                                                              'velikost',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Dvojklik: upravit osobu (karta Jména)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Dvojklik: upravit osobu (karta Atributy)',
        'Doppelklick: Fundstelle bearbeiten': 'Dvojklik: upravit citaci',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Dvojklik: upravit osobu (karta %s)',
        'Bild nicht ladbar': 'obrázek nelze načíst',
        'Geschwister:': 'Sourozenci:',
        'Ehe': 'Manželství',
        'Paten, Zeugen, Pfarrer': 'Kmotři, svědci, farář',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '„Kmotr → Křest” = aktivní osoba byla '
                                                                     'kmotrem této osoby',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Kmotři, svědci, farář, vazby',
        'Tasten + − 0, Esc schließt': 'Klávesy + − 0, Esc zavře',
        'Verbindungen|Geschwister': 'Sourozenci',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Dvojklik: upravit osobu (karta Asociace)',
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
        'Ordner': 'Složka',
        'Netzdiagramm öffnen': 'Otevřít síťový diagram',
        'Netzdiagramm von %s öffnen': 'Otevřít síťový diagram: %s',
        '%d weitere nicht gezeigt': '%d dalších nezobrazeno',
        'Moderne Beziehungen': 'Moderní vztahy'},
 'it': {'Zur Mitte (aktive Person)': 'Al centro (persona attiva)',
        'Zur Mitte': 'Al centro',
        'Großansicht schließen und wieder in Gramps zeigen': 'Chiudi lo schermo intero e mostra di nuovo in '
                                                             'Gramps',
        'Beim Öffnen groß zeigen': "Mostra a schermo intero all'apertura",
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Mostra subito '
                                                                                            'rete e Sphere a '
                                                                                            'tutto schermo '
                                                                                            "all'apertura "
                                                                                            'della vista',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Mostra a tutto '
                                                                                      'schermo (Esc chiude, '
                                                                                      '+ e − cambiano la '
                                                                                      'dimensione)',
        'Schrift- und Kästchengröße': 'Dimensione di caratteri e riquadri',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Quanti livelli di '
                                                                                   'collegamenti mostra la '
                                                                                   'sfera (3 davanti, il '
                                                                                   'resto dietro)',
        'Zur vorherigen Hauptperson der Kugel': 'Torna alla persona principale precedente della sfera',
        'Kugel wieder auf die Person ausrichten': 'Riportare la sfera sulla persona',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Visualizzazione '
                                                                                                                                                      'semplice '
                                                                                                                                                      'per '
                                                                                                                                                      'PC '
                                                                                                                                                      'meno '
                                                                                                                                                      'potenti: '
                                                                                                                                                      'senza '
                                                                                                                                                      'griglia, '
                                                                                                                                                      'sfocatura '
                                                                                                                                                      'e '
                                                                                                                                                      'foto. '
                                                                                                                                                      'Durante '
                                                                                                                                                      'la '
                                                                                                                                                      'rotazione '
                                                                                                                                                      'la '
                                                                                                                                                      'sfera '
                                                                                                                                                      'vi '
                                                                                                                                                      'passa '
                                                                                                                                                      'da '
                                                                                                                                                      'sola '
                                                                                                                                                      'se '
                                                                                                                                                      'serve.',
        '%s von %s': '%s di %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': "Adatta automaticamente la rete all'area "
                                                               'visibile',
        'Größe zurücksetzen auf 100 %': 'Ripristina dimensione al 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Scegli quali collegamenti mostrano rete e '
                                                              'Sphere',
        'Verbindungen': 'Collegamenti',
        'Ehefrau': 'Moglie',
        'Doppelklick: Ereignis bearbeiten': 'Doppio clic: modifica evento',
        'Doppelklick: Familie bearbeiten': 'Doppio clic: modifica famiglia',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Clic: al centro · Doppio clic: modifica '
                                                             'persona',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Passa alla vista delle '
                                                                                 'relazioni e mostra lì la '
                                                                                 'rete di questa persona',
        'Einpassen': 'Adatta',
        'Mit Standardprogramm öffnen': "Apri con l'applicazione predefinita",
        'Schließen (Esc)': 'Chiudi (Esc)',
        'Wieder hier zeigen': 'Mostra di nuovo qui',
        'Großeltern': 'Nonni',
        'Karten': 'Schede',
        'Ansicht 1: Familie als Karten': 'Vista 1: famiglia come schede',
        'Netz': 'Rete',
        'Ansicht 2: Beziehungsnetz um die Person': 'Vista 2: rete di relazioni attorno alla persona',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Vista 3: sfera delle relazioni – '
                                                                        'ruotare tenendo premuto il pulsante '
                                                                        'del mouse',
        'Klein': 'Piccolo',
        'Mittel': 'Medio',
        'Groß': 'Grande',
        'Stufen': 'Livelli',
        'Ausrichten': 'Riallinea',
        'Einfach': 'Semplice',
        'Onkel': 'Zio',
        'Tante': 'Zia',
        'Neffe': 'Nipote',
        'Nichte': 'Nipote',
        'Schwiegervater': 'Suocero',
        'Schwiegermutter': 'Suocera',
        'Schwiegersohn': 'Genero',
        'Schwiegertochter': 'Nuora',
        'Schwager': 'Cognato',
        'Schwägerin': 'Cognata',
        'Cousin': 'Cugino',
        'Cousine': 'Cugina',
        'aktive Person': 'persona attiva',
        'Vorfahren': 'Antenati',
        'Nachkommen': 'Discendenti',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Numero di generazioni mostrate nella rete '
                                                               '(al massimo 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Mostra o nascondi fratelli e sorelle',
        'Paten': 'Padrini',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Mostra o nascondi padrini e '
                                                                           'madrine (in entrambe le '
                                                                           'direzioni)',
        'Zeugen': 'Testimoni',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Mostra o nascondi testimoni di nozze e altri '
                                                               'testimoni',
        'Weitere': 'Altri',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Mostra o nascondi '
                                                                                    'parroco, levatrice, '
                                                                                    'altri ruoli e '
                                                                                    'associazioni',
        'Vater': 'Padre',
        'Mutter': 'Madre',
        'Großvater': 'Nonno',
        'Großmutter': 'Nonna',
        'Urgroßvater': 'Bisnonno',
        'Urgroßmutter': 'Bisnonna',
        'Ururgroßvater': 'Trisnonno',
        'Ururgroßmutter': 'Trisnonna',
        'Vorfahr': 'Antenato',
        'Vorfahrin': 'Antenata',
        'Enkel': 'Nipote',
        'Enkelin': 'Nipote',
        'Urenkel': 'Pronipote',
        'Urenkelin': 'Pronipote',
        'Ururenkel': 'Pro-pronipote',
        'Ururenkelin': 'Pro-pronipote',
        'Nachkomme': 'Discendente',
        'verknüpft': 'associato',
        'Schwester': 'Sorella',
        'Tochter': 'Figlia',
        'Ehemann': 'Marito',
        'Partner': 'Partner',
        'Lebensereignisse': 'Eventi della vita',
        'Beteiligte an eigenen Ereignissen': 'Partecipanti ai propri eventi',
        'Weitere Namen': 'Altri nomi',
        'Attribute': 'Attributi',
        'Verknüpfungen': 'Associazioni',
        'Verknüpft von anderen': 'Collegato da altri',
        'Notizen': 'Note',
        'Galerie': 'Galleria',
        'Quellenangaben': 'Citazioni delle fonti',
        'Kirchenbuchseite anzeigen': 'Mostra pagina del registro parrocchiale',
        'Klick: alle Einträge zeigen': 'Clic: mostra tutte le voci',
        'unbekannt': 'sconosciuto',
        'Person bearbeiten …': 'Modifica persona …',
        'Patenverbindungen dieser Person …': 'Collegamenti tramite padrini di questa persona …',
        'Diese Person war nirgends Pate oder Zeuge': 'Questa persona non è mai stata padrino o testimone',
        'Patenverbindungen': 'Collegamenti tramite padrini',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'Lo '
                                                                                                                                    'strumento '
                                                                                                                                    '«Collegamenti '
                                                                                                                                    'tramite '
                                                                                                                                    'padrini» '
                                                                                                                                    'non '
                                                                                                                                    'è '
                                                                                                                                    'installato. '
                                                                                                                                    'Fa '
                                                                                                                                    'parte '
                                                                                                                                    'di '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(cartella '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Mostra in Gramps',
        'kein Bild: mit Standardprogramm öffnen': "non è un'immagine: apri con l'applicazione predefinita",
        'Großansicht': 'Schermo intero',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': "L'immagine è aperta a "
                                                                                'schermo intero.',
        'Keine aktive Person ausgewählt.': 'Nessuna persona attiva selezionata.',
        'Eltern': 'Genitori',
        '+ Eltern hinzufügen': '+ Aggiungi genitori',
        'Familie': 'Famiglia',
        '+ Partner hinzufügen': '+ Aggiungi partner',
        '+ Kind': '+ Figlio',
        '%d weitere Geschwister': 'altri %d fratelli',
        '%d weitere Vorfahren': 'altri %d antenati',
        '%d weitere Nachkommen': 'altri %d discendenti',
        '%d weitere Verbindungen': 'altri %d collegamenti',
        'Zurück': 'Indietro',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Rotellina: cambia dimensione · '
                                                                        'trascina col mouse: sposta',
        'Bruder': 'Fratello',
        'Geschwister': 'Fratello/sorella',
        'Sohn': 'Figlio',
        'Kind': 'Figlio/a',
        'Beteiligt bei anderen': 'Coinvolto negli eventi di altri',
        'Quellen': 'Fonti',
        'Notizen %d': 'Note %d',
        'Medien %d': 'Media %d',
        'Fundstellen %d': 'Citazioni %d',
        'und %d weitere – anklicken für alle': 'e altri %d – clic per vederli tutti',
        'Quelle': 'Fonte',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Clic: al centro · Doppio clic: modifica',
        'Netzdiagramm': 'Diagramma a rete',
        'Kirchenbuchseite': 'Pagina del registro parrocchiale',
        'Weitere Eltern': 'Altri genitori',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Trascina: '
                                                                                                                                              'ruota '
                                                                                                                                              'la '
                                                                                                                                              'sfera '
                                                                                                                                              '· '
                                                                                                                                              'Rilascia: '
                                                                                                                                              'la '
                                                                                                                                              'persona '
                                                                                                                                              'davanti '
                                                                                                                                              'si '
                                                                                                                                              'blocca '
                                                                                                                                              '· '
                                                                                                                                              'Clic: '
                                                                                                                                              'persona '
                                                                                                                                              'in '
                                                                                                                                              'primo '
                                                                                                                                              'piano '
                                                                                                                                              '· '
                                                                                                                                              'Doppio '
                                                                                                                                              'clic: '
                                                                                                                                              'modifica '
                                                                                                                                              '· '
                                                                                                                                              'Rotellina: '
                                                                                                                                              'dimensione',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Doppio clic: modifica persona (scheda Nomi)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Doppio clic: modifica persona (scheda '
                                                             'Attributi)',
        'Doppelklick: Fundstelle bearbeiten': 'Doppio clic: modifica citazione',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Doppio clic: modifica persona (scheda %s)',
        'Bild nicht ladbar': 'immagine non caricabile',
        'Geschwister:': 'Fratelli:',
        'Ehe': 'Matrimonio',
        'Paten, Zeugen, Pfarrer': 'Padrini, testimoni, parroco',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '«Padrino → Battesimo» = la persona '
                                                                     'attiva è stata padrino di questa '
                                                                     'persona',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Padrini, testimoni, parroco, collegamenti',
        'Tasten + − 0, Esc schließt': 'Tasti + − 0, Esc chiude',
        'Verbindungen|Geschwister': 'Fratelli',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Doppio clic: modifica persona (scheda '
                                                                 'Associazioni)',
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
        'Ordner': 'Cartella',
        'Netzdiagramm öffnen': 'Apri il diagramma a rete',
        'Netzdiagramm von %s öffnen': 'Apri il diagramma a rete di %s',
        '%d weitere nicht gezeigt': 'altri %d non mostrati',
        'Moderne Beziehungen': 'Relazioni moderne'},
 'es': {'Zur Mitte (aktive Person)': 'Al centro (persona activa)',
        'Zur Mitte': 'Al centro',
        'Großansicht schließen und wieder in Gramps zeigen': 'Cerrar la pantalla completa y volver a mostrar '
                                                             'en Gramps',
        'Beim Öffnen groß zeigen': 'Mostrar en pantalla completa al abrir',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Mostrar la red '
                                                                                            'y Sphere en '
                                                                                            'toda la '
                                                                                            'pantalla nada '
                                                                                            'más abrir la '
                                                                                            'vista',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Mostrar en toda la '
                                                                                      'pantalla (Esc cierra, '
                                                                                      '+ y − cambian el '
                                                                                      'tamaño)',
        'Schrift- und Kästchengröße': 'Tamaño de letra y de recuadros',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Cuántos niveles de '
                                                                                   'relaciones muestra la '
                                                                                   'esfera (3 delante, el '
                                                                                   'resto detrás)',
        'Zur vorherigen Hauptperson der Kugel': 'Volver a la persona principal anterior de la esfera',
        'Kugel wieder auf die Person ausrichten': 'Volver a girar la esfera hacia la persona',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Vista '
                                                                                                                                                      'sencilla '
                                                                                                                                                      'para '
                                                                                                                                                      'PC '
                                                                                                                                                      'menos '
                                                                                                                                                      'potentes: '
                                                                                                                                                      'sin '
                                                                                                                                                      'cuadrícula, '
                                                                                                                                                      'desenfoque '
                                                                                                                                                      'ni '
                                                                                                                                                      'fotos. '
                                                                                                                                                      'Al '
                                                                                                                                                      'girar, '
                                                                                                                                                      'la '
                                                                                                                                                      'esfera '
                                                                                                                                                      'cambia '
                                                                                                                                                      'sola '
                                                                                                                                                      'a '
                                                                                                                                                      'ella '
                                                                                                                                                      'si '
                                                                                                                                                      'hace '
                                                                                                                                                      'falta.',
        '%s von %s': '%s de %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Ajustar automáticamente la red al área '
                                                               'visible',
        'Größe zurücksetzen auf 100 %': 'Restablecer tamaño al 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Elegir qué vínculos muestran la red y Sphere',
        'Verbindungen': 'Vínculos',
        'Ehefrau': 'Esposa',
        'Doppelklick: Ereignis bearbeiten': 'Doble clic: editar evento',
        'Doppelklick: Familie bearbeiten': 'Doble clic: editar familia',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Clic: al centro · Doble clic: editar persona',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Ir a la vista de '
                                                                                 'relaciones y mostrar allí '
                                                                                 'la red de esta persona',
        'Einpassen': 'Ajustar',
        'Mit Standardprogramm öffnen': 'Abrir con la aplicación predeterminada',
        'Schließen (Esc)': 'Cerrar (Esc)',
        'Wieder hier zeigen': 'Volver a mostrar aquí',
        'Großeltern': 'Abuelos',
        'Karten': 'Tarjetas',
        'Ansicht 1: Familie als Karten': 'Vista 1: familia como tarjetas',
        'Netz': 'Red',
        'Ansicht 2: Beziehungsnetz um die Person': 'Vista 2: red de relaciones alrededor de la persona',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Vista 3: esfera de relaciones – '
                                                                        'girar manteniendo pulsado el botón '
                                                                        'del ratón',
        'Klein': 'Pequeño',
        'Mittel': 'Mediano',
        'Groß': 'Grande',
        'Stufen': 'Niveles',
        'Ausrichten': 'Realinear',
        'Einfach': 'Sencillo',
        'Onkel': 'Tío',
        'Tante': 'Tía',
        'Neffe': 'Sobrino',
        'Nichte': 'Sobrina',
        'Schwiegervater': 'Suegro',
        'Schwiegermutter': 'Suegra',
        'Schwiegersohn': 'Yerno',
        'Schwiegertochter': 'Nuera',
        'Schwager': 'Cuñado',
        'Schwägerin': 'Cuñada',
        'Cousin': 'Primo',
        'Cousine': 'Prima',
        'aktive Person': 'persona activa',
        'Vorfahren': 'Antepasados',
        'Nachkommen': 'Descendientes',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Número de generaciones que muestra la red '
                                                               '(como máximo 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Mostrar u ocultar hermanos y hermanas',
        'Paten': 'Padrinos',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Mostrar u ocultar padrinos y '
                                                                           'madrinas (en ambas direcciones)',
        'Zeugen': 'Testigos',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Mostrar u ocultar testigos de boda y otros '
                                                               'testigos',
        'Weitere': 'Otros',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Mostrar u ocultar '
                                                                                    'párroco, partera, otros '
                                                                                    'roles y asociaciones',
        'Vater': 'Padre',
        'Mutter': 'Madre',
        'Großvater': 'Abuelo',
        'Großmutter': 'Abuela',
        'Urgroßvater': 'Bisabuelo',
        'Urgroßmutter': 'Bisabuela',
        'Ururgroßvater': 'Tatarabuelo',
        'Ururgroßmutter': 'Tatarabuela',
        'Vorfahr': 'Antepasado',
        'Vorfahrin': 'Antepasada',
        'Enkel': 'Nieto',
        'Enkelin': 'Nieta',
        'Urenkel': 'Bisnieto',
        'Urenkelin': 'Bisnieta',
        'Ururenkel': 'Tataranieto',
        'Ururenkelin': 'Tataranieta',
        'Nachkomme': 'Descendiente',
        'verknüpft': 'asociado',
        'Schwester': 'Hermana',
        'Tochter': 'Hija',
        'Ehemann': 'Esposo',
        'Partner': 'Pareja',
        'Lebensereignisse': 'Acontecimientos de la vida',
        'Beteiligte an eigenen Ereignissen': 'Participantes en eventos propios',
        'Weitere Namen': 'Otros nombres',
        'Attribute': 'Atributos',
        'Verknüpfungen': 'Asociaciones',
        'Verknüpft von anderen': 'Vinculado por otros',
        'Notizen': 'Notas',
        'Galerie': 'Galería',
        'Quellenangaben': 'Citas de fuentes',
        'Kirchenbuchseite anzeigen': 'Mostrar página del libro parroquial',
        'Klick: alle Einträge zeigen': 'Clic: mostrar todas las entradas',
        'unbekannt': 'desconocido',
        'Person bearbeiten …': 'Editar persona …',
        'Patenverbindungen dieser Person …': 'Conexiones por padrinos de esta persona …',
        'Diese Person war nirgends Pate oder Zeuge': 'Esta persona nunca fue padrino ni testigo',
        'Patenverbindungen': 'Conexiones por padrinos',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'La '
                                                                                                                                    'herramienta '
                                                                                                                                    '«Conexiones '
                                                                                                                                    'por '
                                                                                                                                    'padrinos» '
                                                                                                                                    'no '
                                                                                                                                    'está '
                                                                                                                                    'instalada. '
                                                                                                                                    'Forma '
                                                                                                                                    'parte '
                                                                                                                                    'de '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(carpeta '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Mostrar en Gramps',
        'kein Bild: mit Standardprogramm öffnen': 'no es una imagen: abrir con la aplicación predeterminada',
        'Großansicht': 'Pantalla completa',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'La imagen está abierta en '
                                                                                'pantalla completa.',
        'Keine aktive Person ausgewählt.': 'Ninguna persona activa seleccionada.',
        'Eltern': 'Padres',
        '+ Eltern hinzufügen': '+ Añadir padres',
        'Familie': 'Familia',
        '+ Partner hinzufügen': '+ Añadir pareja',
        '+ Kind': '+ Hijo',
        '%d weitere Geschwister': '%d hermanos más',
        '%d weitere Vorfahren': '%d antepasados más',
        '%d weitere Nachkommen': '%d descendientes más',
        '%d weitere Verbindungen': '%d conexiones más',
        'Zurück': 'Atrás',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Rueda del ratón: cambiar tamaño · '
                                                                        'arrastrar con el ratón: mover',
        'Bruder': 'Hermano',
        'Geschwister': 'Hermano/a',
        'Sohn': 'Hijo',
        'Kind': 'Hijo/a',
        'Beteiligt bei anderen': 'Participa en eventos de otros',
        'Quellen': 'Fuentes',
        'Notizen %d': 'Notas %d',
        'Medien %d': 'Medios %d',
        'Fundstellen %d': 'Citas %d',
        'und %d weitere – anklicken für alle': 'y %d más: clic para ver todos',
        'Quelle': 'Fuente',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Clic: al centro · Doble clic: editar',
        'Netzdiagramm': 'Diagrama de red',
        'Kirchenbuchseite': 'Página del libro parroquial',
        'Weitere Eltern': 'Otros padres',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Arrastrar: '
                                                                                                                                              'girar '
                                                                                                                                              'la '
                                                                                                                                              'esfera '
                                                                                                                                              '· '
                                                                                                                                              'Soltar: '
                                                                                                                                              'la '
                                                                                                                                              'persona '
                                                                                                                                              'delantera '
                                                                                                                                              'encaja '
                                                                                                                                              '· '
                                                                                                                                              'Clic: '
                                                                                                                                              'persona '
                                                                                                                                              'al '
                                                                                                                                              'frente '
                                                                                                                                              '· '
                                                                                                                                              'Doble '
                                                                                                                                              'clic: '
                                                                                                                                              'editar '
                                                                                                                                              '· '
                                                                                                                                              'Rueda: '
                                                                                                                                              'tamaño',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Doble clic: editar persona (pestaña Nombres)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Doble clic: editar persona (pestaña Atributos)',
        'Doppelklick: Fundstelle bearbeiten': 'Doble clic: editar cita',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Doble clic: editar persona (pestaña %s)',
        'Bild nicht ladbar': 'no se puede cargar la imagen',
        'Geschwister:': 'Hermanos:',
        'Ehe': 'Matrimonio',
        'Paten, Zeugen, Pfarrer': 'Padrinos, testigos, párroco',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '«Padrino → Bautizo» = la persona '
                                                                     'activa fue padrino de esta persona',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Padrinos, testigos, párroco, vínculos',
        'Tasten + − 0, Esc schließt': 'Teclas + − 0, Esc cierra',
        'Verbindungen|Geschwister': 'Hermanos',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Doble clic: editar persona (pestaña '
                                                                 'Asociaciones)',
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
        'Ordner': 'Carpeta',
        'Netzdiagramm öffnen': 'Abrir el diagrama de red',
        'Netzdiagramm von %s öffnen': 'Abrir el diagrama de red de %s',
        '%d weitere nicht gezeigt': '%d más no mostrados',
        'Moderne Beziehungen': 'Relaciones modernas'},
 'sv': {'Zur Mitte (aktive Person)': 'Till mitten (aktiv person)',
        'Zur Mitte': 'Till mitten',
        'Großansicht schließen und wieder in Gramps zeigen': 'Stäng helskärm och visa i Gramps igen',
        'Beim Öffnen groß zeigen': 'Visa i helskärm vid öppning',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Visa nätet och '
                                                                                            'Sphere över '
                                                                                            'hela skärmen '
                                                                                            'direkt när vyn '
                                                                                            'öppnas',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Visa över hela '
                                                                                      'skärmen (Esc stänger, '
                                                                                      '+ och − ändrar '
                                                                                      'storleken)',
        'Schrift- und Kästchengröße': 'Text- och rutstorlek',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Hur många '
                                                                                   'kopplingsnivåer klotet '
                                                                                   'visar (3 framtill, '
                                                                                   'resten bakom)',
        'Zur vorherigen Hauptperson der Kugel': 'Tillbaka till klotets föregående huvudperson',
        'Kugel wieder auf die Person ausrichten': 'Vrid tillbaka klotet mot personen',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Enkel '
                                                                                                                                                      'visning '
                                                                                                                                                      'för '
                                                                                                                                                      'svagare '
                                                                                                                                                      'datorer: '
                                                                                                                                                      'utan '
                                                                                                                                                      'rutnät, '
                                                                                                                                                      'oskärpa '
                                                                                                                                                      'och '
                                                                                                                                                      'foton. '
                                                                                                                                                      'Vid '
                                                                                                                                                      'vridning '
                                                                                                                                                      'växlar '
                                                                                                                                                      'klotet '
                                                                                                                                                      'själv '
                                                                                                                                                      'dit '
                                                                                                                                                      'vid '
                                                                                                                                                      'behov.',
        '%s von %s': '%s till %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Anpassa nätverket automatiskt till det '
                                                               'synliga området',
        'Größe zurücksetzen auf 100 %': 'Återställ storlek till 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Välj vilka kopplingar nätet och Sphere visar',
        'Verbindungen': 'Kopplingar',
        'Ehefrau': 'Hustru',
        'Doppelklick: Ereignis bearbeiten': 'Dubbelklick: redigera händelse',
        'Doppelklick: Familie bearbeiten': 'Dubbelklick: redigera familj',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Klick: till mitten · Dubbelklick: redigera '
                                                             'person',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Växla till relationsvyn '
                                                                                 'och visa personens nätverk '
                                                                                 'där',
        'Einpassen': 'Anpassa',
        'Mit Standardprogramm öffnen': 'Öppna med standardprogram',
        'Schließen (Esc)': 'Stäng (Esc)',
        'Wieder hier zeigen': 'Visa här igen',
        'Großeltern': 'Mor- och farföräldrar',
        'Karten': 'Kort',
        'Ansicht 1: Familie als Karten': 'Vy 1: familjen som kort',
        'Netz': 'Nätverk',
        'Ansicht 2: Beziehungsnetz um die Person': 'Vy 2: relationsnätverk kring personen',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Vy 3: relationsklot – dra med '
                                                                        'musknappen nedtryckt för att vrida',
        'Klein': 'Liten',
        'Mittel': 'Mellan',
        'Groß': 'Stor',
        'Stufen': 'Nivåer',
        'Ausrichten': 'Rikta',
        'Einfach': 'Enkel',
        'Onkel': 'Farbror/morbror',
        'Tante': 'Faster/moster',
        'Neffe': 'Brorson/systerson',
        'Nichte': 'Brorsdotter/systerdotter',
        'Schwiegervater': 'Svärfar',
        'Schwiegermutter': 'Svärmor',
        'Schwiegersohn': 'Svärson',
        'Schwiegertochter': 'Svärdotter',
        'Schwager': 'Svåger',
        'Schwägerin': 'Svägerska',
        'Cousin': 'Kusin',
        'Cousine': 'Kusin',
        'aktive Person': 'aktiv person',
        'Vorfahren': 'Förfäder',
        'Nachkommen': 'Ättlingar',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Antal generationer som nätverket visar '
                                                               '(högst 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Visa eller dölj bröder och systrar',
        'Paten': 'Faddrar',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Visa eller dölj faddrar (i båda '
                                                                           'riktningarna)',
        'Zeugen': 'Vittnen',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Visa eller dölj vigselvittnen och andra '
                                                               'vittnen',
        'Weitere': 'Övriga',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Visa eller dölj präst, '
                                                                                    'barnmorska, andra '
                                                                                    'roller och kopplingar',
        'Vater': 'Far',
        'Mutter': 'Mor',
        'Großvater': 'Farfar/morfar',
        'Großmutter': 'Farmor/mormor',
        'Urgroßvater': 'Gammelfarfar',
        'Urgroßmutter': 'Gammelfarmor',
        'Ururgroßvater': 'Farfars farfar',
        'Ururgroßmutter': 'Farfars farmor',
        'Vorfahr': 'Förfader',
        'Vorfahrin': 'Förmoder',
        'Enkel': 'Barnbarn',
        'Enkelin': 'Barnbarn',
        'Urenkel': 'Barnbarnsbarn',
        'Urenkelin': 'Barnbarnsbarn',
        'Ururenkel': 'Barnbarnsbarnsbarn',
        'Ururenkelin': 'Barnbarnsbarnsbarn',
        'Nachkomme': 'Ättling',
        'verknüpft': 'kopplad',
        'Schwester': 'Syster',
        'Tochter': 'Dotter',
        'Ehemann': 'Make',
        'Partner': 'Partner',
        'Lebensereignisse': 'Livshändelser',
        'Beteiligte an eigenen Ereignissen': 'Deltagare i egna händelser',
        'Weitere Namen': 'Andra namn',
        'Attribute': 'Egenskaper',
        'Verknüpfungen': 'Kopplingar',
        'Verknüpft von anderen': 'Kopplad från andra',
        'Notizen': 'Anteckningar',
        'Galerie': 'Galleri',
        'Quellenangaben': 'Källhänvisningar',
        'Kirchenbuchseite anzeigen': 'Visa kyrkboksida',
        'Klick: alle Einträge zeigen': 'Klick: visa alla poster',
        'unbekannt': 'okänd',
        'Person bearbeiten …': 'Redigera person …',
        'Patenverbindungen dieser Person …': 'Fadderkopplingar för denna person …',
        'Diese Person war nirgends Pate oder Zeuge': 'Personen var aldrig fadder eller vittne',
        'Patenverbindungen': 'Fadderkopplingar',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'Verktyget '
                                                                                                                                    '”Fadderkopplingar” '
                                                                                                                                    'är '
                                                                                                                                    'inte '
                                                                                                                                    'installerat. '
                                                                                                                                    'Det '
                                                                                                                                    'ingår '
                                                                                                                                    'i '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(mappen '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Visa i Gramps',
        'kein Bild: mit Standardprogramm öffnen': 'ingen bild: öppna med standardprogram',
        'Großansicht': 'Helskärm',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'Bilden är öppen i helskärm.',
        'Keine aktive Person ausgewählt.': 'Ingen aktiv person vald.',
        'Eltern': 'Föräldrar',
        '+ Eltern hinzufügen': '+ Lägg till föräldrar',
        'Familie': 'Familj',
        '+ Partner hinzufügen': '+ Lägg till partner',
        '+ Kind': '+ Barn',
        '%d weitere Geschwister': '%d syskon till',
        '%d weitere Vorfahren': '%d förfäder till',
        '%d weitere Nachkommen': '%d ättlingar till',
        '%d weitere Verbindungen': '%d kopplingar till',
        'Zurück': 'Tillbaka',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Mushjul: ändra storlek · dra med '
                                                                        'musknappen: flytta',
        'Bruder': 'Bror',
        'Geschwister': 'Syskon',
        'Sohn': 'Son',
        'Kind': 'Barn',
        'Beteiligt bei anderen': 'Deltar hos andra',
        'Quellen': 'Källor',
        'Notizen %d': 'Anteckningar %d',
        'Medien %d': 'Media %d',
        'Fundstellen %d': 'Källhänvisningar %d',
        'und %d weitere – anklicken für alle': 'och %d till – klicka för alla',
        'Quelle': 'Källa',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Klick: till mitten · Dubbelklick: redigera',
        'Netzdiagramm': 'Nätverksdiagram',
        'Kirchenbuchseite': 'Kyrkboksida',
        'Weitere Eltern': 'Andra föräldrar',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Dra: '
                                                                                                                                              'vrid '
                                                                                                                                              'klotet '
                                                                                                                                              '· '
                                                                                                                                              'Släpp: '
                                                                                                                                              'främsta '
                                                                                                                                              'personen '
                                                                                                                                              'fastnar '
                                                                                                                                              '· '
                                                                                                                                              'Klick: '
                                                                                                                                              'personen '
                                                                                                                                              'framåt '
                                                                                                                                              '· '
                                                                                                                                              'Dubbelklick: '
                                                                                                                                              'redigera '
                                                                                                                                              '· '
                                                                                                                                              'Mushjul: '
                                                                                                                                              'storlek',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Dubbelklick: redigera person (fliken Namn)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Dubbelklick: redigera person (fliken '
                                                             'Egenskaper)',
        'Doppelklick: Fundstelle bearbeiten': 'Dubbelklick: redigera källhänvisning',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Dubbelklick: redigera person (fliken %s)',
        'Bild nicht ladbar': 'bilden kan inte laddas',
        'Geschwister:': 'Syskon:',
        'Ehe': 'Äktenskap',
        'Paten, Zeugen, Pfarrer': 'Faddrar, vittnen, präst',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '”Fadder → Dop” = den aktiva personen '
                                                                     'var fadder åt denna person',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Faddrar, vittnen, präst, kopplingar',
        'Tasten + − 0, Esc schließt': 'Tangenter + − 0, Esc stänger',
        'Verbindungen|Geschwister': 'Syskon',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Dubbelklick: redigera person (fliken '
                                                                 'Kopplingar)',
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
        'Ordner': 'Mapp',
        'Netzdiagramm öffnen': 'Öppna nätverksdiagram',
        'Netzdiagramm von %s öffnen': 'Öppna nätverksdiagram för %s',
        '%d weitere nicht gezeigt': '%d till visas inte',
        'Moderne Beziehungen': 'Moderna relationer'},
 'da': {'Zur Mitte (aktive Person)': 'Til midten (aktiv person)',
        'Zur Mitte': 'Til midten',
        'Großansicht schließen und wieder in Gramps zeigen': 'Luk fuld skærm og vis i Gramps igen',
        'Beim Öffnen groß zeigen': 'Vis i fuld skærm ved åbning',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Vis nettet og '
                                                                                            'Sphere over '
                                                                                            'hele skærmen, '
                                                                                            'så snart '
                                                                                            'visningen åbnes',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Vis over hele skærmen '
                                                                                      '(Esc lukker, + og − '
                                                                                      'ændrer størrelsen)',
        'Schrift- und Kästchengröße': 'Skrift- og boksstørrelse',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Hvor mange '
                                                                                   'forbindelsesniveauer '
                                                                                   'kuglen viser (3 forrest, '
                                                                                   'resten bagved)',
        'Zur vorherigen Hauptperson der Kugel': 'Tilbage til kuglens forrige hovedperson',
        'Kugel wieder auf die Person ausrichten': 'Drej kuglen tilbage mod personen',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Enkel '
                                                                                                                                                      'visning '
                                                                                                                                                      'til '
                                                                                                                                                      'svagere '
                                                                                                                                                      "pc'er: "
                                                                                                                                                      'uden '
                                                                                                                                                      'gitter, '
                                                                                                                                                      'sløring '
                                                                                                                                                      'og '
                                                                                                                                                      'fotos. '
                                                                                                                                                      'Under '
                                                                                                                                                      'drejning '
                                                                                                                                                      'skifter '
                                                                                                                                                      'kuglen '
                                                                                                                                                      'selv '
                                                                                                                                                      'dertil '
                                                                                                                                                      'ved '
                                                                                                                                                      'behov.',
        '%s von %s': '%s til %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Tilpas netværket automatisk til det synlige '
                                                               'område',
        'Größe zurücksetzen auf 100 %': 'Nulstil størrelse til 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Vælg hvilke forbindelser nettet og Sphere '
                                                              'viser',
        'Verbindungen': 'Forbindelser',
        'Ehefrau': 'Hustru',
        'Doppelklick: Ereignis bearbeiten': 'Dobbeltklik: rediger begivenhed',
        'Doppelklick: Familie bearbeiten': 'Dobbeltklik: rediger familie',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Klik: til midten · Dobbeltklik: rediger person',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Skift til '
                                                                                 'relationsvisningen og vis '
                                                                                 'personens netværk der',
        'Einpassen': 'Tilpas',
        'Mit Standardprogramm öffnen': 'Åbn med standardprogram',
        'Schließen (Esc)': 'Luk (Esc)',
        'Wieder hier zeigen': 'Vis her igen',
        'Großeltern': 'Bedsteforældre',
        'Karten': 'Kort',
        'Ansicht 1: Familie als Karten': 'Visning 1: familien som kort',
        'Netz': 'Netværk',
        'Ansicht 2: Beziehungsnetz um die Person': 'Visning 2: relationsnetværk omkring personen',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Visning 3: relationskugle – drej '
                                                                        'med museknappen holdt nede',
        'Klein': 'Lille',
        'Mittel': 'Mellem',
        'Groß': 'Stor',
        'Stufen': 'Niveauer',
        'Ausrichten': 'Justér',
        'Einfach': 'Enkel',
        'Onkel': 'Onkel',
        'Tante': 'Tante',
        'Neffe': 'Nevø',
        'Nichte': 'Niece',
        'Schwiegervater': 'Svigerfar',
        'Schwiegermutter': 'Svigermor',
        'Schwiegersohn': 'Svigersøn',
        'Schwiegertochter': 'Svigerdatter',
        'Schwager': 'Svoger',
        'Schwägerin': 'Svigerinde',
        'Cousin': 'Fætter',
        'Cousine': 'Kusine',
        'aktive Person': 'aktiv person',
        'Vorfahren': 'Forfædre',
        'Nachkommen': 'Efterkommere',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Antal generationer, som netværket viser '
                                                               '(højst 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Vis eller skjul brødre og søstre',
        'Paten': 'Faddere',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Vis eller skjul faddere (i begge '
                                                                           'retninger)',
        'Zeugen': 'Vidner',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Vis eller skjul forlovere og andre vidner',
        'Weitere': 'Øvrige',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Vis eller skjul præst, '
                                                                                    'jordemoder, andre '
                                                                                    'roller og tilknytninger',
        'Vater': 'Far',
        'Mutter': 'Mor',
        'Großvater': 'Bedstefar',
        'Großmutter': 'Bedstemor',
        'Urgroßvater': 'Oldefar',
        'Urgroßmutter': 'Oldemor',
        'Ururgroßvater': 'Tipoldefar',
        'Ururgroßmutter': 'Tipoldemor',
        'Vorfahr': 'Forfader',
        'Vorfahrin': 'Formoder',
        'Enkel': 'Barnebarn',
        'Enkelin': 'Barnebarn',
        'Urenkel': 'Oldebarn',
        'Urenkelin': 'Oldebarn',
        'Ururenkel': 'Tipoldebarn',
        'Ururenkelin': 'Tipoldebarn',
        'Nachkomme': 'Efterkommer',
        'verknüpft': 'tilknyttet',
        'Schwester': 'Søster',
        'Tochter': 'Datter',
        'Ehemann': 'Ægtemand',
        'Partner': 'Partner',
        'Lebensereignisse': 'Livsbegivenheder',
        'Beteiligte an eigenen Ereignissen': 'Deltagere i egne begivenheder',
        'Weitere Namen': 'Andre navne',
        'Attribute': 'Egenskaber',
        'Verknüpfungen': 'Tilknytninger',
        'Verknüpft von anderen': 'Tilknyttet af andre',
        'Notizen': 'Noter',
        'Galerie': 'Galleri',
        'Quellenangaben': 'Kildehenvisninger',
        'Kirchenbuchseite anzeigen': 'Vis kirkebogsside',
        'Klick: alle Einträge zeigen': 'Klik: vis alle poster',
        'unbekannt': 'ukendt',
        'Person bearbeiten …': 'Rediger person …',
        'Patenverbindungen dieser Person …': 'Fadderforbindelser for denne person …',
        'Diese Person war nirgends Pate oder Zeuge': 'Personen var aldrig fadder eller vidne',
        'Patenverbindungen': 'Fadderforbindelser',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'Værktøjet '
                                                                                                                                    '»Fadderforbindelser« '
                                                                                                                                    'er '
                                                                                                                                    'ikke '
                                                                                                                                    'installeret. '
                                                                                                                                    'Det '
                                                                                                                                    'hører '
                                                                                                                                    'til '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(mappen '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Vis i Gramps',
        'kein Bild: mit Standardprogramm öffnen': 'intet billede: åbn med standardprogram',
        'Großansicht': 'Fuld skærm',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'Billedet er åbent i fuld '
                                                                                'skærm.',
        'Keine aktive Person ausgewählt.': 'Ingen aktiv person valgt.',
        'Eltern': 'Forældre',
        '+ Eltern hinzufügen': '+ Tilføj forældre',
        'Familie': 'Familie',
        '+ Partner hinzufügen': '+ Tilføj partner',
        '+ Kind': '+ Barn',
        '%d weitere Geschwister': '%d søskende mere',
        '%d weitere Vorfahren': '%d forfædre mere',
        '%d weitere Nachkommen': '%d efterkommere mere',
        '%d weitere Verbindungen': '%d forbindelser mere',
        'Zurück': 'Tilbage',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Musehjul: ændr størrelse · træk med '
                                                                        'museknappen: flyt',
        'Bruder': 'Bror',
        'Geschwister': 'Søskende',
        'Sohn': 'Søn',
        'Kind': 'Barn',
        'Beteiligt bei anderen': 'Deltager hos andre',
        'Quellen': 'Kilder',
        'Notizen %d': 'Noter %d',
        'Medien %d': 'Medier %d',
        'Fundstellen %d': 'Kildehenvisninger %d',
        'und %d weitere – anklicken für alle': 'og %d mere – klik for alle',
        'Quelle': 'Kilde',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Klik: til midten · Dobbeltklik: rediger',
        'Netzdiagramm': 'Netværksdiagram',
        'Kirchenbuchseite': 'Kirkebogsside',
        'Weitere Eltern': 'Andre forældre',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Træk: '
                                                                                                                                              'drej '
                                                                                                                                              'kuglen '
                                                                                                                                              '· '
                                                                                                                                              'Slip: '
                                                                                                                                              'forreste '
                                                                                                                                              'person '
                                                                                                                                              'falder '
                                                                                                                                              'på '
                                                                                                                                              'plads '
                                                                                                                                              '· '
                                                                                                                                              'Klik: '
                                                                                                                                              'person '
                                                                                                                                              'frem '
                                                                                                                                              '· '
                                                                                                                                              'Dobbeltklik: '
                                                                                                                                              'rediger '
                                                                                                                                              '· '
                                                                                                                                              'Musehjul: '
                                                                                                                                              'størrelse',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Dobbeltklik: rediger person (fanen Navne)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Dobbeltklik: rediger person (fanen Egenskaber)',
        'Doppelklick: Fundstelle bearbeiten': 'Dobbeltklik: rediger kildehenvisning',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Dobbeltklik: rediger person (fanen %s)',
        'Bild nicht ladbar': 'billedet kan ikke indlæses',
        'Geschwister:': 'Søskende:',
        'Ehe': 'Ægteskab',
        'Paten, Zeugen, Pfarrer': 'Faddere, vidner, præst',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '”Fadder → Dåb” = den aktive person var '
                                                                     'fadder for denne person',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Faddere, vidner, præst, tilknytninger',
        'Tasten + − 0, Esc schließt': 'Taster + − 0, Esc lukker',
        'Verbindungen|Geschwister': 'Søskende',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Dobbeltklik: rediger person (fanen '
                                                                 'Tilknytninger)',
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
        'Ordner': 'Mappe',
        'Netzdiagramm öffnen': 'Åbn netværksdiagram',
        'Netzdiagramm von %s öffnen': 'Åbn netværksdiagram for %s',
        '%d weitere nicht gezeigt': '%d mere vises ikke',
        'Moderne Beziehungen': 'Moderne relationer'},
 'nb': {'Zur Mitte (aktive Person)': 'Til midten (aktiv person)',
        'Zur Mitte': 'Til midten',
        'Großansicht schließen und wieder in Gramps zeigen': 'Lukk fullskjerm og vis i Gramps igjen',
        'Beim Öffnen groß zeigen': 'Vis i fullskjerm ved åpning',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Vis nettet og '
                                                                                            'Sphere over '
                                                                                            'hele skjermen '
                                                                                            'med en gang '
                                                                                            'visningen åpnes',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Vis over hele '
                                                                                      'skjermen (Esc lukker, '
                                                                                      '+ og − endrer '
                                                                                      'størrelsen)',
        'Schrift- und Kästchengröße': 'Skrift- og boksstørrelse',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Hvor mange '
                                                                                   'forbindelsesnivåer kula '
                                                                                   'viser (3 foran, resten '
                                                                                   'bak)',
        'Zur vorherigen Hauptperson der Kugel': 'Tilbake til kulas forrige hovedperson',
        'Kugel wieder auf die Person ausrichten': 'Drei kula tilbake mot personen',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Enkel '
                                                                                                                                                      'visning '
                                                                                                                                                      'for '
                                                                                                                                                      'svakere '
                                                                                                                                                      'PC-er: '
                                                                                                                                                      'uten '
                                                                                                                                                      'rutenett, '
                                                                                                                                                      'uskarphet '
                                                                                                                                                      'og '
                                                                                                                                                      'bilder. '
                                                                                                                                                      'Ved '
                                                                                                                                                      'rotering '
                                                                                                                                                      'bytter '
                                                                                                                                                      'kula '
                                                                                                                                                      'selv '
                                                                                                                                                      'dit '
                                                                                                                                                      'ved '
                                                                                                                                                      'behov.',
        '%s von %s': '%s til %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Tilpass nettverket automatisk til det '
                                                               'synlige området',
        'Größe zurücksetzen auf 100 %': 'Tilbakestill størrelse til 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Velg hvilke forbindelser nettet og Sphere '
                                                              'viser',
        'Verbindungen': 'Forbindelser',
        'Ehefrau': 'Hustru',
        'Doppelklick: Ereignis bearbeiten': 'Dobbeltklikk: rediger hendelse',
        'Doppelklick: Familie bearbeiten': 'Dobbeltklikk: rediger familie',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Klikk: til midten · Dobbeltklikk: rediger '
                                                             'person',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Bytt til '
                                                                                 'relasjonsvisningen og vis '
                                                                                 'personens nettverk der',
        'Einpassen': 'Tilpass',
        'Mit Standardprogramm öffnen': 'Åpne med standardprogram',
        'Schließen (Esc)': 'Lukk (Esc)',
        'Wieder hier zeigen': 'Vis her igjen',
        'Großeltern': 'Besteforeldre',
        'Karten': 'Kort',
        'Ansicht 1: Familie als Karten': 'Visning 1: familien som kort',
        'Netz': 'Nettverk',
        'Ansicht 2: Beziehungsnetz um die Person': 'Visning 2: relasjonsnettverk rundt personen',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Visning 3: relasjonskule – dra med '
                                                                        'museknappen nede for å rotere',
        'Klein': 'Liten',
        'Mittel': 'Middels',
        'Groß': 'Stor',
        'Stufen': 'Nivåer',
        'Ausrichten': 'Juster',
        'Einfach': 'Enkel',
        'Onkel': 'Onkel',
        'Tante': 'Tante',
        'Neffe': 'Nevø',
        'Nichte': 'Niese',
        'Schwiegervater': 'Svigerfar',
        'Schwiegermutter': 'Svigermor',
        'Schwiegersohn': 'Svigersønn',
        'Schwiegertochter': 'Svigerdatter',
        'Schwager': 'Svoger',
        'Schwägerin': 'Svigerinne',
        'Cousin': 'Fetter',
        'Cousine': 'Kusine',
        'aktive Person': 'aktiv person',
        'Vorfahren': 'Forfedre',
        'Nachkommen': 'Etterkommere',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Antall generasjoner som nettverket viser '
                                                               '(høyst 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Vis eller skjul brødre og søstre',
        'Paten': 'Faddere',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Vis eller skjul faddere (i begge '
                                                                           'retninger)',
        'Zeugen': 'Vitner',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Vis eller skjul forlovere og andre vitner',
        'Weitere': 'Andre',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Vis eller skjul prest, '
                                                                                    'jordmor, andre roller '
                                                                                    'og tilknytninger',
        'Vater': 'Far',
        'Mutter': 'Mor',
        'Großvater': 'Bestefar',
        'Großmutter': 'Bestemor',
        'Urgroßvater': 'Oldefar',
        'Urgroßmutter': 'Oldemor',
        'Ururgroßvater': 'Tippoldefar',
        'Ururgroßmutter': 'Tippoldemor',
        'Vorfahr': 'Stamfar',
        'Vorfahrin': 'Stammor',
        'Enkel': 'Barnebarn',
        'Enkelin': 'Barnebarn',
        'Urenkel': 'Oldebarn',
        'Urenkelin': 'Oldebarn',
        'Ururenkel': 'Tippoldebarn',
        'Ururenkelin': 'Tippoldebarn',
        'Nachkomme': 'Etterkommer',
        'verknüpft': 'tilknyttet',
        'Schwester': 'Søster',
        'Tochter': 'Datter',
        'Ehemann': 'Ektemann',
        'Partner': 'Partner',
        'Lebensereignisse': 'Livshendelser',
        'Beteiligte an eigenen Ereignissen': 'Deltakere i egne hendelser',
        'Weitere Namen': 'Andre navn',
        'Attribute': 'Egenskaper',
        'Verknüpfungen': 'Tilknytninger',
        'Verknüpft von anderen': 'Tilknyttet av andre',
        'Notizen': 'Notater',
        'Galerie': 'Galleri',
        'Quellenangaben': 'Kildehenvisninger',
        'Kirchenbuchseite anzeigen': 'Vis kirkebokside',
        'Klick: alle Einträge zeigen': 'Klikk: vis alle oppføringer',
        'unbekannt': 'ukjent',
        'Person bearbeiten …': 'Rediger person …',
        'Patenverbindungen dieser Person …': 'Fadderforbindelser for denne personen …',
        'Diese Person war nirgends Pate oder Zeuge': 'Personen var aldri fadder eller vitne',
        'Patenverbindungen': 'Fadderforbindelser',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'Verktøyet '
                                                                                                                                    '«Fadderforbindelser» '
                                                                                                                                    'er '
                                                                                                                                    'ikke '
                                                                                                                                    'installert. '
                                                                                                                                    'Det '
                                                                                                                                    'hører '
                                                                                                                                    'til '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(mappen '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Vis i Gramps',
        'kein Bild: mit Standardprogramm öffnen': 'ikke et bilde: åpne med standardprogram',
        'Großansicht': 'Fullskjerm',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'Bildet er åpent i '
                                                                                'fullskjerm.',
        'Keine aktive Person ausgewählt.': 'Ingen aktiv person valgt.',
        'Eltern': 'Foreldre',
        '+ Eltern hinzufügen': '+ Legg til foreldre',
        'Familie': 'Familie',
        '+ Partner hinzufügen': '+ Legg til partner',
        '+ Kind': '+ Barn',
        '%d weitere Geschwister': '%d søsken til',
        '%d weitere Vorfahren': '%d forfedre til',
        '%d weitere Nachkommen': '%d etterkommere til',
        '%d weitere Verbindungen': '%d forbindelser til',
        'Zurück': 'Tilbake',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Musehjul: endre størrelse · dra med '
                                                                        'museknappen: flytt',
        'Bruder': 'Bror',
        'Geschwister': 'Søsken',
        'Sohn': 'Sønn',
        'Kind': 'Barn',
        'Beteiligt bei anderen': 'Deltar hos andre',
        'Quellen': 'Kilder',
        'Notizen %d': 'Notater %d',
        'Medien %d': 'Medier %d',
        'Fundstellen %d': 'Kildehenvisninger %d',
        'und %d weitere – anklicken für alle': 'og %d til – klikk for alle',
        'Quelle': 'Kilde',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Klikk: til midten · Dobbeltklikk: rediger',
        'Netzdiagramm': 'Nettverksdiagram',
        'Kirchenbuchseite': 'Kirkebokside',
        'Weitere Eltern': 'Andre foreldre',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Dra: '
                                                                                                                                              'roter '
                                                                                                                                              'kula '
                                                                                                                                              '· '
                                                                                                                                              'Slipp: '
                                                                                                                                              'fremste '
                                                                                                                                              'person '
                                                                                                                                              'låses '
                                                                                                                                              '· '
                                                                                                                                              'Klikk: '
                                                                                                                                              'person '
                                                                                                                                              'fram '
                                                                                                                                              '· '
                                                                                                                                              'Dobbeltklikk: '
                                                                                                                                              'rediger '
                                                                                                                                              '· '
                                                                                                                                              'Musehjul: '
                                                                                                                                              'størrelse',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Dobbeltklikk: rediger person (fanen Navn)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Dobbeltklikk: rediger person (fanen '
                                                             'Egenskaper)',
        'Doppelklick: Fundstelle bearbeiten': 'Dobbeltklikk: rediger kildehenvisning',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Dobbeltklikk: rediger person (fanen %s)',
        'Bild nicht ladbar': 'bildet kan ikke lastes',
        'Geschwister:': 'Søsken:',
        'Ehe': 'Ekteskap',
        'Paten, Zeugen, Pfarrer': 'Faddere, vitner, prest',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '«Fadder → Dåp» = den aktive personen '
                                                                     'var fadder for denne personen',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Faddere, vitner, prest, tilknytninger',
        'Tasten + − 0, Esc schließt': 'Taster + − 0, Esc lukker',
        'Verbindungen|Geschwister': 'Søsken',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Dobbeltklikk: rediger person (fanen '
                                                                 'Tilknytninger)',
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
        'Ordner': 'Mappe',
        'Netzdiagramm öffnen': 'Åpne nettverksdiagram',
        'Netzdiagramm von %s öffnen': 'Åpne nettverksdiagram for %s',
        '%d weitere nicht gezeigt': '%d til vises ikke',
        'Moderne Beziehungen': 'Moderne relasjoner'},
 'fi': {'Zur Mitte (aktive Person)': 'Keskelle (aktiivinen henkilö)',
        'Zur Mitte': 'Keskelle',
        'Großansicht schließen und wieder in Gramps zeigen': 'Sulje koko näyttö ja näytä taas Grampsissa',
        'Beim Öffnen groß zeigen': 'Näytä koko näytöllä avattaessa',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Näytä verkko ja '
                                                                                            'Sphere heti '
                                                                                            'koko näytöllä, '
                                                                                            'kun näkymä '
                                                                                            'avataan',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Näytä koko näytöllä '
                                                                                      '(Esc sulkee, + ja − '
                                                                                      'muuttavat kokoa)',
        'Schrift- und Kästchengröße': 'Tekstin ja laatikoiden koko',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Kuinka monta yhteystasoa '
                                                                                   'pallo näyttää (3 edessä, '
                                                                                   'loput takana)',
        'Zur vorherigen Hauptperson der Kugel': 'Takaisin pallon edelliseen päähenkilöön',
        'Kugel wieder auf die Person ausrichten': 'Käännä pallo takaisin henkilöön',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Yksinkertainen '
                                                                                                                                                      'näkymä '
                                                                                                                                                      'heikommille '
                                                                                                                                                      'tietokoneille: '
                                                                                                                                                      'ilman '
                                                                                                                                                      'ruudukkoa, '
                                                                                                                                                      'sumennusta '
                                                                                                                                                      'ja '
                                                                                                                                                      'kuvia. '
                                                                                                                                                      'Pyöritettäessä '
                                                                                                                                                      'pallo '
                                                                                                                                                      'vaihtaa '
                                                                                                                                                      'siihen '
                                                                                                                                                      'tarvittaessa '
                                                                                                                                                      'itse.',
        '%s von %s': '%s: %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Sovita verkosto automaattisesti näkyvään '
                                                               'alueeseen',
        'Größe zurücksetzen auf 100 %': 'Palauta koko 100 %:iin',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Valitse, mitkä yhteydet verkko ja Sphere '
                                                              'näyttävät',
        'Verbindungen': 'Yhteydet',
        'Ehefrau': 'Vaimo',
        'Doppelklick: Ereignis bearbeiten': 'Kaksoisnapsautus: muokkaa tapahtumaa',
        'Doppelklick: Familie bearbeiten': 'Kaksoisnapsautus: muokkaa perhettä',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Napsautus: keskelle · Kaksoisnapsautus: '
                                                             'muokkaa henkilöä',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Siirry suhdenäkymään ja '
                                                                                 'näytä tämän henkilön '
                                                                                 'verkosto siellä',
        'Einpassen': 'Sovita',
        'Mit Standardprogramm öffnen': 'Avaa oletusohjelmalla',
        'Schließen (Esc)': 'Sulje (Esc)',
        'Wieder hier zeigen': 'Näytä taas tässä',
        'Großeltern': 'Isovanhemmat',
        'Karten': 'Kortit',
        'Ansicht 1: Familie als Karten': 'Näkymä 1: perhe kortteina',
        'Netz': 'Verkosto',
        'Ansicht 2: Beziehungsnetz um die Person': 'Näkymä 2: suhdeverkosto henkilön ympärillä',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Näkymä 3: suhdepallo – pyöritä '
                                                                        'hiiren painike pohjassa',
        'Klein': 'Pieni',
        'Mittel': 'Keskikoko',
        'Groß': 'Suuri',
        'Stufen': 'Tasot',
        'Ausrichten': 'Kohdista',
        'Einfach': 'Yksinkertainen',
        'Onkel': 'Setä/eno',
        'Tante': 'Täti',
        'Neffe': 'Veljenpoika/sisarenpoika',
        'Nichte': 'Veljentytär/sisarentytär',
        'Schwiegervater': 'Appi',
        'Schwiegermutter': 'Anoppi',
        'Schwiegersohn': 'Vävy',
        'Schwiegertochter': 'Miniä',
        'Schwager': 'Lanko',
        'Schwägerin': 'Käly',
        'Cousin': 'Serkku',
        'Cousine': 'Serkku',
        'aktive Person': 'aktiivinen henkilö',
        'Vorfahren': 'Esivanhemmat',
        'Nachkommen': 'Jälkeläiset',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Verkostossa näytettävien sukupolvien määrä '
                                                               '(enintään 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Näytä tai piilota veljet ja sisaret',
        'Paten': 'Kummit',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Näytä tai piilota kummit '
                                                                           '(molempiin suuntiin)',
        'Zeugen': 'Todistajat',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Näytä tai piilota vihkitodistajat ja muut '
                                                               'todistajat',
        'Weitere': 'Muut',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Näytä tai piilota '
                                                                                    'pappi, kätilö, muut '
                                                                                    'roolit ja liitokset',
        'Vater': 'Isä',
        'Mutter': 'Äiti',
        'Großvater': 'Isoisä',
        'Großmutter': 'Isoäiti',
        'Urgroßvater': 'Isoisoisä',
        'Urgroßmutter': 'Isoisoäiti',
        'Ururgroßvater': 'Isoisoisoisä',
        'Ururgroßmutter': 'Isoisoisoäiti',
        'Vorfahr': 'Esi-isä',
        'Vorfahrin': 'Esiäiti',
        'Enkel': 'Lapsenlapsi',
        'Enkelin': 'Lapsenlapsi',
        'Urenkel': 'Lapsenlapsenlapsi',
        'Urenkelin': 'Lapsenlapsenlapsi',
        'Ururenkel': 'Lapsenlapsenlapsenlapsi',
        'Ururenkelin': 'Lapsenlapsenlapsenlapsi',
        'Nachkomme': 'Jälkeläinen',
        'verknüpft': 'liitetty',
        'Schwester': 'Sisar',
        'Tochter': 'Tytär',
        'Ehemann': 'Aviomies',
        'Partner': 'Puoliso',
        'Lebensereignisse': 'Elämäntapahtumat',
        'Beteiligte an eigenen Ereignissen': 'Osalliset omissa tapahtumissa',
        'Weitere Namen': 'Muut nimet',
        'Attribute': 'Ominaisuudet',
        'Verknüpfungen': 'Liitokset',
        'Verknüpft von anderen': 'Muiden liittämä',
        'Notizen': 'Lisätiedot',
        'Galerie': 'Galleria',
        'Quellenangaben': 'Lähdeviitteet',
        'Kirchenbuchseite anzeigen': 'Näytä kirkonkirjan sivu',
        'Klick: alle Einträge zeigen': 'Napsautus: näytä kaikki merkinnät',
        'unbekannt': 'tuntematon',
        'Person bearbeiten …': 'Muokkaa henkilöä …',
        'Patenverbindungen dieser Person …': 'Tämän henkilön kummiyhteydet …',
        'Diese Person war nirgends Pate oder Zeuge': 'Henkilö ei ollut koskaan kummi tai todistaja',
        'Patenverbindungen': 'Kummiyhteydet',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'Työkalua '
                                                                                                                                    '”Kummiyhteydet” '
                                                                                                                                    'ei '
                                                                                                                                    'ole '
                                                                                                                                    'asennettu. '
                                                                                                                                    'Se '
                                                                                                                                    'kuuluu '
                                                                                                                                    'Woodys-Toolboxiin '
                                                                                                                                    '(kansio '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Näytä Grampsissa',
        'kein Bild: mit Standardprogramm öffnen': 'ei kuva: avaa oletusohjelmalla',
        'Großansicht': 'Koko näyttö',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'Kuva on auki koko näytöllä.',
        'Keine aktive Person ausgewählt.': 'Aktiivista henkilöä ei ole valittu.',
        'Eltern': 'Vanhemmat',
        '+ Eltern hinzufügen': '+ Lisää vanhemmat',
        'Familie': 'Perhe',
        '+ Partner hinzufügen': '+ Lisää puoliso',
        '+ Kind': '+ Lapsi',
        '%d weitere Geschwister': '%d sisarusta lisää',
        '%d weitere Vorfahren': '%d esivanhempaa lisää',
        '%d weitere Nachkommen': '%d jälkeläistä lisää',
        '%d weitere Verbindungen': '%d yhteyttä lisää',
        'Zurück': 'Takaisin',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Hiiren rulla: muuta kokoa · vedä '
                                                                        'hiiren painikkeella: siirrä',
        'Bruder': 'Veli',
        'Geschwister': 'Sisarus',
        'Sohn': 'Poika',
        'Kind': 'Lapsi',
        'Beteiligt bei anderen': 'Osallisena muiden tapahtumissa',
        'Quellen': 'Lähteet',
        'Notizen %d': 'Muistiinpanot %d',
        'Medien %d': 'Media %d',
        'Fundstellen %d': 'Lähdeviitteet %d',
        'und %d weitere – anklicken für alle': 'ja %d lisää – napsauta nähdäksesi kaikki',
        'Quelle': 'Lähde',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Napsautus: keskelle · Kaksoisnapsautus: muokkaa',
        'Netzdiagramm': 'Verkostokaavio',
        'Kirchenbuchseite': 'Kirkonkirjan sivu',
        'Weitere Eltern': 'Muut vanhemmat',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Vedä: '
                                                                                                                                              'pyöritä '
                                                                                                                                              'palloa '
                                                                                                                                              '· '
                                                                                                                                              'Päästä '
                                                                                                                                              'irti: '
                                                                                                                                              'etummainen '
                                                                                                                                              'henkilö '
                                                                                                                                              'lukittuu '
                                                                                                                                              '· '
                                                                                                                                              'Napsautus: '
                                                                                                                                              'henkilö '
                                                                                                                                              'eteen '
                                                                                                                                              '· '
                                                                                                                                              'Kaksoisnapsautus: '
                                                                                                                                              'muokkaa '
                                                                                                                                              '· '
                                                                                                                                              'Rulla: '
                                                                                                                                              'koko',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Kaksoisnapsautus: muokkaa henkilöä (välilehti '
                                                         'Nimet)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Kaksoisnapsautus: muokkaa henkilöä (välilehti '
                                                             'Ominaisuudet)',
        'Doppelklick: Fundstelle bearbeiten': 'Kaksoisnapsautus: muokkaa lähdeviitettä',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Kaksoisnapsautus: muokkaa henkilöä (välilehti %s)',
        'Bild nicht ladbar': 'kuvaa ei voi ladata',
        'Geschwister:': 'Sisarukset:',
        'Ehe': 'Avioliitto',
        'Paten, Zeugen, Pfarrer': 'Kummit, todistajat, pappi',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '”Kummi → Kaste” = aktiivinen henkilö '
                                                                     'oli tämän henkilön kummi',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Kummit, todistajat, pappi, liitokset',
        'Tasten + − 0, Esc schließt': 'Näppäimet + − 0, Esc sulkee',
        'Verbindungen|Geschwister': 'Sisarukset',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Kaksoisnapsautus: muokkaa henkilöä '
                                                                 '(välilehti Liitokset)',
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
        'Ordner': 'Kansio',
        'Netzdiagramm öffnen': 'Avaa verkostokaavio',
        'Netzdiagramm von %s öffnen': 'Avaa verkostokaavio: %s',
        '%d weitere nicht gezeigt': '%d lisää ei näytetä',
        'Moderne Beziehungen': 'Modernit suhteet'},
 'is': {'Zur Mitte (aktive Person)': 'Á miðju (virkur einstaklingur)',
        'Zur Mitte': 'Í miðju',
        'Großansicht schließen und wieder in Gramps zeigen': 'Loka öllum skjánum og sýna aftur í Gramps',
        'Beim Öffnen groß zeigen': 'Sýna á öllum skjánum við opnun',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Sýna netið og '
                                                                                            'Sphere strax á '
                                                                                            'öllum skjánum '
                                                                                            'þegar sýnin '
                                                                                            'opnast',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Sýna á öllum skjánum '
                                                                                      '(Esc lokar, + og − '
                                                                                      'breyta stærðinni)',
        'Schrift- und Kästchengröße': 'Stærð leturs og reita',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Hversu mörg tengslaþrep '
                                                                                   'kúlan sýnir (3 fremst, '
                                                                                   'hin fyrir aftan)',
        'Zur vorherigen Hauptperson der Kugel': 'Aftur að fyrri aðalpersónu kúlunnar',
        'Kugel wieder auf die Person ausrichten': 'Snúa kúlunni aftur að einstaklingnum',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Einföld '
                                                                                                                                                      'sýn '
                                                                                                                                                      'fyrir '
                                                                                                                                                      'veikari '
                                                                                                                                                      'tölvur: '
                                                                                                                                                      'án '
                                                                                                                                                      'nets, '
                                                                                                                                                      'móðu '
                                                                                                                                                      'og '
                                                                                                                                                      'mynda. '
                                                                                                                                                      'Þegar '
                                                                                                                                                      'snúið '
                                                                                                                                                      'er '
                                                                                                                                                      'skiptir '
                                                                                                                                                      'kúlan '
                                                                                                                                                      'sjálf '
                                                                                                                                                      'yfir '
                                                                                                                                                      'í '
                                                                                                                                                      'hana '
                                                                                                                                                      'ef '
                                                                                                                                                      'þarf.',
        '%s von %s': '%s – %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Laga netið sjálfkrafa að sýnilega svæðinu',
        'Größe zurücksetzen auf 100 %': 'Endurstilla stærð á 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Veldu hvaða tengsl netið og Sphere sýna',
        'Verbindungen': 'Tengsl',
        'Ehefrau': 'Eiginkona',
        'Doppelklick: Ereignis bearbeiten': 'Tvísmella: breyta atburði',
        'Doppelklick: Familie bearbeiten': 'Tvísmella: breyta fjölskyldu',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Smella: á miðju · Tvísmella: breyta '
                                                             'einstaklingi',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Skipta yfir í tengslasýn '
                                                                                 'og sýna net þessa '
                                                                                 'einstaklings þar',
        'Einpassen': 'Laga að',
        'Mit Standardprogramm öffnen': 'Opna með sjálfgefnu forriti',
        'Schließen (Esc)': 'Loka (Esc)',
        'Wieder hier zeigen': 'Sýna hér aftur',
        'Großeltern': 'Afi og amma',
        'Karten': 'Spjöld',
        'Ansicht 1: Familie als Karten': 'Sýn 1: fjölskyldan sem spjöld',
        'Netz': 'Net',
        'Ansicht 2: Beziehungsnetz um die Person': 'Sýn 2: tengslanet umhverfis einstaklinginn',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Sýn 3: tengslakúla – snúðu með '
                                                                        'músarhnappinn niðri',
        'Klein': 'Lítil',
        'Mittel': 'Miðlungs',
        'Groß': 'Stór',
        'Stufen': 'Þrep',
        'Ausrichten': 'Rétta af',
        'Einfach': 'Einfalt',
        'Onkel': 'Föðurbróðir/móðurbróðir',
        'Tante': 'Föðursystir/móðursystir',
        'Neffe': 'Bróðursonur/systursonur',
        'Nichte': 'Bróðurdóttir/systurdóttir',
        'Schwiegervater': 'Tengdafaðir',
        'Schwiegermutter': 'Tengdamóðir',
        'Schwiegersohn': 'Tengdasonur',
        'Schwiegertochter': 'Tengdadóttir',
        'Schwager': 'Mágur',
        'Schwägerin': 'Mágkona',
        'Cousin': 'Frændi',
        'Cousine': 'Frænka',
        'aktive Person': 'virkur einstaklingur',
        'Vorfahren': 'Forfeður',
        'Nachkommen': 'Afkomendur',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Fjöldi kynslóða sem netið sýnir (mest 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Sýna eða fela bræður og systur',
        'Paten': 'Guðforeldrar',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Sýna eða fela guðforeldra (í '
                                                                           'báðar áttir)',
        'Zeugen': 'Vottar',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Sýna eða fela svaramenn og aðra votta',
        'Weitere': 'Annað',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Sýna eða fela prest, '
                                                                                    'ljósmóður, önnur '
                                                                                    'hlutverk og tengingar',
        'Vater': 'Faðir',
        'Mutter': 'Móðir',
        'Großvater': 'Afi',
        'Großmutter': 'Amma',
        'Urgroßvater': 'Langafi',
        'Urgroßmutter': 'Langamma',
        'Ururgroßvater': 'Langalangafi',
        'Ururgroßmutter': 'Langalangamma',
        'Vorfahr': 'Forfaðir',
        'Vorfahrin': 'Formóðir',
        'Enkel': 'Barnabarn',
        'Enkelin': 'Barnabarn',
        'Urenkel': 'Barnabarnabarn',
        'Urenkelin': 'Barnabarnabarn',
        'Ururenkel': 'Barnabarnabarnabarn',
        'Ururenkelin': 'Barnabarnabarnabarn',
        'Nachkomme': 'Afkomandi',
        'verknüpft': 'tengdur',
        'Schwester': 'Systir',
        'Tochter': 'Dóttir',
        'Ehemann': 'Eiginmaður',
        'Partner': 'Maki',
        'Lebensereignisse': 'Lífsatburðir',
        'Beteiligte an eigenen Ereignissen': 'Þátttakendur í eigin atburðum',
        'Weitere Namen': 'Önnur nöfn',
        'Attribute': 'Eiginleikar',
        'Verknüpfungen': 'Tengingar',
        'Verknüpft von anderen': 'Tengdur af öðrum',
        'Notizen': 'Athugasemdir',
        'Galerie': 'Myndasafn',
        'Quellenangaben': 'Heimildatilvísanir',
        'Kirchenbuchseite anzeigen': 'Sýna síðu í kirkjubók',
        'Klick: alle Einträge zeigen': 'Smella: sýna allar færslur',
        'unbekannt': 'óþekkt',
        'Person bearbeiten …': 'Breyta einstaklingi …',
        'Patenverbindungen dieser Person …': 'Guðforeldratengsl þessa einstaklings …',
        'Diese Person war nirgends Pate oder Zeuge': 'Þessi einstaklingur var aldrei guðforeldri eða vottur',
        'Patenverbindungen': 'Tengsl um guðforeldra',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'Verkfærið '
                                                                                                                                    '„Tengsl '
                                                                                                                                    'um '
                                                                                                                                    'guðforeldra“ '
                                                                                                                                    'er '
                                                                                                                                    'ekki '
                                                                                                                                    'uppsett. '
                                                                                                                                    'Það '
                                                                                                                                    'tilheyrir '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(mappa '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Sýna í Gramps',
        'kein Bild: mit Standardprogramm öffnen': 'ekki mynd: opna með sjálfgefnu forriti',
        'Großansicht': 'Allur skjárinn',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'Myndin er opin á öllum '
                                                                                'skjánum.',
        'Keine aktive Person ausgewählt.': 'Enginn virkur einstaklingur valinn.',
        'Eltern': 'Foreldrar',
        '+ Eltern hinzufügen': '+ Bæta við foreldrum',
        'Familie': 'Fjölskylda',
        '+ Partner hinzufügen': '+ Bæta við maka',
        '+ Kind': '+ Barn',
        '%d weitere Geschwister': '%d systkini til viðbótar',
        '%d weitere Vorfahren': '%d forfeður til viðbótar',
        '%d weitere Nachkommen': '%d afkomendur til viðbótar',
        '%d weitere Verbindungen': '%d tengsl til viðbótar',
        'Zurück': 'Til baka',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Músarhjól: breyta stærð · draga með '
                                                                        'músarhnappi: færa',
        'Bruder': 'Bróðir',
        'Geschwister': 'Systkini',
        'Sohn': 'Sonur',
        'Kind': 'Barn',
        'Beteiligt bei anderen': 'Þátttakandi hjá öðrum',
        'Quellen': 'Heimildir',
        'Notizen %d': 'Athugasemdir %d',
        'Medien %d': 'Miðlar %d',
        'Fundstellen %d': 'Tilvísanir %d',
        'und %d weitere – anklicken für alle': 'og %d til viðbótar – smelltu fyrir allt',
        'Quelle': 'Heimild',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Smella: á miðju · Tvísmella: breyta',
        'Netzdiagramm': 'Netrit',
        'Kirchenbuchseite': 'Síða í kirkjubók',
        'Weitere Eltern': 'Aðrir foreldrar',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Draga: '
                                                                                                                                              'snúa '
                                                                                                                                              'kúlu '
                                                                                                                                              '· '
                                                                                                                                              'Sleppa: '
                                                                                                                                              'fremsti '
                                                                                                                                              'einstaklingur '
                                                                                                                                              'festist '
                                                                                                                                              '· '
                                                                                                                                              'Smella: '
                                                                                                                                              'einstaklingur '
                                                                                                                                              'fram '
                                                                                                                                              '· '
                                                                                                                                              'Tvísmella: '
                                                                                                                                              'breyta '
                                                                                                                                              '· '
                                                                                                                                              'Hjól: '
                                                                                                                                              'stærð',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Tvísmella: breyta einstaklingi (flipinn Nöfn)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Tvísmella: breyta einstaklingi (flipinn '
                                                             'Eiginleikar)',
        'Doppelklick: Fundstelle bearbeiten': 'Tvísmella: breyta tilvísun',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Tvísmella: breyta einstaklingi (flipinn %s)',
        'Bild nicht ladbar': 'ekki hægt að hlaða mynd',
        'Geschwister:': 'Systkini:',
        'Ehe': 'Hjónaband',
        'Paten, Zeugen, Pfarrer': 'Guðforeldrar, vottar, prestur',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '„Guðforeldri → Skírn“ = virki '
                                                                     'einstaklingurinn var guðforeldri þessa '
                                                                     'einstaklings',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Guðforeldrar, vottar, prestur, tengingar',
        'Tasten + − 0, Esc schließt': 'Lyklar + − 0, Esc lokar',
        'Verbindungen|Geschwister': 'Systkini',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Tvísmella: breyta einstaklingi (flipinn '
                                                                 'Tengingar)',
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
        'Ordner': 'Mappa',
        'Netzdiagramm öffnen': 'Opna netrit',
        'Netzdiagramm von %s öffnen': 'Opna netrit: %s',
        '%d weitere nicht gezeigt': '%d til viðbótar ekki sýnd',
        'Moderne Beziehungen': 'Nútímaleg tengsl'},
 'pt': {'Zur Mitte (aktive Person)': 'Para o centro (pessoa ativa)',
        'Zur Mitte': 'Para o centro',
        'Großansicht schließen und wieder in Gramps zeigen': 'Fechar o ecrã inteiro e mostrar de novo no '
                                                             'Gramps',
        'Beim Öffnen groß zeigen': 'Mostrar em ecrã inteiro ao abrir',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Mostrar a rede '
                                                                                            'e Sphere no '
                                                                                            'ecrã inteiro '
                                                                                            'logo ao abrir a '
                                                                                            'vista',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Mostrar no ecrã '
                                                                                      'inteiro (Esc fecha, + '
                                                                                      'e − mudam o tamanho)',
        'Schrift- und Kästchengröße': 'Tamanho da letra e das caixas',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Quantos níveis de '
                                                                                   'ligações a esfera mostra '
                                                                                   '(3 à frente, o resto '
                                                                                   'atrás)',
        'Zur vorherigen Hauptperson der Kugel': 'Voltar à pessoa principal anterior da esfera',
        'Kugel wieder auf die Person ausrichten': 'Voltar a orientar a esfera para a pessoa',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Visualização '
                                                                                                                                                      'simples '
                                                                                                                                                      'para '
                                                                                                                                                      'computadores '
                                                                                                                                                      'mais '
                                                                                                                                                      'fracos: '
                                                                                                                                                      'sem '
                                                                                                                                                      'grelha, '
                                                                                                                                                      'desfoque '
                                                                                                                                                      'nem '
                                                                                                                                                      'fotos. '
                                                                                                                                                      'Ao '
                                                                                                                                                      'rodar, '
                                                                                                                                                      'a '
                                                                                                                                                      'esfera '
                                                                                                                                                      'muda '
                                                                                                                                                      'automaticamente '
                                                                                                                                                      'para '
                                                                                                                                                      'ela '
                                                                                                                                                      'quando '
                                                                                                                                                      'necessário.',
        '%s von %s': '%s de %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Ajustar a rede automaticamente à área '
                                                               'visível',
        'Größe zurücksetzen auf 100 %': 'Repor o tamanho para 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Escolher que ligações a rede e Sphere mostram',
        'Verbindungen': 'Ligações',
        'Ehefrau': 'Esposa',
        'Doppelklick: Ereignis bearbeiten': 'Duplo clique: editar evento',
        'Doppelklick: Familie bearbeiten': 'Duplo clique: editar família',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Clique: para o centro · duplo clique: editar '
                                                             'pessoa',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Mudar para a vista de '
                                                                                 'relações e mostrar aí a '
                                                                                 'rede desta pessoa',
        'Einpassen': 'Ajustar',
        'Mit Standardprogramm öffnen': 'Abrir com o programa predefinido',
        'Schließen (Esc)': 'Fechar (Esc)',
        'Wieder hier zeigen': 'Mostrar aqui de novo',
        'Großeltern': 'Avós',
        'Karten': 'Cartões',
        'Ansicht 1: Familie als Karten': 'Vista 1: família em cartões',
        'Netz': 'Rede',
        'Ansicht 2: Beziehungsnetz um die Person': 'Vista 2: rede de relações em torno da pessoa',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Vista 3: esfera de relações – rodar '
                                                                        'com o botão do rato premido',
        'Klein': 'Pequeno',
        'Mittel': 'Médio',
        'Groß': 'Grande',
        'Stufen': 'Níveis',
        'Ausrichten': 'Realinhar',
        'Einfach': 'Simples',
        'Onkel': 'Tio',
        'Tante': 'Tia',
        'Neffe': 'Sobrinho',
        'Nichte': 'Sobrinha',
        'Schwiegervater': 'Sogro',
        'Schwiegermutter': 'Sogra',
        'Schwiegersohn': 'Genro',
        'Schwiegertochter': 'Nora',
        'Schwager': 'Cunhado',
        'Schwägerin': 'Cunhada',
        'Cousin': 'Primo',
        'Cousine': 'Prima',
        'aktive Person': 'pessoa ativa',
        'Vorfahren': 'Antepassados',
        'Nachkommen': 'Descendentes',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Número de gerações mostradas na rede (no '
                                                               'máximo 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Mostrar ou ocultar irmãos e irmãs',
        'Paten': 'Padrinhos',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Mostrar ou ocultar padrinhos e '
                                                                           'madrinhas (nos dois sentidos)',
        'Zeugen': 'Testemunhas',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Mostrar ou ocultar testemunhas de casamento '
                                                               'e outras testemunhas',
        'Weitere': 'Outros',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Mostrar ou ocultar '
                                                                                    'padre, parteira, outros '
                                                                                    'papéis e associações',
        'Vater': 'Pai',
        'Mutter': 'Mãe',
        'Großvater': 'Avô',
        'Großmutter': 'Avó',
        'Urgroßvater': 'Bisavô',
        'Urgroßmutter': 'Bisavó',
        'Ururgroßvater': 'Trisavô',
        'Ururgroßmutter': 'Trisavó',
        'Vorfahr': 'Antepassado',
        'Vorfahrin': 'Antepassada',
        'Enkel': 'Neto',
        'Enkelin': 'Neta',
        'Urenkel': 'Bisneto',
        'Urenkelin': 'Bisneta',
        'Ururenkel': 'Trineto',
        'Ururenkelin': 'Trineta',
        'Nachkomme': 'Descendente',
        'verknüpft': 'associado',
        'Schwester': 'Irmã',
        'Tochter': 'Filha',
        'Ehemann': 'Marido',
        'Partner': 'Parceiro',
        'Lebensereignisse': 'Acontecimentos da vida',
        'Beteiligte an eigenen Ereignissen': 'Participantes nos próprios eventos',
        'Weitere Namen': 'Outros nomes',
        'Attribute': 'Atributos',
        'Verknüpfungen': 'Associações',
        'Verknüpft von anderen': 'Associado por outros',
        'Notizen': 'Notas',
        'Galerie': 'Galeria',
        'Quellenangaben': 'Citações de fontes',
        'Kirchenbuchseite anzeigen': 'Mostrar página do registo paroquial',
        'Klick: alle Einträge zeigen': 'Clique: mostrar todas as entradas',
        'unbekannt': 'desconhecido',
        'Person bearbeiten …': 'Editar pessoa …',
        'Patenverbindungen dieser Person …': 'Ligações por padrinhos desta pessoa …',
        'Diese Person war nirgends Pate oder Zeuge': 'Esta pessoa nunca foi padrinho nem testemunha',
        'Patenverbindungen': 'Ligações por padrinhos',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'A '
                                                                                                                                    'ferramenta '
                                                                                                                                    '«Ligações '
                                                                                                                                    'por '
                                                                                                                                    'padrinhos» '
                                                                                                                                    'não '
                                                                                                                                    'está '
                                                                                                                                    'instalada. '
                                                                                                                                    'Faz '
                                                                                                                                    'parte '
                                                                                                                                    'da '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(pasta '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Mostrar no Gramps',
        'kein Bild: mit Standardprogramm öffnen': 'não é imagem: abrir com o programa predefinido',
        'Großansicht': 'Ecrã inteiro',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'A imagem está aberta em '
                                                                                'ecrã inteiro.',
        'Keine aktive Person ausgewählt.': 'Nenhuma pessoa ativa selecionada.',
        'Eltern': 'Pais',
        '+ Eltern hinzufügen': '+ Adicionar pais',
        'Familie': 'Família',
        '+ Partner hinzufügen': '+ Adicionar parceiro',
        '+ Kind': '+ Filho',
        '%d weitere Geschwister': 'mais %d irmãos',
        '%d weitere Vorfahren': 'mais %d antepassados',
        '%d weitere Nachkommen': 'mais %d descendentes',
        '%d weitere Verbindungen': 'mais %d ligações',
        'Zurück': 'Voltar',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Roda do rato: alterar tamanho · com '
                                                                        'o botão premido: deslocar',
        'Bruder': 'Irmão',
        'Geschwister': 'Irmão/irmã',
        'Sohn': 'Filho',
        'Kind': 'Filho/a',
        'Beteiligt bei anderen': 'Participação em eventos de outros',
        'Quellen': 'Fontes',
        'Notizen %d': 'Notas %d',
        'Medien %d': 'Multimédia %d',
        'Fundstellen %d': 'Citações %d',
        'und %d weitere – anklicken für alle': 'e mais %d – clique para ver todos',
        'Quelle': 'Fonte',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Clique: para o centro · duplo clique: editar',
        'Netzdiagramm': 'Diagrama de rede',
        'Kirchenbuchseite': 'Página do registo paroquial',
        'Weitere Eltern': 'Outros pais',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Arrastar: '
                                                                                                                                              'rodar '
                                                                                                                                              'a '
                                                                                                                                              'esfera '
                                                                                                                                              '· '
                                                                                                                                              'soltar: '
                                                                                                                                              'a '
                                                                                                                                              'pessoa '
                                                                                                                                              'da '
                                                                                                                                              'frente '
                                                                                                                                              'encaixa '
                                                                                                                                              '· '
                                                                                                                                              'clique: '
                                                                                                                                              'trazer '
                                                                                                                                              'pessoa '
                                                                                                                                              'para '
                                                                                                                                              'a '
                                                                                                                                              'frente '
                                                                                                                                              '· '
                                                                                                                                              'duplo '
                                                                                                                                              'clique: '
                                                                                                                                              'editar '
                                                                                                                                              '· '
                                                                                                                                              'roda: '
                                                                                                                                              'tamanho',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Duplo clique: editar pessoa (separador Nomes)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Duplo clique: editar pessoa (separador '
                                                             'Atributos)',
        'Doppelklick: Fundstelle bearbeiten': 'Duplo clique: editar citação',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Duplo clique: editar pessoa (separador %s)',
        'Bild nicht ladbar': 'não foi possível carregar a imagem',
        'Geschwister:': 'Irmãos:',
        'Ehe': 'Casamento',
        'Paten, Zeugen, Pfarrer': 'Padrinhos, testemunhas, padre',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '«Padrinho → Batismo» = a pessoa ativa '
                                                                     'foi padrinho desta pessoa',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Padrinhos, testemunhas, padre, associações',
        'Tasten + − 0, Esc schließt': 'Teclas + − 0, Esc fecha',
        'Verbindungen|Geschwister': 'Irmãos',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Duplo clique: editar pessoa (separador '
                                                                 'Associações)',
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
        'Ordner': 'Pasta',
        'Netzdiagramm öffnen': 'Abrir diagrama de rede',
        'Netzdiagramm von %s öffnen': 'Abrir diagrama de rede de %s',
        '%d weitere nicht gezeigt': 'mais %d não mostrados',
        'Moderne Beziehungen': 'Relações modernas'},
 'hu': {'Zur Mitte (aktive Person)': 'Középre (aktív személy)',
        'Zur Mitte': 'Középre',
        'Großansicht schließen und wieder in Gramps zeigen': 'Teljes képernyő bezárása és megjelenítés újra '
                                                             'a Grampsban',
        'Beim Öffnen groß zeigen': 'Megnyitáskor teljes képernyőn',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'A háló és a '
                                                                                            'Sphere azonnal '
                                                                                            'teljes '
                                                                                            'képernyőn, '
                                                                                            'amikor a nézet '
                                                                                            'megnyílik',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Megjelenítés a teljes '
                                                                                      'képernyőn (Esc bezár, '
                                                                                      '+ és − méretez)',
        'Schrift- und Kästchengröße': 'Betű- és dobozméret',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Hány kapcsolati szintet '
                                                                                   'mutat a gömb (elöl 3, '
                                                                                   'mögötte a többi)',
        'Zur vorherigen Hauptperson der Kugel': 'Vissza a gömb előző központi személyéhez',
        'Kugel wieder auf die Person ausrichten': 'A gömb visszafordítása a személyre',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Egyszerű '
                                                                                                                                                      'megjelenítés '
                                                                                                                                                      'gyengébb '
                                                                                                                                                      'gépekhez: '
                                                                                                                                                      'rács, '
                                                                                                                                                      'elmosás '
                                                                                                                                                      'és '
                                                                                                                                                      'fényképek '
                                                                                                                                                      'nélkül. '
                                                                                                                                                      'Forgatáskor '
                                                                                                                                                      'a '
                                                                                                                                                      'gömb '
                                                                                                                                                      'szükség '
                                                                                                                                                      'esetén '
                                                                                                                                                      'magától '
                                                                                                                                                      'átvált '
                                                                                                                                                      'rá.',
        '%s von %s': '%s / %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'A háló automatikus igazítása a látható '
                                                               'területhez',
        'Größe zurücksetzen auf 100 %': 'Méret visszaállítása 100 %-ra',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Válaszd ki, mely kapcsolatokat mutasson a '
                                                              'háló és a Sphere',
        'Verbindungen': 'Kapcsolatok',
        'Ehefrau': 'Feleség',
        'Doppelklick: Ereignis bearbeiten': 'Dupla kattintás: esemény szerkesztése',
        'Doppelklick: Familie bearbeiten': 'Dupla kattintás: család szerkesztése',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Kattintás: középre · dupla kattintás: személy '
                                                             'szerkesztése',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Váltás a kapcsolatnézetre, '
                                                                                 'és a személy hálójának '
                                                                                 'megjelenítése ott',
        'Einpassen': 'Igazítás',
        'Mit Standardprogramm öffnen': 'Megnyitás az alapértelmezett programmal',
        'Schließen (Esc)': 'Bezárás (Esc)',
        'Wieder hier zeigen': 'Megjelenítés újra itt',
        'Großeltern': 'Nagyszülők',
        'Karten': 'Kártyák',
        'Ansicht 1: Familie als Karten': '1. nézet: család kártyákként',
        'Netz': 'Háló',
        'Ansicht 2: Beziehungsnetz um die Person': '2. nézet: kapcsolati háló a személy körül',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': '3. nézet: kapcsolati gömb – '
                                                                        'forgatás lenyomott egérgombbal',
        'Klein': 'Kicsi',
        'Mittel': 'Közepes',
        'Groß': 'Nagy',
        'Stufen': 'Szintek',
        'Ausrichten': 'Igazítás',
        'Einfach': 'Egyszerű',
        'Onkel': 'Nagybácsi',
        'Tante': 'Nagynéni',
        'Neffe': 'Unokaöcs',
        'Nichte': 'Unokahúg',
        'Schwiegervater': 'Após',
        'Schwiegermutter': 'Anyós',
        'Schwiegersohn': 'Vő',
        'Schwiegertochter': 'Meny',
        'Schwager': 'Sógor',
        'Schwägerin': 'Sógornő',
        'Cousin': 'Unokatestvér',
        'Cousine': 'Unokatestvér',
        'aktive Person': 'aktív személy',
        'Vorfahren': 'Felmenők',
        'Nachkommen': 'Leszármazottak',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'A hálóban megjelenített nemzedékek száma '
                                                               '(legfeljebb 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Fivérek és nővérek megjelenítése vagy elrejtése',
        'Paten': 'Keresztszülők',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Keresztszülők megjelenítése vagy '
                                                                           'elrejtése (mindkét irányban)',
        'Zeugen': 'Tanúk',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Esküvői tanúk és más tanúk megjelenítése '
                                                               'vagy elrejtése',
        'Weitere': 'Egyebek',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Pap, bába, más szerepek '
                                                                                    'és kapcsolások '
                                                                                    'megjelenítése vagy '
                                                                                    'elrejtése',
        'Vater': 'Apa',
        'Mutter': 'Anya',
        'Großvater': 'Nagyapa',
        'Großmutter': 'Nagyanya',
        'Urgroßvater': 'Dédapa',
        'Urgroßmutter': 'Dédanya',
        'Ururgroßvater': 'Ükapa',
        'Ururgroßmutter': 'Ükanya',
        'Vorfahr': 'Felmenő',
        'Vorfahrin': 'Felmenő',
        'Enkel': 'Unoka',
        'Enkelin': 'Unoka',
        'Urenkel': 'Dédunoka',
        'Urenkelin': 'Dédunoka',
        'Ururenkel': 'Ükunoka',
        'Ururenkelin': 'Ükunoka',
        'Nachkomme': 'Leszármazott',
        'verknüpft': 'kapcsolódó',
        'Schwester': 'Lánytestvér',
        'Tochter': 'Lány',
        'Ehemann': 'Férj',
        'Partner': 'Partner',
        'Lebensereignisse': 'Életesemények',
        'Beteiligte an eigenen Ereignissen': 'Résztvevők a saját eseményeken',
        'Weitere Namen': 'További nevek',
        'Attribute': 'Jellemzők',
        'Verknüpfungen': 'Kapcsolatok',
        'Verknüpft von anderen': 'Mások által kapcsolva',
        'Notizen': 'Jegyzetek',
        'Galerie': 'Galéria',
        'Quellenangaben': 'Forráshivatkozások',
        'Kirchenbuchseite anzeigen': 'Anyakönyvi oldal megjelenítése',
        'Klick: alle Einträge zeigen': 'Kattintás: minden bejegyzés',
        'unbekannt': 'ismeretlen',
        'Person bearbeiten …': 'Személy szerkesztése …',
        'Patenverbindungen dieser Person …': 'E személy keresztszülői kapcsolatai …',
        'Diese Person war nirgends Pate oder Zeuge': 'Ez a személy sehol sem volt keresztszülő vagy tanú',
        'Patenverbindungen': 'Keresztszülői kapcsolatok',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'A '
                                                                                                                                    '„Keresztszülői '
                                                                                                                                    'kapcsolatok” '
                                                                                                                                    'eszköz '
                                                                                                                                    'nincs '
                                                                                                                                    'telepítve. '
                                                                                                                                    'A '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    'része '
                                                                                                                                    '(Werkzeug_Patenverbindungen '
                                                                                                                                    'mappa).',
        'In Gramps zeigen': 'Megjelenítés a Grampsban',
        'kein Bild: mit Standardprogramm öffnen': 'nem kép: megnyitás az alapértelmezett programmal',
        'Großansicht': 'Teljes képernyő',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'A kép teljes képernyőn van '
                                                                                'megnyitva.',
        'Keine aktive Person ausgewählt.': 'Nincs kiválasztott aktív személy.',
        'Eltern': 'Szülők',
        '+ Eltern hinzufügen': '+ Szülők hozzáadása',
        'Familie': 'Család',
        '+ Partner hinzufügen': '+ Partner hozzáadása',
        '+ Kind': '+ Gyermek',
        '%d weitere Geschwister': 'további %d testvér',
        '%d weitere Vorfahren': 'további %d felmenő',
        '%d weitere Nachkommen': 'további %d leszármazott',
        '%d weitere Verbindungen': 'további %d kapcsolat',
        'Zurück': 'Vissza',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Egérgörgő: méret · lenyomott '
                                                                        'egérgombbal: mozgatás',
        'Bruder': 'Fiútestvér',
        'Geschwister': 'Testvér',
        'Sohn': 'Fiú',
        'Kind': 'Gyermek',
        'Beteiligt bei anderen': 'Részvétel mások eseményein',
        'Quellen': 'Források',
        'Notizen %d': 'Jegyzetek %d',
        'Medien %d': 'Média %d',
        'Fundstellen %d': 'Hivatkozások %d',
        'und %d weitere – anklicken für alle': 'és további %d – kattintson az összeshez',
        'Quelle': 'Forrás',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Kattintás: középre · dupla kattintás: szerkesztés',
        'Netzdiagramm': 'Hálódiagram',
        'Kirchenbuchseite': 'Anyakönyvi oldal',
        'Weitere Eltern': 'További szülők',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Húzás: '
                                                                                                                                              'gömb '
                                                                                                                                              'forgatása '
                                                                                                                                              '· '
                                                                                                                                              'elengedés: '
                                                                                                                                              'a '
                                                                                                                                              'legelső '
                                                                                                                                              'személy '
                                                                                                                                              'beugrik '
                                                                                                                                              '· '
                                                                                                                                              'kattintás: '
                                                                                                                                              'személy '
                                                                                                                                              'előre '
                                                                                                                                              '· '
                                                                                                                                              'dupla '
                                                                                                                                              'kattintás: '
                                                                                                                                              'szerkesztés '
                                                                                                                                              '· '
                                                                                                                                              'görgő: '
                                                                                                                                              'méret',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Dupla kattintás: személy szerkesztése (Nevek lap)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Dupla kattintás: személy szerkesztése '
                                                             '(Jellemzők lap)',
        'Doppelklick: Fundstelle bearbeiten': 'Dupla kattintás: hivatkozás szerkesztése',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Dupla kattintás: személy szerkesztése (%s lap)',
        'Bild nicht ladbar': 'a kép nem tölthető be',
        'Geschwister:': 'Testvérek:',
        'Ehe': 'Házasság',
        'Paten, Zeugen, Pfarrer': 'Keresztszülők, tanúk, pap',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '„Keresztszülő → Keresztelő” = az aktív '
                                                                     'személy keresztszülője volt ennek a '
                                                                     'személynek',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Keresztszülők, tanúk, pap, kapcsolatok',
        'Tasten + − 0, Esc schließt': 'Billentyűk: + − 0, Esc bezár',
        'Verbindungen|Geschwister': 'Testvérek',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Dupla kattintás: személy szerkesztése '
                                                                 '(Kapcsolatok lap)',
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
        'Ordner': 'Mappa',
        'Netzdiagramm öffnen': 'Hálódiagram megnyitása',
        'Netzdiagramm von %s öffnen': 'Hálódiagram megnyitása: %s',
        '%d weitere nicht gezeigt': 'további %d nem látható',
        'Moderne Beziehungen': 'Modern kapcsolatok'},
 'sl': {'Zur Mitte (aktive Person)': 'V sredino (aktivna oseba)',
        'Zur Mitte': 'Na sredino',
        'Großansicht schließen und wieder in Gramps zeigen': 'Zapri celoten zaslon in znova prikaži v Gramps',
        'Beim Öffnen groß zeigen': 'Ob odpiranju prikaži čez cel zaslon',
        'Netz und Sphere beim Öffnen der Ansicht gleich über den ganzen Bildschirm zeigen': 'Ob odprtju '
                                                                                            'pogleda takoj '
                                                                                            'prikaži mrežo '
                                                                                            'in Sphere čez '
                                                                                            'cel zaslon',
        'Über den ganzen Bildschirm zeigen (Esc schließt, + und − ändern die Größe)': 'Prikaži čez cel '
                                                                                      'zaslon (Esc zapre, + '
                                                                                      'in − spremenita '
                                                                                      'velikost)',
        'Schrift- und Kästchengröße': 'Velikost pisave in okvirjev',
        'Wie viele Verbindungsstufen die Kugel zeigt (vorn 3, dahinter der Rest)': 'Koliko ravni povezav '
                                                                                   'prikaže krogla (spredaj '
                                                                                   '3, zadaj ostale)',
        'Zur vorherigen Hauptperson der Kugel': 'Nazaj na prejšnjo glavno osebo krogle',
        'Kugel wieder auf die Person ausrichten': 'Kroglo znova usmeri na osebo',
        'Einfache Darstellung für schwächere PCs: ohne Gitter, Unschärfe und Fotos. Beim Drehen schaltet die Kugel bei Bedarf von selbst darauf um.': 'Preprost '
                                                                                                                                                      'prikaz '
                                                                                                                                                      'za '
                                                                                                                                                      'šibkejše '
                                                                                                                                                      'računalnike: '
                                                                                                                                                      'brez '
                                                                                                                                                      'mreže, '
                                                                                                                                                      'zameglitve '
                                                                                                                                                      'in '
                                                                                                                                                      'fotografij. '
                                                                                                                                                      'Med '
                                                                                                                                                      'vrtenjem '
                                                                                                                                                      'krogla '
                                                                                                                                                      'po '
                                                                                                                                                      'potrebi '
                                                                                                                                                      'sama '
                                                                                                                                                      'preklopi '
                                                                                                                                                      'nanj.',
        '%s von %s': '%s od %s',
        'Netz automatisch an den sichtbaren Bereich anpassen': 'Mrežo samodejno prilagodi vidnemu območju',
        'Größe zurücksetzen auf 100 %': 'Ponastavi velikost na 100 %',
        'Wählen, welche Verbindungen Netz und Sphere zeigen': 'Izberite, katere povezave prikažeta mreža in '
                                                              'Sphere',
        'Verbindungen': 'Povezave',
        'Ehefrau': 'Žena',
        'Doppelklick: Ereignis bearbeiten': 'Dvoklik: uredi dogodek',
        'Doppelklick: Familie bearbeiten': 'Dvoklik: uredi družino',
        'Klick: zur Mitte · Doppelklick: Person bearbeiten': 'Klik: v sredino · dvoklik: uredi osebo',
        'Zur Beziehungsansicht wechseln und das Netz dieser Person dort zeigen': 'Preklopi na pogled '
                                                                                 'razmerij in tam pokaži '
                                                                                 'mrežo te osebe',
        'Einpassen': 'Prilagodi',
        'Mit Standardprogramm öffnen': 'Odpri s privzetim programom',
        'Schließen (Esc)': 'Zapri (Esc)',
        'Wieder hier zeigen': 'Znova prikaži tukaj',
        'Großeltern': 'Stari starši',
        'Karten': 'Kartice',
        'Ansicht 1: Familie als Karten': 'Pogled 1: družina kot kartice',
        'Netz': 'Mreža',
        'Ansicht 2: Beziehungsnetz um die Person': 'Pogled 2: mreža odnosov okoli osebe',
        'Ansicht 3: Beziehungskugel – mit gedrückter Maustaste drehen': 'Pogled 3: krogla odnosov – vrtite s '
                                                                        'pritisnjeno miškino tipko',
        'Klein': 'Majhno',
        'Mittel': 'Srednje',
        'Groß': 'Veliko',
        'Stufen': 'Ravni',
        'Ausrichten': 'Poravnaj',
        'Einfach': 'Preprosto',
        'Onkel': 'Stric',
        'Tante': 'Teta',
        'Neffe': 'Nečak',
        'Nichte': 'Nečakinja',
        'Schwiegervater': 'Tast',
        'Schwiegermutter': 'Tašča',
        'Schwiegersohn': 'Zet',
        'Schwiegertochter': 'Snaha',
        'Schwager': 'Svak',
        'Schwägerin': 'Svakinja',
        'Cousin': 'Bratranec',
        'Cousine': 'Sestrična',
        'aktive Person': 'aktivna oseba',
        'Vorfahren': 'Predniki',
        'Nachkommen': 'Potomci',
        'So viele Generationen zeigt das Netz (höchstens 10)': 'Število generacij, prikazanih v mreži '
                                                               '(največ 10)',
        'Brüder und Schwestern zeigen oder ausblenden': 'Prikaži ali skrij brate in sestre',
        'Paten': 'Botri',
        'Paten und Patinnen zeigen oder ausblenden (in beide Richtungen)': 'Prikaži ali skrij botre (v obe '
                                                                           'smeri)',
        'Zeugen': 'Priče',
        'Trauzeugen und andere Zeugen zeigen oder ausblenden': 'Prikaži ali skrij poročne priče in druge '
                                                               'priče',
        'Weitere': 'Drugo',
        'Pfarrer, Hebamme, andere Rollen und Verknüpfungen zeigen oder ausblenden': 'Prikaži ali skrij '
                                                                                    'župnika, babico, druge '
                                                                                    'vloge in povezave',
        'Vater': 'Oče',
        'Mutter': 'Mati',
        'Großvater': 'Dedek',
        'Großmutter': 'Babica',
        'Urgroßvater': 'Praded',
        'Urgroßmutter': 'Prababica',
        'Ururgroßvater': 'Prapraded',
        'Ururgroßmutter': 'Praprababica',
        'Vorfahr': 'Prednik',
        'Vorfahrin': 'Prednica',
        'Enkel': 'Vnuk',
        'Enkelin': 'Vnukinja',
        'Urenkel': 'Pravnuk',
        'Urenkelin': 'Pravnukinja',
        'Ururenkel': 'Prapravnuk',
        'Ururenkelin': 'Prapravnukinja',
        'Nachkomme': 'Potomec',
        'verknüpft': 'povezan',
        'Schwester': 'Sestra',
        'Tochter': 'Hči',
        'Ehemann': 'Mož',
        'Partner': 'Partner',
        'Lebensereignisse': 'Življenjski dogodki',
        'Beteiligte an eigenen Ereignissen': 'Udeleženci lastnih dogodkov',
        'Weitere Namen': 'Druga imena',
        'Attribute': 'Atributi',
        'Verknüpfungen': 'Povezave',
        'Verknüpft von anderen': 'Povezano od drugih',
        'Notizen': 'Opombe',
        'Galerie': 'Galerija',
        'Quellenangaben': 'Navedbe virov',
        'Kirchenbuchseite anzeigen': 'Pokaži stran matične knjige',
        'Klick: alle Einträge zeigen': 'Klik: pokaži vse vnose',
        'unbekannt': 'neznano',
        'Person bearbeiten …': 'Uredi osebo …',
        'Patenverbindungen dieser Person …': 'Botrske povezave te osebe …',
        'Diese Person war nirgends Pate oder Zeuge': 'Ta oseba ni bila nikjer boter ali priča',
        'Patenverbindungen': 'Botrske povezave',
        'Das Werkzeug „Patenverbindungen“ ist nicht installiert. Es gehört zu Woodys-Toolbox (Ordner Werkzeug_Patenverbindungen).': 'Orodje '
                                                                                                                                    '»Botrske '
                                                                                                                                    'povezave« '
                                                                                                                                    'ni '
                                                                                                                                    'nameščeno. '
                                                                                                                                    'Je '
                                                                                                                                    'del '
                                                                                                                                    'zbirke '
                                                                                                                                    'Woodys-Toolbox '
                                                                                                                                    '(mapa '
                                                                                                                                    'Werkzeug_Patenverbindungen).',
        'In Gramps zeigen': 'Pokaži v Gramps',
        'kein Bild: mit Standardprogramm öffnen': 'ni slika: odpri s privzetim programom',
        'Großansicht': 'Celoten zaslon',
        'Das Bild ist in der Großansicht über den ganzen Bildschirm geöffnet.': 'Slika je odprta čez cel '
                                                                                'zaslon.',
        'Keine aktive Person ausgewählt.': 'Ni izbrane aktivne osebe.',
        'Eltern': 'Starši',
        '+ Eltern hinzufügen': '+ Dodaj starše',
        'Familie': 'Družina',
        '+ Partner hinzufügen': '+ Dodaj partnerja',
        '+ Kind': '+ Otrok',
        '%d weitere Geschwister': 'še %d bratov in sester',
        '%d weitere Vorfahren': 'še %d prednikov',
        '%d weitere Nachkommen': 'še %d potomcev',
        '%d weitere Verbindungen': 'še %d povezav',
        'Zurück': 'Nazaj',
        'Mausrad: Größe ändern · mit gedrückter Maustaste verschieben': 'Kolesce miške: velikost · s '
                                                                        'pritisnjeno tipko: premik',
        'Bruder': 'Brat',
        'Geschwister': 'Brat/sestra',
        'Sohn': 'Sin',
        'Kind': 'Otrok',
        'Beteiligt bei anderen': 'Udeležba pri dogodkih drugih',
        'Quellen': 'Viri',
        'Notizen %d': 'Opombe %d',
        'Medien %d': 'Mediji %d',
        'Fundstellen %d': 'Navedbe %d',
        'und %d weitere – anklicken für alle': 'in še %d – kliknite za vse',
        'Quelle': 'Vir',
        'Klick: zur Mitte · Doppelklick: bearbeiten': 'Klik: v sredino · dvoklik: uredi',
        'Netzdiagramm': 'Mrežni diagram',
        'Kirchenbuchseite': 'Stran matične knjige',
        'Weitere Eltern': 'Drugi starši',
        'Ziehen: Kugel drehen · Loslassen: vorderste Person rastet ein · Klick: Person nach vorn · Doppelklick: bearbeiten · Mausrad: Größe': 'Vlečenje: '
                                                                                                                                              'vrtenje '
                                                                                                                                              'krogle '
                                                                                                                                              '· '
                                                                                                                                              'spust: '
                                                                                                                                              'sprednja '
                                                                                                                                              'oseba '
                                                                                                                                              'se '
                                                                                                                                              'zaskoči '
                                                                                                                                              '· '
                                                                                                                                              'klik: '
                                                                                                                                              'oseba '
                                                                                                                                              'naprej '
                                                                                                                                              '· '
                                                                                                                                              'dvoklik: '
                                                                                                                                              'urejanje '
                                                                                                                                              '· '
                                                                                                                                              'kolesce: '
                                                                                                                                              'velikost',
        'Doppelklick: Person bearbeiten (Reiter Namen)': 'Dvoklik: uredi osebo (zavihek Imena)',
        'Doppelklick: Person bearbeiten (Reiter Attribute)': 'Dvoklik: uredi osebo (zavihek Atributi)',
        'Doppelklick: Fundstelle bearbeiten': 'Dvoklik: uredi navedbo',
        'Doppelklick: Person bearbeiten (Reiter %s)': 'Dvoklik: uredi osebo (zavihek %s)',
        'Bild nicht ladbar': 'slike ni mogoče naložiti',
        'Geschwister:': 'Bratje in sestre:',
        'Ehe': 'Zakon',
        'Paten, Zeugen, Pfarrer': 'Botri, priče, duhovnik',
        '„Pate → Taufe“ = aktive Person war Pate bei dieser Person': '»Boter → Krst« = aktivna oseba je bila '
                                                                     'boter tej osebi',
        'Paten, Zeugen, Pfarrer, Verknüpfungen': 'Botri, priče, duhovnik, povezave',
        'Tasten + − 0, Esc schließt': 'Tipke + − 0, Esc zapre',
        'Verbindungen|Geschwister': 'Sorojenci',
        'Doppelklick: Person bearbeiten (Reiter Verknüpfungen)': 'Dvoklik: uredi osebo (zavihek Povezave)',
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
        'Ordner': 'Mapa',
        'Netzdiagramm öffnen': 'Odpri mrežni diagram',
        'Netzdiagramm von %s öffnen': 'Odpri mrežni diagram: %s',
        '%d weitere nicht gezeigt': 'še %d ni prikazanih',
        'Moderne Beziehungen': 'Sodobni odnosi'}}
