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
"""Fenster „Lange Namen kürzen“: Orte in der Datenbank, zum Anhaken und Ändern."""

import html

from gi.repository import Gtk

from gramps.gen.db import DbTxn
from gramps.gen.lib import PlaceName

import oh_kern as kern
import oh_namen as namen


class Zeile:
    def __init__(self, place):
        self.handle, self.alt = place.handle, place.get_name().get_value()
        self.neu = namen.kurz(self.alt)
        self.art = "%s · %s" % (place.get_type(), place.gramps_id)
        # „Herzogtum Lauenburg“ und „Grafschaft Bentheim“ heißen auch heutige Landkreise so
        self.an = kern.darf_kuerzen(place.get_type())


def suche(db, wurzel=None):
    """Orte mit kürzbarem Namen: in der Hierarchie von 'wurzel' oder alle"""
    if wurzel is None:
        orte = db.iter_places()
    else:
        orte = (kern.ort(db, h) for h in {wurzel} | kern.vorfahren(db, wurzel))
    zeilen = []
    for place in orte:
        name = place and place.get_name().get_value()
        # das Heilige Römische Reich hat ein eigenes Feld, siehe Reich
        if name and namen.kurz(name) != name and not namen.reichsform(name):
            zeilen.append(Zeile(place))
    return sorted(zeilen, key=lambda z: (not z.an, kern.norm(z.alt)))


def ausfuehren(db, zeilen):
    """Kurzen Namen setzen; der ausgeschriebene bleibt als weiterer Name erhalten."""
    anzahl = 0
    with DbTxn("Lange Namen kürzen", db) as trans:
        for zeile in zeilen:
            place, neu = kern.ort(db, zeile.handle), zeile.neu.strip()
            if not place or not neu or neu == zeile.alt:
                continue
            haupt = place.get_name()
            if haupt.get_value() != zeile.alt:
                continue  # inzwischen geändert
            lang = PlaceName(haupt)
            lang.set_value(namen.voll(zeile.alt))
            weitere = [n for n in place.get_alternative_names() if n.get_value() != neu]
            if lang.get_value() not in [n.get_value() for n in weitere]:
                weitere.insert(0, lang)
            place.set_alternative_names(weitere)
            if place.get_title() == zeile.alt:
                place.set_title(neu)
            haupt.set_value(neu)
            db.commit_place(place, trans)
            anzahl += 1
    return anzahl


class Reich:
    """Das Heilige Römische Reich: ein Ort mit zwei datierten Namen"""

    def __init__(self, db):
        self.db = db
        orte = kern.reichsorte(db)
        orte.sort(key=lambda p: -sum(1 for _x in db.find_backlink_handles(p.handle)))
        self.orte = [p.handle for p in orte]
        self.noetig = len(orte) > 1 or (len(orte) == 1 and not kern.reich_datiert(orte[0]))
        self.an = self.noetig and len(orte) == 1  # Zusammenlegen nie vorab
        self.jahr, self.kurz = namen.WECHSEL, True

    def text(self):
        liste = ", ".join(kern.bezeichnung(kern.ort(self.db, h)) for h in self.orte)
        if len(self.orte) == 1:
            return "%s: zwei Namen mit Zeitraum eintragen" % liste
        return "%d Orte zu einem zusammenlegen, mit zwei Namen und Zeitraum: %s" % (
            len(self.orte), liste,
        )  # fmt: skip

    def ausfuehren(self, dbstate):
        """Handle des gebliebenen Ortes"""
        bleibt = self.orte[0]
        paare = [kern.Paar(bleibt, h, kern.SICHER, "") for h in self.orte[1:]]
        if paare:
            kern.zusammenfuehren(dbstate, paare)
        with DbTxn("Namen des Heiligen Römischen Reichs", self.db) as trans:
            place = kern.ort(self.db, bleibt)
            kern.setze_reichsnamen(place, self.jahr, self.kurz)
            self.db.commit_place(place, trans)
        return bleibt


