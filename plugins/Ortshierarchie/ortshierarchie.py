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
"""Oberfläche des Werkzeugs Ortshierarchie."""

import html
import os
import re
import threading
import time
import urllib.parse

from gi.repository import Gdk, GLib, Gtk, Pango

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.const import USER_DATA
from gramps.gen.errors import WindowActiveError
from gramps.gui.dialog import ErrorDialog, OkDialog, QuestionDialog2
from gramps.gui.display import display_url
from gramps.gui.editors import EditEvent, EditFamily, EditPerson, EditPlace
from gramps.gui.managedwindow import ManagedWindow
from gramps.gui.plug import tool
from gramps.gui.selectors import SelectorFactory
from gramps.gui.utils import ProgressMeter, process_pending_events

import oh_ansicht as ansicht
import oh_ariadne as ariadne
import oh_ariadnegeben as ariadnegeben
import oh_bestand as bestand
import oh_buchfenster as buchfenster
import oh_claude as claude
import oh_einstellungen as einstellungen
import oh_kartenfenster as kartenfenster
import oh_kern as kern
import oh_luecke as lueckensuche
import oh_fremdnamen as fremdnamen
import oh_frueh as frueh
import oh_fruehfenster as fruehfenster
import oh_gleiche as gleiche
import oh_namen as namen
import oh_namenfenster as namenfenster
import oh_richtig as richtig
import oh_namensfund as namensfund
import oh_ortsuche as ortsuche
import oh_schreibweise as schreibweise
import oh_spitze as spitze
import oh_stelle as stelle
import oh_suche as netzsuche
import oh_textfenster as textfenster
import oh_umbenannt as umbenannt
import oh_verbindungen as verbindungen
import oh_webseiten as webseiten
import oh_wiki as wiki
from oh_diagramm import Anker, Blase, Diagramm, aufteilen, ins_bild
from oh_jahr import Jahresfenster

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

TITEL = _("Place Hierarchy")


# Überlebt das Schließen des Fensters, solange Gramps läuft
RUECKGAENGIG = kern.Rueckgaengig()
SELBST = _("chosen by you")
START_ORT = []  # vom Rechtsklick-Menü übergebener Ort
OFFEN = []  # das offene Fenster (höchstens eines)
ANTWORT_EREIGNISSE, ANTWORT_WIKIPEDIA, ANTWORT_SELBST, ANTWORT_FRUEH = 1, 2, 3, 4
ANTWORT_KLAEREN, ANTWORT_OBERSTER = 6, 7
OBERSTER = _("No enclosing place belongs here")
OBERSTER_HINWEIS = (
    _("This is the topmost place. The hint disappears, nothing changes in your family tree")
)
# Wo sich ein Ort suchen lässt: (Reiter, Beschriftung, Hinweis)
SUCHEN = (
    (0, "GOV", _("Searches for this place in GOV and shows what can be applied")),
    (2, "Ariadne", _("Searches for this place in the Ariadne Database")),
    (1, _("Wikipedia and websites"), _("Searches for this place in Wikipedia and on the websites")),
)
REITER_ARIADNE = 2
REITER_TEXT = 3
REITER_ZEIT = 4  # Reiter „Zeit vor 1806“
REITER_KARTE = 7  # Reiter „Landkarte und Globus“
NAMEN_REITER = _("Other spellings")
NAMEN_LEER = (
    _(
        "Other spellings of the place appear here as soon as articles or a pasted text have "
        "been evaluated."
    )
)
NAME_KNOPF = _("Enter correct name …")
NAME_HINWEIS = (
    _("If the name is dialect or a spelling mistake. The old name of the place is kept")
)
SCHRITTE = 60  # Verwendungen je Leerlauf-Durchgang


def zeige_offenes(handle):
    """Offenes Fenster auf diesen Ort umstellen; False, wenn keines offen ist."""
    if not OFFEN:
        return False
    OFFEN[0].wechsle(handle)
    OFFEN[0].window.present()
    return True


LEGENDE = (
    ("vorhanden", _("already in Gramps")),
    ("neu", _("will be added")),
    ("aendern", _("Change period")),
    ("offen", _("please check")),
    ("weg", _("only in Gramps")),
)


class Plan:
    """Zeigt Bestand und Vorschläge einer Datenquelle als Flussdiagramme."""

    def __init__(self, fenster, jahr):
        self.fenster = fenster
        self.hierarchie = None
        self.planer = None
        self.treffer = {}
        self.aktionen = []
        self.widget = self._baue(jahr)

    @property
    def db(self):
        return self.fenster.dbstate.db

    def _baue(self, jahr):
        fen = self.fenster
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.jetzt = Diagramm(
            bei_ort=self._befund_menue,
            bei_zeile=lambda zeile: fen._schliesse_luecke([zeile.daten], self),
            bei_doppel=fen._bearbeite,
            bei_rechts=self._verbindungen,
            bei_ziehen=self._gezogen,
        )
        self.bild = Diagramm(
            bei_ort=self._ort_menue,
            bei_zeile=self._umschalten,
            bei_doppel=lambda s: fen._bearbeite(self._handle(s)),
            bei_rechts=lambda s: self._verbindungen(self._handle(s)),
            bei_ziehen=self._gezogen_unten,
        )
        self.jahr = Gtk.SpinButton.new_with_range(800, 2100, 1)
        self.jahr.set_value(jahr)
        self.jahr.connect("value-changed", self._vorschau)
        self.jahresfenster = Jahresfenster(self.jahr, self._zeige_jahr)
        frage = Gtk.Label(label=_("What did the place belong to in the year"))
        frage.set_tooltip_text(
            _(
                "For viewing only, changes nothing. For example the birth year of an "
                "ancestor. Point at the year and move up or down, a click takes the year. "
                "You can also type it."
            )
        )
        box.pack_start(
            fen._zeile(
                frage,
                self.jahr,
                Gtk.Label(label=_("?   (drawn bold in both diagrams)")),
            ),
            False, False, 0,
        )  # fmt: skip
        self.antwort = fen._text()
        box.pack_start(self.antwort, False, False, 0)
        # Höhen folgen dem Inhalt, bis der Benutzer die Trennlinie selbst verschiebt
        self._selbst_geteilt = False
        self._wachsen = False
        self.teiler = teiler = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL)
        teiler.connect("button-press-event", self._trennlinie)
        teiler.connect("size-allocate", lambda *_a: GLib.idle_add(self._teile_auf))
        for titel, bild, packe in (
            (_("This is how it is now in Gramps"), self.jetzt, teiler.pack1),
            (_("This can be applied (checked items)"), self.bild, teiler.pack2),
        ):
            teil = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            kopf = fen._text(titel)
            kopf.set_markup(
                _("<b>%s</b>   <small>Same places? Drag one onto the other with the mouse.</small>") % titel
                if bild is self.jetzt
                else "<b>%s</b>" % titel
            )
            zeile = fen._zeile(kopf)
            if bild is self.bild:
                self.legende = fen._text()
                zeile.pack_start(self.legende, False, False, 12)
            else:
                self.befund = fen._text()
                zeile.pack_start(self.befund, True, True, 12)
            teil.pack_start(zeile, False, False, 0)
            bild.widget.set_size_request(-1, 110)
            teil.pack_start(bild.widget, True, True, 0)
            packe(teil, True, False)
        teiler.set_position(210)
        box.pack_start(teiler, True, True, 0)

        self.anwenden = fen._betont(
            fen._knopf(_("Apply checked ones"), self._uebernehmen)
        )
        self.anwenden.set_sensitive(False)
        zeile = fen._zeile(self.anwenden)
        for text, hinweis, tun in (
            (_("Show all", "button"), _("Fit diagrams to the window"), None),
            ("+", _("Larger (also Ctrl and mouse wheel)"), 1.2),
            ("−", _("Smaller (also Ctrl and mouse wheel)"), 1 / 1.2),
        ):
            zeile.pack_end(
                fen._knopf(text, lambda _k, f=tun: self._zoomen(f), hinweis),
                False, False, 0,
            )  # fmt: skip
        box.pack_start(zeile, False, False, 0)
        self.meldung = fen._text()
        box.pack_start(self.meldung, False, False, 0)
        return box

    def _trennlinie(self, teiler, ereignis):
        if ereignis.window == teiler.get_handle_window():
            self._selbst_geteilt = True
        return False

    def _teile_auf(self):
        """Höhe der beiden Diagramme und des Fensters nach dem Inhalt richten."""
        platz = self.teiler.get_allocated_height()
        if self._selbst_geteilt or platz < 100 or not self.teiler.get_mapped():
            return False
        rand = platz - sum(
            b.widget.get_allocated_height() for b in (self.jetzt, self.bild)
        )
        kopf = self.jetzt.widget.get_parent().get_allocated_height()
        kopf -= self.jetzt.widget.get_allocated_height()
        oben, unten = self.jetzt.wunschhoehe(), self.bild.wunschhoehe()
        fehlt = oben + max(110, unten) + rand - platz
        if self._wachsen:
            schmal = max(b.wunschbreite() for b in (self.jetzt, self.bild))
            schmal -= self.bild.widget.get_allocated_width()
            # erst die Breite: von ihr hängt ab, wie hoch die Diagramme werden
            if not self.fenster.wachse(schmal, 0):
                self._wachsen = False
                self.fenster.wachse(0, fehlt)
        stelle = aufteilen(platz - rand, oben, unten) + kopf
        if abs(self.teiler.get_position() - stelle) > 1:
            self.teiler.set_position(stelle)
        return False

    def _zoomen(self, faktor):
        for bild in (self.jetzt, self.bild):
            if faktor:
                bild.vergroessern(faktor)
            else:
                bild.alles_zeigen()

    def leeren(self):
        self.hierarchie = self.planer = None
        self.treffer, self.aktionen = {}, []
        self.meldung.set_text("")
        self._zeichnen()

    def zeige(self, hierarchie, behalten=False):
        """
        Neue Hierarchie mit dem Bestand abgleichen und anzeigen. 'behalten': dieselbe
        Quelle in anderem Umfang, Haken und gewählte Zuordnungen bleiben.
        """
        self.meldung.set_text("")
        self.hierarchie = hierarchie
        alt = self.treffer if behalten else {}
        self.treffer = kern.gleiche_ab(self.db, hierarchie, self.fenster.place)
        belegt = {t.handle for s, t in alt.items() if t.handle and s in self.treffer}
        for schluessel, treffer in self.treffer.items():
            if schluessel in alt:
                self.treffer[schluessel] = alt[schluessel]
            elif treffer.handle in belegt:
                self.treffer[schluessel] = kern.Treffer(
                    None, kern.NEU, _("not present")
                )
        self._fuellen(behalten)
        if not self.aktionen:
            self.meldung.set_text(_("All of this is already in Gramps in this form."))

    def _fuellen(self, behalten=False):
        """Vorschläge neu berechnen; 'behalten' lässt gesetzte Haken stehen."""

        def merkmal(akt):
            return (akt.handle, akt.art, akt.alt, akt.neu)

        haken = {merkmal(a): a.an for a in self.aktionen} if behalten else {}
        self.planer = kern.Planer(self.db, self.hierarchie, self.treffer)
        self.aktionen = self.planer.aktionen()
        for akt in self.aktionen:
            akt.an = haken.get(merkmal(akt), akt.an)
        self._zeichnen()

    def auffrischen(self):
        """Nach Änderungen an Orten: Bestand neu lesen, Zuordnungen behalten."""
        if self.hierarchie is None or kern.ort(self.db, self.fenster.place) is None:
            self.leeren()
            return
        for schluessel, treffer in self.treffer.items():
            if treffer.handle and kern.ort(self.db, treffer.handle) is None:
                self.treffer[schluessel] = kern.Treffer(
                    None, kern.NEU, _("not present")
                )
            elif any(kern.ort(self.db, h) is None for h in treffer.kandidaten):
                # inzwischen verschmolzen oder gelöscht: neu suchen
                self.treffer[schluessel] = kern.Treffer(
                    None, kern.NEU, _("not present")
                )
        self._fehlende_suchen()
        self._fuellen(True)

    def _fehlende_suchen(self):
        """Inzwischen angelegte Orte erkennen, damit keine Doppelten entstehen."""
        fehlend = [
            s
            for s, t in self.treffer.items()
            if t.guete == kern.NEU and t.grund != SELBST
        ]
        if not fehlend:
            return
        frisch = kern.gleiche_ab(self.db, self.hierarchie, self.fenster.place)
        belegt = {t.handle for t in self.treffer.values() if t.handle}
        for schluessel in fehlend:
            if frisch[schluessel].handle not in belegt:
                self.treffer[schluessel] = frisch[schluessel]

    def _zeichnen(self):
        db, wurzel = self.db, self.fenster.place
        if kern.ort(db, wurzel) is None:
            self.jetzt.setze({}, [], None, _("Choose a place above."))
        else:
            fen = self.fenster
            knoten, kanten = ansicht.bestand(
                db, wurzel, fen.luecken, fen.ortsbefunde,
                spitze.hinweise(db, fen.spitzen, fen.merker),
            )  # fmt: skip
            self.jetzt.setze(knoten, kanten, wurzel)
        if self.hierarchie is None:
            self.bild.setze({}, [], None, _("Nothing loaded yet."))
            self.legende.set_text("")
        else:
            knoten, kanten = ansicht.vorschlaege(
                db, self.hierarchie, self.treffer, self.aktionen, self.planer.frueher,
                self.planer.gedeckt,
            )
            self.bild.setze(knoten, kanten, self.hierarchie.wurzel)
        self._wachsen = True
        GLib.idle_add(self._teile_auf)
        if self.hierarchie is not None:
            farben = self.bild._farben()[2]
            self.legende.set_markup(
                "   ".join(
                    '<span foreground="#%02x%02x%02x">■</span> <small>%s</small>'
                    % (*(int(w * 255) for w in farben[art]), text)
                    for art, text in LEGENDE
                )
            )
        anzahl = sum(a.an for a in self.aktionen)
        self.anwenden.set_label(_("Apply checked ones (%d)") % anzahl)
        self.anwenden.set_sensitive(anzahl > 0)
        self._vorschau()

    def _umschalten(self, zeile):
        zeile.daten.an = not zeile.daten.an
        self._zeichnen()

    def _handle(self, schluessel):
        treffer = self.treffer.get(schluessel)
        # Orte, die nur in Gramps stehen, tragen ihr Handle als Schlüssel
        return treffer.handle if treffer else schluessel

    def _verbindungen(self, handle):
        """Rechtsklick auf einen Kasten: Fenster mit allen Verbindungen dieses Ortes."""
        handle = handle[0] if isinstance(handle, tuple) else handle  # „Lücke“
        if kern.ort(self.db, handle):
            fen = self.fenster
            verbindungen.zeige(fen.dbstate, fen.uistate, handle, fen.track)
        else:
            self.meldung.set_text(
                _("This place is not in Gramps yet and has no connections there.")
            )

    def _befund_menue(self, schluessel, rechteck):
        """Kleines Fenster am Ort: was die Prüfung gefunden hat, mit Beheben."""
        fen = self.fenster
        if isinstance(schluessel, tuple):  # Kasten „Lücke“
            for _von, nach, zeilen in self.jetzt.kanten:
                if nach == schluessel:
                    fen._schliesse_luecke([z.daten for z in zeilen], self)
                    break
            return None
        funde = fen.ortsbefunde.get(schluessel)
        if not funde:
            return spitze.menue(self, schluessel, rechteck) or self._einfaches_menue(
                schluessel, rechteck
            )
        box = fen._seite()
        kopf = fen._text()
        kopf.set_markup("<b>%s</b>" % html.escape(funde[0].ort))
        box.pack_start(kopf, False, False, 0)
        wahl = []
        for fund in funde:
            text = "%s: %s" % (fund.stufe, fund.text)
            if fund.vorschlag:
                text += "\n→ " + fund.vorschlag
            zeile = fen._text(text)
            zeile.set_max_width_chars(60)
            if fund.tun:
                kasten = Gtk.CheckButton()
                kasten.add(zeile)
                kasten.set_active(fund.an)
                wahl.append((kasten, fund))
                zeile = kasten
            if fund.adresse:
                lesen = fen._knopf(_("Read up"), lambda _k, a=fund.adresse: display_url(a))
                lesen.set_valign(Gtk.Align.CENTER)
                zeile = fen._zeile(zeile, lesen)
            box.pack_start(zeile, False, False, 0)

        def beheben(_knopf):
            auswahl = [f for k, f in wahl if k.get_active()]
            blase.schliesse()
            if auswahl:
                self.meldung.set_text(
                    _("%d corrections made. You can go back with “Undo” at the top right.") % fen.behebe(auswahl)
                )

        def vorschlaege(_knopf):
            blase.schliesse()
            fen._stelle_richtig(schluessel, self)

        doppelt = next((f.gleiche for f in funde if f.gleiche), None)

        def klaeren(_knopf):
            blase.schliesse()
            ergebnis = gleiche.klaere(
                fen, doppelt, kern.ort(self.db, schluessel).get_name().get_value(),
                fen.merker, RUECKGAENGIG,
            )  # fmt: skip
            if ergebnis:
                fen.auffrischen()
                self.meldung.set_text(ergebnis[2])

        namenswechsel = next((f.wechsel for f in funde if f.wechsel), None)

        def umbenennen(_knopf):
            blase.schliesse()
            text = umbenannt.frage(fen, *namenswechsel, fen.merker, RUECKGAENGIG)
            if text:
                fen.auffrischen()
                self.meldung.set_text(text)

        def bearbeiten(_knopf):
            blase.schliesse()
            fen._bearbeite(schluessel)

        knoepfe = fen._zeile()
        if wahl:
            knoepfe.pack_start(
                fen._knopf(_("Fix checked ones"), beheben), False, False, 0
            )
        if doppelt:
            knoepfe.pack_start(
                fen._knopf(
                    _("Merge or not …"), klaeren,
                    _("Shows the places with the same name side by side for a decision"),
                ),
                False, False, 0,
            )  # fmt: skip
        if namenswechsel:
            knoepfe.pack_start(
                fen._knopf(
                    _("Just renamed? …"), umbenennen,
                    _("Turn both into one place with two names, each in its own time"),
                ),
                False, False, 0,
            )  # fmt: skip
        if any(not f.tun and not f.gleiche and not f.wechsel for f in funde):
            knoepfe.pack_start(
                fen._knopf(
                    _("Look for suggestions …"), vorschlaege,
                    _("Searches GOV for how this can be corrected"),
                ),
                False, False, 0,
            )  # fmt: skip
        if schluessel in fen.spitzen:

            def oberort(_knopf):
                blase.schliesse()
                spitze.menue(self, schluessel, rechteck)

            knoepfe.pack_start(
                fen._knopf(
                    _("Enter enclosing place …"), oberort,
                    _("Look for suggestions, choose yourself or confirm as topmost place"),
                ),
                False, False, 0,
            )  # fmt: skip
        if spitze.fehlt(fen, schluessel):

            def oberster(_knopf):
                blase.schliesse()
                spitze._bestaetige(self, schluessel, True)

            knoepfe.pack_start(
                fen._knopf(OBERSTER, oberster, OBERSTER_HINWEIS), False, False, 0
            )

        def name(_knopf):
            blase.schliesse()
            fen.richtiger_name(schluessel, self)

        knoepfe.pack_start(fen._knopf(NAME_KNOPF, name, NAME_HINWEIS), False, False, 0)
        knoepfe.pack_start(fen._knopf(_("Edit place …"), bearbeiten), False, False, 0)
        knoepfe.pack_end(
            fen._knopf(_("Close"), lambda _k: blase.schliesse()), False, False, 0
        )
        box.pack_start(knoepfe, False, False, 0)
        box.pack_start(
            self.such_zeile(schluessel, lambda: blase.schliesse()), False, False, 0
        )
        blase = Blase(self.jetzt, schluessel, rechteck, box)
        return blase

    def _einfaches_menue(self, handle, rechteck):
        """Kleines Fenster an einem Ort ohne Auffälligkeiten"""
        fen, place = self.fenster, kern.ort(self.db, handle)
        if place is None:
            return None
        box = fen._seite()
        kopf = fen._text()
        kopf.set_markup("<b>%s</b>" % html.escape(place.get_name().get_value()))
        box.pack_start(kopf, False, False, 0)

        def danach(tun):
            def geklickt(_knopf):
                blase.schliesse()
                tun()

            return geklickt

        box.pack_start(
            fen._zeile(
                fen._knopf(
                    NAME_KNOPF, danach(lambda: fen.richtiger_name(handle, self)), NAME_HINWEIS
                ),
                fen._knopf(_("Edit place …"), danach(lambda: fen._bearbeite(handle))),
                fen._knopf(_("Close"), lambda _k: blase.schliesse()),
            ),
            False, False, 0,
        )  # fmt: skip
        if spitze.fehlt(fen, handle):
            box.pack_start(
                fen._zeile(
                    fen._knopf(
                        OBERSTER, danach(lambda: spitze._bestaetige(self, handle, True)),
                        OBERSTER_HINWEIS,
                    )
                ),
                False, False, 0,
            )  # fmt: skip
        box.pack_start(self.such_zeile(handle, lambda: blase.schliesse()), False, False, 0)
        blase = Blase(self.jetzt, handle, rechteck, box)
        return blase

    def such_zeile(self, handle, schliesse):
        """„Diesen Ort suchen in:“ mit einem Knopf je Quelle"""
        fen = self.fenster

        def suche(reiter):
            def geklickt(_knopf):
                schliesse()
                fen.suche_ort(handle, reiter)

            return geklickt

        return fen._zeile(
            fen._text(_("Search for this place in:")),
            *(fen._knopf(text, suche(nr), hinweis) for nr, text, hinweis in SUCHEN),
        )

    def _ort_menue(self, schluessel, rechteck):
        """Kleines Fenster am Kasten: Zuordnung, Bearbeiten und Angaben zum Ort."""
        fen = self.fenster
        treffer = self.treffer.get(schluessel)
        if treffer and treffer.guete == kern.MEHRDEUTIG:
            self._gleichnamige(schluessel)
            return None
        box = fen._seite()
        kopf = fen._text()
        name = self.bild.knoten[schluessel].titel
        kopf.set_markup("<b>%s</b>" % html.escape(name))
        box.pack_start(kopf, False, False, 0)
        if treffer:
            place = kern.ort(self.db, treffer.handle)
            box.pack_start(
                fen._text(
                    "%s\n%s, %s"
                    % (
                        _("In Gramps: ") + kern.bezeichnung(place)
                        if place
                        else _("Not yet assigned to a place in Gramps"),
                        treffer.guete,
                        treffer.grund,
                    )
                ),
                False, False, 0,
            )  # fmt: skip

        def danach(tun):
            def geklickt(_knopf):
                blase.schliesse()
                tun()

            return geklickt

        knoepfe = fen._zeile()
        if treffer and schluessel != self.hierarchie.wurzel:
            knoepfe.pack_start(
                fen._knopf(
                    _("Change assignment …"),
                    danach(lambda: self._zuordnung_aendern(schluessel)),
                ),
                False, False, 0,
            )  # fmt: skip
        if kern.ort(self.db, self._handle(schluessel)):
            knoepfe.pack_start(
                fen._knopf(
                    _("Edit place …"),
                    danach(lambda: fen._bearbeite(self._handle(schluessel))),
                ),
                False, False, 0,
            )  # fmt: skip
        knoepfe.pack_end(
            fen._knopf(_("Close"), lambda _k: blase.schliesse()), False, False, 0
        )
        box.pack_start(knoepfe, False, False, 0)
        if kern.ort(self.db, self._handle(schluessel)):
            box.pack_start(
                self.such_zeile(self._handle(schluessel), lambda: blase.schliesse()),
                False, False, 0,
            )  # fmt: skip
        else:
            box.pack_start(
                fen._zeile(
                    fen._knopf(
                        _("Search and create this place individually …"),
                        danach(lambda: fen.neuer_ort(name)),
                        _("The place is not in Gramps yet. Searches for it in GOV and Ariadne"),
                    )
                ),
                False, False, 0,
            )  # fmt: skip
        extra = (
            ansicht.angaben(schluessel, self.treffer, self.aktionen) if treffer else []
        )
        if extra:
            liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            for akt in extra:
                kasten = Gtk.CheckButton(label="%s: %s" % (akt.art, akt.neu))
                kasten.set_active(akt.an)
                kasten.set_tooltip_text(akt.hinweis)
                kasten.connect("toggled", self._angabe_geaendert, akt)
                liste.pack_start(kasten, False, False, 0)
            rahmen = Gtk.ScrolledWindow()
            rahmen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            rahmen.set_propagate_natural_height(True)
            rahmen.set_max_content_height(240)
            rahmen.add(liste)
            box.pack_start(fen._text(_("Also apply:")), False, False, 0)
            box.pack_start(rahmen, True, True, 0)
        blase = Blase(self.bild, schluessel, rechteck, box)
        return blase

    def _gleichnamige(self, schluessel):
        """Mehrere gleichnamige Orte: verschmelzen, einen wählen oder neu anlegen."""
        fen, stand = self.fenster, self.hierarchie
        ergebnis = gleiche.klaere(
            fen, self.treffer[schluessel].kandidaten,
            stand.objekte[schluessel].hauptname()[0], fen.merker, RUECKGAENGIG,
            schluessel, True,
        )  # fmt: skip
        if ergebnis is None:
            return
        art, handle, meldung = ergebnis
        if self.hierarchie is stand:  # sonst wurde der Ort inzwischen gewechselt
            self.treffer[schluessel] = (
                kern.Treffer(handle, kern.SICHER, SELBST)
                if handle
                else kern.Treffer(None, kern.NEU, SELBST)
            )
            self._fuellen(True)
        if art == gleiche.VERSCHMELZEN:
            fen.auffrischen()
        self.meldung.set_text(meldung)

    def _angabe_geaendert(self, kasten, akt):
        akt.an = kasten.get_active()
        self._zeichnen()

    def _gezogen(self, weg, bleibt):
        """Kasten auf einen anderen gezogen: beide Orte zusammenführen"""
        fen = self.fenster
        if weg == bleibt:
            self.meldung.set_text(_("Both boxes already stand for the same place in Gramps."))
            return
        meldung = gleiche.gezogen(fen, weg, bleibt, fen.merker, RUECKGAENGIG)
        if meldung:
            fen.auffrischen()
        self.meldung.set_text(meldung or _("Not merged, nothing was changed."))

    def _gezogen_unten(self, quelle, ziel):
        """Im unteren Diagramm kann einer der beiden Orte in Gramps noch fehlen"""
        eins, zwei = self._handle(quelle), self._handle(ziel)
        if kern.ort(self.db, eins) and kern.ort(self.db, zwei):
            self._gezogen(eins, zwei)
            return
        neu, handle = (quelle, zwei) if kern.ort(self.db, zwei) else (ziel, eins)
        place = kern.ort(self.db, handle)
        if place is None:
            text = (
                _(
                    "Neither place is in Gramps yet, so there is nothing to merge. Just "
                    "check the right one."
                )
            )
        elif any(t.handle == handle for t in self.treffer.values()):
            text = _("%s is already assigned to another box.") % kern.bezeichnung(place)
        else:
            self.treffer[neu] = kern.Treffer(handle, kern.SICHER, SELBST)
            self._fuellen(True)
            text = _("“%s” is not created, %s from Gramps is used.") % (
                self.hierarchie.objekte[neu].hauptname()[0], kern.bezeichnung(place),
            )  # fmt: skip
        self.meldung.set_text(text)

    def _zuordnung_aendern(self, schluessel):
        if schluessel == self.hierarchie.wurzel:
            return
        frage = QuestionDialog2(
            self.hierarchie.objekte[schluessel].hauptname()[0],
            _("Which place in Gramps is this?"),
            _("Choose existing place"),
            _("Create new"),
            parent=self.fenster.window,
        )
        if frage.run():
            place = self.fenster._waehle_ort()
            if place is None:
                return
            if any(t.handle == place.handle for t in self.treffer.values()):
                self.fenster._fehler(
                    _("Already taken"),
                    _("This place is already assigned to another entry."),
                )
                return
            neu = kern.Treffer(place.handle, kern.SICHER, SELBST)
        else:
            neu = kern.Treffer(None, kern.NEU, SELBST)
        self.treffer[schluessel] = neu
        self._fuellen()

    def _vorschau(self, *geaendert):
        # beim Abhaken eines Vorschlags (ohne Angabe) bleibt der Ausschnitt stehen
        self._zeige_jahr(self.jahr.get_value_as_int(), bool(geaendert))

    def _zeige_jahr(self, jahr, rollen=True):
        """Antwort und dicke Linie in beiden Diagrammen für dieses Jahr."""
        tag = kern.datetime.date(jahr, 7, 1).toordinal()
        zeilen = []
        for woher, bild in (
            (_("In Gramps"), self.jetzt),
            (_("According to ") + self.hierarchie.herkunft if self.hierarchie else "", self.bild),
        ):
            namen = bild.hervorheben(tag)
            if rollen:
                bild.zeige_weg()
            if namen:
                zeilen.append(
                    "<b>%s:</b> %s"
                    % (
                        woher,
                        html.escape("  →  ".join(namen))
                        if len(namen) > 1
                        else _("no enclosing place is entered for %d") % jahr,
                    )
                )
        self.antwort.set_markup("\n".join(zeilen))

    def _uebernehmen(self, _knopf):
        if RUECKGAENGIG.laeuft:
            return
        auswahl = [a for a in self.aktionen if a.an]
        if not auswahl:
            self.fenster._fehler(_("Nothing selected"), _("Please check suggestions."))
            return
        if any(
            t.handle and not kern.ort(self.db, t.handle) for t in self.treffer.values()
        ):
            self.leeren()
            self.fenster._fehler(
                _("Places have changed"),
                _("An assigned place has been deleted in the meantime. Please load again."),
            )
            return
        planer = self.planer
        geaendert, neu = RUECKGAENGIG.ausfuehren(
            self.db,
            _("Applied from %s for %s")
            % (
                self.hierarchie.herkunft,
                kern.bezeichnung(kern.ort(self.db, self.fenster.place)),
            ),
            lambda: planer.ausfuehren(auswahl),
        )
        for schluessel, handle in planer.neu_angelegt.items():
            self.treffer[schluessel] = kern.Treffer(handle, kern.SICHER, _("newly created"))
        self._fuellen()
        self.fenster.auffrischen()
        self.meldung.set_text(
            _(
                "%d changes applied, %d places created. You can go back with “Undo” at the "
                "top right."
            ) % (geaendert, neu)
        )


