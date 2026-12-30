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
"""Reiter „Aus Textdatei“: einlesen, im Flussdiagramm vergleichen, Angehaktes übernehmen."""

import os

from gi.repository import Gdk, Gtk

from gramps.gen.const import GRAMPS_LOCALE as glocale

import oh_kern as kern
import oh_ortsuche as ortsuche
import oh_textdatei as textdatei

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

ANLEITUNG = _(
    "Each line says to which place a place belonged and when. The first line names the "
    "columns, their order does not matter:\n\n"
    "Place: name of the place. If it is empty, the place of the line above applies.\n"
    "Type: for example village, district, country.\n"
    "Belongs to: the enclosing place. Several levels are possible with “>”.\n"
    "From, Until: 1850, 5.1850 or 1.5.1850. Empty means unknown or until today.\n"
    "Latitude, Longitude: location, for example 48.8 and 16.0.\n"
    "Additional name: other name of the place in this period.\n"
    "Source: where it is written. It is recorded at the place.\n\n"
    "Only the first column is required. The list can also be written in Excel: save it as CSV "
    "or copy the cells and click “Use copied text”.\n"
    "For places with the same name add the type or the ID from Gramps: "
    "“Znaim (District)” or “Znaim [P0012]”.\n\n"
    "Example:\n\n"
)