class Fenster:
    def __init__(self, fen):
        self.fen, self.db, self.zeilen = fen, fen.dbstate.db, []
        self.dialog = Gtk.Dialog(
            title="Lange Namen kürzen", transient_for=fen.window, modal=True
        )
        self.dialog.set_default_size(820, 560)
        self.dialog.add_button("Schließen", Gtk.ResponseType.CANCEL)
        self.ok = self.dialog.add_button("Angehaktes übernehmen", Gtk.ResponseType.OK)
        box = fen._seite()
        text = fen._text()
        text.set_max_width_chars(100)
        text.set_markup(
            "<b>Welche Namen sollen kürzer werden?</b>\n"
            + html.escape(
                "Der ausgeschriebene Name bleibt als weiterer Name am Ort, darum wird der "
                "Ort überall weiter gefunden. Den kurzen Namen kannst du nach einem "
                "Doppelklick ändern."
            )
        )
        box.pack_start(text, False, False, 0)
        self.status = fen._text()
        self.reich = Reich(self.db)
        if self.reich.noetig:
            box.pack_start(self._reichsfeld(), False, False, 0)
        self.alle = Gtk.CheckButton(label="Alle Orte der Datenbank, nicht nur diese Hierarchie")
        self.alle.set_active(fen.place is None)
        self.alle.set_sensitive(fen.place is not None)
        self.alle.connect("toggled", lambda _k: self.fuelle())
        box.pack_start(
            fen._zeile(
                self.alle,
                fen._knopf("Alle anhaken", lambda _k: self._setze(True)),
                fen._knopf("Keine", lambda _k: self._setze(False)),
            ),
            False, False, 0,
        )  # fmt: skip
        self.modell = Gtk.ListStore(bool, str, str, str)
        liste = Gtk.TreeView(model=self.modell)
        haken = Gtk.CellRendererToggle()
        haken.connect("toggled", self._umschalten)
        liste.append_column(Gtk.TreeViewColumn("", haken, active=0))
        for nummer, (titel, breite) in enumerate(
            (("Jetzt", 290), ("Kurz (Doppelklick zum Ändern)", 240), ("Ort", 170)), 1
        ):
            feld = Gtk.CellRendererText()
            if nummer == 2:
                feld.set_property("editable", True)
                feld.connect("edited", self._geaendert)
            spalte = Gtk.TreeViewColumn(titel, feld, text=nummer)
            spalte.set_resizable(True)
            spalte.set_min_width(breite)
            liste.append_column(spalte)
        rahmen = Gtk.ScrolledWindow()
        rahmen.set_shadow_type(Gtk.ShadowType.IN)
        rahmen.add(liste)
        box.pack_start(rahmen, True, True, 0)
        box.pack_start(self.status, False, False, 0)
        self.dialog.get_content_area().pack_start(box, True, True, 0)
        self.fuelle()
        self.dialog.show_all()

    def _reichsfeld(self):
        fen, reich = self.fen, self.reich
        haken = fen._text(reich.text())
        haken.set_max_width_chars(95)
        self.reich_an = Gtk.CheckButton()
        self.reich_an.add(haken)
        self.reich_an.set_active(reich.an)
        self.reich_jahr = Gtk.SpinButton.new_with_range(1400, 1806, 1)
        self.reich_jahr.set_value(reich.jahr)
        self.reich_kurz = Gtk.CheckButton(label="kurz (HRR, HRR DN)")
        self.reich_kurz.set_active(reich.kurz)
        vorschau = fen._text()
        vorschau.set_max_width_chars(100)

        def stand(*_args):
            reich.an = self.reich_an.get_active()
            reich.jahr = self.reich_jahr.get_value_as_int()
            reich.kurz = self.reich_kurz.get_active()
            form = namen.kurz if reich.kurz else str
            vorschau.set_markup(
                "<small>%s</small>"
                % html.escape(
                    "Ergebnis: „%s“ bis %d, „%s“ ab %d. Der Zusatz ist ab 1474 belegt und "
                    "steht 1512 in den Akten des Reichstags zu Köln. Ein förmlicher Titel "
                    "war er nach heutiger Forschung wohl nie. Eigene Daten an diesen "
                    "beiden Namen werden ersetzt."
                    % (form(namen.REICH), reich.jahr - 1, form(namen.NATION), reich.jahr)
                )
            )
            self._zaehle()

        for feld, signal in (
            (self.reich_an, "toggled"), (self.reich_kurz, "toggled"),
            (self.reich_jahr, "value-changed"),
        ):  # fmt: skip
            feld.connect(signal, stand)
        innen = fen._seite()
        innen.pack_start(self.reich_an, False, False, 0)
        innen.pack_start(
            fen._zeile(
                fen._text("„Deutscher Nation“ ab dem Jahr"), self.reich_jahr, self.reich_kurz
            ),
            False, False, 0,
        )  # fmt: skip
        innen.pack_start(vorschau, False, False, 0)
        rahmen = Gtk.Frame(label="Heiliges Römisches Reich")
        rahmen.add(innen)
        stand()
        return rahmen

    def fuelle(self):
        self.zeilen = suche(self.db, None if self.alle.get_active() else self.fen.place)
        self.modell.clear()
        for z in self.zeilen:
            self.modell.append([z.an, z.alt, z.neu, z.art])
        self._zaehle()

    def _zaehle(self):
        anzahl = sum(z.an for z in self.zeilen) + self.reich.an
        self.ok.set_label("Angehaktes übernehmen (%d)" % anzahl)
        self.ok.set_sensitive(anzahl > 0)
        if not self.zeilen:
            text = "Hier gibt es keine weiteren Namen, die sich kürzen lassen."
        elif any(not kern.darf_kuerzen(kern.ort(self.db, z.handle).get_type()) for z in self.zeilen):
            text = (
                "Nicht vorab angehakt sind Kreise und kleine Orte: Dort kann das Wort zum "
                "Namen gehören, wie beim Landkreis „Herzogtum Lauenburg“."
            )
        else:
            text = ""
        self.status.set_text(text)

    def _setze(self, an):
        for nummer, zeile in enumerate(self.zeilen):
            zeile.an = self.modell[nummer][0] = an
        self._zaehle()

    def _umschalten(self, _feld, pfad):
        zeile = self.zeilen[int(pfad)]
        zeile.an = self.modell[pfad][0] = not zeile.an
        self._zaehle()

    def _geaendert(self, _feld, pfad, text):
        if text.strip():
            self.zeilen[int(pfad)].neu = self.modell[pfad][2] = text.strip()


def zeige(fen, rueckgaengig):
    """Fragen und ausführen; liefert die Meldung oder None"""
    if rueckgaengig.laeuft:
        return None
    fenster = Fenster(fen)
    antwort = fenster.dialog.run()
    auswahl, reich = [z for z in fenster.zeilen if z.an], fenster.reich
    fenster.dialog.destroy()
    if antwort != Gtk.ResponseType.OK or not (auswahl or reich.an):
        return None
    db = fen.dbstate.db

    def tun():
        if reich.an:
            bleibt = reich.ausfuehren(fen.dbstate)
            if fen.place in reich.orte and fen.place != bleibt:
                fen._setze_ort(kern.ort(db, bleibt))
        return ausfuehren(db, auswahl)

    anzahl = rueckgaengig.ausfuehren(db, "Namen gekürzt oder datiert", tun)
    teile = []
    if reich.an:
        teile.append("Heiliges Römisches Reich: ein Ort mit zwei datierten Namen.")
    if anzahl:
        teile.append("%d %s gekürzt." % (anzahl, "Name" if anzahl == 1 else "Namen"))
    return " ".join(teile + ["Zurück geht es mit „Rückgängig“ oben rechts."])
