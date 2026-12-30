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
"""Fenster „Buch oder Text auswerten“: links die Vorschläge zum Entscheiden, rechts die Buchseite.

Gesucht und geprüft wird in oh_buch.py. Nichts wird von selbst angenommen, und in die Ariadne
Datenbank kommt erst etwas mit dem Knopf „Angenommene eintragen“. An Gramps ändert sich nichts.
"""

import os
import threading

from gi.repository import Gdk, GLib, Gtk, Pango

from gramps.gen.const import GRAMPS_LOCALE as glocale

import oh_buch as buch
import oh_claude as claude
import oh_kern as kern

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

NEU = "neu"
# Links steht, was in die Ariadne Datenbank kommt, rechts die Anzeige
ORTSARTEN = {
    "Dorf": _("village", "kind of place"), "Gemeinde": _("municipality", "kind of place"),
    "Stadt": _("town", "kind of place"), "Markt": _("market town", "kind of place"),
    "Weiler": _("hamlet", "kind of place"), "Ortsteil": _("part of a town", "kind of place"),
    "Wüstung": _("deserted village", "kind of place"), "Gut": _("estate", "kind of place"),
    "Einöde": _("isolated farm", "kind of place"),
}  # fmt: skip
ANGABEN = {
    "Name": _("Name", "book"), "Zugehörigkeit": _("Affiliation", "book"),
    "Ersterwähnung": _("First mention", "book"), "Grundherrschaft": _("Manorial lord", "book"),
    "Pfarrei": _("Parish", "book"), "Kirche": _("Church", "book"), "Schule": _("School", "book"),
    "Einwohner": _("Inhabitants", "book"), "Häuser": _("Houses", "book"), "Brand": _("Fire", "book"),
    "Krieg": _("War", "book"), "Seuche": _("Epidemic", "book"),
    "Naturereignis": _("Natural event", "book"), "Sonstiges": _("Other", "book"),
}  # fmt: skip
FARBEN = {buch.OFFEN: "", buch.JA: _("✔ accepted"), buch.NEIN: _("✘ rejected"), buch.FERTIG: _("● added")}
SPRACHEN = (("de", _("German", "lowercase")), ("cs", _("Czech", "lowercase")), ("la", _("Latin", "lowercase")), ("pl", _("Polish", "lowercase")),
            ("sk", _("Slovak", "lowercase")), ("hu", _("Hungarian", "lowercase")), ("sl", _("Slovenian", "lowercase")), ("fr", _("French", "lowercase")))  # fmt: skip


def cent(dollar):
    """Betrag in US-Cent, unter zehn Cent mit einer Stelle hinter dem Komma"""
    wert = dollar * 100
    return ("%.1f" % wert if wert < 10 else "%.0f" % wert).replace(".", "," if kern.GENAU[0] else ".")


def _text(text="", grau=False):
    label = Gtk.Label(label=text)
    label.set_xalign(0)
    label.set_line_wrap(True)
    if grau:
        label.get_style_context().add_class("dim-label")
    return label