class Ortshierarchie(tool.Tool, ManagedWindow):
    """Fenster mit den Reitern GOV, Wikipedia, Ariadne, Zeit vor 1806, Prüfen, Doppelte."""

    def __init__(self, dbstate, user, options_class, name, callback=None):
        self.uistate = user.uistate
        self.dbstate = dbstate
        tool.Tool.__init__(self, dbstate, options_class, name)
        ManagedWindow.__init__(self, self.uistate, [], self.__class__)

        self.kenner = bestand.Kenner()  # von wann bis wann es die Orte gab
        self.quelle = kern.GovQuelle(os.path.join(USER_DATA, "ortshierarchie_gov"))
        self.werte = einstellungen.laden()
        self.ariadne = ariadne.AriadneQuelle(einstellungen.ARIADNE)
        self.ariadne.einstellen(self.werte)
        kern.sprachen.anwenden(self.werte)
        namen.KUERZEN = self.werte["namen_kuerzen"]
        self.place = None
        self.leser = stelle.Leser()  # Artikel für „Nachlesen“
        self.netz = {
            seite: wiki.WikiQuelle(None, seite)
            for seite in netzsuche.ZUERST + netzsuche.WEITERE
        }
        self._webseiten_anwenden()
        self.funde = []
        self.trotzdem = set()  # Länder, zu denen Claude trotz Hinweis lesen soll
        self.wartet_auf_claude = None  # Artikel, dessen Text für Claude kopiert wurde
        self.vor_google = ""  # Zwischenablage, bevor Google geöffnet wurde
        self.artikel = None
        self.abschnitte = []
        self.alle_namen = []  # andere Schreibweisen aus den Texten
        self.namensfunde = []  # davon am Ort noch nicht eingetragen
        self.befunde = []
        self.paare = []
        # zum gewählten Ort: Verwendung, Lücken und Prüfung für das Diagramm
        self.verwendung = self._bekannt = None
        self.luecken = []
        self.ortsbefunde = {}
        self.spitzen = {}  # oberste Orte mit Zeit ohne Oberort, siehe oh_spitze
        self._lauf = 0
        self.merker = gleiche.Merker()

        fenster = Gtk.Window()
        self._groesse, self._gesetzt = None, 0.0  # zuletzt selbst eingestellt
        fenster.set_default_size(1240, 820)
        self.set_window(fenster, None, TITEL)
        fenster.connect("notify::is-active", self._claude_zurueck)

        # Plananzeigen: Abgleich, Vorschläge und Vorschau je Datenquelle
        self.gov_plan = Plan(self, self.werte["jahr_gov"])
        self.wiki_plan = Plan(self, self.werte["jahr_wiki"])
        self.ariadne_plan = Plan(self, self.werte["jahr_ariadne"])
        self.text_plan = Plan(self, self.werte["jahr_gov"])

        buch = Gtk.Notebook()
        buch.append_page(self._seite_gov(), Gtk.Label(label=_("Build from GOV")))
        buch.append_page(self._seite_wiki(), Gtk.Label(label=_("From Wikipedia and websites")))
        buch.append_page(self._seite_ariadne(), Gtk.Label(label=_("Build from Ariadne")))
        self.textreiter = textfenster.Textreiter(self, self.text_plan)
        buch.append_page(self.textreiter.seite, Gtk.Label(label=_("From text file")))
        buch.append_page(self._seite_zeit(), Gtk.Label(label=_("Before 1806")))
        buch.append_page(self._seite_pruefen(), Gtk.Label(label=_("Check hierarchy")))
        buch.append_page(self._seite_doppelte(), Gtk.Label(label=_("Duplicate places")))
        self.landkarte = kartenfenster.Kartenreiter(self, self.werte["jahr_gov"])
        buch.append_page(self.landkarte.seite, Gtk.Label(label=_("Map and globe")))
        self.inhalt = buch
        self._davor = 0  # Reiter, von dem aus „Zeit vor 1806“ gewählt wurde
        buch.connect("switch-page", self._reiter_gewechselt)
        kopf = self._seite()
        self.ort_label = self._text(_("No place chosen"))
        self.folgen = Gtk.CheckButton(label=_("Follow selection in Gramps"))
        self.folgen.set_active(self.werte["folgen"])
        self.folgen.set_tooltip_text(
            _(
                "If you click another place in Gramps, this window follows. As long as "
                "something is still checked here to be applied, it waits."
            )
        )
        self.folgen.connect("toggled", self._folgen_geaendert)
        self.wechsel = self._knopf(
            "", lambda _k: self.wechsle(self.uistate.get_active("Place"))
        )
        self.wechsel.set_no_show_all(True)
        zeile = self._zeile(
            self._knopf(_("Choose place …"), self._ort_gewaehlt),
            self.ort_label,
            self.folgen,
            self.wechsel,
        )
        zeile.pack_start(
            self._knopf(
                _("Search new place …"),
                lambda _k: self.neuer_ort(),
                _("Search GOV or Ariadne for a place that is not in Gramps yet and create it"),
            ),
            False, False, 0,
        )  # fmt: skip
        zeile.reorder_child(zeile.get_children()[-1], 1)
        self.herkunft = None  # Ort, von dem aus ein anderer Kasten gesucht wurde
        self.heim = self._knopf("", self._heim, _("Back to the place you were at before"))
        self.heim.set_no_show_all(True)
        zeile.pack_start(self.heim, False, False, 0)
        zeile.pack_end(
            self._knopf(
                _("Close"), lambda _k: self.close(), _("Closes the Place Hierarchy window")
            ),
            False, False, 0,
        )  # fmt: skip
        zeile.pack_end(
            self._knopf(
                _("Settings …"),
                self._einstellungen,
                _("Start values as well as version, authors and license (Info tab)"),
            ),
            False, False, 0,
        )  # fmt: skip
        self.zurueck = self._knopf(_("Undo", "button"), self._rueckgaengig)
        zeile.pack_end(self.zurueck, False, False, 0)
        kopf.pack_start(zeile, False, False, 0)
        kopf.pack_start(buch, True, True, 0)
        fenster.add(kopf)

        self._signal = self.dbstate.connect("database-changed", self._db_gewechselt)
        # auch Änderungen von außerhalb zeigen (Ortseditor, Bearbeiten > Rückgängig)
        self._wartet = False
        self._db = self.dbstate.db
        self._ort_signale = [
            self._db.connect("place-" + art, self._orte_geaendert)
            for art in ("add", "update", "delete", "rebuild")
        ]
        self._ort_signale += [
            self._db.connect("event-" + art, self._orte_geaendert)
            for art in ("add", "update", "delete", "rebuild")
        ]
        # Klicks auf Orte in Gramps mitbekommen, auch vor dem ersten Öffnen der Orte
        self.uistate.register(self.dbstate, "Place", 0)
        self._auswahl_wartet = self._neu_gewaehlt = False
        self._verlauf = self.uistate.get_history("Place")
        self._verlauf_signal = self._verlauf.connect(
            "active-changed", self._auswahl_geaendert
        )
        OFFEN[:] = [self]
        aktiv = START_ORT.pop() if START_ORT else self.uistate.get_active("Place")
        START_ORT.clear()
        if aktiv:
            self._setze_ort(kern.ort(self.dbstate.db, aktiv))
        self.auffrischen()
        self.show()

    def build_menu_names(self, obj):
        # Das zweite Feld erlaubt Unterfenster (Ortseditor, Ortsauswahl)
        return (TITEL, TITEL)

    def close(self, *obj):
        if self._signal is not None:
            self.dbstate.disconnect(self._signal)
            self._signal = None
            for signal in self._ort_signale:
                self._db.disconnect(signal)
            self._verlauf.disconnect(self._verlauf_signal)
            self._lauf += 1  # laufende Suche beenden
            if self.buchfenster is not None and not self.buchfenster.zu:
                self.buchfenster.window.close()
            OFFEN.clear()
        ManagedWindow.close(self, *obj)

    def _db_gewechselt(self, *_args):
        self.close()

    @property
    def plaene(self):
        return self.gov_plan, self.wiki_plan, self.ariadne_plan, self.text_plan

    def merke_kartenquelle(self, wahl):
        self.werte["karte_quelle"] = wahl
        try:
            einstellungen.speichern(self.werte)
        except OSError:
            pass  # gilt dann nur für dieses Fenster

    # --- Auswahl in Gramps
    def _folgen_geaendert(self, _knopf):
        self.werte["folgen"] = self.folgen.get_active()
        try:
            einstellungen.speichern(self.werte)
        except OSError:
            pass  # gilt dann nur für dieses Fenster
        self._auswahl_geaendert()

    def _auswahl_geaendert(self, *_args):
        self._neu_gewaehlt = True
        if not self._auswahl_wartet:
            self._auswahl_wartet = True
            GLib.idle_add(self._folge_auswahl)

    def unfertig(self, ausser=None):
        """Gibt es hier Vorschläge, die beim Wechseln verloren gingen?"""
        return (
            any(a.an for p in self.plaene if p is not ausser for a in p.aktionen)
            or bool(self.abschnitte) and self.wiki_plan.hierarchie is None
        )

    def _folge_auswahl(self):
        """Dem in Gramps gewählten Ort folgen oder den Wechsel anbieten."""
        self._auswahl_wartet = False
        # nur einem neuen Klick folgen, sonst spränge „Ort wählen …“ zurück
        neu, self._neu_gewaehlt = self._neu_gewaehlt, False
        if self._signal is None:
            return False
        db = self.dbstate.db
        place = kern.ort(db, self.uistate.get_active("Place"))
        anders = place is not None and kern.siedlung(db, place).handle != self.place
        if anders and neu and self.folgen.get_active() and not (
            RUECKGAENGIG.laeuft or self.unfertig()
        ):
            self.wechsle(place.handle)
            anders = False
        if anders:
            self.wechsel.set_label(_("Switch to: ") + kern.bezeichnung(place))
        self.wechsel.set_visible(anders)
        return False

    def neuer_ort(self, name=""):
        """Ort suchen, der noch nicht in Gramps steht, anlegen und hier zeigen"""
        if RUECKGAENGIG.laeuft or not self.inhalt.get_sensitive() or not self._verlassen():
            return
        handle, wikipedia = ortsuche.frage(
            self.dbstate, self.uistate, self.track, self.window, name, self.quelle, self.ariadne
        )
        if handle:
            self.auffrischen()
            self.wechsle(handle)
            if wikipedia:
                self.suche_ort(handle, 1)

    def _verlassen(self, ausser=None):
        """Angehaktes ginge beim Wechseln verloren: vorher fragen"""
        return not self.unfertig(ausser) or bool(
            QuestionDialog2(
                _("Show another place?"),
                _(
                    "Something for this place is still waiting to be applied. If you switch, "
                    "this selection is lost. Nothing changes in Gramps."
                ),
                _("Switch"), _("Stay here"), parent=self.window,
            ).run()
        )  # fmt: skip

    def suche_ort(self, handle, reiter):
        """Einen Ort aus dem Flussdiagramm in einer Quelle suchen"""
        if RUECKGAENGIG.laeuft or not self.inhalt.get_sensitive():
            return
        if handle != self.place:
            if not self._verlassen():
                return
            herkunft = self.herkunft or self.place
            self.wechsle(handle)
            self.herkunft = herkunft if herkunft != self.place else None
            self._zeige_heim()
        self.inhalt.set_current_page(reiter)
        {0: self._laden, 1: self._netz_suchen, 2: self._ariadne_suchen}[reiter](None)

    def _zeige_heim(self):
        place = kern.ort(self.dbstate.db, self.herkunft)
        if place:
            self.heim.set_label(_("← Back to ") + kern.bezeichnung(place))
        self.heim.set_visible(place is not None)

    def _heim(self, _knopf):
        if self._verlassen():
            self.wechsle(self.herkunft)

    def wechsle(self, handle):
        """Fenster auf einen anderen Ort umstellen."""
        self._setze_ort(kern.ort(self.dbstate.db, handle))
        self.wechsel.set_visible(False)

    # --- Verwendung und Lücken
    def _untersuche(self):
        """Lücken und Auffälligkeiten sofort zeigen, Verwendungen nach und nach."""
        self._lauf += 1
        self.luecken, self.ortsbefunde, self.spitzen = [], {}, {}
        self.verwendung = None
        db = self.dbstate.db
        if kern.ort(db, self.place) is None:
            for plan in self.plaene:
                plan.befund.set_text("")
            return
        self.verwendung = kern.Verwendung(db, self.place)
        self.spitzen = spitze.offene(db, self.place, self.kenner)
        for handle in [self.place] + sorted(kern.vorfahren(db, self.place)):
            place = kern.ort(db, handle)
            funde = place and (
                kern.pruefe_ort(db, place, False) + bestand.pruefe(db, place, self.kenner)
            )
            if funde:
                self.ortsbefunde[handle] = funde
        weg = [self.place] + sorted(kern.vorfahren(db, self.place))
        for gruppe in gleiche.gruppen(db, weg, self.merker):
            for handle in gruppe:
                place = kern.ort(db, handle)
                fund = kern.Befund(
                    kern.WARNUNG, place,
                    _("%d places with the same name in the diagram: %s.")
                    % (
                        len(gruppe),
                        ", ".join(kern.bezeichnung(kern.ort(db, h)) for h in gruppe),
                    ),
                    _("Merge if it is the same place"),
                )  # fmt: skip
                fund.gleiche = gruppe
                self.ortsbefunde.setdefault(handle, []).append(fund)
        for bleibt, geht, wechsel in umbenannt.paare(db, self.merker, weg):
            for handle in (bleibt, geht):
                fund = kern.Befund(
                    kern.HINWEIS, kern.ort(db, handle),
                    _("Perhaps the same place, just renamed: %s.") % wechsel.text(),
                    _("Turn into one place with two names"),
                )  # fmt: skip
                fund.wechsel = bleibt, geht, wechsel
                self.ortsbefunde.setdefault(handle, []).append(fund)
        if self._bekannt is not None and self._bekannt.wurzel == self.place:
            # bis zum neuen Ergebnis mit den bekannten Verwendungen rechnen
            vorlaeufig = self._bekannt.mit_neuen_orten()
            self.luecken = vorlaeufig.luecken()
            text = vorlaeufig.text(self.luecken)
        else:
            self.luecken = self.verwendung.luecken()
            text = _("Looking up where it is used …")
        for plan in self.plaene:
            plan.befund.set_text(text)
        GLib.idle_add(
            self._suche_verwendung, self._lauf, self.verwendung, self.verwendung.sammeln()
        )

    def _suche_verwendung(self, lauf, verwendung, schritte):
        if lauf != self._lauf:
            return False  # überholt
        if RUECKGAENGIG.laeuft:
            return True
        for _nummer in range(SCHRITTE):
            if next(schritte, schritte) is schritte:
                break
        else:
            return True
        self._bekannt = verwendung
        self.luecken = verwendung.luecken()
        text = verwendung.text(self.luecken)
        for plan in self.plaene:
            plan.befund.set_text(text)
            plan._zeichnen()
        return False

    def _zeige_verwendungen(self, luecke, treffer=None):
        """Betroffene Ereignisse auflisten; das gewählte wird geöffnet."""
        db = self.dbstate.db
        eintraege, zeilen = [], []
        for datum, klasse, handle, ort in treffer or luecke.ereignisse:
            if klasse == "Event":
                if not db.has_event_handle(handle):
                    continue
                ereignis = db.get_event_from_handle(handle)
                art, name = str(ereignis.get_type()), ereignis.get_description()
                wer = []
                for klasse2, handle2 in db.find_backlink_handles(
                    handle, ["Person", "Family"]
                ):
                    wer.append(kern.wer_text(db, klasse2, handle2))
                name = "; ".join(wer) or name
            else:
                art, name = _("Ordinance", "event of a family"), kern.wer_text(db, klasse, handle)
            eintraege.append((klasse, handle))
            zeilen.append(
                [kern.zeit_text(datum), art, name, kern.bezeichnung(kern.ort(db, ort))]
            )
        if not zeilen:
            return
        nummer = self._auswahl(
            _("%d events in the gap at %s")
            % (len(zeilen), kern.bezeichnung(kern.ort(db, luecke.ort))),
            [(_("Date"), 160), (_("Type"), 120), (_("Who"), 320), (_("Place"), 200)],
            zeilen,
            _("Open event"),
        )
        if nummer is None:
            return
        klasse, handle = eintraege[nummer]
        editor, lesen = {
            "Event": (EditEvent, db.get_event_from_handle),
            "Person": (EditPerson, db.get_person_from_handle),
            "Family": (EditFamily, db.get_family_from_handle),
        }[klasse]
        try:
            editor(self.dbstate, self.uistate, self.track, lesen(handle))
        except WindowActiveError:
            pass

    def _klaer_knopf(self, reihe, suche, vorschlag, dialog, antwort):
        """Knopf „Klären …“ an einem Vorschlag mit mehreren gleichnamigen Orten"""

        def geklickt(_knopf):
            suche.klaeren = vorschlag.unklar
            dialog.response(antwort)

        knopf = self._knopf(
            _("Clarify …"), geklickt, _(
                "Merge the places with the same name or choose the one that is meant"
            )
        )
        knopf.set_valign(Gtk.Align.START)
        reihe.pack_start(knopf, False, False, 0)

    def _klaere(self, suche, plan):
        """Gleichnamige Orte zu suche.klaeren entscheiden; True, wenn entschieden"""
        wechsel = getattr(suche, "umbenannt", {}).get(suche.klaeren)
        if wechsel:
            andere = suche.treffer[suche.klaeren].kandidaten
            meldung = umbenannt.frage(
                self, suche.handle, andere[0] if andere else None, wechsel, self.merker,
                RUECKGAENGIG, suche.klaeren,
            )  # fmt: skip
            if meldung:
                self.auffrischen()
                plan.meldung.set_text(meldung)
            return meldung is not None
        ergebnis = gleiche.klaere(
            self, suche.treffer[suche.klaeren].kandidaten,
            suche.hier.objekte[suche.klaeren].hauptname()[0], self.merker, RUECKGAENGIG,
            suche.klaeren,
        )  # fmt: skip
        if ergebnis is None:
            return False
        self.auffrischen()
        plan.meldung.set_text(ergebnis[2])
        return True

    def _gov_frage(self, place):
        """GOV-Kennung zu einem Ort erfragen; None, wenn nichts gewählt wurde."""
        name = kern.suchname(place)
        zeilen = self._gov_treffer(name, place) if name else []
        return self._gov_auswahl(name, zeilen) if zeilen else None

    def _suche_luecke(self, luecken, plan):
        """GOV befragen; liefert (Suche oder None, Meldung)."""

        def melden(text):
            plan.meldung.set_text(_("Looking for suggestions in GOV: %s …") % text)
            process_pending_events()

        db = self.dbstate.db
        place = kern.ort(db, self.place)
        geladen = self.gov_plan.hierarchie
        self.inhalt.set_sensitive(False)
        try:
            melden(place.get_name().get_value())
            kennung = (
                geladen.wurzel
                if geladen
                else kern.gov_kennung(place) or self._gov_frage(place)
            )
            if not kennung:
                return None, _("The place is not assigned in GOV.")
            hierarchie = lueckensuche.LueckenHierarchie(
                self.quelle,
                kennung,
                self.verwaltung,
                self.kurz_haken.get_active(),
                melden,
            )
            suche = lueckensuche.Suche(
                db, hierarchie, self.place, luecken, self._gov_frage
            )
            if not geladen:
                self.gov_feld.set_text(kennung)
            return suche, ""
        except kern.GovFehler as err:
            return None, _("GOV cannot be reached right now: %s") % err
        finally:
            self.inhalt.set_sensitive(True)
            plan.meldung.set_text("")

    def _schliesse_luecke(self, luecken, plan):
        """Vorschläge für eine Lücke suchen, zeigen und Angehaktes übernehmen."""
        if RUECKGAENGIG.laeuft or not self.inhalt.get_sensitive():
            return
        db, stand = self.dbstate.db, self.place
        if kern.ort(db, luecken[0].ort) is None:
            return
        suche, fehler = self._suche_luecke(luecken, plan)
        if self._signal is None or self.dbstate.db is not db or self.place != stand:
            return  # Fenster oder Ort während der Abfrage gewechselt
        ereignisse = [e for x in luecken for e in x.ereignisse]
        while True:
            dialog = self._luecken_dialog(luecken, suche, fehler, len(ereignisse))
            antwort = dialog.run()
            dialog.destroy()
            if antwort == ANTWORT_KLAEREN:
                if self._klaere(suche, plan):
                    if self.place == stand and kern.ort(db, luecken[0].ort):
                        self._schliesse_luecke(luecken, plan)
                    return
                continue
            if antwort != ANTWORT_SELBST:
                break
            oben = self._waehle_ort()
            if oben:
                hindernis = suche.eigener(oben.handle)
                if hindernis:
                    self._fehler(_("Not possible"), hindernis)
        if antwort == ANTWORT_OBERSTER:
            spitze._bestaetige(plan, luecken[0].ort, True)
        elif antwort == ANTWORT_EREIGNISSE:
            self._zeige_verwendungen(luecken[0], ereignisse)
        elif antwort == ANTWORT_WIKIPEDIA:
            self.inhalt.set_current_page(1)
            self._netz_suchen(None)
        elif antwort == ANTWORT_FRUEH:
            self._fruehe_zeit(luecken[0].ort if luecken[0].ort in self.spitzen else None)
        elif antwort == Gtk.ResponseType.OK and suche:
            geaendert, neu = RUECKGAENGIG.ausfuehren(
                db,
                _("Gap closed at %s") % kern.bezeichnung(kern.ort(db, suche.ort)),
                suche.ausfuehren,
            )
            self.auffrischen()
            plan.meldung.set_text(
                _("%d %s applied, %d %s created. You can go back with “Undo” at the top right.")
                % (
                    geaendert, _("entry") if geaendert == 1 else _("entries"),
                    neu, _("place", "one") if neu == 1 else _("places"),
                )
            )

    def _kuerze_namen(self, fenster=namenfenster):
        """Fenster „Namen kürzen“ oder „Fremde Sprachen“, danach alles auf den neuen Stand"""
        if not self.dbstate.is_open() or not self.inhalt.get_sensitive():
            return
        meldung = fenster.zeige(self, RUECKGAENGIG)
        if meldung:
            place = kern.ort(self.dbstate.db, self.place)
            if place:
                self.ort_label.set_text(kern.bezeichnung(place))
            self.auffrischen()
            for plan in self.plaene:
                plan.meldung.set_text(meldung)
            self.pruef_status.set_text(meldung)

    def setze_kuerzen(self, an):
        """Einstellung aus dem Fenster „Zeit vor 1806“ übernehmen und merken"""
        self.werte["namen_kuerzen"] = namen.KUERZEN = an
        try:
            einstellungen.speichern(self.werte)
        except OSError:
            pass  # gilt dann nur, bis das Fenster geschlossen wird

    def _reiter_gewechselt(self, _buch, _seite, nummer):
        if nummer == REITER_KARTE:
            self.landkarte.zeige()
        if nummer != REITER_ZEIT:
            self._davor = nummer
        elif self.inhalt.get_mapped():
            GLib.idle_add(self._zeit_reiter)

    def _zeit_reiter(self):
        """Der Reiter öffnet gleich sein Fenster, danach geht es zurück zum Diagramm."""
        if self._signal is None or self.inhalt.get_current_page() != REITER_ZEIT:
            return False
        if kern.ort(self.dbstate.db, self.place) is None:
            return False  # der Reiter selbst sagt, was zu tun ist
        uebernommen = self._fruehe_zeit()
        if self._signal is not None and self.inhalt.get_current_page() == REITER_ZEIT:
            # das Ergebnis steht nur in den Reitern davor
            self.inhalt.set_current_page(
                0 if uebernommen and self._davor > REITER_ZEIT else self._davor
            )
        return False

    def _fruehe_zeit(self, oberster=None):
        """Vorschläge aus der Geschichtskarte, Jahr 1 bis 1850; True, wenn übernommen."""
        if RUECKGAENGIG.laeuft or not self.inhalt.get_sensitive():
            return
        if self.place is None or kern.ort(self.dbstate.db, self.place) is None:
            self._fehler(_("No place chosen"), _("Please choose a place first."))
            return
        reiter = self.inhalt.get_current_page()
        reiter = self._davor if reiter == REITER_ZEIT else reiter
        plan = {1: self.wiki_plan, REITER_ARIADNE: self.ariadne_plan, REITER_TEXT: self.text_plan}.get(
            reiter, self.gov_plan
        )
        return fruehfenster.zeige(self, plan, RUECKGAENGIG, oberster)

    # --- Richtigstellung
    def _suche_richtig(self, handle, plan):
        """GOV zum Ort befragen; ohne GOV bleiben die gerechneten Möglichkeiten."""

        def melden(text):
            plan.meldung.set_text(_("Looking for suggestions in GOV: %s …") % text)
            process_pending_events()

        db = self.dbstate.db
        place = kern.ort(db, handle)
        hierarchie, fehler, leben = None, "", {}
        self.inhalt.set_sensitive(False)
        try:
            melden(place.get_name().get_value())
            kennung = kern.gov_kennung(place) or next(
                (
                    k
                    for k, t in self.gov_plan.treffer.items()
                    if t.handle == handle and t.guete in (kern.SICHER, kern.WAHRSCHEINLICH)
                ),
                None,
            )
            kennung = kennung or self._gov_frage(place)
            if kennung:
                hierarchie = lueckensuche.LueckenHierarchie(
                    self.quelle, kennung, self.verwaltung,
                    self.kurz_haken.get_active(), melden,
                )  # fmt: skip
            else:
                fehler = _("The place is not assigned in GOV.")
            leben = self._leben_der_oberorte(place, melden)
        except kern.GovFehler as err:
            fehler = _("GOV cannot be reached right now: %s") % err
        finally:
            self.inhalt.set_sensitive(True)
            plan.meldung.set_text("")
        place = kern.ort(db, handle) if self.dbstate.db is db else None
        return place and richtig.Richtigstellung(db, place, hierarchie, leben), fehler

    def _leben_der_oberorte(self, place, melden):
        """{Handle: (von, bis, Fundstelle)} der Oberorte, bei denen der Anfang fehlt"""
        db, ergebnis, offen = self.dbstate.db, {}, []
        for ref in place.get_placeref_list():
            oben, zeit = kern.ort(db, ref.ref), kern.gemeint(ref.get_date_object())
            if not oben or not zeit or zeit[0] is not None or zeit[1] is None:
                continue
            geladen = self.gov_plan.hierarchie  # steht er schon im unteren Diagramm?
            for kennung, treffer in self.gov_plan.treffer.items():
                if geladen and treffer.handle == ref.ref and treffer.guete in (
                    kern.SICHER, kern.WAHRSCHEINLICH,
                ):  # fmt: skip
                    obj = geladen.objekte.get(kennung)
                    teile = lueckensuche.bestehen(obj) if hasattr(obj, "typen") else []
                    if teile and teile != [lueckensuche.IMMER]:
                        ergebnis[ref.ref] = teile[0][0], teile[-1][1], "GOV"
            if ref.ref not in ergebnis:
                offen.append(oben)
        if offen:
            self.kenner.suche(
                offen, self.quelle, self.netz[netzsuche.WIKIPEDIA], melden=melden
            )
            for oben in offen:
                fund = self.kenner.frage(oben)
                if fund:
                    ergebnis[oben.handle] = (*fund.spanne(), fund.quelle)
        return ergebnis

    def _stelle_richtig(self, handle, plan):
        """Vorschläge zu den Auffälligkeiten eines Ortes zeigen und übernehmen."""
        if RUECKGAENGIG.laeuft or not self.inhalt.get_sensitive():
            return
        db, stand = self.dbstate.db, self.place
        if kern.ort(db, handle) is None:
            return
        suche, fehler = self._suche_richtig(handle, plan)
        if (
            suche is None or self._signal is None
            or self.dbstate.db is not db or self.place != stand
        ):  # fmt: skip
            return  # Fenster oder Ort während der Abfrage gewechselt
        antwort = ANTWORT_KLAEREN
        while antwort == ANTWORT_KLAEREN:
            dialog = self._richtig_dialog(suche, fehler)
            antwort = dialog.run()
            dialog.destroy()
            if antwort == ANTWORT_KLAEREN and self._klaere(suche, plan):
                if kern.ort(db, handle):
                    self._stelle_richtig(handle, plan)
                return
        if antwort == ANTWORT_WIKIPEDIA:
            if handle != self.place:
                self.wechsle(handle)
            self.inhalt.set_current_page(1)
            self._netz_suchen(None)
        elif antwort == ANTWORT_SELBST:
            self._bearbeite(handle)
        elif antwort == Gtk.ResponseType.OK:
            gewaehlt = len(suche.gewaehlt())
            geaendert, neu = RUECKGAENGIG.ausfuehren(
                db, _("Correction for %s") % suche.ort, suche.ausfuehren
            )
            self.auffrischen()
            text = _("%d of %d corrections applied") % (geaendert, gewaehlt)
            if neu:
                text += _(", %d %s created") % (neu, _("place", "one") if neu == 1 else _("places"))
            text += _(". You can go back with “Undo” at the top right.")
            if geaendert < gewaehlt:
                text += _(" The rest no longer matched after that, please search again.")
            plan.meldung.set_text(text)

    def _richtig_dialog(self, suche, fehler):
        """Fenster mit den Möglichkeiten je Überschneidung und den Angaben des GOV."""
        dialog = Gtk.Dialog(
            title=_("Correction for %s") % suche.ort,
            transient_for=self.window, modal=True,
        )  # fmt: skip
        dialog.set_default_size(820, 560)
        knopf = dialog.add_button(_("Search Wikipedia and websites"), ANTWORT_WIKIPEDIA)
        if suche.handle != self.place:
            knopf.set_tooltip_text(
                _(
                    "The window switches to “%s” for this. Suggestions for the current place "
                    "that have not been applied yet are lost."
                ) % suche.name
            )
        dialog.add_button(_("Edit place …"), ANTWORT_SELBST)
        dialog.add_button(_("Close"), Gtk.ResponseType.CANCEL)
        ok = dialog.add_button(_("Apply selected"), Gtk.ResponseType.OK)
        box = self._seite()

        def ueberschrift(text):
            kopf = self._text()
            kopf.set_max_width_chars(90)
            kopf.set_markup("<b>%s</b>" % html.escape(text))
            box.pack_start(kopf, False, False, 4)

        def zaehle():
            anzahl = len(suche.gewaehlt())
            ok.set_label(_("Apply selected (%d)") % anzahl)
            ok.set_sensitive(anzahl > 0)

        def umschalten(knopf, eintrag):
            eintrag.aktion.an = knopf.get_active()
            zaehle()

        def zeile(knopf, eintrag):
            text = self._text()
            text.set_max_width_chars(80)
            text.set_markup(
                "%s\n<small>%s</small>"
                % (html.escape(eintrag.text), html.escape(eintrag.grund))
            )
            knopf.add(text)
            knopf.set_sensitive(eintrag.aktion.tun is not None)
            knopf.connect("toggled", umschalten, eintrag)
            reihe = Gtk.Box(spacing=8)
            reihe.pack_start(knopf, True, True, 0)
            quellen = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            for kennung in dict.fromkeys(eintrag.quellen):
                name = suche.hier.objekte[kennung].hauptname()[0]
                quellen.pack_start(
                    self._knopf(
                        _("Reference: ") + (name if len(name) < 26 else name[:24] + "…"),
                        lambda _k, a=kern.gov_link(kennung).get_path(): display_url(a),
                        _("Opens “%s” in GOV") % name,
                    ),
                    False, False, 0,
                )  # fmt: skip
            quellen.set_valign(Gtk.Align.START)
            reihe.pack_start(quellen, False, False, 0)
            if eintrag.unklar:
                self._klaer_knopf(reihe, suche, eintrag, dialog, ANTWORT_KLAEREN)
            box.pack_start(reihe, False, False, 2)

        for frage in suche.fragen:
            ueberschrift(frage.text)
            if not frage.moeglichkeiten:
                box.pack_start(
                    self._text(_("There is no suggestion for this.")), False, False, 2
                )
                continue
            lassen = Gtk.RadioButton(label=_("Leave as is"))
            box.pack_start(lassen, False, False, 2)
            for eintrag in frage.moeglichkeiten:
                zeile(Gtk.RadioButton.new_from_widget(lassen), eintrag)
        if suche.zusaetze:
            ueberschrift(_("Further information from GOV about “%s”") % suche.name)
            for eintrag in suche.zusaetze:
                zeile(Gtk.CheckButton(), eintrag)
        if fehler:
            box.pack_start(self._text(fehler), False, False, 4)
        if not suche.fragen and not suche.zusaetze:
            box.pack_start(
                self._text(
                    _(
                        "There is no suggestion for this. Perhaps searching Wikipedia and "
                        "websites helps."
                    )
                ),
                False, False, 4,
            )  # fmt: skip
        if suche.schritte:
            weg = self._text()
            weg.set_max_width_chars(90)
            weg.set_markup(
                _("<b>This is what GOV says</b>\n<small>%s</small>")
                % html.escape("\n".join("• " + s for s in suche.schritte))
            )
            box.pack_start(weg, False, False, 8)
        rahmen = Gtk.ScrolledWindow()
        rahmen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        rahmen.add(box)
        dialog.get_content_area().pack_start(rahmen, True, True, 0)
        zaehle()
        dialog.show_all()
        return dialog

    def _luecken_dialog(self, luecken, suche, fehler, ereignisse):
        """Fenster mit den Vorschlägen, ihrer Begründung und dem Suchweg."""
        place = kern.ort(self.dbstate.db, luecken[0].ort)
        dialog = Gtk.Dialog(
            title=_("Gap at %s") % kern.bezeichnung(place),
            transient_for=self.window, modal=True,
        )  # fmt: skip
        dialog.set_default_size(780, 520)
        if ereignisse:
            dialog.add_button(
                _("Affected events (%d) …") % ereignisse, ANTWORT_EREIGNISSE
            )
        dialog.add_button(_("Search Wikipedia and websites"), ANTWORT_WIKIPEDIA)
        if luecken[0].art == "oberort" and any(
            x.von is None or x.von < fruehfenster.GRENZE for x in luecken
        ):
            dialog.add_button(_("Before 1806 …"), ANTWORT_FRUEH)
        if suche and suche.art == "oberort" and suche.rest:
            dialog.add_button(_("Choose enclosing place yourself …"), ANTWORT_SELBST).set_tooltip_text(
                _(
                    "For the period without a suggestion (%s) set an existing place from "
                    "Gramps above “%s”"
                )
                % (
                    lueckensuche.zeiten(suche.rest),
                    kern.ort(self.dbstate.db, suche.unten).get_name().get_value(),
                )
            )
        if luecken[0].art == "oberort" and luecken[0].ort not in self.merker.oberste:
            dialog.add_button(OBERSTER, ANTWORT_OBERSTER).set_tooltip_text(OBERSTER_HINWEIS)
        dialog.add_button(_("Close"), Gtk.ResponseType.CANCEL)
        ok = dialog.add_button(_("Apply checked ones"), Gtk.ResponseType.OK)
        box = self._seite()
        kopf = self._text()
        kopf.set_markup(
            "<b>%s</b>"
            % html.escape(
                _("What name did “%s” have in this period: %s?")
                % (place.get_name().get_value(), ", ".join(x.zeit() or "immer" for x in luecken))
                if luecken[0].art == "name"
                else _("What did “%s” belong to in this period: %s?")
                % (place.get_name().get_value(), ", ".join(x.zeit() or "immer" for x in luecken))
            )
        )
        box.pack_start(kopf, False, False, 0)
        vorschlaege = suche.vorschlaege if suche else []

        def zaehle(*_args):
            anzahl = sum(v.aktion.an for v in vorschlaege)
            ok.set_label(_("Apply checked ones (%d)") % anzahl)
            ok.set_sensitive(anzahl > 0)

        def umschalten(kasten, vorschlag):
            vorschlag.aktion.an = kasten.get_active()
            zaehle()

        for vorschlag in vorschlaege:
            text = self._text()
            text.set_max_width_chars(80)
            text.set_markup(
                "<b>%s</b>\n<small>%s</small>"
                % (html.escape(vorschlag.text), html.escape(vorschlag.grund))
            )
            kasten = Gtk.CheckButton()
            kasten.add(text)
            kasten.set_active(vorschlag.aktion.an)
            kasten.set_sensitive(vorschlag.aktion.tun is not None)
            kasten.connect("toggled", umschalten, vorschlag)
            zeile = Gtk.Box(spacing=8)
            zeile.pack_start(kasten, True, True, 0)
            if vorschlag.quelle:
                adresse = kern.gov_link(vorschlag.quelle).get_path()
                knopf = self._knopf(
                    _("Reference", "source passage"),
                    lambda _k, a=adresse: display_url(a),
                    _("Opens the page in GOV that the information comes from"),
                )
                knopf.set_valign(Gtk.Align.START)
                zeile.pack_start(knopf, False, False, 0)
            if vorschlag.unklar:
                self._klaer_knopf(zeile, suche, vorschlag, dialog, ANTWORT_KLAEREN)
            box.pack_start(zeile, False, False, 4)
        if not vorschlaege:
            box.pack_start(
                self._text(
                    fehler
                    or _(
                        "GOV has no suggestion for this period. Perhaps searching Wikipedia "
                        "and websites helps. If you know it yourself, use “Choose enclosing "
                        "place yourself …” below."
                    )
                    if luecken[0].art == "oberort"
                    else _(
                        "GOV has no name for this period. You can double-click the place in "
                        "the diagram and add the name yourself."
                    )
                ),
                False, False, 4,
            )  # fmt: skip
        if suche and suche.schritte:
            weg = self._text()
            weg.set_max_width_chars(90)
            weg.set_markup(
                _("<b>This is how the search was done</b>\n<small>%s</small>")
                % html.escape("\n".join("• " + s for s in suche.schritte))
            )
            box.pack_start(weg, False, False, 8)
        rahmen = Gtk.ScrolledWindow()
        rahmen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        rahmen.add(box)
        dialog.get_content_area().pack_start(rahmen, True, True, 0)
        zaehle()
        dialog.show_all()
        return dialog

    def wachse(self, breiter, hoeher):
        """
        Fenster größer machen, höchstens bis 90 % des Bildschirms. True, wenn es wächst.
        Hat der Benutzer es selbst kleiner gezogen, bleibt es so.
        """
        fenster = self.window
        flaeche = fenster.get_window()
        if flaeche is None or fenster.is_maximized():
            return False
        breite, hoehe = fenster.get_size()
        if self._groesse is None:  # so groß, wie der Bildschirm es beim Öffnen zuließ
            self._groesse = breite, hoehe
        kleiner = breite < self._groesse[0] - 3 or hoehe < self._groesse[1] - 3
        if kleiner and time.monotonic() - self._gesetzt > 1:
            return False
        schirm = fenster.get_display().get_monitor_at_window(flaeche).get_workarea()
        neu = (
            max(breite, min(breite + breiter, int(schirm.width * 0.9))),
            max(hoehe, min(hoehe + hoeher, int(schirm.height * 0.9))),
        )
        if neu == (breite, hoehe):
            return False
        self._groesse, self._gesetzt = neu, time.monotonic()
        fenster.resize(*neu)
        ins_bild(fenster, schirm, *neu)
        return True

    def behebe(self, auswahl):
        """Korrekturen aus der Prüfung ausführen (rückgängig machbar)."""
        db = self.dbstate.db
        anzahl = RUECKGAENGIG.ausfuehren(
            db, _("%d corrections") % len(auswahl), lambda: kern.verbessern(db, auswahl)
        )
        self.auffrischen()
        return anzahl

    def _orte_geaendert(self, *_args):
        """Viele Meldungen auf einmal lösen nur ein Neuzeichnen aus."""
        if not self._wartet:
            self._wartet = True
            GLib.idle_add(self._spaeter_auffrischen)

    def _spaeter_auffrischen(self):
        self._wartet = False
        # Gramps arbeitet Ereignisse auch mitten in einer Änderung ab. Danach
        # frischt die ändernde Stelle selbst auf.
        if self._signal is not None and not RUECKGAENGIG.laeuft:
            self.auffrischen()
        return False

    def auffrischen(self):
        """Diagramme und Rückgängig-Knopf auf den Stand der Datenbank bringen."""
        if self.place and kern.ort(self.dbstate.db, self.place) is None:
            self.place = None
            self.ort_label.set_text(_("No place chosen"))
        self._untersuche()
        for plan in self.plaene:
            plan.auffrischen()
        self.textreiter.auffrischen()
        self._namen_zeigen()
        self.landkarte.auffrischen(self.inhalt.get_current_page() == REITER_KARTE)
        self._folge_auswahl()
        text, fremd = RUECKGAENGIG.stand(self.dbstate.db)
        self.zurueck.set_sensitive(text is not None)
        self.zurueck.set_tooltip_text(
            _("Undoes: ") + text
            if text
            else _("Here you can undo what this window has changed")
        )

    def _rueckgaengig(self, _knopf):
        db = self.dbstate.db
        text, fremd = RUECKGAENGIG.stand(db)
        if text is None:
            self.auffrischen()
            return
        if fremd:
            self._fehler(
                _("Something else was changed after that"),
                _(
                    "After “%s” there was another change in Gramps: “%s”. So that it is not "
                    "lost, please undo it yourself first via Edit > Undo."
                ) % (text, fremd),
            )
            return
        if RUECKGAENGIG.zuruecknehmen(db) is None:
            self._fehler(_("Undo not possible"), _("Gramps refused it."))
        # Listen mit überholtem Inhalt leeren
        self.befunde, self.paare = [], []
        self.befund_modell.clear()
        self.paar_modell.clear()
        self.auffrischen()
        meldung = _("Undone: %s.") % text
        for plan in self.plaene:
            plan.meldung.set_text(meldung)
        self.pruef_status.set_text(meldung + _(" Please check again."))
        self.doppel_status.set_text(meldung + _(" Please search again."))

    # ------------------------------------------------------------ Bausteine
    @staticmethod
    def _knopf(text, funktion, hinweis=None):
        knopf = Gtk.Button(label=text)
        knopf.connect("clicked", funktion)
        if hinweis:
            knopf.set_tooltip_text(hinweis)
        return knopf

    def _lies_nach(self, meldung, adresse, orte, von=None, bis=None, weitere=()):
        """Artikel im Browser an der Stelle öffnen, die zu Ort und Jahren passt."""
        fenster = meldung.get_toplevel()
        meldung.show()
        meldung.set_text(_("Looking for the passage in the article …"))
        fenster.set_sensitive(False)
        process_pending_events()
        try:
            adresse, text = self.leser.suche(adresse, orte, von, bis, weitere)
        finally:
            fenster.set_sensitive(True)
        meldung.set_text(text)
        display_url(adresse)

    @staticmethod
    def _betont(knopf):
        """Der Knopf, mit dem es auf dieser Seite weitergeht, wird farbig."""
        knopf.get_style_context().add_class("suggested-action")
        return knopf

    def _mehr(self, eintraege):
        """Knopf „Mehr“ für selten Gebrauchtes; eintraege: [(Text, Funktion, Hinweis)]"""
        knopf = Gtk.Button(label=_("More ▾"))
        anker = Anker(knopf)

        def oeffne(_knopf):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            box.set_border_width(6)

            def waehle(_eintrag, tun):
                anker.blase.schliesse()
                tun(None)

            for text, tun, hinweis in eintraege:
                eintrag = self._knopf(text, lambda k, t=tun: waehle(k, t), hinweis)
                eintrag.set_relief(Gtk.ReliefStyle.NONE)
                eintrag.get_child().set_xalign(0)
                box.pack_start(eintrag, False, False, 0)
            anker.blase = anker.zeige(box) or anker.blase

        anker.blase = None
        knopf.connect("clicked", oeffne)
        return knopf

    @staticmethod
    def _zeile(*teile):
        zeile = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for teil in teile:
            zeile.pack_start(teil, False, False, 0)
        return zeile

    @staticmethod
    def _text(text=""):
        label = Gtk.Label(label=text)
        label.set_xalign(0)
        label.set_line_wrap(True)
        return label

    @staticmethod
    def _seite():
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(10)
        return box

    @staticmethod
    def _tabelle(spalten, haken=None, aktiviert=None, geaendert=None, aenderbar=()):
        """
        Tabelle mit Textspalten [(Titel, Breite)]. Mit 'haken' steht vorne ein
        Kästchen; Modell: [Haken, Haken erlaubt, Texte...], sonst [Texte...].
        """
        texte = [str] * len(spalten)
        modell = Gtk.ListStore(*(([bool, bool] if haken else []) + texte))
        ansicht = Gtk.TreeView(model=modell)
        versatz = 0

        def bearbeitet(_zelle, pfad, text, nummer):
            neu = geaendert(int(pfad), nummer, text)
            if neu is not None:
                modell[int(pfad)][nummer + versatz] = neu

        if haken:
            versatz = 2
            kasten = Gtk.CellRendererToggle()
            kasten.connect("toggled", lambda _z, pfad: haken(modell, int(pfad)))
            ansicht.append_column(
                Gtk.TreeViewColumn("", kasten, active=0, activatable=1, sensitive=1)
            )
        for nummer, (titel, breite) in enumerate(spalten):
            zelle = Gtk.CellRendererText()
            zelle.set_property("wrap-mode", Pango.WrapMode.WORD_CHAR)
            zelle.set_property("wrap-width", breite)
            if nummer in aenderbar:
                zelle.set_property("editable", True)
                zelle.connect("edited", bearbeitet, nummer)
            spalte = Gtk.TreeViewColumn(titel, zelle, text=nummer + versatz)
            spalte.set_resizable(True)
            ansicht.append_column(spalte)
        if aktiviert:
            ansicht.connect(
                "row-activated", lambda _v, pfad, _s: aktiviert(pfad.get_indices()[0])
            )
        rahmen = Gtk.ScrolledWindow()
        rahmen.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        rahmen.add(ansicht)
        return rahmen, modell

    @staticmethod
    def _umschalter(liste):
        """Haken in der Tabelle und am zugehörigen Objekt umschalten."""

        def haken(modell, index):
            liste()[index].an = not liste()[index].an
            modell[index][0] = liste()[index].an

        return haken

    def _bearbeite(self, handle):
        # der Kasten „Lücke“ hat (Handle, Art) als Schlüssel
        handle = handle[0] if isinstance(handle, tuple) else handle
        place = kern.ort(self.dbstate.db, handle)
        if place:
            try:
                EditPlace(self.dbstate, self.uistate, self.track, place)
            except WindowActiveError:
                pass

    def _waehle_ort(self):
        auswahl = SelectorFactory("Place")(self.dbstate, self.uistate, self.track)
        return auswahl.run()

    def _fehler(self, titel, text):
        ErrorDialog(titel, text, parent=self.window)

    def _webseiten_anwenden(self):
        """Haken und eigene Einträge aus dem Reiter „Webseiten“ gelten ab jetzt."""
        self.seiten_zuerst, self.seiten_weitere = webseiten.anwenden(self.werte)
        self.zwischenstufen = {}  # neu suchen, siehe oh_fruehfenster._suche_stufen
        for seite in self.seiten_zuerst:
            self.netz.setdefault(seite, wiki.WikiQuelle(None, seite))

    def _einstellungen(self, _knopf, reiter=0):
        try:
            werte = einstellungen.Einstellungen(
                self.window, self.werte, reiter
            ).frage()
        except OSError as err:
            self._fehler(_("Key not saved"), str(err))
            return
        if werte is None:
            return
        vorher = self.werte.get("sprachen_aus")
        werte = self.werte = dict(self.werte, **werte)
        kern.sprachen.anwenden(werte)
        namen.KUERZEN = werte["namen_kuerzen"]
        self._webseiten_anwenden()
        self._setze_verwaltung(werte["verwaltung"])
        self.kurz_haken.set_active(werte["gemeinde_ueberspringen"])
        self.gov_plan.jahr.set_value(werte["jahr_gov"])
        self.wiki_plan.jahr.set_value(werte["jahr_wiki"])
        self.ariadne_plan.jahr.set_value(werte["jahr_ariadne"])
        self.ariadne.einstellen(werte)
        self._ariadne_knoepfe()
        try:
            einstellungen.speichern(werte)
        except OSError as err:
            self._fehler(_("Settings not saved"), str(err))
        if werte.get("sprachen_aus") != vorher:
            self.auffrischen()  # Vorschläge mit den neuen Sprachen

    # ------------------------------------------------------------ Reiter 1
    def _seite_gov(self):
        seite = self._seite()
        self.gov_feld = Gtk.Entry()
        self.gov_feld.set_width_chars(34)
        self.gov_feld.set_placeholder_text(_("Name, GOV ID or link"))
        self.gov_feld.connect("activate", self._laden)
        self.gov_knopf = self._knopf(
            _("Search GOV"),
            self._laden,
            _(
                "Searches for the place in GOV and compares it with Gramps. If the field "
                "already contains an ID, it is loaded right away.\n"
                "Right-click: choose political or church administration"
            ),
        )
        self.gov_knopf.connect("button-press-event", self._gov_rechtsklick)
        self.gov_knopf.connect("popup-menu", lambda _k: self._waehle_verwaltung())
        self.gov_anker = Anker(self.gov_knopf)
        self.art_text = self._text()
        self._setze_verwaltung(self.werte["verwaltung"])
        seite.pack_start(
            self._zeile(
                self.gov_feld,
                self.gov_knopf,
                self._mehr(
                    (
                        (
                            _("Search for the name again …"),
                            self._gov_neu,
                            _("If the ID in the field belongs to a different place"),
                        ),
                        (
                            _("Open GOV page in browser"),
                            self._browser,
                            _("Shows the place on the GOV page"),
                        ),
                        (
                            _("Import GOV files …"),
                            self._dateien,
                            _(
                                "If the GOV server rejects the direct query: use files saved "
                                "in the browser"
                            ),
                        ),
                    )
                ),
                self.art_text,
            ),
            False, False, 0,
        )  # fmt: skip
        self.kurz_haken = Gtk.CheckButton(
            label=_("Skip a municipality of the same name between village and district")
        )
        self.kurz_haken.set_active(self.werte["gemeinde_ueberspringen"])
        self.alle_haken = Gtk.CheckButton(label=_("Show all GOV connections"))
        self.alle_haken.set_tooltip_text(
            _(
                "Otherwise the lower diagram shows only one enclosing place for each period. "
                "Additional connections are never checked in advance. Memberships such as "
                "the United Nations or the EU are left out."
            )
        )
        self.alle_haken.connect("toggled", self._alle_umschalten)
        seite.pack_start(
            self._zeile(self.kurz_haken, self.alle_haken), False, False, 0
        )
        self.status = self._text()
        seite.pack_start(self.status, False, False, 0)

        seite.pack_start(self.gov_plan.widget, True, True, 0)
        return seite

    def _setze_verwaltung(self, art):
        self.verwaltung = art
        self.art_text.set_markup(
            _("<small>%s administration (change: right-click “Search GOV”)</small>")
            % (_("Church", "administration") if art == kern.KIRCHLICH else _("Political"))
        )

    def _gov_rechtsklick(self, _knopf, ereignis):
        if ereignis.button != 3:
            return False
        return self._waehle_verwaltung()

    def _waehle_verwaltung(self):
        """Kleines Fenster am Knopf: politische oder kirchliche Verwaltung"""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(10)
        erster = None
        for art, text in (
            (kern.POLITISCH, _("Political administration")),
            (kern.KIRCHLICH, _("Church administration")),
        ):
            punkt = Gtk.RadioButton.new_with_label_from_widget(erster, text)
            erster = erster or punkt
            punkt.set_active(art == self.verwaltung)
            punkt.connect("toggled", self._verwaltung_gewaehlt, art)
            box.pack_start(punkt, False, False, 0)
        self.gov_blase = self.gov_anker.zeige(box)
        return True

    def _verwaltung_gewaehlt(self, punkt, art):
        if not punkt.get_active() or art == self.verwaltung:
            return
        self.gov_blase.schliesse()
        self._setze_verwaltung(art)
        if self.gov_plan.hierarchie is not None:
            GLib.idle_add(self._neu_laden)

    def _neu_laden(self):
        """Dieselbe Kennung mit der anderen Verwaltung zeigen"""
        alt = self.gov_plan.hierarchie
        if self._signal is None or alt is None or not self.inhalt.get_sensitive():
            return False
        if kern.ort(self.dbstate.db, self.place) is not None:
            hierarchie = self._gov_hierarchie(alt.wurzel)
            if hierarchie is not None and self.gov_plan.hierarchie is alt:
                self._gov_meldung(hierarchie)
                self.gov_plan.zeige(hierarchie)
        return False

    def _gov_neu(self, _knopf):
        """Trotz bekannter Kennung nach dem Namen suchen"""
        if self._gov_suchen(None):
            self._laden(None)

    def _setze_ort(self, place):
        if place is None:
            return
        gewaehlt = place
        place = kern.siedlung(self.dbstate.db, place)
        self.place = place.handle
        self.herkunft = None
        self._zeige_heim()
        text = kern.bezeichnung(place)
        if place.handle != gewaehlt.handle:
            text += _("  (enclosing place of %s)") % kern.bezeichnung(gewaehlt)
        self.ort_label.set_text(text)
        self.gov_feld.set_text(kern.gov_kennung(place) or "")
        self.titel_feld.set_text(kern.suchname(place))
        self.ariadne_feld.set_text(kern.suchname(place))
        self.grenze.set_value(wiki.vorschlag_grenzjahr(place))
        self._untersuche()
        self._leeren()

    def _leeren(self):
        self.gov_plan.leeren()
        self.wiki_plan.leeren()
        self.ariadne_plan.leeren()
        self.textreiter.leeren()
        self.landkarte.auffrischen(self.inhalt.get_current_page() == REITER_KARTE)
        self.ariadne_wahl = None
        self.ariadne_status.set_text("")
        self.schritte.set_visible_child_name("funde")
        self.artikel, self.abschnitte, self.funde = None, [], []
        self.alle_namen = []
        self._namen_zeigen()
        self.abschnitt_modell.clear()
        self.fund_modell.clear()
        self.status.set_text("")
        self.wiki_status.set_text("")

    def _ort_gewaehlt(self, _knopf):
        self._setze_ort(self._waehle_ort())

    def _browser(self, _knopf):
        kennung = kern.eingabe_kennung(self.gov_feld.get_text())
        # ein Name ohne Ziffern ist keine Kennung
        bekannt = re.search(r"\d", kennung)
        display_url(kern.gov_link(kennung).get_path() if bekannt else kern.GOV)

    def _dateien(self, _knopf):
        dialog = Gtk.FileChooserDialog(
            title=_("Choose saved GOV files"),
            transient_for=self.window,
            action=Gtk.FileChooserAction.OPEN,
        )
        dialog.add_buttons(
            _("Cancel"), Gtk.ResponseType.CANCEL, _("Import", "button"), Gtk.ResponseType.OK
        )
        dialog.set_select_multiple(True)
        antwort = dialog.run()
        dateien = dialog.get_filenames() if antwort == Gtk.ResponseType.OK else []
        dialog.destroy()
        gut, schlecht = [], []
        for datei in dateien:
            try:
                gut.append(self.quelle.datei_aufnehmen(datei))
            except (kern.GovFehler, OSError) as err:
                schlecht.append("%s: %s" % (os.path.basename(datei), err))
        if schlecht:
            self._fehler(_("Not all files could be read"), "\n\n".join(schlecht))
        if gut:
            self.status.set_text(_("Imported: ") + ", ".join(gut))

    def _laden(self, _widget):
        if self.place is None or kern.ort(self.dbstate.db, self.place) is None:
            self._fehler(_("No place chosen"), _("Please choose a place first."))
            return
        kennung = kern.eingabe_kennung(self.gov_feld.get_text())
        if not kern.KENNUNG.match(kennung) and not re.search(r"\d", kennung):
            kennung = self._gov_suchen(None)  # leer oder ein Name
        if not kennung:
            return
        self.gov_plan.leeren()
        hierarchie = self._gov_hierarchie(kennung)
        if hierarchie is None:
            return
        fund = schreibweise.aus_gov(kern.ort(self.dbstate.db, self.place), hierarchie)
        meldung = fund and self.richtiger_name(self.place, self.gov_plan, fund)
        if kern.ort(self.dbstate.db, self.place) is None:
            return
        self._gov_meldung(hierarchie)
        self.gov_plan.zeige(hierarchie)
        if meldung:
            self.gov_plan.meldung.set_text(meldung)

    def richtiger_name(self, handle, plan, fund=None):
        """Mundart oder Schreibfehler: richtigen Namen eintragen, der alte bleibt erhalten."""
        if RUECKGAENGIG.laeuft or not self.inhalt.get_sensitive():
            return None
        meldung = schreibweise.frage(
            self, handle, fund or schreibweise.Fund(), self.merker, RUECKGAENGIG
        )
        if meldung:
            place = kern.ort(self.dbstate.db, self.place)
            if place:
                self.ort_label.set_text(kern.bezeichnung(place))
                self.titel_feld.set_text(kern.suchname(place))
            self.auffrischen()
            plan.meldung.set_text(meldung)
        return meldung

    def _alle_umschalten(self, _haken):
        alt = self.gov_plan.hierarchie
        if alt is None or kern.ort(self.dbstate.db, self.place) is None:
            return
        hierarchie = self._gov_hierarchie(alt.wurzel)
        if hierarchie is not None and self.gov_plan.hierarchie is alt:
            self._gov_meldung(hierarchie)
            self.gov_plan.zeige(hierarchie, True)

    def _gov_hierarchie(self, kennung):
        """Hierarchie laden; None nach einer Fehlermeldung"""
        self.inhalt.set_sensitive(False)
        try:
            return kern.GovHierarchie(
                self.quelle,
                kennung,
                self.verwaltung,
                self.kurz_haken.get_active(),
                self._melde_laden,
                self.alle_haken.get_active(),
            )
        except kern.GovFehler as err:
            self.status.set_text("")
            self._fehler(
                _("GOV data not available"),
                _(
                    "%s\n"
                    "\n"
                    "You can open this page in the browser, save it as a file and import it "
                    "with “Import GOV files”."
                ) % err,
            )
            return None
        finally:
            self.inhalt.set_sensitive(True)

    def _gov_meldung(self, hierarchie):
        kennung = hierarchie.wurzel
        obj = hierarchie.objekte[kennung]
        place = kern.ort(self.dbstate.db, self.place)
        meldung = _("Loaded: %s, %d places in the hierarchy.") % (
            obj.hauptname()[0],
            len(hierarchie.leisten),
        )
        if not kern.ortsnamen(place) & {kern.norm(n[0]) for n in obj.namen}:
            meldung += _(" Caution: The name does not match your chosen place.")
        if not hierarchie.leisten[kennung]:
            meldung += _(" GOV gives no enclosing place for this hierarchy.")
        if hierarchie.fehlend:
            meldung += _(" Could not be loaded: %s.") % ", ".join(hierarchie.fehlend)
        versteckt = 0 if self.alle_haken.get_active() else hierarchie.versteckt()
        if versteckt:
            meldung += (
                _(" GOV gives %d more %s: check “Show all GOV connections”.")
                % (versteckt, _("connection", "one") if versteckt == 1 else _("connections", "several"))
            )
        self.status.set_text(meldung)

    def _gov_suchen(self, _knopf):
        """Namen im GOV suchen und Treffer wählen lassen; liefert die Kennung."""
        place = kern.ort(self.dbstate.db, self.place)
        name = self.gov_feld.get_text().strip()
        if not name or re.search(r"\d", name):
            name = kern.suchname(place) if place else ""
        if not name:
            self._fehler(_("No name"), _("Please choose a place or enter a name."))
            return None
        self.status.set_text(_("Searching for “%s” in GOV …") % name)
        self.inhalt.set_sensitive(False)
        process_pending_events()
        try:
            zeilen = self._gov_treffer(name, place)
        except kern.GovFehler as err:
            self.status.set_text("")
            self._fehler(_("GOV search not possible"), str(err))
            return None
        finally:
            self.inhalt.set_sensitive(True)
        if not zeilen:
            self.status.set_text(
                _(
                    "There is nothing matching “%s” in GOV. Try a different spelling, "
                    "without additions."
                ) % name
            )
            return None
        kennung = self._gov_auswahl(name, zeilen)
        if kennung:
            self.gov_feld.set_text(kennung)
            self.status.set_text(
                _("Chosen: %s.") % kennung
            )
        else:
            self.status.set_text("")
        return kennung

    def lagen(self, place):
        """Mögliche Lagen eines Ortes laut Wikipedia, siehe oh_suche.lagen"""
        return netzsuche.lagen(
            self.netz[netzsuche.WIKIPEDIA], *netzsuche.suchworte(self.dbstate.db, place)
        )

    def _gov_treffer(self, name, place):
        """Suchtreffer als Tabellenzeilen, der nächstgelegene zuerst."""
        gefunden = self.quelle.suche(name, self.verwaltung)
        einordnung = kern.Einordnung(self.quelle.typen())
        lage = (place.get_latitude(), place.get_longitude()) if place else ("", "")
        if place and not lage[0] and len(gefunden) > 5:
            # viele gleichnamige Orte auf der Erde: ungefähre Lage aus Wikipedia
            try:
                funde, eindeutig = self.lagen(place)
            except kern.GovFehler:
                eindeutig = False
            if eindeutig:
                lage = tuple(str(w) for w in funde[0][2:])
        mit_abstand = []
        for obj in gefunden:
            km = None
            if lage[0]:
                km = kern.abstand_km(*lage, obj.lat, obj.lon)
            mit_abstand.append((km, obj))
        mit_abstand.sort(
            key=lambda e: (
                e[0] is None,
                e[0] or 0,
                kern.norm(e[1].hauptname()[0]) != kern.norm(name),
            )
        )
        zeilen = []
        for nummer, (km, obj) in enumerate(mit_abstand[:60]):
            oben = ""
            # den Oberort nur bei den ersten nachfragen, sonst dauert es zu lange
            if nummer < 12 and obj.eltern:
                juengster = max(
                    obj.eltern, key=lambda e: (e[2] is None, e[2] or 0, e[1] or 0)
                )
                try:
                    oben = self.quelle.objekt(juengster[0]).hauptname()[0]
                except kern.GovFehler:
                    oben = "?"
                process_pending_events()
            zeilen.append(
                [
                    obj.hauptname()[0],
                    einordnung.name(obj),
                    oben,
                    obj.plz,
                    "" if km is None else "%d km" % round(km),
                    obj.id,
                ]
            )
        return zeilen

    def _gov_auswahl(self, name, zeilen):
        nummer = self._auswahl(
            _("GOV: results for %s") % name,
            [(_("Name"), 190), (_("Type", "GOV"), 130), (_("Belongs to"), 190), (_("Postal code", "column"), 60),
             (_("Distance"), 80), (_("ID", "identifier"), 130)],
            zeilen,
        )  # fmt: skip
        return None if nummer is None else zeilen[nummer][5]

    def _auswahl(self, titel, spalten, zeilen, knopf=_("Select")):
        """Fenster mit Tabelle; liefert die Nummer der gewählten Zeile."""
        dialog = Gtk.Dialog(title=titel, transient_for=self.window, modal=True)
        dialog.set_default_size(820, 420)
        dialog.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        dialog.add_button(knopf, Gtk.ResponseType.OK)
        rahmen, modell = self._tabelle(
            spalten, aktiviert=lambda _i: dialog.response(Gtk.ResponseType.OK)
        )
        for zeile in zeilen:
            modell.append(zeile)
        dialog.get_content_area().pack_start(rahmen, True, True, 0)
        dialog.show_all()
        wahl = rahmen.get_child().get_selection()
        wahl.select_path("0")
        antwort = dialog.run()
        _modell, stelle = wahl.get_selected()
        nummer = None
        if antwort == Gtk.ResponseType.OK and stelle is not None:
            nummer = modell.get_path(stelle).get_indices()[0]
        dialog.destroy()
        return nummer

    def _melde_laden(self, text):
        self.status.set_text(_("Loading %s …") % text)
        process_pending_events()

    # ------------------------------------------------------------ Ariadne
    def _seite_ariadne(self):
        seite = self._seite()
        self.buchfenster = None
        self.ariadne_wahl = None  # (Kennung, liegt der Ort nur darin?)
        self.ariadne_feld = Gtk.Entry()
        self.ariadne_feld.set_width_chars(34)
        self.ariadne_feld.set_placeholder_text(_("Name of the place or of a territory"))
        self.ariadne_feld.connect("activate", self._ariadne_suchen)
        self.ariadne_bearbeiten = self._knopf(
            _("Edit in Ariadne …"),
            self._ariadne_bearbeiten,
            _("Opens the editing page of the database in the browser"),
        )
        self.ariadne_bearbeiten.set_no_show_all(True)
        self.ariadne_kontinente = Gtk.CheckButton(label=_("Include continents"))
        self.ariadne_kontinente.set_tooltip_text(_(
            "Then Europe, for example, is shown above the states"
        ))
        self.ariadne_alle = Gtk.CheckButton(label=_("Show all connections"))
        self.ariadne_alle.set_tooltip_text(
            _(
                "Otherwise the lower diagram shows only the smallest enclosing place for "
                "each period."
            )
        )
        for haken in (self.ariadne_kontinente, self.ariadne_alle):
            haken.connect("toggled", self._ariadne_umschalten)
        seite.pack_start(
            self._zeile(
                self.ariadne_feld,
                self._betont(
                    self._knopf(
                        _("Search Ariadne"),
                        self._ariadne_suchen,
                        _(
                            "Searches the Ariadne Database: states, countries, districts and "
                            "counties. Villages are not in it yet, but they can be assigned "
                            "to a county."
                        ),
                    )
                ),
                self._mehr(
                    (
                        (
                            _("Look for new data now"),
                            self._ariadne_neu,
                            _("Otherwise the plugin looks once a day"),
                        ),
                        (
                            _("Open Ariadne Database in browser"),
                            lambda _k: display_url(ariadne.SEITE),
                            _("Shows the public page with sources and license"),
                        ),
                    )
                ),
                self.ariadne_bearbeiten,
                self._knopf(
                    _("Evaluate book or text …"),
                    self._ariadne_buch,
                    _(
                        "Reads the history of a place from a PDF or a text. What you accept "
                        "one by one goes into the Ariadne Database on this computer."
                    ),
                ),
                self._knopf(
                    _("Add from Gramps to Ariadne …"),
                    self._ariadne_geben,
                    _(
                        "Shows the chosen place with its enclosing places. What you check "
                        "goes into the Ariadne Database on this computer. Your family tree "
                        "stays unchanged."
                    ),
                ),
            ),
            False, False, 0,
        )  # fmt: skip
        self.ariadne_auswahl = Gtk.ComboBoxText()
        self.ariadne_auswahl.set_tooltip_text(
            _(
                "Limits the list of results: all places, only completely verified ones or "
                "only those to which a certain contributor has added something"
            )
        )
        self._ariadne_auswahl_fuellen()
        seite.pack_start(
            self._zeile(
                Gtk.Label(label=_("Show:")), self.ariadne_auswahl,
                self.ariadne_alle, self.ariadne_kontinente,
            ),
            False, False, 0,
        )  # fmt: skip
        self.ariadne_status = self._text()
        seite.pack_start(self.ariadne_status, False, False, 0)
        seite.pack_start(self.ariadne_plan.widget, True, True, 0)
        self._ariadne_knoepfe()
        return seite

    def _ariadne_knoepfe(self):
        self.ariadne_bearbeiten.set_visible(bool(self.ariadne.eigener))

    def _ariadne_auswahl_fuellen(self):
        """Beitragende neu eintragen; die Wahl bleibt, solange es sie noch gibt"""
        feld, bisher = self.ariadne_auswahl, self.ariadne_auswahl.get_active_id()
        feld.remove_all()
        for kennzeichen, text in self.ariadne.auswahl():
            feld.append(kennzeichen, text)
        if not feld.set_active_id(bisher or ""):
            feld.set_active_id("")

    def _ariadne_melden(self, text):
        self.ariadne_status.set_text(_("Loading %s …") % text)
        process_pending_events()

    def _ariadne_bereit(self, sofort=False):
        """Daten bereitlegen; None nach einer Fehlermeldung, sonst ein Hinweis"""
        self.inhalt.set_sensitive(False)
        try:
            hinweis = self.ariadne.bereite_vor(self._ariadne_melden, sofort)
            self._ariadne_auswahl_fuellen()
            return hinweis
        except kern.GovFehler as err:
            self.ariadne_status.set_text("")
            self._fehler(_("Ariadne Database not available"), str(err))
            return None
        finally:
            self.inhalt.set_sensitive(True)

    def _ariadne_neu(self, _knopf):
        hinweis = self._ariadne_bereit(True)
        if hinweis is not None:
            self.ariadne_status.set_text(
                hinweis
                or _("The Ariadne Database is up to date: %d places.")
                % len(self.ariadne.orte)
            )

    def _ariadne_bearbeiten(self, _knopf):
        wahl = self.ariadne_wahl
        try:
            self.ariadne.bearbeite(wahl and wahl[0])
        except OSError as err:
            self._fehler(_("Editing page not started"), str(err))

    def _ariadne_ordner_fragen(self):
        """Ordner der Datenbank zum Bearbeiten; „“ bei Abbruch"""
        frage = QuestionDialog2(
            _("Where is the Ariadne Database?"),
            _(
                "To add entries the plugin needs the folder “Ariadne-Datenbank” on this "
                "computer. Please show it to me once, after that the plugin remembers it."
            ),
            _("Choose folder …"), _("Cancel"), parent=self.window,
        )  # fmt: skip
        if not frage.run():
            return ""
        dialog = Gtk.FileChooserDialog(
            title=_("Choose the folder “Ariadne-Datenbank”"),
            transient_for=self.window,
            action=Gtk.FileChooserAction.SELECT_FOLDER,
        )
        dialog.add_buttons(_("Cancel"), Gtk.ResponseType.CANCEL, _("Choose"), Gtk.ResponseType.OK)
        ordner = dialog.get_filename() if dialog.run() == Gtk.ResponseType.OK else ""
        dialog.destroy()
        if ordner and not ariadne.ist_eigener_ordner(ordner):
            self._fehler(_("It is not located here"), _("There is no Ariadne Database in “%s”.") % ordner)
            return ""
        return ordner or ""

    def _ariadne_buch(self, _knopf):
        """Fenster zum Auswerten eines Buches; höchstens eines zugleich"""
        if self.buchfenster is not None and not self.buchfenster.zu:
            self.buchfenster.window.present()
            return
        if self._ariadne_eigener():
            self.buchfenster = buchfenster.oeffne(self, self.ariadne.eigener)

    def _ariadne_eigener(self):
        """Ist die Datenbank zum Bearbeiten da und gelesen? Fragt sonst nach dem Ordner"""
        if not self.ariadne.eigener:
            ordner = self._ariadne_ordner_fragen()
            if not ordner:
                return False
            self.werte["ariadne_ordner"] = ordner
            einstellungen.speichern(self.werte)
            self.ariadne.einstellen(self.werte)
            self._ariadne_knoepfe()
        return self._ariadne_bereit() is not None

    def _ariadne_geben(self, _knopf):
        """Teile der eigenen Hierarchie in die Ariadne Datenbank eintragen"""
        if kern.ort(self.dbstate.db, self.place) is None:
            self._fehler(_("No place chosen"), _("Please choose a place first."))
        elif self._ariadne_eigener():
            meldung = ariadnegeben.zeige(self)
            if meldung:
                self._ariadne_bereit(True)
                self.landkarte.auffrischen(False)
                self.ariadne_status.set_text(meldung)

    def _ariadne_suchen(self, _widget):
        place = kern.ort(self.dbstate.db, self.place)
        if place is None:
            self._fehler(_("No place chosen"), _("Please choose a place first."))
            return
        hinweis = self._ariadne_bereit()
        if hinweis is None:
            return
        name = self.ariadne_feld.get_text().strip() or kern.suchname(place)
        bekannt = self.ariadne.kennung(place)
        if bekannt and kern.norm(name) == kern.norm(kern.suchname(place)):
            wahl = bekannt, False
        else:
            wahl = self._ariadne_waehlen(place, name)
        if wahl is None:
            return
        self.ariadne_wahl = wahl
        self._ariadne_zeigen(hinweis)

    def _ariadne_waehlen(self, place, name):
        """Treffer wählen lassen; liefert (Kennung, liegt der Ort nur darin?) oder None"""
        quelle, zeilen, kennungen = self.ariadne, [], []
        auswahl = self.ariadne_auswahl.get_active_id() or ""
        funde = quelle.suche(name)
        passend = [k for k in funde if quelle.passt(k, auswahl)]
        for kennung in passend[:80]:
            kennungen.append(kennung)
            zeilen.append(quelle.zeile(kennung) + ["", quelle.wer_am_ort(kennung)])
        versteckt = len(funde) - len(passend)
        for kennung, oben in quelle.oberorte(self.dbstate.db, place.handle):
            if not quelle.passt(kennung, auswahl):
                versteckt += kennung not in funde
                continue
            text = _("already an enclosing place: ") + kern.bezeichnung(oben)
            if kennung in kennungen:
                zeilen[kennungen.index(kennung)][4] = text
            else:
                kennungen.append(kennung)
                zeilen.append(quelle.zeile(kennung) + [text, quelle.wer_am_ort(kennung)])
        if not zeilen and versteckt:
            self.ariadne_status.set_text(
                _("“%s” hides all %d results. Choose “All places” under “Show”.")
                % (self.ariadne_auswahl.get_active_text(), versteckt)
            )
            return None
        if not zeilen:
            self.ariadne_status.set_text(
                _(
                    "There is nothing about “%s” in the Ariadne Database. Villages are not "
                    "in it yet. Enter the name of a county, district or country in which "
                    "your place lies."
                ) % name
            )
            return None
        nummer, darin = self._ariadne_auswahl(place, zeilen)
        if nummer is None:
            self.ariadne_status.set_text("")
            return None
        return kennungen[nummer], darin

    def _ariadne_auswahl(self, place, zeilen):
        """Fenster mit den Treffern: (Nummer oder None, liegt der Ort nur darin?)"""
        ist, darin = 1, 2
        dialog = Gtk.Dialog(
            title=_("Ariadne: What matches %s?") % kern.bezeichnung(place),
            transient_for=self.window, modal=True,
        )  # fmt: skip
        dialog.set_default_size(980, 460)
        dialog.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        dialog.add_button(_("My place lies in it"), darin)
        dialog.add_button(_("This is my place"), ist)
        dialog.get_content_area().pack_start(
            self._text(
                _(
                    "Click a row, then choose below: Is this exactly your place? Or a "
                    "territory it belongs to? Nothing is entered at this point."
                )
            ),
            False, False, 8,
        )  # fmt: skip
        rahmen, modell = self._tabelle(
            [(_("Name"), 220), (_("Type"), 130), (_("Existence"), 90), (_("Belongs to"), 260),
             (_("In Gramps"), 200), (_("Contributed by"), 170)],
        )  # fmt: skip
        for zeile in zeilen:
            modell.append(zeile)
        dialog.get_content_area().pack_start(rahmen, True, True, 0)
        dialog.show_all()
        wahl = rahmen.get_child().get_selection()
        wahl.select_path("0")
        antwort = dialog.run()
        _modell, stelle = wahl.get_selected()
        nummer = None
        if antwort in (ist, darin) and stelle is not None:
            nummer = modell.get_path(stelle).get_indices()[0]
        dialog.destroy()
        return nummer, antwort == darin

    def _ariadne_hierarchie(self):
        kennung, darin = self.ariadne_wahl
        place = kern.ort(self.dbstate.db, self.place)
        try:
            return ariadne.AriadneHierarchie(
                self.ariadne, kennung, self.ariadne_alle.get_active(),
                self.ariadne_kontinente.get_active(),
                kern.suchname(place) or "?" if darin else None,
            )  # fmt: skip
        except kern.GovFehler as err:
            self._fehler(_("Place not found"), "%s: %s" % (kennung, err))
            return None

    def _ariadne_zeigen(self, hinweis="", behalten=False):
        hierarchie = self._ariadne_hierarchie()
        if hierarchie is None:
            return
        kennung, darin = self.ariadne_wahl
        obj = self.ariadne.objekt(kennung)
        place = kern.ort(self.dbstate.db, self.place)
        meldung = "%s: %s (%s)." % (
            _("Lies in") if darin else _("Found"), obj.hauptname()[0], obj.art
        )  # fmt: skip
        if darin:
            meldung += _(" Ariadne does not say since when your place has belonged to it.")
        else:
            typ = hierarchie.einordnung.gramps_typ(obj)
            if not kern.vertraeglich(place.get_type(), typ):
                meldung += (
                    _(
                        " Caution: In Gramps your place is “%s”. Perhaps “My place lies in "
                        "it” fits better."
                    ) % place.get_type()
                )
        if len(hierarchie.leisten) == 1:
            meldung += _(" Ariadne gives no enclosing place.")
        if hierarchie.fehlend:
            meldung += _(" %d enclosing places are missing from the copy on this computer.") % len(hierarchie.fehlend)
        versteckt = 0 if self.ariadne_alle.get_active() else hierarchie.versteckt()
        if versteckt:
            meldung += _(" Further connections: %d, visible with “Show all connections”.") % versteckt
        anders = self.ariadne.abweichend(kennung)
        if anders:
            meldung += _(" Contributors state something different: %s.") % anders
        meldung += _(" Most of the information is unverified, so nothing is checked in advance.")
        self.ariadne_status.set_text((meldung + " " + hinweis).strip())
        self.ariadne_plan.zeige(hierarchie, behalten)

    def _ariadne_umschalten(self, _haken):
        if self.ariadne_plan.hierarchie is None or not self.ariadne_wahl:
            return
        if kern.ort(self.dbstate.db, self.place) is not None:
            self._ariadne_zeigen("", True)

    # ------------------------------------------------------------ Wikipedia
    def _seite_wiki(self):
        seite = self._seite()
        self.titel_feld = Gtk.Entry()
        self.titel_feld.set_width_chars(28)
        self.titel_feld.set_placeholder_text(_("Name of the place"))
        self.titel_feld.connect("activate", self._netz_suchen)
        seite.pack_start(
            self._zeile(
                self.titel_feld,
                self._knopf(
                    _("Search", "button"),
                    self._netz_suchen,
                    _(
                        "Searches for the place in Wikipedia and GenWiki "
                        "(wiki.genealogy.net), together with an enclosing place. If "
                        "Wikipedia finds nothing, Wikisource is added. The settings show "
                        "which sites are searched."
                    ),
                ),
                self._knopf(
                    _("Search other websites as well"),
                    lambda _k: self._netz_suchen(None, True),
                    _(
                        "Searches all checked websites for the place name alone, without an "
                        "enclosing place, and also opens Google in the browser. Only the "
                        "place name is transmitted."
                    ),
                ),
                self._knopf(
                    _("Use AI overview"),
                    self._ki_uebernehmen,
                    _(
                        "First press “Search other websites as well” and copy the Google "
                        "page with Ctrl+A and Ctrl+C. The plugin picks out the AI overview "
                        "and shows the periods in it. None of them is checked."
                    ),
                ),
                self._mehr(
                    (
                        (
                            _("Search with enclosing place in browser"),
                            self._browser_suchen,
                            _(
                                "Google search for the place with an enclosing place. Only "
                                "place names are transmitted"
                            ),
                        ),
                        (
                            _("Paste text from a website …"),
                            self._text_einfuegen,
                            _("First select the text on the website and copy it with Ctrl+C"),
                        ),
                    )
                ),
            ),
            False, False, 0,
        )  # fmt: skip
        self.wiki_status = self._text()
        seite.pack_start(self.wiki_status, False, False, 0)

        self.schritte = Gtk.Stack()
        wahl = Gtk.StackSwitcher()
        wahl.set_stack(self.schritte)
        seite.pack_start(wahl, False, False, 0)
        funde = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        rahmen, self.fund_modell = self._tabelle(
            [(_("About", "article"), 150), (_("Website"), 90), (_("Article"), 230), (_("Topic"), 620)],
            haken=self._umschalter(lambda: self.funde),
            aktiviert=lambda i: display_url(
                self.funde[i].seite.adresse(self.funde[i].titel)
            ),
        )
        funde.pack_start(
            self._text(_("A double-click opens an article in the browser.")), False, False, 0
        )
        funde.pack_start(rahmen, True, True, 0)
        funde.pack_start(
            self._zeile(
                self._betont(
                    self._knopf(
                        _("Next: evaluate checked articles"),
                        self._auswerten,
                        _("Searches the articles for when the place belonged to what"),
                    )
                )
            ),
            False, False, 0,
        )  # fmt: skip
        oben = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        oben.pack_start(
            self._zeile(
                self._text(_("Let Claude read the text:")),
                self._knopf(
                    _("1. Copy article text for Claude"),
                    self._claude_fragen,
                    _(
                        "Copies the article text and the task and opens claude.ai. Paste it "
                        "there with Ctrl+V. Only the Wikipedia text goes out, nothing from "
                        "your family tree except the place name."
                    ),
                ),
                self._knopf(
                    _("2. Paste answer from Claude"),
                    self._claude_antwort,
                    _(
                        "First copy the answer on claude.ai. Usually not necessary: when you "
                        "come back, a copied answer is applied automatically."
                    ),
                ),
                self._text(_("or")),
                self._knopf(
                    _("Evaluate directly (costs money)"),
                    self._claude_direkt,
                    _(
                        "Without copying, with your own API key: sends the article text and "
                        "place name to Claude and enters the answer. Key and model are in "
                        "the settings."
                    ),
                ),
            ),
            False, False, 0,
        )  # fmt: skip
        oben.pack_start(
            self._text(
                _(
                    "Periods found. Years and hierarchy can be clicked and changed, the "
                    "hierarchy runs from the large to the small territory:"
                )
            ),
            False, False, 0,
        )  # fmt: skip
        rahmen, self.abschnitt_modell = self._tabelle(
            [(_("From"), 60), (_("To"), 60), ("Hierarchie", 400), (_("Reference", "source passage"), 420)],
            haken=self._umschalter(lambda: self.abschnitte),
            geaendert=self._abschnitt_geaendert,
            aenderbar=(0, 1, 2),
        )
        oben.pack_start(rahmen, True, True, 0)
        self.grenze = Gtk.SpinButton.new_with_range(800, 2100, 1)
        self.grenze.set_value(1806)
        self.grenze.set_tooltip_text(
            _(
                "If there is no year under “To”, the period ends here. Finished lists are "
                "limited entirely to this time so that they do not overlay later entries."
            )
        )
        oben.pack_start(
            self._zeile(
                self._knopf(
                    _("Add row"),
                    self._abschnitt_neu,
                    _("For periods you know from other sources"),
                ),
                Gtk.Label(label=_("Without end year valid until")),
                self.grenze,
                self._betont(
                    self._knopf(_("Next: show as flowchart"), self._wiki_planen)
                ),
            ),
            False, False, 0,
        )  # fmt: skip
        self.schritte.add_titled(funde, "funde", _("1. Articles found"))
        self.schritte.add_titled(oben, "zeiten", _("2. Periods found"))
        self.schritte.add_titled(self.wiki_plan.widget, "bild", _("3. Flowchart"))
        self.schritte.add_titled(self._seite_namen(), "namen", NAMEN_REITER)
        seite.pack_start(self.schritte, True, True, 0)
        return seite

    def _seite_namen(self):
        """Andere Schreibweisen aus den gelesenen Texten, zum Anhaken"""
        self.namen_seite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.namen_text = self._text(NAMEN_LEER)
        self.namen_seite.pack_start(self.namen_text, False, False, 0)
        rahmen, self.namen_modell = self._tabelle(
            [(_("Spelling"), 180), (_("Year"), 90), (_("Language"), 100), (_("Reference", "source passage"), 560),
             (_("Website"), 160)],
            haken=self._umschalter(lambda: self.namensfunde),
            geaendert=self._name_geaendert,
            aenderbar=(0, 1),
        )  # fmt: skip
        self.namen_seite.pack_start(rahmen, True, True, 0)
        self.namen_seite.pack_start(
            self._zeile(
                self._knopf(_("Check all"), lambda _k: self._namen_haken(True)),
                self._knopf(_("Uncheck all"), lambda _k: self._namen_haken(False)),
                self._betont(
                    self._knopf(
                        _("Add checked ones as additional names"),
                        self._namen_eintragen,
                        _("The main name is kept. The references are added to the place as a note."),
                    )
                ),
            ),
            False, False, 0,
        )  # fmt: skip
        return self.namen_seite

    def _namen_zeigen(self):
        """Nur zeigen, was am Ort noch fehlt"""
        place = kern.ort(self.dbstate.db, self.place)
        self.namensfunde = namensfund.offene(place, self.alle_namen) if place else []
        self.namen_modell.clear()
        for fund in self.namensfunde:
            self.namen_modell.append(
                [
                    fund.an, True, fund.name, namensfund.zeit_text(fund.zeit),
                    namensfund.sprachname(fund), fund.fundstelle, fund.artikel.herkunft
                    if fund.artikel.seite else fund.artikel.titel,
                ]  # fmt: skip
            )
        anzahl = len(self.namensfunde)
        self.schritte.child_set_property(
            self.namen_seite, "title", NAMEN_REITER + (" (%d)" % anzahl if anzahl else "")
        )
        if anzahl:
            text = (
                _(
                    "This is how the place is also written in the texts. Please read the "
                    "reference and check what is correct. Spelling and year can be clicked "
                    "and changed, for example 1349, from 1342 or around 1120."
                )
            )
        elif self.alle_namen:
            text = _("All spellings found are already recorded for the place.")
        else:
            text = NAMEN_LEER
        self.namen_text.set_text(text)

    def _namen_haken(self, an):
        for zeile, fund in enumerate(self.namensfunde):
            fund.an = self.namen_modell[zeile][0] = an

    def _name_geaendert(self, index, spalte, text):
        fund, text = self.namensfunde[index], text.strip()
        if spalte == 0:
            fund.name = text or fund.name
            return fund.name
        try:
            fund.zeit = namensfund.lies_zeit(text)
        except ValueError:
            return None
        return namensfund.zeit_text(fund.zeit)

    def _namen_eintragen(self, _knopf):
        place = kern.ort(self.dbstate.db, self.place)
        auswahl = [f for f in self.namensfunde if f.an]
        if place is None or not auswahl:
            self._fehler(_("Nothing checked"), _("Please check at least one spelling."))
            return
        if RUECKGAENGIG.laeuft or not self.inhalt.get_sensitive():
            return
        anzahl = namensfund.trage_ein(self.dbstate.db, place.handle, auswahl, RUECKGAENGIG)
        self.auffrischen()
        self.wiki_status.set_text(
            _("%s entered. “Undo” takes it back.")
            % (_("1 additional name") if anzahl == 1 else _("%d additional names") % anzahl)
        )

    def _suchnamen(self, place):
        """(Namen, Oberorte) für die Suche: Eingabe, Namen aus Gramps und dem GOV"""
        gov = self.gov_plan.hierarchie
        weitere = [n[0] for n in gov.objekte[gov.wurzel].namen] if gov else []
        namen, oben = netzsuche.suchworte(self.dbstate.db, place, weitere)
        eingabe = self.titel_feld.get_text().strip()
        return list(dict.fromkeys([eingabe or namen[0]] + namen)), oben

    def _netz_suchen(self, _widget, weitere=False):
        """
        Ort mit Oberort in Wikipedia und GenWiki suchen, notfalls auch auf den anderen
        Webseiten. weitere: überall, allein nach dem Namen, dazu Google im Browser.
        """
        place = kern.ort(self.dbstate.db, self.place)
        if place is None:
            self._fehler(_("No place chosen"), _("Please choose a place first."))
            return
        if not self.titel_feld.get_text().strip() and not place.get_name().get_value():
            self._fehler(_("No name"), _("Please enter a place name."))
            return

        def melden(text):
            self.wiki_status.set_text(_("Searching at %s …") % text)
            process_pending_events()

        if not weitere and not self.seiten_zuerst + self.seiten_weitere:
            self._fehler(
                _("No website checked"),
                _("Please check at least one in the settings, “Websites” tab."),
            )
            return
        namen, oben = self._suchnamen(place)
        suche = netzsuche.Suche(self.netz, melden)
        self.inhalt.set_sensitive(False)
        try:
            funde = []
            for seite in self.seiten_zuerst:
                funde += suche.suche(seite, namen, oben, weitere)
            gut = [
                f
                for f in funde
                if f.art != netzsuche.ERWAEHNT and f.seite is netzsuche.WIKIPEDIA
            ]
            if weitere or not gut:
                for seite in self.seiten_weitere:
                    funde += suche.suche(seite, namen, oben, weitere)
        finally:
            self.inhalt.set_sensitive(True)
        if self.place != place.handle:
            return  # während der Suche gewechselt
        self.funde = sorted(funde, key=lambda f: netzsuche.RANG.index(f.art))
        self.fund_modell.clear()
        for fund in self.funde:
            self.fund_modell.append(
                [fund.an, True, fund.art, fund.seite.name, fund.titel, fund.auszug[:300]]
            )
        self.schritte.set_visible_child_name("funde")
        gesucht = _("“%s”") % namen[0]
        if oben and not weitere:
            gesucht += _(" with “%s”") % oben[0]
        if not self.funde:
            meldung = (
                _(
                    "There is nothing about %s. Try a different spelling or search in the "
                    "browser under “More”."
                ) % gesucht
            )
        else:
            meldung = _("%d articles about %s found. ") % (len(self.funde), gesucht)
            anzahl = sum(f.an for f in self.funde)
            meldung += (
                _("Matching ones are checked, then “Next” below.")
                if anzahl
                else _("Please check the right one, then “Next” below.")
            )
        if suche.fehler:
            meldung += _(" Not everything was searched: ") + " ".join(dict.fromkeys(suche.fehler))
        if weitere:
            meldung += (
                _(
                    "\n"
                    "Google is open in the browser. Click an empty spot there, press Ctrl+A "
                    "and Ctrl+C, then click “Use AI overview” here."
                )
            )
        self.wiki_status.set_text(meldung)
        if weitere:
            self.vor_google = self._ablage_text()
            display_url(netzsuche.namen_suche(namen[0]))

    @staticmethod
    def _ablage_text():
        return Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text() or ""

    def _ki_uebernehmen(self, _knopf):
        """Kopierte Google-Seite: nur die Übersicht mit KI auswerten."""
        place = kern.ort(self.dbstate.db, self.place)
        if place is None:
            self._fehler(_("No place chosen"), _("Please choose a place first."))
            return
        kopiert = self._ablage_text()
        if not kopiert.strip() or kopiert == self.vor_google:
            self._fehler(
                _("Nothing copied yet"),
                _(
                    "Please press “Search other websites as well” first. Then click an empty "
                    "spot on the Google page and press Ctrl+A and Ctrl+C."
                ),
            )
            return
        text = netzsuche.ki_text(kopiert)
        if not text:
            self._fehler(
                _("No AI overview"),
                _(
                    "Google did not show an AI overview for this search. Click “AI Mode” at "
                    "the top there, select the answer and copy it with Ctrl+C."
                ),
            )
            return
        namen = self._suchnamen(place)[0]
        if not netzsuche.nennt(text, namen):
            self._fehler(
                _("Different place"),
                _(
                    "“%s” does not occur in the copied text. Please copy the Google page "
                    "about this place."
                ) % namen[0],
            )
            return
        titel = _("Google, AI overview of %s") % time.strftime("%d.%m.%Y")
        artikel = wiki.Artikel(titel, None, text)
        artikel.seite, artikel.adresse = None, netzsuche.namen_suche(namen[0])
        artikel.nur_geschichte = False
        self._zeige_auswertung(place, [(artikel, netzsuche.KI)])

    def _browser_suchen(self, _knopf):
        place = kern.ort(self.dbstate.db, self.place)
        if place is None:
            self._fehler(_("No place chosen"), _("Please choose a place first."))
            return
        display_url(netzsuche.browser_suche(*self._suchnamen(place)))

    def _auswerten(self, _knopf):
        """Angehakte Artikel laden und nach Zeiträumen durchsuchen."""
        place = kern.ort(self.dbstate.db, self.place)
        auswahl = [f for f in self.funde if f.an]
        if place is None or not auswahl:
            self._fehler(
                _("No article checked"),
                _("Please search first and check at least one article."),
            )
            return
        geladen, probleme = [], []
        self.inhalt.set_sensitive(False)
        try:
            for fund in auswahl:
                self.wiki_status.set_text(_("Loading “%s” …") % fund.titel)
                process_pending_events()
                try:
                    geladen.append(
                        (self.netz[fund.seite].artikel(fund.titel), fund.art)
                    )
                except kern.GovFehler as err:
                    probleme.append(str(err))
        finally:
            self.inhalt.set_sensitive(True)
        if self.place != place.handle:
            return
        if not geladen:
            self._fehler(_("Article not available"), "\n".join(probleme))
            return
        self._zeige_auswertung(place, geladen, probleme)
        fund = schreibweise.aus_artikeln(
            place, [a for a, art in geladen if art == netzsuche.UEBER_ORT],
            self.titel_feld.get_text().strip(),
        )
        meldung = fund and self.richtiger_name(place.handle, self.wiki_plan, fund)
        if meldung:
            self.wiki_status.set_text(meldung)

    def _zeige_auswertung(self, place, geladen, probleme=()):
        """geladen: [(Artikel, wovon er handelt)]"""
        namen = self._suchnamen(place)[0]
        self.wiki_plan.leeren()
        self.artikel = netzsuche.zusammen([a for a, _art in geladen])
        self.abschnitte = [
            t for artikel, art in geladen for t in netzsuche.lies(artikel, art, namen)
        ]
        self.abschnitte.sort(key=lambda t: (not t.an, t.von or 0, t.bis or 9999))
        self.alle_namen = namensfund.sammle(
            [a for a, art in geladen if art in (netzsuche.UEBER_ORT, netzsuche.KI)], namen
        )
        self._namen_zeigen()
        self.abschnitt_modell.clear()
        for teil in self.abschnitte:
            self._abschnitt_zeigen(teil)
        self.schritte.set_visible_child_name("zeiten")
        listen = sum(t.an for t in self.abschnitte)
        meldung = _("Evaluated: %s. ") % self.artikel.titel
        if not self.abschnitte:
            meldung += (
                _(
                    "No periods recognized. Perhaps Claude finds more in the text, or you "
                    "enter them yourself with “Add row”."
                )
            )
        else:
            meldung += _("%d periods found") % len(self.abschnitte)
            meldung += (
                _(", %d of them from a finished list (checked).") % listen
                if listen
                else _(". Please verify and check what is correct.")
            )
        if self.namensfunde:
            meldung += _(" Other spellings of the place: %d, see the “%s” tab.") % (
                len(self.namensfunde), NAMEN_REITER,
            )  # fmt: skip
        self.wiki_status.set_text(" ".join([meldung, *probleme]))
        if listen:
            self._wiki_planen(None, still=True)

    def _text_einfuegen(self, _knopf):
        """Kopierten Text einer beliebigen Webseite wie einen Artikel auswerten."""
        place = kern.ort(self.dbstate.db, self.place)
        if place is None:
            self._fehler(_("No place chosen"), _("Please choose a place first."))
            return
        inhalt = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text() or ""
        dialog = Gtk.Dialog(
            title=_("Evaluate text from a website"), transient_for=self.window, modal=True
        )
        dialog.set_default_size(720, 460)
        dialog.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        dialog.add_button(_("Evaluate"), Gtk.ResponseType.OK)
        box = self._seite()
        adresse = Gtk.Entry()
        adresse.set_placeholder_text("https://…")
        adresse.set_hexpand(True)
        zeile = Gtk.Box(spacing=8)
        zeile.pack_start(Gtk.Label(label=_("Address of the website")), False, False, 0)
        zeile.pack_start(adresse, True, True, 0)
        box.pack_start(zeile, False, False, 0)
        box.pack_start(
            self._text(_("The address is recorded as a source for the place. The copied text:")),
            False, False, 0,
        )  # fmt: skip
        feld = Gtk.TextView()
        feld.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        puffer = feld.get_buffer()
        puffer.set_text(inhalt)
        rahmen = Gtk.ScrolledWindow()
        rahmen.add(feld)
        box.pack_start(rahmen, True, True, 0)
        dialog.get_content_area().pack_start(box, True, True, 0)
        dialog.show_all()
        antwort = dialog.run()
        text = puffer.get_text(puffer.get_start_iter(), puffer.get_end_iter(), False)
        quelle = adresse.get_text().strip()
        dialog.destroy()
        if antwort == Gtk.ResponseType.OK:
            self._werte_text_aus(place, text, quelle)

    def _werte_text_aus(self, place, text, quelle):
        if not text.strip():
            self._fehler(
                _("No text"),
                _("Please select the text on the website and copy it with Ctrl+C."),
            )
            return
        if quelle and not re.match(r"https?://\S+$", quelle):
            self._fehler(_("Check address"), _("It must begin with http:// or https://."))
            return
        name = urllib.parse.urlsplit(quelle).netloc or _("pasted text")
        artikel = wiki.Artikel(name, None, text)
        artikel.seite, artikel.adresse = None, quelle
        artikel.nur_geschichte = False
        self._zeige_auswertung(place, [(artikel, netzsuche.UEBER_ORT)])

    def _claude_lohnt(self, place):
        """Länder stehen meist selbst ganz oben: vorher Bescheid sagen, einmal je Ort."""
        if kern.grund(place.get_type()) != kern.PT.COUNTRY or place.handle in self.trotzdem:
            return True
        frage = QuestionDialog2(
            _("Claude usually finds nothing here"),
            _(
                "“%s” is entered as a country. Countries are often at the very top "
                "themselves, then the article names no larger territory above it. If you are "
                "missing an enclosing place, click the box of the country in the flowchart."
            )
            % place.get_name().get_value(),
            _("Let it read anyway"), _("Cancel"), parent=self.window,
        )  # fmt: skip
        if not frage.run():
            return False
        self.trotzdem.add(place.handle)
        return True

    def _nichts_gefunden(self):
        """Was „KEINE ANGABEN“ bedeutet und wie es weitergeht"""
        place = kern.ort(self.dbstate.db, self.place)
        text = _("Claude found nothing in the article about what the place belonged to. ")
        if place and kern.grund(place.get_type()) == kern.PT.COUNTRY:
            return text + (
                _(
                    "For countries this is often correct, they are at the very top "
                    "themselves. Click the box of the country in the flowchart and choose "
                    "“This is the topmost place”, or have suggestions shown there."
                )
            )
        return text + (
            _(
                "Check other articles under “1. Articles found”, for example about the "
                "district or the dominion, or try “Build from GOV”."
            )
        )

    def _claude_fragen(self, _knopf):
        place = kern.ort(self.dbstate.db, self.place)
        if self.artikel is None:
            self._auswerten(None)
        if place is None or self.artikel is None:
            return  # die Meldung kam schon beim Laden
        if not self._claude_lohnt(place):
            return
        frage, gekuerzt = wiki.claude_frage(
            self.artikel, kern.suchname(place)
        )
        ablage = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        ablage.set_text(frage, -1)
        ablage.store()
        self.wartet_auf_claude = self.artikel
        display_url(wiki.CLAUDE)
        self.wiki_status.set_text(
            _(
                "The article text has been copied, with instructions for Claude. On "
                "claude.ai: 1. Paste with Ctrl+V and send (the long text appears there as a "
                "small box, that is correct). 2. Wait until the answer is finished. 3. Click "
                "the copy icon below the answer. 4. Come back here, the answer is then "
                "applied automatically."
            )
            + (_(" The article is very long, the end is missing.") if gekuerzt else "")
        )

    def _claude_antwort(self, _knopf):
        if self.artikel is None:
            self._fehler(
                _("No article loaded"),
                _("Please evaluate the article first and copy the article text for Claude."),
            )
            return
        self._claude_uebernehmen(
            self._ablage_text(),
            _(
                "The clipboard contains no matching answer. On claude.ai please click the "
                "copy icon below the answer and then press “2. Paste answer from Claude” again."
            ),
        )

    @staticmethod
    def _ablage_zeigen(text):
        """Anfang des gelesenen Textes für die Fehlermeldung"""
        kurz = " ".join(text.split())
        if not kurz:
            return _("\n\nWhat was read: nothing, there is no text.")
        return _("\n\nWhat was read: “%s%s”") % (kurz[:150], " …" if len(kurz) > 150 else "")

    def _claude_zurueck(self, *_args):
        """Zurück aus dem Browser: Ist die Antwort schon kopiert, gleich übernehmen."""
        if self.wartet_auf_claude is not None and self.window.is_active():
            GLib.idle_add(self._claude_nachsehen)

    def _claude_nachsehen(self):
        if self._signal is None or self.wartet_auf_claude is None:
            return False
        if self.wartet_auf_claude is not self.artikel or not self.inhalt.get_sensitive():
            self.wartet_auf_claude = None  # inzwischen ein anderer Artikel
            return False
        text = self._ablage_text()
        if wiki.lies_antwort(text, self.artikel):
            self._claude_uebernehmen(text, "")
        elif wiki.nichts_gefunden(text):
            self.wartet_auf_claude = None
            self.wiki_status.set_text(self._nichts_gefunden())
        return False

    def _claude_direkt(self, _knopf):
        """Auswertung über die kostenpflichtige Schnittstelle."""
        schluessel = claude.schluessel_laden()
        if not schluessel:
            self._einstellungen(None, 1)
            schluessel = claude.schluessel_laden()
            if not schluessel:
                self.wiki_status.set_text(
                    _(
                        "The API key is still missing for “Evaluate directly” (Settings, "
                        "Claude tab)."
                    )
                )
                return
        place = kern.ort(self.dbstate.db, self.place)
        if self.artikel is None:
            self._auswerten(None)
        if place is None or self.artikel is None:
            return  # die Meldung kam schon beim Laden
        if not self._claude_lohnt(place):
            return
        text, _gekuerzt = wiki.claude_frage(
            self.artikel, kern.suchname(place), None
        )
        try:
            antwort, kosten = self._claude_warten(
                text, schluessel, self.werte["claude_modell"]
            )
        except claude.Abgebrochen:
            self.wiki_status.set_text(
                _("Canceled. What was used up to then may still be charged.")
            )
            return
        except claude.ClaudeFehler as err:
            self._fehler(_("Claude could not evaluate"), str(err))
            return
        self._claude_uebernehmen(
            antwort,
            _("Claude's answer did not have the expected structure."),
            _(" Cost: about %s US cents.") % ("%.1f" % (kosten * 100)).replace(".", "," if kern.GENAU[0] else "."),
        )

    def _claude_warten(self, text, schluessel, modell):
        """Im Hintergrund fragen, damit Gramps bedienbar gezeichnet bleibt."""
        dialog = Gtk.Dialog(
            title=_("Claude is reading the article"), transient_for=self.window, modal=True
        )
        dialog.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        rad = Gtk.Spinner()
        rad.start()
        zeile = self._zeile(rad, Gtk.Label(label=_("This can take one to two minutes.")))
        zeile.set_border_width(16)
        dialog.get_content_area().pack_start(zeile, True, True, 0)
        abbruch, ergebnis = threading.Event(), []

        def fertig():
            if not abbruch.is_set():  # sonst gibt es das Fenster nicht mehr
                dialog.response(Gtk.ResponseType.OK)
            return False

        def arbeit():
            try:
                ergebnis.append(claude.frage(text, schluessel, modell, abbruch.is_set))
            except Exception as err:
                ergebnis.append(err)
            GLib.idle_add(fertig)

        dialog.show_all()
        threading.Thread(target=arbeit, daemon=True).start()
        antwort = dialog.run()
        abbruch.set()
        dialog.destroy()
        if antwort != Gtk.ResponseType.OK:
            raise claude.Abgebrochen()
        if isinstance(ergebnis[0], Exception):
            raise ergebnis[0]
        return ergebnis[0]

    def _claude_uebernehmen(self, text, unpassend, zusatz=""):
        neue = wiki.lies_antwort(text, self.artikel)
        rest, war_frage = wiki.ohne_frage(text)
        if not neue and war_frage and "KEINE ANGABEN" not in rest:
            self._fehler(
                _("That is still the article text"),
                _(
                    "The clipboard still contains the article text, not Claude's answer. On "
                    "claude.ai please paste with Ctrl+V, send and wait until the answer is "
                    "finished. Then click the copy icon below the answer and come back here."
                ),
            )
            return
        if not neue:
            self._fehler(
                _("No periods found"),
                (
                    self._nichts_gefunden()
                    if "KEINE ANGABEN" in rest
                    else _(
                        "Claude names territories, but no years for them. Without years "
                        "nothing can be applied."
                    )
                    if re.search(r"^\W*[-–—?]\s*\|\s*[-–—?]\s*\|.+\|", rest, re.M)
                    else unpassend + self._ablage_zeigen(text)
                )
                + zusatz,
            )
            return
        self.wartet_auf_claude = None
        # erneutes Einfügen ersetzt die vorige Antwort
        self.abschnitte = [
            a for a in self.abschnitte if _("Claude: “") not in a.fundstelle
        ] + neue
        self.abschnitt_modell.clear()
        for teil in self.abschnitte:
            self._abschnitt_zeigen(teil)
        self.schritte.set_visible_child_name("zeiten")
        fraglich = sum(a.fundstelle.startswith(_("ATTENTION")) for a in neue)
        self.wiki_status.set_text(
            _(
                "%d periods taken over from Claude, %d of them marked with ATTENTION. Please "
                "compare them with the reference and check what is correct."
            )
            % (len(neue), fraglich)
            + zusatz
        )

    def _abschnitt_zeigen(self, teil):
        self.abschnitt_modell.append(
            [
                teil.an,
                True,
                str(teil.von or ""),
                str(teil.bis or ""),
                ", ".join(teil.kette),
                teil.fundstelle,
            ]
        )

    def _abschnitt_neu(self, _knopf):
        teil = wiki.Abschnitt(None, None, [], _("your own information"), True)
        self.abschnitte.append(teil)
        self._abschnitt_zeigen(teil)

    def _abschnitt_geaendert(self, index, spalte, text):
        """Geänderte Zelle übernehmen; liefert den anzuzeigenden Text."""
        teil = self.abschnitte[index]
        text = text.strip()
        if spalte == 2:
            teil.kette = [t.strip() for t in text.split(",") if t.strip()]
            return ", ".join(teil.kette)
        if text and not re.fullmatch(r"[1-9]\d{2,3}", text):
            return None
        setattr(teil, "bis" if spalte else "von", int(text) if text else None)
        return text

    def _wiki_planen(self, _knopf, still=False):
        """Angehakte Zeiträume als Flussdiagramm; still: ohne Fehlermeldung."""
        melde = (lambda *_a: None) if still else self._fehler
        place = kern.ort(self.dbstate.db, self.place)
        auswahl = [a for a in self.abschnitte if a.an and a.kette]
        if place is None or not auswahl:
            melde(_("Nothing selected"), _("Please check at least one period."))
            return
        for teil in auswahl:
            if teil.von and teil.bis and teil.von > teil.bis:
                melde(
                    _("Check period"), _("From %d to %d is not possible.") % (teil.von, teil.bis)
                )
                return
        hierarchie = wiki.WikiHierarchie(
            place.get_name().get_value(),
            auswahl,
            None,
            self.grenze.get_value_as_int(),
        )
        if not hierarchie.leisten[hierarchie.wurzel]:
            melde(
                _("No periods left"),
                _("All checked periods begin after the year that is set."),
            )
            return
        self.wiki_plan.zeige(hierarchie)
        self.schritte.set_visible_child_name("bild")

    # ------------------------------------------------------------ Zeit vor 1806
    def _seite_zeit(self):
        seite = self._seite()
        seite.pack_start(
            self._text(
                _(
                    "Which realms did the place belong to before 1806, back to the year 0? "
                    "Suggestions from a historical map, for places all over the world. A "
                    "place must be chosen above for this."
                )
            ),
            False, False, 0,
        )  # fmt: skip
        seite.pack_start(
            self._zeile(
                self._betont(
                    self._knopf(_("Show suggestions …"), lambda _k: self._fruehe_zeit())
                )
            ),
            False, False, 0,
        )  # fmt: skip
        return seite

    # ------------------------------------------------------------ Prüfen
    def _seite_pruefen(self):
        seite = self._seite()
        seite.pack_start(
            self._text(
                _(
                    "Finds missing enclosing places, gaps, overlaps, order, whether the "
                    "periods match your events and whether an enclosing place existed at all "
                    "at that time. A double-click opens the place."
                )
            ),
            False, False, 0,
        )  # fmt: skip
        zeile = self._zeile(
            self._knopf(
                _("Check this place"), self._pruefe_einen, _("The chosen place and its enclosing places")
            ),
            self._knopf(
                _("Check this place with internet"), self._suche_bestand,
                _(
                    "First asks GOV and Wikipedia for the chosen place and its enclosing "
                    "places from when to when they existed"
                ),
            ),
            self._knopf(_("Check all places"), self._pruefe_alle),
        )  # fmt: skip
        zeile.pack_end(
            self._knopf(
                _("Shorten names …"),
                lambda _k: self._kuerze_namen(),
                _(
                    "“Königreich Böhmen” becomes “Kgr. Böhmen”, “Heiliges Römisches Reich” "
                    "becomes “HRR”. You choose beforehand"
                ),
            ),
            False, False, 0,
        )  # fmt: skip
        zeile.pack_end(
            self._knopf(
                _("Foreign languages …"),
                lambda _k: self._kuerze_namen(fremdnamen),
                _(
                    "Shows place names in languages you have deselected. Only what you check "
                    "is removed"
                ),
            ),
            False, False, 0,
        )  # fmt: skip
        seite.pack_start(zeile, False, False, 0)
        self.pruef_status = self._text()
        seite.pack_start(self.pruef_status, False, False, 0)
        rahmen, self.befund_modell = self._tabelle(
            [(_("Level"), 80), (_("Place"), 200), (_("Finding"), 400), (_("Suggestion", "column"), 280)],
            haken=self._umschalter(lambda: self.befunde),
            aktiviert=lambda i: self._bearbeite(self.befunde[i].handle),
        )
        seite.pack_start(rahmen, True, True, 0)
        seite.pack_start(
            self._zeile(
                self._betont(
                    self._knopf(_("Apply checked corrections"), self._verbessern)
                )
            ),
            False, False, 0,
        )  # fmt: skip
        return seite

    def _pruefe_einen(self, _knopf):
        if self.place is None:
            self._setze_ort(self._waehle_ort())
        if self.place is not None:
            oben = kern.vorfahren(self.dbstate.db, self.place) - {self.place}
            self._pruefe([self.place] + sorted(oben))

    def _suche_bestand(self, _knopf):
        """Lebenszeiten nachschlagen, dann den Ort samt Oberorten prüfen"""
        if self.place is None:
            self._setze_ort(self._waehle_ort())
        if self.place is None:
            return
        db, stand = self.dbstate.db, self.place
        orte = [kern.ort(db, h) for h in kern.vorfahren(db, stand) | {stand}]

        def melden(text):
            self.pruef_status.set_text(_("Looking up: %s …") % text)
            process_pending_events()

        self.inhalt.set_sensitive(False)
        fehler, ohne = "", []
        try:
            ohne = self.kenner.suche(
                [p for p in orte if p], self.quelle, self.netz[netzsuche.WIKIPEDIA],
                melden=melden,
            )  # fmt: skip
        except kern.GovFehler as err:
            fehler = _(" The query did not work completely: %s") % err
        finally:
            self.inhalt.set_sensitive(True)
        if self._signal is None or self.dbstate.db is not db or self.place != stand:
            return  # Fenster oder Ort während der Abfrage gewechselt
        self.auffrischen()
        self._pruefe_einen(None)
        if ohne:
            fehler += _(" No years found for: %s.") % ", ".join(sorted(ohne))
        self.pruef_status.set_text(self.pruef_status.get_text() + fehler)

    def _pruefe_alle(self, _knopf):
        self._pruefe(list(self.dbstate.db.get_place_handles()))

    def _pruefe(self, handles):
        db = self.dbstate.db
        self.befunde, bekannt = [], {}
        self.geprueft = handles
        balken = ProgressMeter(TITEL, "", can_cancel=True, parent=self.window)
        balken.set_pass(_("Checking places"), max(1, len(handles)))
        for handle in handles:
            place = kern.ort(db, handle)
            if place:
                self.befunde += kern.pruefe_ort(db, place, bekannt=bekannt)
                self.befunde += bestand.pruefe(db, place, self.kenner, True)
            balken.step()
            if balken.get_cancelled():
                break
        abbruch = balken.get_cancelled()
        balken.close()
        stufen = [kern.FEHLER, kern.WARNUNG, kern.HINWEIS]
        self.befunde.sort(key=lambda b: (stufen.index(b.stufe), b.ort))
        self.befund_modell.clear()
        for bef in self.befunde:
            self.befund_modell.append(
                [bef.an, bef.tun is not None, bef.stufe, bef.ort, bef.text, bef.vorschlag]
            )
        self.pruef_status.set_text(
            _("%s%d findings. Safe ones are checked, please decide everything else yourself.")
            % (_("Canceled. ") if abbruch else "", len(self.befunde))
        )

    def _verbessern(self, _knopf):
        auswahl = [b for b in self.befunde if b.an]
        if not auswahl:
            self._fehler(_("Nothing selected"), _("Please check corrections."))
            return
        anzahl = self.behebe(auswahl)
        self._pruefe(self.geprueft)
        self.pruef_status.set_text(
            _("%d corrections applied, %d findings left.") % (anzahl, len(self.befunde))
        )

    # ------------------------------------------------------------ Reiter 3
    def _seite_doppelte(self):
        seite = self._seite()
        seite.pack_start(
            self._text(
                _(
                    "Finds places that were created more than once. When merging, the place "
                    "used more often remains and takes over events, names, notes and "
                    "assignments of the other. Search again afterwards, because then the "
                    "enclosed places are recognized as well."
                )
            ),
            False, False, 0,
        )  # fmt: skip
        seite.pack_start(
            self._zeile(
                self._knopf(_("Search duplicates"), self._suche_doppelte),
                self._knopf(
                    _("Show separated ones again"),
                    self._zeige_getrennte,
                    _("Places for which you chose “Do not merge” are otherwise left out here"),
                ),
            ),
            False, False, 0,
        )  # fmt: skip
        self.doppel_status = self._text()
        seite.pack_start(self.doppel_status, False, False, 0)
        rahmen, self.paar_modell = self._tabelle(
            [(_("Remains"), 330), (_("Is merged into it"), 330), (_("Match", "column"), 110), (_("Reason"), 230)],
            haken=self._umschalter(lambda: self.paare),
            aktiviert=lambda i: self._bearbeite(self.paare[i].weg),
        )
        seite.pack_start(rahmen, True, True, 0)
        seite.pack_start(
            self._zeile(
                self._betont(self._knopf(_("Merge checked ones", "duplicates"), self._zusammen))
            ),
            False, False, 0,
        )  # fmt: skip
        return seite

    def _suche_doppelte(self, _knopf=None):
        db = self.dbstate.db
        balken = ProgressMeter(TITEL, "", parent=self.window)
        balken.set_pass(_("Looking for duplicate places"), max(1, db.get_number_of_places()))
        try:
            self.paare = kern.finde_doppelte(db, balken.step)
            for bleibt, geht, wechsel in umbenannt.paare(db, self.merker):
                paar = kern.Paar(
                    bleibt, geht, kern.PRUEFEN, _("perhaps only renamed: ") + wechsel.text()
                )
                paar.wechsel = wechsel
                self.paare.append(paar)
        finally:
            balken.close()
        alle = len(self.paare)
        self.paare = [
            p for p in self.paare if not self.merker.getrennt(p.behalten, p.weg)
        ]
        self.paar_modell.clear()
        for paar in self.paare:
            self.paar_modell.append(
                [paar.an, True, self._langname(paar.behalten), self._langname(paar.weg),
                 paar.guete, paar.grund]
            )  # fmt: skip
        self.doppel_status.set_text(
            _("%d possible duplicates. Only safe matches are checked.") % len(self.paare)
            + (
                _(" You have kept %d pairs separate.") % (alle - len(self.paare))
                if alle > len(self.paare)
                else ""
            )
        )

    def _zeige_getrennte(self, _knopf):
        self.merker.vergiss_getrennte()
        self.auffrischen()
        self._suche_doppelte()

    def _langname(self, handle):
        db = self.dbstate.db
        place = kern.ort(db, handle)
        oben = [
            kern.bezeichnung(kern.ort(db, r.ref))
            for r in place.get_placeref_list()[:2]
            if kern.ort(db, r.ref)
        ]
        return "%s, %s%s" % (
            kern.bezeichnung(place),
            place.get_type(),
            _(", in ") + " / ".join(oben) if oben else "",
        )

    def _zusammen(self, _knopf):
        auswahl = [p for p in self.paare if p.an]
        if not auswahl:
            self._fehler(_("Nothing selected"), _("Please check pairs."))
            return
        einzeln = [p for p in auswahl if p.wechsel]
        if einzeln:  # jedes Jahr selbst bestätigen lassen
            fertig = [
                umbenannt.frage(self, p.behalten, p.weg, p.wechsel, self.merker, RUECKGAENGIG)
                for p in einzeln
                if kern.ort(self.dbstate.db, p.behalten) and kern.ort(self.dbstate.db, p.weg)
            ]
            auswahl = [p for p in auswahl if not p.wechsel]
            if not auswahl:
                if any(fertig):
                    self.auffrischen()
                    self._suche_doppelte()
                return
        frage = QuestionDialog2(
            _("Merge %d pairs of places?") % len(auswahl),
            _(
                "Did you make a backup first? As long as Gramps stays open, you can also go "
                "back with “Undo” at the top right."
            ),
            _("Merge", "duplicates"),
            _("Cancel"),
            parent=self.window,
        )
        if not frage.run():
            return
        balken = ProgressMeter(TITEL, "", parent=self.window)
        balken.set_pass(_("Merging places"), len(auswahl))
        try:
            anzahl = RUECKGAENGIG.ausfuehren(
                self.dbstate.db,
                _("%d pairs of places merged") % len(auswahl),
                lambda: kern.zusammenfuehren(self.dbstate, auswahl, balken.step),
            )
        finally:
            balken.close()
        if self.place and kern.ort(self.dbstate.db, self.place) is None:
            self.place = None
            self.ort_label.set_text(_("No place chosen"))
        self._leeren()
        self.auffrischen()
        self._suche_doppelte()
        OkDialog(_("Done"), _("%d places merged.") % anzahl, parent=self.window)


class OrtshierarchieOptions(tool.ToolOptions):
    """Leer: Die Einstellungen verwaltet oh_einstellungen."""
