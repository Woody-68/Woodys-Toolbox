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
# CSS-Vorlage für eigene Themen (dieselbe wie bei den mitgelieferten Themen)

TEMPLATE = r'''/*
 * GTK-Thema "{name}" für Gramps (GTK 3)
 * {desc}
 *
 * Grundlage: das in GTK eingebaute Thema Adwaita. Darüber liegen eigene
 * Farben, Schrift, Rundungen und Abstände. Werte unten frei anpassbar.
 */
@import url("resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained{variant}.css");

/* ---- Farben, die auch Gramps und Plugins verwenden ---- */
@define-color theme_bg_color {bg};
@define-color theme_fg_color {fg};
@define-color theme_base_color {base};
@define-color theme_text_color {text};
@define-color theme_selected_bg_color {accent};
@define-color theme_selected_fg_color {sel_fg};
@define-color insensitive_bg_color {bg2};
@define-color insensitive_fg_color {muted};
@define-color insensitive_base_color {bg2};
@define-color theme_unfocused_bg_color {bg};
@define-color theme_unfocused_fg_color {fg};
@define-color theme_unfocused_base_color {base};
@define-color theme_unfocused_text_color {text};
@define-color theme_unfocused_selected_bg_color {accent};
@define-color theme_unfocused_selected_fg_color {sel_fg};
@define-color borders {border};
@define-color unfocused_borders {border};
@define-color warning_color #C77C02;
@define-color error_color #C0392B;
@define-color success_color #2E8B57;

/* ---- Schrift ----
 * Das Thema gibt keine feste Schrift vor: es gilt die Schrift aus
 * Gramps (Bearbeiten > Einstellungen > Thema > Schriftart), ohne eigene
 * Wahl die Systemschrift (Windows: Segoe UI).
 * Empfohlen für dieses Thema: {font} {size}
 */
window, dialog, .background {{
    background-color: {bg};
    color: {fg};
}}
label {{
    font-weight: {weight};
}}

/* ---- Menüleiste und Menüs ---- */
menubar, .menubar {{
    background-color: {bar};
    color: {bar_fg};
    border-bottom: 1px solid {border};
    box-shadow: none;
}}
menubar > menuitem {{
    color: {bar_fg};
    padding: 4px 10px;
}}
menubar > menuitem:hover {{
    background-color: {accent};
    color: {sel_fg};
    box-shadow: none;
}}
menu, .menu, .context-menu {{
    background-color: {base};
    color: {text};
    border: 1px solid {border};
    padding: 4px 0;
}}
menu menuitem {{
    padding: 5px 14px;
    color: {text};
}}
menu menuitem:hover {{
    background-color: {accent};
    color: {sel_fg};
}}
menu menuitem:disabled {{
    color: {muted};
}}

/* ---- Werkzeugleiste und Statuszeile ---- */
toolbar, .toolbar, .primary-toolbar {{
    background-color: {bg2};
    background-image: none;
    border-bottom: 1px solid {border};
    padding: 4px 6px;
}}
toolbar button {{
    border-radius: {radius}px;
    padding: 4px 6px;
}}
statusbar {{
    background-color: {bg2};
    color: {muted};
    border-top: 1px solid {border};
    padding: 2px 8px;
}}

/* ---- Knöpfe ---- */
button {{
    background-image: none;
    background-color: {bg2};
    color: {fg};
    border: 1px solid {border};
    border-radius: {radius}px;
    box-shadow: none;
    text-shadow: none;
    -gtk-icon-shadow: none;
}}
button:hover {{
    background-color: {hover};
    border-color: {accent};
}}
button:active, button:checked {{
    background-color: {accent};
    color: {sel_fg};
    border-color: {accent};
}}
button:disabled {{
    background-color: {bg2};
    color: {muted};
}}
button.flat, toolbar button.flat, toolbar toolbutton button {{
    background-color: transparent;
    border-color: transparent;
}}
button.flat:hover, toolbar toolbutton button:hover {{
    background-color: {hover};
    border-color: {border};
}}
/* aktiver Bereich: Navigator links und Ansichtsknöpfe der Werkzeugleiste */
button.flat:checked, button.flat:active,
toolbar toolbutton button:checked, toolbar toolbutton button:active {{
    background-image: none;
    box-shadow: none;
    text-shadow: none;
    background-color: {accent};
    border-color: {accent};
    color: {sel_fg};
}}
button:checked label, button:active label,
toolbar toolbutton button:checked label {{
    color: {sel_fg};
}}

/* ---- Eingabefelder ---- */
entry, spinbutton, combobox button.combo {{
    background-image: none;
    background-color: {base};
    color: {text};
    border: 1px solid {border};
    border-radius: {radius}px;
    box-shadow: none;
    min-height: 26px;
}}
entry:focus, spinbutton:focus {{
    border-color: {accent};
    box-shadow: inset 0 0 0 1px {accent};
}}
entry selection, textview text selection, label selection {{
    background-color: {accent};
    color: {sel_fg};
}}
textview, textview text {{
    background-color: {base};
    color: {text};
}}

/* ---- Listen: Personen, Familien, Ereignisse, Orte, Quellen ---- */
treeview.view {{
    background-color: {base};
    color: {text};
    -GtkTreeView-vertical-separator: {row};
    -GtkTreeView-horizontal-separator: 10;
}}
treeview.view:hover {{
    background-color: {hover};
}}
treeview.view:selected, treeview.view:selected:focus {{
    background-color: {accent};
    color: {sel_fg};
}}
treeview.view header button {{
    background-image: none;
    background-color: {bg2};
    color: {muted};
    font-weight: bold;
    border-width: 0 1px 1px 0;
    border-style: solid;
    border-color: {border};
    border-radius: 0;
    padding: 5px 8px;
}}
treeview.view header button:hover {{
    color: {fg};
}}
list, listbox {{
    background-color: {base};
    color: {text};
}}
list row:selected, listbox row:selected {{
    background-color: {accent};
    color: {sel_fg};
}}

/* ---- Reiter: Gramplet-Leisten, Editoren ---- */
notebook > header {{
    background-color: {bg2};
    border-color: {border};
    padding: 2px 4px;
}}
notebook > header tab {{
    padding: 5px 12px;
    margin: 2px 1px;
    border-radius: {radius}px {radius}px 0 0;
    color: {muted};
    box-shadow: none;
}}
notebook > header tab:hover {{
    background-color: {hover};
    color: {fg};
}}
notebook > header tab:checked,
notebook > header.top > tabs > tab:checked,
notebook > header.bottom > tabs > tab:checked,
notebook > header.left > tabs > tab:checked,
notebook > header.right > tabs > tab:checked {{
    background-color: {base};
    color: {fg};
    box-shadow: inset 0 -3px {accent};
}}
notebook > header.top > tabs > tab:hover:not(:checked),
notebook > header.bottom > tabs > tab:hover:not(:checked) {{
    box-shadow: inset 0 -3px alpha({accent}, 0.4);
}}
notebook > stack:not(:only-child) {{
    background-color: {base};
}}

/* ---- Kontrollkästchen, Fortschritt, Schieber ---- */
check:checked, radio:checked {{
    background-image: none;
    background-color: {accent};
    border-color: {accent};
    color: {sel_fg};
}}
progressbar progress, scale highlight, levelbar block.filled {{
    background-image: none;
    background-color: {accent};
    border-color: {accent};
}}
switch:checked {{
    background-color: {accent};
}}

/* ---- Rollbalken, Trenner, Rahmen ---- */
scrollbar {{
    background-color: transparent;
    border: none;
}}
scrollbar slider {{
    background-color: alpha({fg}, 0.35);
    border-radius: 8px;
    min-width: 8px;
    min-height: 8px;
    border: 2px solid transparent;
}}
scrollbar slider:hover {{
    background-color: alpha({fg}, 0.55);
}}
paned > separator {{
    background-image: none;
    background-color: {border};
    min-width: 1px;
    min-height: 1px;
}}
frame > border, scrolledwindow.frame {{
    border-color: {border};
    border-radius: {radius}px;
}}

/* ---- Hinweise, Links ---- */
tooltip, tooltip.background {{
    background-color: {tip};
    color: {tip_fg};
    border-radius: {radius}px;
    border: none;
}}
tooltip * {{
    color: {tip_fg};
}}
*:link, button.link > label {{
    color: {accent};
}}
'''
