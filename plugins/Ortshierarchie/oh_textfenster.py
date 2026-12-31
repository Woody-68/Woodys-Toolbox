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
from oh_diagramm import Diagramm, Knoten, Zeile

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

GRENZE = 150  # so viele Orte bleiben im Diagramm noch übersichtlich
LEGENDE = (
    ("vorhanden", _("already in Gramps")),
    ("neu", _("not yet in Gramps")),
    ("aendern", _("different period in Gramps")),
    ("pruefen", _("several with the same name")),
)


class Textreiter:
    def __init__(self, fenster, plan):
        self.fen, self.plan = fenster, plan
        self.datei = self.kennung = None
        self.gewaehlt = {}  # Kennung in der Datei -> Handle, vom Benutzer bestätigt
        self.seite = fenster._seite()
        self.alle = fenster._knopf(
            _("Show all places"), lambda _k: self.uebersicht(),
            _("Shows all places of the file and what they belong to"),
        )  # fmt: skip
        self.waehlen = fenster._knopf(
            _("Place from the file …"), self._waehlen, _("Lists all places of the file")
        )
        self.voriger = fenster._knopf(
            _("Previous place"), lambda _k: self._gehe(-1), _("Shows the previous place of the file")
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
            fenster._zeile(
                self.alle, self.voriger, self.weiter, self.waehlen, self.anderer, self.maengel
            ),
            False, False, 0,
        )  # fmt: skip
        self.status = fenster._text()
        self.seite.pack_start(self.status, False, False, 0)
        self.stapel = Gtk.Stack()
        self.stapel.add_named(plan.widget, "plan")
        self.stapel.add_named(self._baue_netz(), "netz")
        self.seite.pack_start(self.stapel, True, True, 0)
        self.einzeln = False  # das Netz zeigt nur einen Ort, der in Gramps fehlt
        self._wechselt = self._veraltet = False
        self.seite.connect("map", self._sichtbar)
        self._knoepfe()

    def _baue_netz(self):
        """Orte der Datei mit ihrer Zusammengehörigkeit; hier wird nichts eingetragen"""
        fen = self.fen
        box = fen._seite()
        box.set_border_width(0)
        self.kopf = fen._text()
        box.pack_start(self.kopf, False, False, 0)
        self.teil = Gtk.ComboBoxText()
        self.teil.connect("changed", self._teil_gewaehlt)
        self.teile = []  # Kennung je Eintrag, None: die ganze Datei
        self.gezeigt = None
        self.teil_zeile = fen._zeile(fen._text(_("Show:")), self.teil)
        self.teil_zeile.show_all()
        self.teil_zeile.set_no_show_all(True)
        self.legende = fen._text()
        box.pack_start(fen._zeile(self.teil_zeile, self.legende), False, False, 0)
        self.netz = Diagramm(
            bei_ort=lambda k, _rechteck: self._kasten(k), bei_doppel=self._kasten
        )
        box.pack_start(self.netz.widget, True, True, 0)
        self.anlegen = fen._betont(
            fen._knopf(
                _("Create this place …"), self._neu_anlegen,
                _("Shows the place with its enclosing places again before anything is entered"),
            )
        )  # fmt: skip
        self.klaeren = fen._knopf(
            _("Which place is it …"), self._anderer, _("Shows the places with this name in Gramps")
        )
        for knopf in (self.anlegen, self.klaeren):
            knopf.set_no_show_all(True)
        zeile = fen._zeile(self.anlegen, self.klaeren)
        for text, hinweis, faktor in (
            (_("Show all", "button"), _("Fit diagrams to the window"), None),
            ("+", _("Larger (also Ctrl and mouse wheel)"), 1.2),
            ("−", _("Smaller (also Ctrl and mouse wheel)"), 1 / 1.2),
        ):
            zeile.pack_end(
                fen._knopf(
                    text,
                    lambda _k, f=faktor: self.netz.vergroessern(f) if f else self.netz.alles_zeigen(),
                    hinweis,
                ),
                False, False, 0,
            )  # fmt: skip
        box.pack_start(zeile, False, False, 0)
        return box

    @property
    def db(self):
        return self.fen.dbstate.db

    def _knoepfe(self):
        orte = self.datei.auswahl() if self.datei else []
        for knopf in (self.alle, self.waehlen):
            knopf.set_sensitive(bool(orte))
        for knopf in (self.voriger, self.weiter):
            knopf.set_sensitive(len(orte) > 1)
        self.anderer.set_sensitive(self.kennung is not None)
        anzahl = len(self.datei.probleme) if self.datei else 0
        self.maengel.set_sensitive(anzahl > 0)
        self.maengel.set_label(_("Notes on the file (%d) …") % anzahl)

    def leeren(self):
        """Das Fenster zeigt einen anderen Ort; die Datei bleibt geladen."""
        self.plan.leeren()
        if self._wechselt:  # `zeige` füllt gleich selbst
            return
        self.kennung = None
        self.status.set_text(self._geladen() if self.datei else "")
        self._knoepfe()
        if self.datei:
            self._neu_zeichnen()
        else:
            self.stapel.set_visible_child_name("plan")

    def auffrischen(self):
        """In Gramps hat sich etwas geändert"""
        if self.datei is None or self._wechselt:
            return
        if self.plan.hierarchie is None or self.stapel.get_visible_child_name() == "netz":
            self._neu_zeichnen()

    def _neu_zeichnen(self):
        """Nur wenn der Reiter zu sehen ist: Der Abgleich liest alle Orte in Gramps."""
        self._veraltet = not self.seite.get_mapped()
        if self._veraltet:
            return
        if self.einzeln and self.kennung in self.datei.orte:
            self.zeige(self.kennung)
        else:
            self.uebersicht()

    def _sichtbar(self, _seite):
        if self._veraltet and self.datei:
            self._neu_zeichnen()

    # --- Zusammengehörigkeit
    def _teil_gewaehlt(self, _liste):
        nummer = self.teil.get_active()
        if self.teile and nummer >= 0:  # beim Füllen der Liste ist 'teile' noch leer
            self.gezeigt = self.teile[nummer]
            self._zeichne_teil()

    def _fuelle_teile(self):
        """Auswahl: die ganze Datei oder ein Oberort mit allem, was dazugehört"""
        datei, self.teile = self.datei, []
        self.teil.remove_all()
        kinder = textdatei.unterorte(datei)
        teile = [None] + [k for k in datei.orte if k in kinder]
        for kennung in teile:
            self.teil.append_text(
                _("the whole file (%d places)") % len(datei.orte) if kennung is None
                else _("%s and what belongs to it") % datei.orte[kennung].titel()
            )  # fmt: skip
        start = 0
        if len(datei.orte) > GRENZE:  # der größte Teil, der noch ganz hineinpasst
            umfang = [textdatei.ausschnitt(datei, k, GRENZE)[1] for k in teile]
            passend = [(u, -i) for i, u in enumerate(umfang) if u <= GRENZE]
            start = -max(passend)[1] if passend else 0
        self.teil.set_active(start)
        self.teile, self.gezeigt = teile, teile[start]

    def uebersicht(self, nach_name=None):
        """Alle Orte der Datei als Flussdiagramm, verglichen mit Gramps"""
        self.einzeln, self.kennung, self._veraltet = False, None, False
        self.plan.leeren()
        self.zuordnung = textdatei.zuordnung(
            self.db, self.datei, nach_name or textdatei.in_gramps(self.db), self.gewaehlt
        )
        self.teil_zeile.set_visible(True)
        self.anlegen.set_visible(False)
        self.klaeren.set_visible(False)
        if not self.teile:
            self._fuelle_teile()
        self._zeichne_teil()
        self.status.set_text(self._geladen() + self._ohne_kopf())
        self._knoepfe()
        self.stapel.set_visible_child_name("netz")

    def _zeichne_teil(self):
        wurzel = self.gezeigt
        kennungen, alle = textdatei.ausschnitt(self.datei, wurzel, GRENZE)
        text = _(
            "This is how the places of the file belong together. Nothing is entered here. "
            "Click a place to compare it with Gramps."
        )
        if alle > GRENZE:
            text += " " + _("Only %d of %d places fit here, please choose a part below.") % (
                GRENZE, alle,
            )  # fmt: skip
        self.kopf.set_text(text)
        self._zeichne(kennungen, wurzel or kennungen[0])

    def _zeichne(self, kennungen, wurzel):
        datei, db = self.datei, self.db
        knoten, kanten = {}, []
        for kennung in kennungen:
            ort, handles = datei.orte[kennung], self.zuordnung[kennung]
            art = ("neu", "vorhanden")[len(handles)] if len(handles) < 2 else "pruefen"
            knoten[kennung] = Knoten(
                ort.name, [ort.art or _("Type missing"), self._stand(handles, ort.name)], art,
                _("Text file, line %s") % ", ".join(str(z) for z in sorted(set(ort.zeilen))[:8])
                + "\n" + _("Click to compare this place with Gramps"),
            )  # fmt: skip
            linien = {}
            for ziel, von, bis in ort.eltern:
                art = "neu"
                if len(handles) == 1 and len(self.zuordnung[ziel]) == 1:
                    art = textdatei.stand_der_kante(
                        db, handles[0], self.zuordnung[ziel][0], (von, bis),
                        (kennung, ziel) in datei.belegt,
                    )  # fmt: skip
                zeit = kern.kurz_datum(kern.als_datum(von, bis))
                quellen = ort.quellen.get((ziel, von, bis), [])
                linien.setdefault(ziel, []).append(
                    Zeile(zeit, (von, bis), art, hinweis="\n".join(quellen))
                )
            kanten += [(kennung, ziel, zeilen) for ziel, zeilen in linien.items()]
        self.netz.setze(knoten, kanten, wurzel)
        farben = self.netz._farben()[2]
        self.legende.set_markup(
            "   ".join(
                '<span foreground="#%02x%02x%02x">■</span> <small>%s</small>'
                % (*(int(w * 255) for w in farben[art]), text)
                for art, text in LEGENDE
            )
        )

    def _kasten(self, kennung):
        self.zeige(kennung)

    def _ohne_kopf(self):
        if not self.datei.ohne_kopf:
            return ""
        return _(
            " The file has no heading. It was read as: place, type, belongs to, from, until, source."
        )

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
        if not self.fen._verlassen(self.plan):
            return
        self.datei, self.gewaehlt, self.teile = datei, {}, []
        orte = datei.auswahl()
        nach_name = textdatei.in_gramps(self.db)
        passend = [
            k for k in orte
            if self.fen.place in textdatei.kandidaten(self.db, datei.orte[k], nach_name)
        ]  # fmt: skip
        if len(passend) == 1:  # der gerade gezeigte Ort steht in der Datei
            self.gewaehlt[passend[0]] = self.fen.place
        self.uebersicht(nach_name)
        if len(orte) == 1:
            self.zeige(orte[0], nach_name)

    # --- Ort der Datei wählen
    def _stand(self, handles, name=None):
        if not handles:
            return _("not yet in Gramps")
        if len(handles) > 1:
            return _("%d places with the same name") % len(handles)
        place = kern.ort(self.db, handles[0])
        if name and kern.norm(name) == kern.norm(place.get_name().get_value()):
            return _("in Gramps: ") + place.gramps_id
        return kern.bezeichnung(place)

    def _waehlen(self, _knopf, nach_name=None):
        nach_name = nach_name or textdatei.in_gramps(self.db)
        orte = self.datei.auswahl()
        stand = textdatei.zuordnung(self.db, self.datei, nach_name, self.gewaehlt)
        nummer = self.fen._auswahl(
            _("Which place from the file do you want to compare?"),
            [(_("Place"), 200), (_("Type"), 110), (_("Belongs to"), 300), (_("In Gramps"), 190)],
            [self.datei.zeile(k) + [self._stand(stand[k])] for k in orte],
            _("Compare"),
        )
        if nummer is not None:
            self.zeige(orte[nummer], nach_name)

    def _naechster(self, _knopf):
        self._gehe(1)

    def _gehe(self, schritt):
        orte = self.datei.auswahl()
        if self.kennung in orte:
            stelle = orte.index(self.kennung) + schritt
        else:
            stelle = 0 if schritt > 0 else len(orte) - 1
        if not 0 <= stelle < len(orte):
            self.status.set_text(
                _("That was the last place of the file.") if schritt > 0
                else _("That was the first place of the file.")
            )  # fmt: skip
            return
        self.zeige(orte[stelle])

    def _anderer(self, _knopf):
        self.zeige(self.kennung, fragen=True)

    def _frage(self, ort, handles):
        """Handle, NEU oder None (abgebrochen)"""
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
        return handles[nummer] if nummer < len(handles) else textdatei.NEU

    def zeige(self, kennung, nach_name=None, fragen=False):
        """
        Einen Ort der Datei zeigen: im Vergleich mit Gramps oder, wenn er dort fehlt oder
        nicht eindeutig ist, nur mit seinen Oberorten. Angelegt wird erst auf Wunsch.
        """
        ort = self.datei.orte[kennung]
        nach_name = nach_name or textdatei.in_gramps(self.db)
        handles = textdatei.kandidaten(self.db, ort, nach_name)
        wahl = self.gewaehlt.get(kennung)
        if wahl != textdatei.NEU and kern.ort(self.db, wahl) is None:
            wahl = None
        if fragen and handles:
            wahl = self._frage(ort, handles)
            if wahl is None:
                return
        elif wahl is None and len(handles) == 1:
            wahl = handles[0]
        # Die Datei bleibt geladen, darum geht hier nur Angehaktes der anderen Reiter verloren
        if not self.fen._verlassen(self.plan):
            return
        if wahl:
            self.gewaehlt[kennung] = wahl
        if wahl is None and ort.gramps_id:
            text = _("There is no place with the ID %s in Gramps.") % ort.gramps_id
            self._zeige_allein(kennung, nach_name, text)
        elif wahl is None and handles:
            text = _(
                "There are %d places named “%s” in Gramps. Choose which one it is, or simply "
                "go on with “Next place”."
            ) % (len(handles), ort.name)
            self._zeige_allein(kennung, nach_name, text, klaeren=True)
        elif wahl in (None, textdatei.NEU):
            text = _(
                "“%s” is not yet in Gramps. Nothing has been entered. Create the place or "
                "simply go on with “Next place”."
            ) % ort.name
            self._zeige_allein(kennung, nach_name, text, anlegen=True)
        elif kern.siedlung(self.db, kern.ort(self.db, wahl)).handle != wahl:
            text = _(
                "“%s” is a street or a house in Gramps. Streets and houses cannot be compared."
            ) % kern.bezeichnung(kern.ort(self.db, wahl))
            self._zeige_allein(kennung, nach_name, text)
        else:
            self._vergleiche(kennung, wahl)

    def _zeige_allein(self, kennung, nach_name, text, anlegen=False, klaeren=False):
        self.kennung, self.einzeln, self._veraltet = kennung, True, False
        self.plan.leeren()
        self.zuordnung = textdatei.zuordnung(self.db, self.datei, nach_name, self.gewaehlt)
        self.teil_zeile.set_visible(False)
        self.anlegen.set_visible(anlegen)
        self.klaeren.set_visible(klaeren)
        self.kopf.set_text(text)
        self._zeichne(textdatei.mit_oberorten(self.datei, [kennung]), kennung)
        self.stapel.set_visible_child_name("netz")
        self._melde(kennung)

    def _vergleiche(self, kennung, handle):
        if handle != self.fen.place:
            self._wechselt = True
            try:
                self.fen.wechsle(handle)
            finally:
                self._wechselt = False
        self.kennung, self.einzeln, self._veraltet = kennung, False, False
        self.stapel.set_visible_child_name("plan")
        self.plan.zeige(textdatei.TextHierarchie(self.datei, kennung))
        self._melde(kennung, kern.ort(self.db, handle))

    def _melde(self, kennung, place=None):
        """Statuszeile: der wievielte Ort der Datei, womit verglichen"""
        orte, text = self.datei.auswahl(), self._geladen()
        if kennung in orte:
            werte = self.datei.titel, orte.index(kennung) + 1, len(orte)
            if place:
                text = _("%s: place %d of %d, compared with %s.") % (
                    *werte, kern.bezeichnung(place),
                )  # fmt: skip
            else:
                text = _("%s: place %d of %d.") % werte
        text += self._ohne_kopf()
        if not self.datei.orte[kennung].eltern:
            text += _(" The file gives no enclosing place for it.")
        self.status.set_text(text)
        self._knoepfe()

    def _neu_anlegen(self, _knopf):
        kennung = self.kennung
        handle = self._anlegen(
            self.datei.orte[kennung], textdatei.TextHierarchie(self.datei, kennung)
        )
        if not handle:
            return
        self.gewaehlt[kennung] = handle
        self._wechselt = True
        try:
            self.fen.auffrischen()
        finally:
            self._wechselt = False
        self._vergleiche(kennung, handle)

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
