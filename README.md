# Woodys Toolbox – Erweiterungen für Gramps

Sieben Plugins und 24 Farbthemen für das Ahnenforschungsprogramm [Gramps](https://gramps-project.org).
Geprüft unter Windows mit Gramps 6.0.8, 6.1 (Beta) und 5.2.4.

*English: see [README.txt](README.txt). The plugins are available in 16 languages, “Ortshierarchie” in English and German. Each plugin folder contains an English README.md.*

![Netzansicht einer Familie](bilder/2_Modern_view_Network.png)

## Was ist dabei?

| Plugin | Wofür | In Gramps zu finden unter |
|---|---|---|
| **Beziehungsansicht Modern** | Familie als Karten, Netz oder drehbare Kugel | Beziehungen › „Modern view“, Diagramme › „Sphere“ |
| **Ereigniskarte** | Alle Ereignisse einer Person auf der Landkarte | Gramplet in der unteren Leiste |
| **Stammbaum** | Stammbaum als Eiche, Kirsche, Kiefer und mehr, speicherbar als PNG, PDF oder SVG | Diagramme › „Stammbaum“ |
| **Patenverbindungen** | Familien mit denselben Paten oder Trauzeugen finden | Werkzeuge › Woodys Toolbox |
| **Kirchenbuch Assistent** | Abgeschriebene Kirchenbücher übernehmen, doppelte Personen suchen | Werkzeuge › Woodys Toolbox |
| **Ortshierarchie** | Zeitlich richtige Oberorte aus GOV und Wikipedia, doppelte Orte | Werkzeuge › Woodys Toolbox |
| **Themen-Werkstatt** | Aussehen von Gramps wählen und selbst gestalten | Werkzeuge › Woodys Toolbox |

![Stammbaum](bilder/9_Family_tree.jpg)

Die Bilder zeigen nur erfundene Personen und den Beispielstammbaum von Gramps.
Mehr steht in [INHALT.txt](INHALT.txt) und in der `LIESMICH.txt` der Plugins.

## Vorher sichern

**Bitte vor der Installation und vor dem Ausprobieren eine Sicherung des Stammbaums anlegen**
(Stammbäume › Sicherung erstellen …). Einige Werkzeuge ändern die Datenbank.
Die Erweiterungen werden so bereitgestellt, wie sie sind, ohne jede Gewähr.

## Installieren

### In Gramps, über die Erweiterungsverwaltung

1. Bearbeiten › Erweiterungsverwaltung … › **Projekte** öffnen und auf das Plus klicken.
2. Projektname `Woodys Toolbox`, dazu die URL für deine Gramps-Version eintragen:

   - Gramps 6.1: `https://raw.githubusercontent.com/Woody-68/Woodys-Toolbox/main/gramps61`
   - Gramps 6.0: `https://raw.githubusercontent.com/Woody-68/Woodys-Toolbox/main/gramps60`
   - Gramps 5.2: `https://raw.githubusercontent.com/Woody-68/Woodys-Toolbox/main/gramps52`

3. Im Reiter **Erweiterungen** das Projekt wählen, auf **Installieren** klicken und Gramps neu starten.

*In Gramps: Edit › Addon Manager… › Projects › plus button, enter the URL for your version, then install from the Addons tab.*

Die 24 Farbthemen kommen auf diesem Weg nicht mit, dafür gibt es das ZIP. Der Link ist nur für Gramps gedacht,
im Browser zeigt er eine Fehlerseite.

### Alles zusammen als ZIP, mit den Themen

1. Oben auf **Code › Download ZIP** klicken und die Datei entpacken.
2. Gramps schließen.
3. Windows: Doppelklick auf `Installieren.bat`. Linux und macOS: im Terminal `sh installieren.sh`.
4. Gramps wieder starten.

Die Installationsdatei versorgt jede gefundene Gramps-Version (5.2, 6.0 und 6.1).

## Lizenz und Quellen

GNU General Public License, Version 2 oder später, siehe [LICENSE](LICENSE).
Copyright © 2026 Stefan Fleischmann, mitentwickelt mit Claude (Anthropic).

Enthaltene fremde Daten und Bilder:
- Hintergründe im Stammbaum: mit KI gemalt (Stable Diffusion XL), Nachweis in [LIESMICH.txt](plugins/Diagramm_Eichenstammbaum/LIESMICH.txt)
- Geschichtskarte in der Ortshierarchie: Cliopatria 0.2.2, Seshat Global History Databank,
  J. S. Bennett u. a. (2025), <https://doi.org/10.1038/s41597-025-04516-9>,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), verändert, siehe
  [LIESMICH.txt](plugins/Ortshierarchie/LIESMICH.txt)
- Lebensdaten von Gebieten und deutsche Namen: Wikidata, CC0
