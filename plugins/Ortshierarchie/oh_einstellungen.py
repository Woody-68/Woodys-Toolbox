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
#
"""Einstellungen des Werkzeugs und Reiter Info (Version, Autoren, Lizenz)."""

import glob
import json
import logging
import os
import re
import time

from gi.repository import Gtk, Pango

from gramps.gen.const import USER_DATA
from gramps.gui.display import display_url
from gramps.gui.utils import process_pending_events

import oh_ariadne as ariadne
import oh_claude as claude
import oh_kern as kern
import oh_sprachen as sprachen
import oh_webseiten as webseiten

LOG = logging.getLogger(".ortshierarchie")
ORDNER = os.path.dirname(os.path.abspath(__file__))
DATEI = os.path.join(ORDNER, "einstellungen.json")
PLUGIN_ID = "ortshierarchie"
STANDARD = {
    "verwaltung": kern.POLITISCH,
    "gemeinde_ueberspringen": True,
    "jahr_gov": 1850,
    "jahr_wiki": 1750,
    "claude_modell": claude.STANDARD_MODELL,
    "folgen": True,
    "karte_quelle": "beides",  # oder "eigene", "ariadne", siehe oh_landkarte
    "namen_kuerzen": False,
    "sprachen_aus": [],
    "webseiten_aus": [],
    "webseiten": [],
    "jahr_ariadne": 1850,
    "ariadne_aus": [],
    "ariadne_ordner": "",
}
ARIADNE = os.path.join(USER_DATA, "ortshierarchie_ariadne")  # Kopie der Datenbank
from oh_frueh import NENNUNG  # noqa: E402

DANK = (
    "Anregung: GetGOV von Nick Hall und Gary Griffin (GPL 2 oder später). "
    "Es wurde kein Code übernommen."
)
FREI = (
    "Dieses Plugin ist freie Software: Du darfst es benutzen, weitergeben und "
    "verändern. Es kommt ohne jede Gewährleistung."
)


def laden():
    """Gespeicherte Einstellungen; Fehlendes und Unbrauchbares wird Standard."""
    werte = dict(STANDARD)
    try:
        with open(DATEI, encoding="utf-8") as datei:
            gelesen = json.load(datei)
    except (OSError, ValueError):
        return werte
    if not isinstance(gelesen, dict):
        return werte
    if gelesen.get("verwaltung") in (kern.POLITISCH, kern.KIRCHLICH):
        werte["verwaltung"] = gelesen["verwaltung"]
    if isinstance(gelesen.get("gemeinde_ueberspringen"), bool):
        werte["gemeinde_ueberspringen"] = gelesen["gemeinde_ueberspringen"]
    for name in ("folgen", "namen_kuerzen"):
        if isinstance(gelesen.get(name), bool):
            werte[name] = gelesen[name]
    if gelesen.get("karte_quelle") in ("eigene", "ariadne", "beides"):
        werte["karte_quelle"] = gelesen["karte_quelle"]
    if gelesen.get("claude_modell") in list(claude.MODELLE):
        werte["claude_modell"] = gelesen["claude_modell"]
    for name in ("jahr_gov", "jahr_wiki", "jahr_ariadne"):
        jahr = gelesen.get(name)
        if type(jahr) is int and 800 <= jahr <= 2100:
            werte[name] = jahr
    aus = gelesen.get("ariadne_aus")
    if isinstance(aus, list):
        werte["ariadne_aus"] = [
            d for d in aus if isinstance(d, str) and ariadne.DATEI.fullmatch(d)
        ]
    if isinstance(gelesen.get("ariadne_ordner"), str):
        werte["ariadne_ordner"] = gelesen["ariadne_ordner"]
    werte["sprachen_aus"] = sprachen.bereinigt(gelesen)
    werte["webseiten_aus"], werte["webseiten"] = webseiten.bereinigt(gelesen)
    return werte