class Buchfenster:
    def __init__(self, fen, ordner):
        self.fen, self.ordner = fen, ordner
        self.arbeit = self.fund = None
        self.abbruch = threading.Event()
        self.zu = self.laeuft = self._still = False
        self._baue()

    # ------------------------------------------------------------ Aufbau
    def _baue(self):
        self.window = Gtk.Window(title=_("Evaluate book or text"))
        self.window.set_transient_for(self.fen.window)
        self.window.set_destroy_with_parent(True)
        self.window.set_default_size(1240, 840)
        self.window.connect("delete-event", self._schliesse)
        self.window.connect("destroy", self._zerstoert)
        self.inhalt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.inhalt.set_border_width(12)
        self.window.add(self.inhalt)

        self.oben = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.datei_knopf = self._knopf(_("1. Choose book …"), self._waehle, _("PDF, Word (docx) or text (txt)"))
        self.text_knopf = self._knopf(
            _("Use copied text"), self._zwischenablage,
            _("Takes the text you copied before with Ctrl+C, for example on a website"),
        )  # fmt: skip
        self.buch_text = _text(_("No book chosen yet."))
        self.oben.pack_start(self._zeile(self.datei_knopf, self.text_knopf, self.buch_text), False, False, 0)
        self.oben.pack_start(self._angaben(), False, False, 0)
        self.inhalt.pack_start(self.oben, False, False, 0)
        self.inhalt.pack_start(self._mitte(), True, True, 0)

        self.status = _text(
            _(
                "Choose the book first. The plugin then finds the pages that say something "
                "about the place. Until then nothing leaves your computer."
            )
        )
        self.stopp = self._knopf(_("Cancel"), lambda _k: self.abbruch.set())
        self.stopp.set_no_show_all(True)
        self.eintragen = self._knopf(
            _("3. Add accepted ones to Ariadne"), self._trage_ein,
            _("Writes only to this computer. Nothing is uploaded."),
        )  # fmt: skip
        unten = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        unten.pack_start(self.status, True, True, 0)
        unten.pack_end(self.eintragen, False, False, 0)
        unten.pack_end(self.stopp, False, False, 0)
        self.inhalt.pack_start(unten, False, False, 0)
        self._knoepfe()

    @staticmethod
    def _knopf(text, tun, hinweis=None):
        knopf = Gtk.Button(label=text)
        knopf.connect("clicked", tun)
        if hinweis:
            knopf.set_tooltip_text(hinweis)
        return knopf

    @staticmethod
    def _zeile(*teile):
        zeile = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for teil in teile:
            zeile.pack_start(teil, False, False, 0)
        return zeile

    def _angaben(self):
        gitter = Gtk.Grid(row_spacing=6, column_spacing=10)
        place = kern.ort(self.fen.dbstate.db, self.fen.place)
        namen = []
        if place is not None:
            namen = list(dict.fromkeys(n.get_value() for n in place.get_all_names() if n.get_value()))
        self.ort = Gtk.Entry(text=kern.suchname(place) if place is not None else "")
        self.auch = Gtk.Entry(
            text=", ".join(n for n in namen if n != self.ort.get_text()),
            placeholder_text=_("separated by commas, for example Kalndorf, Chvalovice"),
        )
        self.auch.set_tooltip_text(_(
            "This way the plugin also finds pages with old or foreign names of the place"
        ))
        self.quelle = Gtk.Entry(placeholder_text=_(
            "for example J. Sample: History of Sampletown (1931)"
        ))
        self.quelle.set_tooltip_text(_(
            "Will be shown publicly with every detail, followed by the page"
        ))
        self.seite_eins = Gtk.SpinButton.new_with_range(0, 200, 1)
        self.seite_eins.set_tooltip_text(
            _(
                "So that the page number of the book appears in the source. 0 means unknown, "
                "then the page of the file counts."
            )
        )
        self.in_ariadne = Gtk.ComboBoxText()
        self.art = Gtk.ComboBoxText.new_with_entry()
        for art in ORTSARTEN.values():
            self.art.append_text(art)
        self.art.set_active(0)
        self.seiten = Gtk.Entry(placeholder_text=_("for example 3-5, 9"))
        self.lesen = self._knopf(
            _("2. Let Claude read"), self._lies_seiten,
            _(
                "Sends only the listed pages to Anthropic (Claude) and costs money from your "
                "credit there"
            ),
        )  # fmt: skip
        self.kosten = _text(grau=True)
        alle = self._knopf(_("All pages"), lambda _k: self._setze_seiten(True))
        passend = self._knopf(_("Only matching ones"), lambda _k: self._setze_seiten(False))
        for feld in (self.ort, self.auch, self.quelle, self.seiten):
            feld.set_hexpand(True)
        reihen = (
            (_("Place in the book:"), self.ort, _("Other names of the place:"), self.auch),
            (_("Book title as source:"), self.quelle, _("Page 1 of the book is this page in the file:"), self.seite_eins),
            (_("Place in Ariadne:"), self.in_ariadne, _("If new, what is it?"), self.art),
            (_("These pages:"), self.seiten, None, self._zeile(passend, alle, self.lesen)),
        )
        for y, (links, eins, rechts, zwei) in enumerate(reihen):
            gitter.attach(_text(links), 0, y, 1, 1)
            gitter.attach(eins, 1, y, 1, 1)
            if rechts:
                gitter.attach(_text(rechts), 2, y, 1, 1)
                gitter.attach(zwei, 3, y, 1, 1)
            else:
                gitter.attach(zwei, 2, y, 2, 1)
        gitter.attach(self.kosten, 1, len(reihen), 3, 1)
        self.ort.connect("activate", self._ort_geaendert)
        self.ort.connect("focus-out-event", self._ort_geaendert)
        self.auch.connect("activate", self._namen_geaendert)
        self.auch.connect("focus-out-event", self._namen_geaendert)
        self.seiten.connect("changed", self._zeige_kosten)
        self.in_ariadne.connect("changed", lambda _b: self._knoepfe())
        self.seite_eins.connect("value-changed", self._versatz_geaendert)
        self.gitter = gitter
        return gitter

    def _mitte(self):
        self.modell = Gtk.ListStore(str, str, str, str, str, int)
        self.liste = Gtk.TreeView(model=self.modell)
        for nummer, (titel, breite) in enumerate(
            ((_("Status", "state"), 105), (_("Page"), 60), (_("What"), 105), (_("Detail", "item of information"), 200), (_("Period"), 110))
        ):
            zelle = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END)
            spalte = Gtk.TreeViewColumn(titel, zelle, text=nummer)
            spalte.set_resizable(True)
            spalte.set_fixed_width(breite)
            spalte.set_expand(nummer == 3)
            self.liste.append_column(spalte)
        self.liste.get_selection().connect("changed", self._gewaehlt)
        rahmen = Gtk.ScrolledWindow()
        rahmen.set_shadow_type(Gtk.ShadowType.IN)
        rahmen.add(self.liste)

        links = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        links.pack_start(rahmen, True, True, 0)
        links.pack_start(self._bearbeiten(), False, False, 0)

        self.seite_titel = _text()
        self.original = self._knopf(
            _("View original page"), self._zeige_original, _("Shows the page of the PDF as an image")
        )
        self.seite = Gtk.TextView(editable=False, cursor_visible=False)
        self.seite.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        for rand in ("left", "right", "top", "bottom"):
            getattr(self.seite, "set_%s_margin" % rand)(12)
        self.stelle_marke = self.seite.get_buffer().create_tag(
            "stelle", background="#ffe58a", foreground="#1c1c1c"
        )
        rahmen = Gtk.ScrolledWindow()
        rahmen.set_shadow_type(Gtk.ShadowType.IN)
        rahmen.add(self.seite)
        kopf = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        kopf.pack_start(self.seite_titel, True, True, 0)
        kopf.pack_end(self.original, False, False, 0)
        rechts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        rechts.pack_start(kopf, False, False, 0)
        rechts.pack_start(rahmen, True, True, 0)

        self.geteilt = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        links.set_margin_end(8)
        rechts.set_margin_start(8)
        self.geteilt.pack1(links, True, False)
        self.geteilt.pack2(rechts, True, False)
        self.geteilt.set_position(660)
        return self.geteilt

    def _bearbeiten(self):
        self.felder = Gtk.Grid(row_spacing=6, column_spacing=8)
        self.was = Gtk.ComboBoxText()
        for art in buch.ARTEN:
            self.was.append(art, ANGABEN.get(art, art))
        self.wert, self.zusatz = Gtk.Entry(), Gtk.Entry(placeholder_text=_("for example: around 1345"))
        self.wert.set_hexpand(True)
        self.von, self.bis = Gtk.Entry(width_chars=11), Gtk.Entry(width_chars=11)
        self.sprache = Gtk.ComboBoxText()
        self._sprachen = []
        for kennung, name in SPRACHEN:
            self._sprache_dazu(kennung, name)
        self.ziel = Gtk.ComboBoxText()
        self.ziel_text = _text(_("Which territory?"))
        self.sprache_text = _text(_("Language of the name"))
        self.achtung = _text()
        self.ja = self._knopf(_("Accept"), lambda _k: self._entscheide(buch.JA))
        self.ja.get_style_context().add_class("suggested-action")
        self.nein = self._knopf(_("Reject"), lambda _k: self._entscheide(buch.NEIN))
        self.offen = self._knopf(_("Open again"), lambda _k: self._entscheide(buch.OFFEN))
        zeit = self._zeile(self.von, _text("bis"), self.bis)
        for y, (name, feld) in enumerate((
            (_text(_("What")), self.was), (_text(_("Detail", "item of information")), self.wert), (self.ziel_text, self.ziel),
            (self.sprache_text, self.sprache), (_text(_("From")), zeit), (_text(_("Remark")), self.zusatz),
        )):  # fmt: skip
            self.felder.attach(name, 0, y, 1, 1)
            self.felder.attach(feld, 1, y, 1, 1)
        self.felder.attach(self.achtung, 0, 6, 2, 1)
        self.felder.attach(self._zeile(self.ja, self.nein, self.offen), 0, 7, 2, 1)
        self.was.connect("changed", self._was_geaendert)
        self.wert.connect("activate", self._was_geaendert)
        self.wert.connect("focus-out-event", self._was_geaendert)
        return self.felder

    def _sprache_dazu(self, kennung, name):
        self.sprache.append(kennung, name)
        self._sprachen.append(kennung)

    def zeige(self):
        self.window.show_all()
        self._knoepfe()

    # ------------------------------------------------------------ Hintergrundarbeit
    def _im_hintergrund(self, arbeit, fertig):
        """arbeit(melden) läuft neben dem Fenster her, danach fertig(Ergebnis)"""
        self.abbruch.clear()
        self.laeuft = True
        self._knoepfe()

        def melden(text):
            GLib.idle_add(lambda: self.zu or self.status.set_text(text) or False)

        def ende(ergebnis):
            if self.zu:
                return False
            self.laeuft = False
            if isinstance(ergebnis, claude.Abgebrochen):
                self.status.set_text(_("Canceled. What had already been read is remembered."))
            elif isinstance(ergebnis, (buch.BuchFehler, claude.ClaudeFehler)):
                self.status.set_text("")
                self.fen._fehler(_("That did not work"), str(ergebnis))
            elif isinstance(ergebnis, Exception):
                self.status.set_text("")
                self.fen._fehler(_("Unexpected error"), "%s: %s" % (type(ergebnis).__name__, ergebnis))
            else:
                fertig(ergebnis)
            self._knoepfe()
            return False

        def lauf():
            try:
                ergebnis = arbeit(melden)
            except Exception as err:
                ergebnis = err
            GLib.idle_add(ende, ergebnis)

        threading.Thread(target=lauf, daemon=True).start()

    def _knoepfe(self):
        da = self.arbeit is not None
        self.oben.set_sensitive(not self.laeuft)
        self.geteilt.set_sensitive(not self.laeuft)
        self.gitter.set_sensitive(da)
        self.stopp.set_visible(self.laeuft)
        self.art.set_sensitive(self.in_ariadne.get_active_id() == NEU)
        zahl = sum(f.stand == buch.JA for f in self.arbeit.funde) if da else 0
        self.eintragen.set_sensitive(bool(zahl) and not self.laeuft)
        self.eintragen.set_label(_("3. Add accepted ones to Ariadne") + (" (%d)" % zahl if zahl else ""))
        # der nächste Schritt ist farbig
        gelesen = da and bool(self.arbeit.funde)
        for knopf, dran in (
            (self.datei_knopf, not da), (self.lesen, da and not gelesen), (self.eintragen, bool(zahl)),
        ):  # fmt: skip
            stil = knopf.get_style_context()
            (stil.add_class if dran else stil.remove_class)("suggested-action")
        fertig = self.fund is not None and self.fund.stand == buch.FERTIG
        self.felder.set_sensitive(self.fund is not None and not fertig)
        self.offen.set_sensitive(self.fund is not None and self.fund.stand in (buch.JA, buch.NEIN))
        self.original.set_sensitive(self.fund is not None and da and self.arbeit.buch.ist_pdf and os.name == "nt")

    # ------------------------------------------------------------ Buch
    def _waehle(self, _knopf):
        dialog = Gtk.FileChooserDialog(
            title=_("Choose book"), transient_for=self.window, action=Gtk.FileChooserAction.OPEN
        )
        dialog.add_buttons(_("Cancel"), Gtk.ResponseType.CANCEL, _("Open"), Gtk.ResponseType.OK)
        for name, muster in ((_("Books and texts"), ("*.pdf", "*.PDF", "*.docx", "*.txt")), (_("All files"), ("*",))):
            auswahl = Gtk.FileFilter()
            auswahl.set_name(name)
            for m in muster:
                auswahl.add_pattern(m)
            dialog.add_filter(auswahl)
        pfad = dialog.get_filename() if dialog.run() == Gtk.ResponseType.OK else None
        dialog.destroy()
        if pfad:
            self.oeffne(pfad)

    def oeffne(self, pfad):
        self.status.set_text(_("Opening the book …"))
        self._im_hintergrund(lambda melden: buch.lies(pfad, melden, self.abbruch.is_set), self._geoeffnet)

    def _zwischenablage(self, _knopf):
        text = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text() or ""
        if len(text.strip()) < 40:
            self.status.set_text(
                _(
                    "No longer text has been copied. First select it where it is, press "
                    "Ctrl+C and then click here again."
                )
            )
            return
        self._geoeffnet(buch.Buch("", buch.teile_text(text)))

    def _geoeffnet(self, neues):
        self._uebernimm_kopf()
        self.arbeit = buch.Arbeit(neues, self.ort.get_text().strip())
        self._zeige_arbeit()

    def _zeige_arbeit(self):
        arbeit, neues = self.arbeit, self.arbeit.buch
        self._still = True
        self.quelle.set_text(arbeit.quelle)
        if arbeit.namen:
            self.auch.set_text(arbeit.namen)
        self.seite_eins.set_value(0 if arbeit.versatz is None else arbeit.versatz + 1)
        self.seite_eins.set_sensitive(neues.ist_pdf)
        self._still = False
        wort = _("pages") if neues.ist_pdf else _("sections")
        text = "%s: %d %s" % (os.path.basename(neues.pfad) or _("Copied text"), len(neues.seiten), wort)
        if neues.erkannt:
            text += _(", %d of them scanned and read by Windows") % len(neues.erkannt)
        if neues.leer:
            text += _(", %d without text") % neues.leer
        self.buch_text.set_text(text)
        self._fuelle_ariadne()
        self._fuelle_liste()
        self._setze_seiten(False)

    def _ort_geaendert(self, *_args):
        """Ein anderer Ort hat seinen eigenen Stand."""
        name = self.ort.get_text().strip()
        if self.arbeit is not None and not self._still and kern.norm(name) != kern.norm(self.arbeit.ort):
            self._uebernimm_kopf()
            self.arbeit = buch.Arbeit(self.arbeit.buch, name)
            self._zeige_arbeit()
        return False

    def _namen_geaendert(self, *_args):
        if self.arbeit is not None and self.auch.get_text().strip() != self.arbeit.namen:
            self.arbeit.namen = self.auch.get_text().strip()
            self._setze_seiten(False)
        return False

    def _versatz_geaendert(self, _feld):
        if self.arbeit is None or self._still:
            return
        wert = self.seite_eins.get_value_as_int()
        self.arbeit.versatz = wert - 1 if wert else None
        self._fuelle_liste()

    def _namen(self):
        return [n.strip() for n in [self.ort.get_text(), *self.auch.get_text().split(",")] if n.strip()]

    def _setze_seiten(self, alle):
        if self.arbeit is None:
            return
        neues = self.arbeit.buch
        nummern = range(1, len(neues.seiten) + 1) if alle else buch.passende(neues, self._namen())
        offen = [n for n in nummern if n not in self.arbeit.gelesen and neues.seiten[n - 1]]
        self.seiten.set_text(buch.als_bereich(offen))
        self._zeige_kosten()
        if self.arbeit.funde:
            frei = sum(f.stand == buch.OFFEN for f in self.arbeit.funde)
            self.status.set_text(
                _(
                    "You have already worked here: %d details, %d of them still open. Pages "
                    "already read do not cost again."
                ) % (len(self.arbeit.funde), frei)
            )
        elif offen:
            self.status.set_text(
                _(
                    "%d of %d pages seem to say something about the place. You can change "
                    "the pages. They only go to the internet when you click “Let Claude read”."
                )
                % (len(offen), len(neues.seiten))
            )
        else:
            self.status.set_text(
                _(
                    "No further page mentions the place together with a year or matching "
                    "words. Enter other names of the place above or use “All pages”."
                )
            )

    def _nummern(self):
        neues = self.arbeit.buch
        nummern = buch.aus_bereich(self.seiten.get_text(), len(neues.seiten))
        return [n for n in nummern if neues.seiten[n - 1]]

    def _zeige_kosten(self, *_args):
        if self.arbeit is None:
            return
        try:
            nummern = self._nummern()
        except buch.BuchFehler as err:
            self.kosten.set_text(str(err))
            self.lesen.set_sensitive(False)
            return
        self.lesen.set_sensitive(bool(nummern))
        if not nummern:
            self.kosten.set_text("")
            return
        modell = self.fen.werte["claude_modell"]
        wenig, viel = buch.schaetze(self.arbeit.buch, nummern, modell)
        text = _("%d pages to Claude, estimated %s to %s US cents (%s).") % (
            len(nummern), cent(wenig), cent(viel), claude.MODELLE[modell][0].split(" (")[0],
        )  # fmt: skip
        nochmal = [n for n in nummern if n in self.arbeit.gelesen]
        if nochmal:
            text += _(" Already read: page %s.") % buch.als_bereich(nochmal)
        self.kosten.set_text(text)

    # ------------------------------------------------------------ Claude
    def _lies_seiten(self, _knopf):
        self._uebernimm_kopf()
        try:
            nummern = self._nummern()
        except buch.BuchFehler as err:
            self.status.set_text(str(err))
            return
        namen = self._namen()
        if not self.ort.get_text().strip():
            self.status.set_text(_("Please first enter what the place is called in the book."))
            return
        schluessel = claude.schluessel_laden()
        if not schluessel:
            self.fen._einstellungen(None, 1)
            schluessel = claude.schluessel_laden()
            if not schluessel:
                self.status.set_text(_(
                    "The API key is still missing for this (Settings, “Claude” tab)."
                ))
                return
        arbeit, modell = self.arbeit, self.fen.werte["claude_modell"]
        vorher, kosten_vorher = len(arbeit.funde), arbeit.kosten

        def lesen(melden):
            schlecht, teile = 0, buch.stuecke(arbeit.buch, nummern)
            for zahl, teil in enumerate(teile, 1):
                melden(
                    _(
                        "Claude is reading page %s (part %d of %d). This takes one to two "
                        "minutes per part."
                    )
                    % (buch.als_bereich(teil), zahl, len(teile))
                )
                antwort, kosten = claude.frage(
                    buch.frage(arbeit.buch, teil, namen[0], namen[1:]), schluessel, modell, self.abbruch.is_set
                )
                funde, falsch = buch.lies_antwort(antwort, arbeit.buch, teil)
                if not funde and "KEINE ANGABEN" not in antwort.upper():
                    arbeit.kosten += kosten
                    raise buch.BuchFehler(_("Claude's answer did not have the expected structure."))
                schlecht += falsch
                arbeit.dazu(funde, teil, kosten)  # gleich merken, falls ein späterer Teil scheitert
            return schlecht

        def fertig(schlecht):
            self._setze_seiten(False)
            text = _("%d details found, it cost about %s US cents.") % (
                len(arbeit.funde) - vorher, cent(arbeit.kosten - kosten_vorher),
            )  # fmt: skip
            if schlecht:
                text += _(" %d unusable lines were left out.") % schlecht
            self.status.set_text(text + _(" Now decide line by line."))

        def danach(ergebnis):
            self._fuelle_liste()
            fertig(ergebnis)

        self._im_hintergrund(lesen, danach)

    # ------------------------------------------------------------ Vorschläge
    def _fuelle_liste(self, waehle=None):
        """Liste neu zeigen; danach ist 'waehle' gewählt, sonst die alte Zeile oder die erste offene"""
        self._still = True
        self.modell.clear()
        for nummer, f in enumerate(self.arbeit.funde):
            stand = FARBEN[f.stand] or (_("⚠ please check") if f.achtung else _("open"))
            self.modell.append([stand, self.arbeit.seite(f.seite), ANGABEN.get(f.was, f.was), f.wert, f.zeit, nummer])
        self._still = False
        funde = self.arbeit.funde
        ziel = waehle if waehle is not None else self.fund
        if ziel not in funde:
            ziel = next((f for f in funde if f.stand == buch.OFFEN), funde[0] if funde else None)
        if ziel is None:
            self._zeige_fund(None)
            return
        pfad = Gtk.TreePath.new_from_string(str(funde.index(ziel)))
        self.liste.get_selection().select_path(pfad)
        self.liste.scroll_to_cell(pfad, None, False, 0, 0)

    def _gewaehlt(self, auswahl):
        if self._still:
            return
        _modell, stelle = auswahl.get_selected()
        self._zeige_fund(None if stelle is None else self.arbeit.funde[self.modell[stelle][5]])

    def _zeige_fund(self, fund):
        self.fund = fund
        self._still = True
        puffer = self.seite.get_buffer()
        if fund is None:
            puffer.set_text("")
            for feld in (self.wert, self.von, self.bis, self.zusatz):
                feld.set_text("")
            for text in (self.seite_titel, self.achtung):
                text.set_text("")
        else:
            self.was.set_active_id(fund.was)
            self.wert.set_text(fund.wert)
            self.von.set_text(_deutsch(fund.von))
            self.bis.set_text(_deutsch(fund.bis))
            self.zusatz.set_text(fund.zusatz)
            if fund.sprache and fund.sprache not in self._sprachen:
                self._sprache_dazu(fund.sprache, fund.sprache)
            self.sprache.set_active_id(fund.sprache or "de")
            self.achtung.set_text("⚠ " + fund.achtung if fund.achtung else "")
            self.seite_titel.set_text("%s, %s" % (self.quelle.get_text(), self.arbeit.seite(fund.seite)))
            text = self.arbeit.buch.seiten[fund.seite - 1]
            puffer.set_text(text)
            treffer = buch.finde(fund.stelle, text)
            if treffer:
                von, bis = (puffer.get_iter_at_offset(n) for n in treffer)
                puffer.apply_tag(self.stelle_marke, von, bis)
                marke = puffer.create_mark(None, von, True)
                GLib.idle_add(lambda: self.zu or self.seite.scroll_to_mark(marke, 0, True, 0, 0.3) and False)
        self._still = False
        self._was_geaendert()
        self._knoepfe()

    def _was_geaendert(self, *_args):
        """Je nach Art die passenden Felder zeigen; bei Zugehörigkeit Gebiete aus Ariadne anbieten"""
        if self._still:
            return False
        was = self.was.get_active_id() if self.fund is not None else None
        for feld, dazu in ((self.sprache, buch.NAME), (self.sprache_text, buch.NAME),
                           (self.ziel, buch.GEHOERT), (self.ziel_text, buch.GEHOERT)):  # fmt: skip
            feld.set_no_show_all(True)
            feld.set_visible(was == dazu)
        if was == buch.GEHOERT:
            self._fuelle_ziele()
        return False

    def _fuelle_ziele(self):
        wert = self.wert.get_text().strip()
        if getattr(self, "_ziel_fuer", None) == (self.fund, wert):
            return
        self._ziel_fuer = self.fund, wert
        quelle = self.fen.ariadne
        kennungen, genau = buch.ziele(quelle, wert)
        alt = self.fund.ziel if self.fund.wert == wert else ""
        if alt and alt in quelle.orte and alt not in kennungen:
            kennungen.insert(0, alt)
        self.ziel.remove_all()
        self.ziel.append("", _("Keep as text only (no territory from Ariadne)"))
        for kennung in kennungen:
            self.ziel.append(kennung, " · ".join(t for t in quelle.zeile(kennung) if t))
        entschieden = self.fund.stand != buch.OFFEN and self.fund.wert == wert
        self.ziel.set_active_id(alt if entschieden or alt else genau)

    def _entscheide(self, stand):
        fund = self.fund
        if fund is None:
            return
        if stand == buch.JA:
            neu = buch.Fund(**fund.als_dict())
            neu.was = self.was.get_active_id()
            neu.wert = " ".join(self.wert.get_text().split())
            neu.von, neu.bis = self.von.get_text().strip(), self.bis.get_text().strip()
            neu.zusatz = " ".join(self.zusatz.get_text().split())
            neu.sprache = self.sprache.get_active_id() or "de"
            if neu.was == buch.GEHOERT:
                self._fuelle_ziele()
            neu.ziel = (self.ziel.get_active_id() or "") if neu.was == buch.GEHOERT else ""
            meldung = buch.pruefe_eingabe(neu, self.arbeit.buch)
            if meldung:
                self.achtung.set_text("⚠ " + meldung)
                return
            for feld in buch.Fund.FELDER:
                setattr(fund, feld, getattr(neu, feld))
        fund.stand = stand
        self.arbeit.sichere()
        funde = self.arbeit.funde
        stelle = funde.index(fund)
        reihe = funde[stelle + 1 :] + funde[:stelle]
        weiter = next((f for f in reihe if f.stand == buch.OFFEN), fund)
        self._fuelle_liste(fund if stand == buch.OFFEN else weiter)
        frei = sum(f.stand == buch.OFFEN for f in funde)
        self.status.set_text(
            _("%d still open.") % frei if frei
            else _("Everything is decided. Now “Add accepted ones to Ariadne”.")
        )  # fmt: skip

    def _zeige_original(self, _knopf):
        pfad, nummer = self.arbeit.buch.pfad, self.fund.seite
        self.status.set_text(_("Fetching the page …"))

        def fertig(datei):
            bild = Gtk.Image.new_from_file(datei)
            os.remove(datei)
            if bild.get_pixbuf() is None:
                self.status.set_text(_("The page cannot be shown."))
                return
            self.status.set_text("")
            fenster = Gtk.Window(title=_("Page %d of the file") % nummer, transient_for=self.window)
            fenster.set_destroy_with_parent(True)
            fenster.set_default_size(min(1000, bild.get_pixbuf().get_width() + 30), 860)
            rahmen = Gtk.ScrolledWindow()
            rahmen.add(bild)
            fenster.add(rahmen)
            fenster.show_all()
            self.originalfenster = fenster

        self._im_hintergrund(lambda _melden: buch.seitenbild(pfad, nummer), fertig)

    # ------------------------------------------------------------ Ariadne
    def _fuelle_ariadne(self):
        """Gleichnamige Orte anbieten. Gibt es welche, muss der Benutzer selbst wählen."""
        quelle, arbeit = self.fen.ariadne, self.arbeit
        kennungen = []
        for name in self._namen():
            kennungen += [k for k in quelle.nach_name.get(kern.norm(name), {}) if k not in kennungen]
        if arbeit.kennung in quelle.orte and arbeit.kennung not in kennungen:
            kennungen.insert(0, arbeit.kennung)
        self.in_ariadne.remove_all()
        for kennung in kennungen:
            self.in_ariadne.append(kennung, " · ".join(t for t in quelle.zeile(kennung) if t))
        self.in_ariadne.append(NEU, _("Create new"))
        if arbeit.kennung in quelle.orte:
            self.in_ariadne.set_active_id(arbeit.kennung)
        elif not kennungen:
            self.in_ariadne.set_active_id(NEU)

    def _uebernimm_kopf(self):
        """Titel und Namen aus den Feldern merken"""
        if self.arbeit is None:
            return
        self.arbeit.quelle = " ".join(self.quelle.get_text().split())
        self.arbeit.namen = self.auch.get_text().strip()
        if self.arbeit.funde or self.arbeit.gelesen:
            self.arbeit.sichere()

    def _trage_ein(self, _knopf):
        self._uebernimm_kopf()
        arbeit, wahl = self.arbeit, self.in_ariadne.get_active_id()
        funde = [f for f in arbeit.funde if f.stand == buch.JA]
        if not arbeit.quelle:
            self.status.set_text(_(
                "Please enter the book title above. It will be shown as the source of every "
                "detail."
            ))
            return
        if not wahl:
            self.status.set_text(
                _(
                    "Ariadne already knows places with this name. Please choose above under "
                    "“Place in Ariadne” whether it is one of them or a new one."
                )
            )
            return
        auftrag = {"angaben": [arbeit.angabe(f) for f in funde]}
        if wahl == NEU:
            art = self.art.get_child().get_text().strip()
            art = next((a for a, text in ORTSARTEN.items() if text == art), art)
            if not art:
                self.status.set_text(_(
                    "Please state above what the place is, for example a village."
                ))
                return
            auftrag["neu"] = {
                "name": self.ort.get_text().strip(), "art": art, "sprache": "de",
                "quelle": arbeit.quelle, "trotzdem": self.in_ariadne.get_model().iter_n_children(None) > 1,
            }  # fmt: skip
        else:
            auftrag["id"] = wahl
        self.status.set_text(_("Adding …"))

        def fertig(antwort):
            arbeit.kennung = antwort["id"]
            for f in funde:
                f.stand = buch.FERTIG
            arbeit.sichere()
            self.fen.ariadne.bereite_vor()
            self._fuelle_ariadne()
            self._fuelle_liste()
            text = _("Added to “%s” in Ariadne: %d new") % (antwort["name"], antwort["neu"])
            for feld, wort in (("bestaetigt", _("%d existing ones confirmed")), ("schon_da", _("%d were already there")),
                               ("abgelehnt", _(
                                   "%d left out because you marked them as wrong in Ariadne"
                               ))):  # fmt: skip
                if antwort.get(feld):
                    text += ", " + wort % antwort[feld]
            text += _(". Nothing has been uploaded yet.")
            for warnung in antwort.get("warnungen") or ():
                text += _(" Please check: ") + warnung
            self.status.set_text(text)

        self._im_hintergrund(lambda _melden: buch.trage_ein(self.ordner, auftrag), fertig)

    # ------------------------------------------------------------ Schließen
    def _schliesse(self, *_args):
        try:
            self._uebernimm_kopf()
        except OSError:
            pass  # das Schließen darf daran nicht scheitern
        return False

    def _zerstoert(self, *_args):
        self.zu = True
        self.abbruch.set()


def _deutsch(wert):
    """1918-10-28 wird 28.10.1918"""
    return ".".join(str(int(t)) for t in reversed(wert.split("-"))) if wert else ""


def oeffne(fen, ordner):
    fenster = Buchfenster(fen, ordner)
    fenster.zeige()
    return fenster
