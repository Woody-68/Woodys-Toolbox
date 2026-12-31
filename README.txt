Woodys-Toolbox – add-ons for Gramps 5.2 / 6.0 / 6.1
=============================================
Windows, Linux, macOS · 16 languages (follows the Gramps language setting):
German, English, French, Dutch, Polish, Czech, Italian, Spanish, Swedish,
Danish, Norwegian, Finnish, Icelandic, Portuguese, Hungarian, Slovenian

IMPORTANT – BACK UP FIRST
Before installing or trying these add-ons, make a backup of your family
tree (Family Trees › Make Backup… or Export to a .gramps file).
Some functions write to your database (notes, tags, tag colours; the
Parish Register Assistant creates people, "Find duplicate people" merges
them; "Ortshierarchie" changes and merges places).
These add-ons are provided as they are, without any warranty. To the extent
permitted by law, the author accepts no liability for any data loss or
other damage resulting from their use.

CONTENTS
plugins/
  Beziehungsansicht_Modern    Relationships › view "Modern view"
                              Three display modes: Cards, Network (up to 10
                              generations) and a rotatable 3D Sphere.
                              Gramplet "Events and sources" in the
                              sidebar: events, godparents, witnesses,
                              sources, parish register pages.
                              Thread back to the start person (color can
                              be chosen, can be switched off), names in
                              the color of their tags.
                              Also: view "Sphere" under Charts.
                              Menu "Links": show or hide siblings,
                              godparents and witnesses one by one.
                              Network and Sphere open full screen
                              (Esc closes, + and - zoom).
  Gramplet_Ereigniskarte      Gramplet "Event map": all events of the
                              active person on a map, connected as a life
                              path. Needs osmgpsmap (Geography view).
  Themen_Werkstatt            Tools › Woodys Toolbox › "Theme workshop":
                              themes with preview, own theme (separate
                              light and dark colours), automatic light/dark, default font per theme, tag
                              colours readable in dark themes, icons
                              matching each theme (can be switched off),
                              your own pictures as icons.
  Werkzeug_Patenverbindungen  Tools › Woodys Toolbox ›
                              "Godparent connections": families sharing a
                              godparent or witness, connections between
                              them via ancestors, descendants and
                              marriages, weighted hints (★–★★★), family
                              tree as PNG, research note and tag, and a
                              godparent network of a whole place.
  Diagramm_Eichenstammbaum    Charts › view "Family tree": the family
                              tree painted as a tree (oak, cherry, pine,
                              bamboo and other styles). Male line in
                              the trunk, siblings with their families on
                              the branches. Choosable progenitor and end
                              person, tablets (shield, parchment, scroll,
                              card), banner shapes, tree shape from almost
                              regular to very gnarled. Save as PNG, PDF or
                              SVG. Read-only, never writes to your tree.
                              Also: Tools › Woodys Toolbox › "Family tree"
                              (jumps to the view under Charts).
  Kirchenbuch_Assistent       Tools › Woodys Toolbox › "Parish Register
                              Assistant": transcribed parish registers
                              (Excel, CSV, OpenDocument) into Gramps.
                              Page image (pictures or PDF) next to the
                              table, matching with your family tree,
                              writes people, families, godparents,
                              sources and page images (kept in the Gramps
                              media folder, one subfolder per source).
                              Work state is saved automatically.
                              Also reads a house book from a prepared
                              Excel table (German only).
                              Tools › Woodys Toolbox › "Find duplicate
                              people": find, compare and merge
                              duplicates, one by one or many at once.
  Ortshierarchie              Tools › Woodys Toolbox › "Ortshierarchie"
                              (place hierarchy, in English and German):
                              dated enclosing places from GOV and German
                              Wikipedia, checks existing hierarchies,
                              finds and merges duplicate places. Changes
                              only what you tick.
themes/                       24 colour themes (light and dark).
                              Needs the Gramps add-on "Themes".
Themen-Vorschau/              Preview images of all themes.

INSTALLATION
1. Back up your family tree (see above).
2. Close Gramps.
3. Windows: run Installieren.bat
   Linux / macOS: run installieren.sh  (sh installieren.sh)
   The script copies the plugins into your Gramps plugin folder and the
   themes into your themes folder.
4. Start Gramps.

QUICK START
- Modern view: Relationships › choose "Modern view" in the toolbar ›
  switch between Cards, Network and Sphere at the top.
  Right-click a person: edit, move to centre, godparent connections.
- Sphere: drag to rotate · click a person to bring them to the front ·
  double-click to edit · mouse wheel to zoom.
- Event map: "Modern view" puts it into the bottom bar. In other views, add
  the gramplet "Event map" to the bottom bar or sidebar.
- Theme workshop: Tools › Woodys Toolbox › "Theme workshop" › click a card.
  The icons change along with the theme; tab "Icons" lets you keep one set
  or go back to the original Gramps icons. Tab "Own icons": load your own
  pictures and assign them to any icon.
- Parish Register Assistant: Tools › Woodys Toolbox › open a table,
  choose the page images, match with your tree, then write.
- Godparent connections: Tools › Woodys Toolbox ›
  "Godparent connections" › pick a person (or "Search all godparents") ›
  click a family pair to see the tree and hints.
  Tab "Godparent network of a place": choose a place and period.
  Roles are recognised from the event role name (Godparent, Godfather,
  Pate, Patin, Witness, Trauzeuge, … and the Gramps role "Witness").

Every plugin has a button "About …" showing version, authors and licence
(Parish Register Assistant and Ortshierarchie: in their settings).

Most plugin folders also contain a detailed LIESMICH.txt (in German).
Written with the help of an AI assistant (Claude).
Feedback and translation corrections are welcome.
