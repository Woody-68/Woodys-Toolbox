#!/bin/sh
# ------------------------------------------------------------------
#  Installation von Woodys-Toolbox (Linux und macOS)
#  Aufruf im Terminal:   sh installieren.sh
#  Gramps vorher schließen!
# ------------------------------------------------------------------
HIER="$(cd "$(dirname "$0")" && pwd)"
PLUGINS="Beziehungsansicht_Modern Gramplet_Ereigniskarte Themen_Werkstatt Werkzeug_Patenverbindungen Diagramm_Eichenstammbaum Kirchenbuch_Assistent Ortshierarchie"
ALT="GrampsModern ThemenWerkstatt KirchenbuchWerkzeuge ThemenSchrift ModerneBeziehungen ModernesAussehen"
FLATPAK="$HOME/.var/app/org.gramps_project.Gramps"

echo
echo " Woodys-Toolbox wird installiert ... (Gramps muss geschlossen sein)"
echo

uebernehmen() {  # Einstellungen aus alten Ordnern übernehmen
    von="$1"; nach="$2"; datei="$3"
    if [ -f "$von/$datei" ] && [ ! -f "$nach/$datei" ]; then cp "$von/$datei" "$nach/"; fi
}

install_plugins() {
    ziel="$1"
    echo " Plugins nach $ziel"
    mkdir -p "$ziel"
    for p in $PLUGINS; do
        mkdir -p "$ziel/$p"
        cp -R "$HIER/plugins/$p/." "$ziel/$p/"
    done
    uebernehmen "$ziel/GrampsModern" "$ziel/Beziehungsansicht_Modern" einstellungen.json
    uebernehmen "$ziel/GrampsModern" "$ziel/Beziehungsansicht_Modern" ereigniskarte_eingerichtet.txt
    uebernehmen "$ziel/ThemenWerkstatt" "$ziel/Themen_Werkstatt" einstellungen.json
    for f in "$ziel"/ThemenWerkstatt/etikettfarben_*.json; do
        [ -f "$f" ] && cp "$f" "$ziel/Themen_Werkstatt/"
    done
    for a in $ALT; do
        if [ -d "$ziel/$a" ]; then
            rm -rf "$ziel/$a"
            echo "   alter Ordner $a entfernt"
        fi
    done
}

gefunden=0
OLDIFS="$IFS"; IFS='
'
for basis in $(printf '%s\n' "$HOME/Library/Application Support/gramps" "${XDG_DATA_HOME:-$HOME/.local/share}/gramps" "$HOME/.gramps" "$FLATPAK/data/gramps"); do
    for v in gramps52 gramps60 gramps61 gramps62; do
        if [ -d "$basis/$v" ]; then
            gefunden=1
            IFS="$OLDIFS"; install_plugins "$basis/$v/plugins"; IFS='
'
        fi
    done
done
IFS="$OLDIFS"

if [ "$gefunden" = 0 ]; then
    if [ "$(uname)" = "Darwin" ]; then
        standard="$HOME/Library/Application Support/gramps/gramps60/plugins"
    else
        standard="${XDG_DATA_HOME:-$HOME/.local/share}/gramps/gramps60/plugins"
    fi
    echo " Kein Gramps-Ordner gefunden – lege an: $standard"
    install_plugins "$standard"
fi

echo " Themen nach $HOME/.themes"
mkdir -p "$HOME/.themes"
for t in "$HIER"/themes/*/; do cp -R "${t%/}" "$HOME/.themes/"; done
if [ -d "$FLATPAK" ]; then
    echo " Themen auch für Flatpak-Gramps nach $FLATPAK/data/themes"
    mkdir -p "$FLATPAK/data/themes"
    for t in "$HIER"/themes/*/; do cp -R "${t%/}" "$FLATPAK/data/themes/"; done
fi

echo
echo " Fertig. Gramps jetzt starten."
echo " Beziehungen > Ansicht \"Modern view\""
echo " Werkzeuge > Woodys Toolbox > Themen-Werkstatt"
echo " Werkzeuge > Woodys Toolbox > Kirchenbuch Assistent"
echo " Werkzeuge > Woodys Toolbox > Ortshierarchie"
echo