def speichern(werte):
    with open(DATEI, "w", encoding="utf-8") as datei:
        json.dump(werte, datei, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- Angaben
def lies(name):
    """Textdatei aus dem Plugin-Ordner."""
    try:
        with open(
            os.path.join(ORDNER, name), encoding="utf-8-sig", errors="replace"
        ) as datei:
            return datei.read()
    except OSError:
        return "Die Datei %s fehlt." % name


def _anmeldung():
    """Eintrag des Plugins bei Gramps (Version, Beschreibung, Autoren)."""
    try:
        from gramps.gen.plug import BasePluginManager

        return BasePluginManager.get_instance().get_plugin(PLUGIN_ID)
    except Exception:
        LOG.debug("Plugin-Eintrag nicht lesbar", exc_info=True)
        return None


def _version_aus_datei():
    gefunden = re.search(r'version="([\d.]+)"', lies("ortshierarchie.gpr.py"))
    return gefunden.group(1) if gefunden else "?"


def _dateistand():
    try:
        neueste = max(
            os.path.getmtime(p) for p in glob.glob(os.path.join(ORDNER, "*.py"))
        )
        return time.strftime("%d.%m.%Y", time.localtime(neueste))
    except (OSError, ValueError):
        return "?"


def angaben():
    """(Beschreibung, [(Bezeichnung, Wert)]) für den Reiter Info."""
    from gramps.gen.const import VERSION

    eintrag = _anmeldung()
    autoren = getattr(eintrag, "authors", None) or [
        "Stefan Fleischmann",
        "Claude (Anthropic)",
    ]
    return getattr(eintrag, "description", None) or "", [
        ("Version", getattr(eintrag, "version", None) or _version_aus_datei()),
        ("Dateien vom", _dateistand()),
        ("Autoren", ", ".join(autoren)),
        ("Dank", DANK),
        ("Lizenz", "GNU General Public License (GPL), Version 2 oder später"),
        ("Datenquellen", "GOV (gov.genealogy.net), Wikipedia, GenWiki, Wikisource, Wikidata"),
        ("Ariadne", ariadne.LIZENZ),
        ("Zeit vor 1806", NENNUNG),
        ("Ordner", ORDNER),
        ("Gramps", str(VERSION)),
    ]


# ---------------------------------------------------------------- Fenster
def _text(text, fett=False):
    label = Gtk.Label(label=text)
    label.set_xalign(0)
    label.set_yalign(0)
    label.set_line_wrap(True)
    label.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    label.set_max_width_chars(64)
    if fett:
        merkmale = Pango.AttrList.new()
        merkmale.insert(Pango.attr_weight_new(Pango.Weight.BOLD))
        label.set_attributes(merkmale)
    return label


def _seite():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.set_border_width(14)
    return box


def _zeige_text(eltern, titel, name):
    """Lizenztext oder Anleitung zum Lesen."""
    dialog = Gtk.Dialog(title=titel, transient_for=eltern, modal=True)
    dialog.set_default_size(760, 560)
    dialog.add_button("Schließen", Gtk.ResponseType.CLOSE)
    ansicht = Gtk.TextView()
    ansicht.set_editable(False)
    ansicht.set_cursor_visible(False)
    ansicht.set_monospace(True)
    ansicht.set_left_margin(10)
    ansicht.set_right_margin(10)
    ansicht.get_buffer().set_text(lies(name))
    rahmen = Gtk.ScrolledWindow()
    rahmen.add(ansicht)
    dialog.get_content_area().pack_start(rahmen, True, True, 0)
    dialog.show_all()
    dialog.run()
    dialog.destroy()


def _seite_info(dialog):
    seite = _seite()
    beschreibung, zeilen = angaben()
    seite.pack_start(_text("Ortshierarchie", fett=True), False, False, 0)
    if beschreibung:
        seite.pack_start(_text(beschreibung), False, False, 0)
    gitter = Gtk.Grid(column_spacing=14, row_spacing=6)
    for nummer, (name, wert) in enumerate(zeilen):
        gitter.attach(_text(name), 0, nummer, 1, 1)
        feld = _text(wert)
        feld.set_selectable(True)
        feld.set_can_focus(False)
        gitter.attach(feld, 1, nummer, 1, 1)
    seite.pack_start(gitter, False, False, 0)
    seite.pack_start(_text(FREI), False, False, 0)
    knoepfe = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    for text, titel, name in (
        ("Lizenztext …", "Lizenz", "COPYING"),
        ("Anleitung …", "Anleitung", "LIESMICH.txt"),
    ):
        knopf = Gtk.Button(label=text)
        knopf.connect("clicked", lambda _k, t=titel, n=name: _zeige_text(dialog, t, n))
        knoepfe.pack_start(knopf, False, False, 0)
    seite.pack_start(knoepfe, False, False, 0)
    return seite


class Einstellungen:
    """Fenster mit den Reitern Allgemein, Claude, Webseiten, Ariadne, Sprachen und Info."""

    def __init__(self, eltern, werte, reiter=0):
        self.reiter = reiter
        self.dialog = Gtk.Dialog(
            title="Ortshierarchie: Einstellungen", transient_for=eltern, modal=True
        )
        self.dialog.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
        self.dialog.add_button("Übernehmen", Gtk.ResponseType.OK)
        self.buch = Gtk.Notebook()
        self.buch.append_page(self._allgemein(werte), Gtk.Label(label="Allgemein"))
        self.buch.append_page(self._claude(werte), Gtk.Label(label="Claude"))
        self.buch.append_page(self._webseiten(werte), Gtk.Label(label="Webseiten"))
        self.buch.append_page(self._ariadne(werte), Gtk.Label(label="Ariadne"))
        self.buch.append_page(self._sprachen(werte), Gtk.Label(label="Sprachen"))
        self.buch.append_page(_seite_info(self.dialog), Gtk.Label(label="Info"))
        self.dialog.get_content_area().pack_start(self.buch, True, True, 0)

    def _allgemein(self, werte):
        seite = _seite()
        seite.pack_start(
            _text("Womit das Fenster beim Öffnen startet:"), False, False, 0
        )
        self.verwaltung = Gtk.ComboBoxText()
        self.verwaltung.append(kern.POLITISCH, "Politische Verwaltung")
        self.verwaltung.append(kern.KIRCHLICH, "Kirchliche Verwaltung")
        self.verwaltung.set_active_id(werte["verwaltung"])
        self.jahr_gov = Gtk.SpinButton.new_with_range(800, 2100, 1)
        self.jahr_gov.set_value(werte["jahr_gov"])
        self.jahr_wiki = Gtk.SpinButton.new_with_range(800, 2100, 1)
        self.jahr_wiki.set_value(werte["jahr_wiki"])
        self.jahr_ariadne = Gtk.SpinButton.new_with_range(800, 2100, 1)
        self.jahr_ariadne.set_value(werte["jahr_ariadne"])
        gitter = Gtk.Grid(column_spacing=14, row_spacing=6)
        for nummer, (name, feld) in enumerate(
            (
                ("Verwaltung im Reiter GOV", self.verwaltung),
                ("„Wozu gehörte der Ort im Jahr“, Reiter GOV", self.jahr_gov),
                ("„Wozu gehörte der Ort im Jahr“, Reiter Wikipedia", self.jahr_wiki),
                ("„Wozu gehörte der Ort im Jahr“, Reiter Ariadne", self.jahr_ariadne),
            )
        ):
            gitter.attach(_text(name), 0, nummer, 1, 1)
            gitter.attach(feld, 1, nummer, 1, 1)
        seite.pack_start(gitter, False, False, 0)
        self.gemeinde = Gtk.CheckButton(
            label="Gleichnamige Gemeinde zwischen Dorf und Kreis überspringen"
        )
        self.gemeinde.set_active(werte["gemeinde_ueberspringen"])
        seite.pack_start(self.gemeinde, False, False, 0)
        self.kuerzen = Gtk.CheckButton(
            label="Neue Orte mit kurzem Namen anlegen (Kgr. Böhmen, HRR)"
        )
        self.kuerzen.set_tooltip_text(
            "Der ausgeschriebene Name bleibt als weiterer Name am Ort."
        )
        self.kuerzen.set_active(werte["namen_kuerzen"])
        seite.pack_start(self.kuerzen, False, False, 0)
        return seite

    def _claude(self, werte):
        seite = _seite()
        seite.pack_start(
            _text(
                "Nur für „Direkt auswerten“ im Reiter Wikipedia. Der Weg über Kopieren "
                "und Einfügen auf claude.ai braucht hier nichts."
            ),
            False, False, 0,
        )  # fmt: skip
        self.schluessel = Gtk.Entry()
        self.schluessel.set_visibility(False)
        self.schluessel.set_input_purpose(Gtk.InputPurpose.PASSWORD)
        self.schluessel.set_width_chars(40)
        self.modell = Gtk.ComboBoxText()
        for kennung, (name, _ein, _aus) in claude.MODELLE.items():
            self.modell.append(kennung, name)
        self.modell.set_active_id(werte["claude_modell"])
        gitter = Gtk.Grid(column_spacing=14, row_spacing=6)
        for nummer, (name, feld) in enumerate(
            (("API-Schlüssel", self.schluessel), ("Modell", self.modell))
        ):
            gitter.attach(_text(name), 0, nummer, 1, 1)
            gitter.attach(feld, 1, nummer, 1, 1)
        seite.pack_start(gitter, False, False, 0)
        self.schluessel_stand = _text("")
        seite.pack_start(self.schluessel_stand, False, False, 0)
        knoepfe = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for text, funktion in (
            ("Schlüssel anlegen (Browser) …", lambda _k: display_url(claude.KONSOLE)),
            ("Gespeicherten Schlüssel löschen", self._schluessel_loeschen),
        ):
            knopf = Gtk.Button(label=text)
            knopf.connect("clicked", funktion)
            knoepfe.pack_start(knopf, False, False, 0)
        seite.pack_start(knoepfe, False, False, 0)
        seite.pack_start(
            _text(
                "Jede Auswertung kostet Geld und wird deinem Konto auf "
                "platform.claude.com berechnet, nicht dem Abo auf claude.ai. Der "
                "Schlüssel bleibt auf diesem Computer und wird unter Windows "
                "verschlüsselt gespeichert."
            ),
            False, False, 0,
        )  # fmt: skip
        self._zeige_stand()
        return seite

    def _webseiten(self, werte):
        seite = _seite()
        seite.pack_start(
            _text(
                "Diese Webseiten werden durchsucht. Ohne Haken fragt das Plugin die Seite "
                "nicht mehr ab. Schon Geladenes aus dem GOV bleibt nutzbar."
            ),
            False, False, 0,
        )  # fmt: skip
        aus, eigene = webseiten.bereinigt(werte)
        self.web_gitter = Gtk.Grid(column_spacing=14, row_spacing=4)
        self.web_fest, self.web_eigene = {}, []
        for nummer, (kennung, name, rechner, wofuer) in enumerate(webseiten.FEST):
            haken = Gtk.CheckButton(label=name)
            haken.set_active(kennung not in aus)
            self.web_fest[kennung] = haken
            self.web_gitter.attach(haken, 0, nummer, 1, 1)
            self.web_gitter.attach(_text(rechner), 1, nummer, 1, 1)
            self.web_gitter.attach(_text(wofuer), 2, nummer, 1, 1)
        self._web_zeile = len(webseiten.FEST)
        for eintrag in eigene:
            self._web_dazu(eintrag)
        rahmen = Gtk.ScrolledWindow()
        rahmen.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        rahmen.set_min_content_height(210)
        rahmen.add(self.web_gitter)
        seite.pack_start(rahmen, True, True, 0)
        self.web_feld = Gtk.Entry()
        self.web_feld.set_placeholder_text("https://…")
        self.web_feld.connect("activate", self._web_pruefen)
        knopf = Gtk.Button(label="Prüfen und eintragen")
        knopf.connect("clicked", self._web_pruefen)
        zeile = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        zeile.pack_start(_text("Neue Webseite"), False, False, 0)
        zeile.pack_start(self.web_feld, True, True, 0)
        zeile.pack_start(knopf, False, False, 0)
        seite.pack_start(zeile, False, False, 0)
        self.web_stand = _text("")
        seite.pack_start(self.web_stand, False, False, 0)
        return seite

    def _ariadne(self, werte):
        seite = _seite()
        seite.pack_start(
            _text(
                "Die Ariadne Datenbank ist eine öffentliche Sammlung von Staaten, Ländern, "
                "Kreisen und Bezirken. Auf diesem PC liegt eine Kopie, damit es auch ohne "
                "Internet geht. Einmal am Tag sieht das Plugin beim Suchen nach Neuem."
            ),
            False, False, 0,
        )  # fmt: skip
        self.ari_teile, self._ari_aus = {}, list(werte["ariadne_aus"])
        teile = ariadne.teile_der_kopie(ARIADNE)
        seite.pack_start(
            _text(
                "Diese Teile werden geladen:"
                if teile
                else "Welche Teile geladen werden, kannst du hier wählen, sobald du im "
                "Reiter „Aus Ariadne aufbauen“ zum ersten Mal gesucht hast."
            ),
            False, False, 0,
        )  # fmt: skip
        for datei, titel, orte in teile:
            haken = Gtk.CheckButton(label="%s (%s Orte)" % (titel, orte))
            haken.set_active(datei in ariadne.GRUNDLAGE or datei not in self._ari_aus)
            if datei in ariadne.GRUNDLAGE:
                haken.set_sensitive(False)
                haken.set_tooltip_text("Wird immer gebraucht")
            else:
                self.ari_teile[datei] = haken
            seite.pack_start(haken, False, False, 0)
        self.ari_ordner = Gtk.Entry()
        self.ari_ordner.set_text(werte["ariadne_ordner"])
        self.ari_ordner.set_placeholder_text("leer lassen, wenn du nichts davon hast")
        self.ari_ordner.connect("changed", self._ari_pruefen)
        knopf = Gtk.Button(label="Ordner wählen …")
        knopf.connect("clicked", self._ari_waehlen)
        zeile = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        zeile.pack_start(self.ari_ordner, True, True, 0)
        zeile.pack_start(knopf, False, False, 0)
        seite.pack_start(
            _text(
                "Nur für den Herausgeber: Ordner „Ariadne-Datenbank“ auf diesem PC. Dann "
                "liest das Plugin direkt daraus, auch was noch nicht hochgeladen ist."
            ),
            False, False, 0,
        )  # fmt: skip
        seite.pack_start(zeile, False, False, 0)
        self.ari_stand = _text("")
        seite.pack_start(self.ari_stand, False, False, 0)
        seite.pack_start(_text("Lizenz: " + ariadne.LIZENZ), False, False, 0)
        self._ari_pruefen(None)
        return seite

    def _ari_pruefen(self, _feld):
        ordner = self.ari_ordner.get_text().strip()
        self.ari_stand.set_text(
            "" if not ordner
            else "Ordner gefunden." if ariadne.ist_eigener_ordner(ordner)
            else "In diesem Ordner liegt die Datenbank nicht. Er wird nicht benutzt."
        )  # fmt: skip

    def _ari_waehlen(self, _knopf):
        dialog = Gtk.FileChooserDialog(
            title="Ordner „Ariadne-Datenbank“ wählen",
            transient_for=self.dialog,
            action=Gtk.FileChooserAction.SELECT_FOLDER,
        )
        dialog.add_buttons("Abbrechen", Gtk.ResponseType.CANCEL, "Wählen", Gtk.ResponseType.OK)
        if dialog.run() == Gtk.ResponseType.OK:
            self.ari_ordner.set_text(dialog.get_filename() or "")
        dialog.destroy()

    def _ari_abgewaehlt(self):
        """Abgewählte Teile; was hier gerade nicht zu sehen ist, bleibt, wie es war"""
        fremd = [d for d in self._ari_aus if d not in self.ari_teile]
        return fremd + [d for d, h in self.ari_teile.items() if not h.get_active()]

    def _sprachen(self, werte):
        seite = _seite()
        seite.pack_start(
            _text("Ortsnamen aus GOV und Ariadne werden nur in den angehakten Sprachen übernommen:"),
            False, False, 0,
        )  # fmt: skip
        aus, self.sprachen = sprachen.bereinigt(werte), {}
        gitter = Gtk.Grid(column_spacing=22, row_spacing=4)
        zeilen = -(-len(sprachen.SPRACHEN) // 3)
        for nummer, (kennung, name) in enumerate(sprachen.SPRACHEN):
            haken = self.sprachen[kennung] = Gtk.CheckButton(label=name)
            haken.set_active(kennung not in aus)
            gitter.attach(haken, nummer // zeilen, nummer % zeilen, 1, 1)
        seite.pack_start(gitter, False, False, 0)
        knoepfe = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for text, welche in (
            ("Alle anhaken", sprachen.BEKANNT), ("Nur Deutsch", ["de"]),
        ):  # fmt: skip
            knopf = Gtk.Button(label=text)
            knopf.connect("clicked", lambda _k, w=welche: self._sprachen_setzen(w))
            knoepfe.pack_start(knopf, False, False, 0)
        seite.pack_start(knoepfe, False, False, 0)
        seite.pack_start(
            _text(
                "Namen, die schon in Gramps stehen, bleiben. Entfernen kannst du sie im Reiter "
                "„Hierarchie prüfen“ mit „Fremde Sprachen …“. Hauptname eines neuen Ortes "
                "wird der deutsche, wenn Deutsch angehakt ist. Kennt die Quelle einen neuen "
                "Ort in keiner angehakten Sprache, bekommt er trotzdem einen Namen von "
                "dort, damit er nicht namenlos ist."
            ),
            False, False, 0,
        )  # fmt: skip
        return seite

    def _sprachen_setzen(self, welche):
        for kennung, haken in self.sprachen.items():
            haken.set_active(kennung in welche)

    def _web_dazu(self, eintrag):
        """Zeile für eine selbst eingetragene Webseite"""
        haken = Gtk.CheckButton(label=eintrag["name"])
        haken.set_active(eintrag["an"])
        rechner = _text(eintrag["technik"].split("/")[2])
        weg = Gtk.Button(label="Entfernen")
        weg.set_halign(Gtk.Align.START)
        satz = (haken, eintrag)

        def entfernen(_knopf):
            self.web_eigene.remove(satz)
            for teil in (haken, rechner, weg):
                self.web_gitter.remove(teil)
            self.web_stand.set_text(
                "%s ist aus der Liste. Es gilt nach „Übernehmen“." % eintrag["name"]
            )

        weg.connect("clicked", entfernen)
        for spalte, teil in enumerate((haken, rechner, weg)):
            self.web_gitter.attach(teil, spalte, self._web_zeile, 1, 1)
        self._web_zeile += 1
        self.web_eigene.append(satz)
        self.web_gitter.show_all()

    def _web_pruefen(self, _feld):
        if not self.web_feld.get_text().strip():
            self.web_stand.set_text("Bitte zuerst eine Adresse eintippen.")
            return
        self.web_stand.set_text("Die Adresse wird geprüft …")
        process_pending_events()
        try:
            eintrag = webseiten.erkenne(self.web_feld.get_text())
        except kern.GovFehler as err:
            self.web_stand.set_text(str(err))
            return
        if eintrag["technik"] in [e["technik"] for _h, e in self.web_eigene]:
            self.web_stand.set_text("%s steht schon in der Liste." % eintrag["name"])
            return
        self._web_dazu(eintrag)
        self.web_feld.set_text("")
        self.web_stand.set_text(
            "%s lässt sich durchsuchen und steht jetzt in der Liste. Es gilt nach "
            "„Übernehmen“." % eintrag["name"]
        )

    def _zeige_stand(self):
        if os.path.exists(claude.DATEI):
            text = "Ein Schlüssel ist gespeichert. Leer lassen, um ihn zu behalten."
        elif claude.schluessel_laden():
            text = "Es wird der Schlüssel aus ANTHROPIC_API_KEY benutzt."
        else:
            text = "Noch kein Schlüssel gespeichert."
        self.schluessel_stand.set_text(text)

    def _schluessel_loeschen(self, _knopf):
        try:
            claude.schluessel_loeschen()
        except OSError as err:
            self.schluessel_stand.set_text("Löschen gescheitert: %s" % err)
            return
        self.schluessel.set_text("")
        self._zeige_stand()

    def werte(self):
        return {
            "claude_modell": self.modell.get_active_id(),
            "verwaltung": self.verwaltung.get_active_id(),
            "gemeinde_ueberspringen": self.gemeinde.get_active(),
            "namen_kuerzen": self.kuerzen.get_active(),
            "jahr_gov": self.jahr_gov.get_value_as_int(),
            "jahr_wiki": self.jahr_wiki.get_value_as_int(),
            "jahr_ariadne": self.jahr_ariadne.get_value_as_int(),
            "ariadne_aus": self._ari_abgewaehlt(),
            "ariadne_ordner": self.ari_ordner.get_text().strip(),
            "sprachen_aus": [k for k, h in self.sprachen.items() if not h.get_active()],
            "webseiten_aus": [k for k, h in self.web_fest.items() if not h.get_active()],
            "webseiten": [dict(e, an=h.get_active()) for h, e in self.web_eigene],
        }

    def frage(self):
        """Fenster zeigen; liefert die neuen Werte oder None bei Abbruch."""
        self.dialog.show_all()
        self.buch.set_current_page(self.reiter)
        try:
            if self.dialog.run() == Gtk.ResponseType.OK:
                neu = self.schluessel.get_text().strip()
                if neu:
                    claude.schluessel_speichern(neu)
                return self.werte()
            return None
        finally:
            self.dialog.destroy()