class Textreiter:
    def __init__(self, fenster, plan):
        self.fen, self.plan = fenster, plan
        self.datei = self.kennung = None
        self.gewaehlt = {}  # Kennung in der Datei -> Handle, vom Benutzer bestätigt
        self.seite = fenster._seite()
        self.waehlen = fenster._knopf(
            _("Place from the file …"), self._waehlen, _("Shows all places of the file")
        )
        self.weiter = fenster._knopf(
            _("Next place"), self._naechster, _("Shows the next place of the file")
        )
        self.anderer = fenster._knopf(
            _("Different place in Gramps …"), self._anderer,
            _("If the file means a different place with the same name, or a new one"),
        )  # fmt: skip
        self.maengel = fenster._knopf(
            "", self._zeige_probleme, _("Lines that could not be read or need checking")
        )
        self.seite.pack_start(
            fenster._zeile(
                fenster._betont(
                    fenster._knopf(
                        _("Choose text file …"), self._oeffnen,
                        _("Reads places with period and enclosing place. Nothing is entered yet."),
                    )
                ),
                fenster._knopf(
                    _("Use copied text"), self._ablage,
                    _("Takes what you copied with Ctrl+C, for example cells from Excel"),
                ),
                fenster._knopf(
                    _("How the file should look …"), self._erklaeren,
                    _("Explains the columns and saves a sample file"),
                ),
            ),
            False, False, 0,
        )  # fmt: skip
        self.seite.pack_start(
            fenster._zeile(self.waehlen, self.weiter, self.anderer, self.maengel), False, False, 0
        )
        self.status = fenster._text()
        self.seite.pack_start(self.status, False, False, 0)
        self.seite.pack_start(plan.widget, True, True, 0)
        self._knoepfe()

    @property
    def db(self):
        return self.fen.dbstate.db

    def _knoepfe(self):
        orte = self.datei.auswahl() if self.datei else []
        self.waehlen.set_sensitive(bool(orte))
        self.weiter.set_sensitive(len(orte) > 1)
        self.anderer.set_sensitive(self.kennung is not None)
        anzahl = len(self.datei.probleme) if self.datei else 0
        self.maengel.set_sensitive(anzahl > 0)
        self.maengel.set_label(_("Notes on the file (%d) …") % anzahl)

    def leeren(self):
        """Das Fenster zeigt einen anderen Ort; die Datei bleibt geladen."""
        self.kennung = None
        self.plan.leeren()
        self.status.set_text(self._geladen() if self.datei else "")
        self._knoepfe()

    def _geladen(self):
        return _("Loaded: %s, %d places.") % (self.datei.titel, len(self.datei.auswahl()))

    # --- Einlesen
    def _oeffnen(self, _knopf):
        dialog = Gtk.FileChooserDialog(
            title=_("Choose text file"), transient_for=self.fen.window,
            action=Gtk.FileChooserAction.OPEN,
        )  # fmt: skip
        dialog.add_buttons(
            _("Cancel"), Gtk.ResponseType.CANCEL, _("Import", "button"), Gtk.ResponseType.OK
        )
        for name, muster in ((_("Text files"), ("*.txt", "*.csv", "*.tsv")), (_("All files"), ("*",))):
            filter_ = Gtk.FileFilter()
            filter_.set_name(name)
            for m in muster:
                filter_.add_pattern(m)
            dialog.add_filter(filter_)
        pfad = dialog.get_filename() if dialog.run() == Gtk.ResponseType.OK else None
        dialog.destroy()
        if not pfad:
            return
        try:
            with open(pfad, "rb") as datei:
                daten = datei.read()
        except OSError as err:
            self.fen._fehler(_("File cannot be read"), str(err))
            return
        self.lade(textdatei.entschluesseln(daten), os.path.basename(pfad))

    def _ablage(self, _knopf):
        text = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text() or ""
        if not text.strip():
            self.fen._fehler(_("No text"), _("Please first copy the lines with Ctrl+C."))
            return
        self.lade(text, _("copied text"))

    def lade(self, text, titel):
        datei = textdatei.Datei(text, titel)
        if not datei.auswahl():
            self.fen._fehler(
                _("No places found"),
                "\n".join(datei.probleme[:8])
                or _("“How the file should look” explains the columns."),
            )
            return
        if not self.fen._verlassen():
            return
        self.datei, self.gewaehlt = datei, {}
        self.leeren()
        orte = datei.auswahl()
        nach_name = textdatei.in_gramps(self.db)
        passend = [
            k for k in orte
            if self.fen.place in textdatei.kandidaten(self.db, datei.orte[k], nach_name)
        ]  # fmt: skip
        if len(passend) == 1:  # der gerade gezeigte Ort steht in der Datei
            self.gewaehlt[passend[0]] = self.fen.place
            self.zeige(passend[0], nach_name)
        elif len(orte) == 1:
            self.zeige(orte[0], nach_name)
        else:
            self._waehlen(None, nach_name)

    # --- Ort der Datei wählen
    def _stand(self, kennung, nach_name):
        orte = textdatei.kandidaten(self.db, self.datei.orte[kennung], nach_name)
        if not orte:
            return _("not yet in Gramps")
        if len(orte) > 1:
            return _("%d places with the same name") % len(orte)
        return kern.bezeichnung(kern.ort(self.db, orte[0]))

    def _waehlen(self, _knopf, nach_name=None):
        nach_name = nach_name or textdatei.in_gramps(self.db)
        orte = self.datei.auswahl()
        nummer = self.fen._auswahl(
            _("Which place from the file do you want to compare?"),
            [(_("Place"), 200), (_("Type"), 110), (_("Belongs to"), 300), (_("In Gramps"), 190)],
            [self.datei.zeile(k) + [self._stand(k, nach_name)] for k in orte],
            _("Compare"),
        )
        if nummer is not None:
            self.zeige(orte[nummer], nach_name)

    def _naechster(self, _knopf):
        orte = self.datei.auswahl()
        stelle = orte.index(self.kennung) + 1 if self.kennung in orte else 0
        if stelle >= len(orte):
            self.status.set_text(_("That was the last place of the file."))
            return
        self.zeige(orte[stelle])

    def _anderer(self, _knopf):
        self.zeige(self.kennung, fragen=True)

    def _frage(self, ort, handles):
        """Handle, "neu" oder None (abgebrochen)"""
        zeilen = []
        for handle in handles:
            place = kern.ort(self.db, handle)
            oben = [kern.ort(self.db, r.ref) for r in place.get_placeref_list()]
            zeilen.append(
                [kern.bezeichnung(place), str(place.get_type()),
                 ", ".join(dict.fromkeys(p.get_name().get_value() for p in oben if p))]
            )  # fmt: skip
        nummer = self.fen._auswahl(
            _("Which place in Gramps is “%s”?") % ort.titel(),
            [(_("Place"), 280), (_("Type"), 140), (_("Belongs to"), 300)],
            zeilen + [[_("None of these, create new"), "", ""]],
        )
        if nummer is None:
            return None
        return handles[nummer] if nummer < len(handles) else "neu"

    def zeige(self, kennung, nach_name=None, fragen=False):
        """Ort der Datei mit Gramps vergleichen; fehlt er dort, das Anlegen anbieten"""
        ort = self.datei.orte[kennung]
        handles = textdatei.kandidaten(
            self.db, ort, nach_name or textdatei.in_gramps(self.db)
        )
        wahl = None if fragen else self.gewaehlt.get(kennung)
        if wahl is None or kern.ort(self.db, wahl) is None:
            wahl = handles[0] if len(handles) == 1 and not fragen else None
            if wahl is None:
                wahl = self._frage(ort, handles) if handles else "neu"
        if wahl is None:
            return
        if ort.gramps_id and not handles:
            self.fen._fehler(
                _("Place not found"),
                _("There is no place with the ID %s in Gramps.") % ort.gramps_id,
            )
            return
        hierarchie = textdatei.TextHierarchie(self.datei, kennung)
        neu = wahl == "neu"
        if neu:
            if not self.fen._verlassen():
                return
            wahl = self._anlegen(ort, hierarchie)
            if not wahl:
                return
            self.fen.auffrischen()
        place = kern.ort(self.db, wahl)
        if kern.siedlung(self.db, place).handle != wahl:
            self.fen._fehler(
                _("Streets and houses cannot be compared"),
                _("“%s” is a street or a house in Gramps.") % kern.bezeichnung(place),
            )
            return
        if wahl != self.fen.place:
            if not neu and not self.fen._verlassen():
                return
            self.fen.wechsle(wahl)
        self.gewaehlt[kennung] = wahl
        self.kennung = kennung
        self.plan.zeige(hierarchie)
        orte = self.datei.auswahl()
        text = self._geladen()
        if kennung in orte:
            text = _("%s: place %d of %d, compared with %s.") % (
                self.datei.titel, orte.index(kennung) + 1, len(orte), kern.bezeichnung(place),
            )  # fmt: skip
        if self.datei.ohne_kopf:
            text += _(
                " The file has no heading. It was read as: place, type, belongs to, from, until, source."
            )
        if not ort.eltern:
            text += _(" The file gives no enclosing place for it.")
        self.status.set_text(text)
        self._knoepfe()

    def _anlegen(self, ort, hierarchie):
        handle, _wikipedia = ortsuche.frage(
            self.fen.dbstate, self.fen.uistate, self.fen.track, self.fen.window, ort.name,
            self.fen.quelle, self.fen.ariadne, hierarchie,
        )  # fmt: skip
        return handle

    # --- Erklärungen
    def _textfenster(self, titel, text, knoepfe=()):
        dialog = Gtk.Dialog(title=titel, transient_for=self.fen.window, modal=True)
        dialog.set_default_size(820, 560)
        for name, antwort in knoepfe:
            dialog.add_button(name, antwort)
        dialog.add_button(_("Close"), Gtk.ResponseType.CLOSE)
        ansicht = Gtk.TextView()
        ansicht.set_editable(False)
        ansicht.set_cursor_visible(False)
        ansicht.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        ansicht.set_left_margin(10)
        ansicht.set_right_margin(10)
        ansicht.get_buffer().set_text(text)
        rahmen = Gtk.ScrolledWindow()
        rahmen.add(ansicht)
        dialog.get_content_area().pack_start(rahmen, True, True, 0)
        dialog.show_all()
        antwort = dialog.run()
        dialog.destroy()
        return antwort

    def _zeige_probleme(self, _knopf):
        self._textfenster(
            _("Notes on the file"),
            _("What cannot be read is left out, everything else is used:")
            + "\n\n" + "\n".join(self.datei.probleme),
        )  # fmt: skip

    def _erklaeren(self, _knopf):
        antwort = self._textfenster(
            _("How the file should look"), ANLEITUNG + textdatei.MUSTER,
            [(_("Save sample file …"), Gtk.ResponseType.OK)],
        )  # fmt: skip
        if antwort != Gtk.ResponseType.OK:
            return
        dialog = Gtk.FileChooserDialog(
            title=_("Save sample file"), transient_for=self.fen.window,
            action=Gtk.FileChooserAction.SAVE,
        )  # fmt: skip
        dialog.add_buttons(
            _("Cancel"), Gtk.ResponseType.CANCEL, _("Save", "button"), Gtk.ResponseType.OK
        )
        dialog.set_do_overwrite_confirmation(True)
        dialog.set_current_name(_("places.txt"))
        pfad = dialog.get_filename() if dialog.run() == Gtk.ResponseType.OK else None
        dialog.destroy()
        if not pfad:
            return
        try:
            with open(pfad, "w", encoding="utf-8-sig") as datei:  # so liest auch Excel Umlaute
                datei.write(textdatei.MUSTER)
        except OSError as err:
            self.fen._fehler(_("File cannot be saved"), str(err))
