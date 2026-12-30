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
#
# Häuserbuch einlesen: Fenster
#
# Zu öffnen nur im Kirchenbuch Assistenten (Knopf „Häuserbuch …“, Startauswahl, „CSV / Excel öffnen“), kein eigener Menüeintrag.
#
import json
import os
import sys

from gi.repository import Gtk, Pango

from gramps.gen.const import GRAMPS_LOCALE as glocale, USER_DATA
from gramps.gui.dialog import ErrorDialog, OkDialog
from gramps.gui.managedwindow import ManagedWindow
from gramps.gui.plug import tool

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

_HIER = os.path.dirname(os.path.abspath(__file__))
if _HIER not in sys.path:
    sys.path.insert(0, _HIER)
import haeuserbuch_kern as kern

MERKER = os.path.join(USER_DATA, "haeuserbuch_einlesen.json")
NEU, TEXT, OFFEN = _("Create new"), _("Mention only in the text"), _("Please choose …")


class HaeuserbuchTool(tool.Tool, ManagedWindow):
    def __init__(self, dbstate, user, options_class, name, callback=None, datei=""):
        tool.Tool.__init__(self, dbstate, options_class, name)
        ManagedWindow.__init__(self, user.uistate, [], self.__class__)
        self.dbstate, self.buch = dbstate, None
        self.wahl, self.laeuft, self.ablage = [], False, ""
        self.set_window(Gtk.Window(), None, _("Import house book"))
        self.window.set_default_size(1100, 720)
        self.window.add(self._aufbau())
        self._laden()
        if datei:
            self.dateien["buch"].set_text(datei)
        self.show()

    def build_menu_names(self, _obj):
        return (_("Import house book"), _("Import house book"))

    # -- Aufbau --
    def _aufbau(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=12)
        gitter = Gtk.Grid(column_spacing=8, row_spacing=6)
        self.dateien = {}
        for zeile, (k, text, arten) in enumerate((
                ("buch", _("House book (Excel)"), ("Excel",)),
                ("bilder", _("Page images (PDF or folder, optional)"), ("PDF", "Ordner")))):
            gitter.attach(Gtk.Label(label=text, xalign=0), 0, zeile, 1, 1)
            feld = Gtk.Entry(hexpand=True)
            gitter.attach(feld, 1, zeile, 1, 1)
            knoepfe = Gtk.Box(spacing=4, homogeneous=True)
            for art in arten:
                knopf = Gtk.Button(label="%s …" % (_("Folder") if art == "Ordner" else art) if len(arten) > 1 else _("Choose …"))
                knopf.connect("clicked", self._datei, feld, text, art)
                knoepfe.pack_start(knopf, True, True, 0)
            gitter.attach(knoepfe, 2, zeile, 1, 1)
            self.dateien[k] = feld
            feld.connect("changed", self._veraltet)
        gitter.attach(Gtk.Label(label=_("Village in the family tree"), xalign=0), 0, 2, 1, 1)
        self.dorf = Gtk.ComboBoxText()
        gitter.attach(self.dorf, 1, 2, 2, 1)
        box.pack_start(gitter, False, False, 0)
        self.unsicher = Gtk.CheckButton(label=_("Also enter assumed relationships (column “Verwandtschaft: unsicher”)"))
        self.alle = Gtk.CheckButton(label=_("Create all houses of the village, even those not recorded yet"))
        box.pack_start(self.unsicher, False, False, 0)
        box.pack_start(self.alle, False, False, 0)
        reihe = Gtk.Box(spacing=8)
        self.b_pruefen = Gtk.Button(label=_("1. Check"))
        self.b_pruefen.connect("clicked", self.pruefen)
        self.b_neu = Gtk.Button(label=_("Create all open ones as new"), sensitive=False)
        self.b_neu.connect("clicked", self._alle_neu)
        self.b_los = Gtk.Button(label=_("2. Enter into the family tree"), sensitive=False)
        self.b_los.get_style_context().add_class("suggested-action")
        self.b_los.connect("clicked", self.eintragen)
        zu = Gtk.Button(label=_("Close"))
        zu.connect("clicked", self.close)
        for b in (self.b_pruefen, self.b_neu, self.b_los):
            reihe.pack_start(b, False, False, 0)
        reihe.pack_end(zu, False, False, 0)
        self.meldung = Gtk.Label(xalign=0, wrap=True)
        self.meldung.set_text(_("Choose a file and click “1. Check”. This does not change the family tree yet."))
        # Spalten: Kennung, Person, Rolle, Jahr, Wahl, Grund, Farbe, Zeile, Liste der Möglichkeiten
        self.liste = Gtk.ListStore(str, str, str, str, str, str, str, int, Gtk.ListStore)
        self.baum = Gtk.TreeView(model=self.liste)
        for nr, (titel, breite) in enumerate(((_("Identifier"), 90), (_("Person in the book"), 220), (_("Role"), 120), (_("Year"), 50))):
            r = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END)
            s = Gtk.TreeViewColumn(titel, r, text=nr)
            s.set_resizable(True)
            s.set_fixed_width(breite)
            s.set_sort_column_id(nr)
            self.baum.append_column(s)
        r = Gtk.CellRendererCombo(editable=True, has_entry=False, text_column=0, ellipsize=Pango.EllipsizeMode.END)
        r.connect("changed", self._gewaehlt)
        s = Gtk.TreeViewColumn(_("Person in the family tree (click to change)"), r, text=4, model=8, cell_background=6)
        s.set_resizable(True)
        s.set_fixed_width(310)
        self.baum.append_column(s)
        s = Gtk.TreeViewColumn(_("Why"), Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END), text=5)
        self.baum.append_column(s)
        rolle = Gtk.ScrolledWindow(vexpand=True)
        rolle.add(self.baum)
        box.pack_start(rolle, True, True, 0)
        box.pack_start(self.meldung, False, False, 0)
        box.pack_start(reihe, False, False, 0)
        return box

    def _datei(self, _k, feld, titel, art):
        ordner = art == "Ordner"
        d = Gtk.FileChooserDialog(title=titel, transient_for=self.window, action=Gtk.FileChooserAction.SELECT_FOLDER
                                  if ordner else Gtk.FileChooserAction.OPEN)
        d.add_buttons(_("Cancel"), Gtk.ResponseType.CANCEL, _("Select"), Gtk.ResponseType.OK)
        if not ordner:
            f = Gtk.FileFilter()
            endung = {"Excel": "*.xlsx", "PDF": "*.[pP][dD][fF]"}[art]
            f.set_name("%s (%s)" % (art, "*.pdf" if art == "PDF" else endung))
            f.add_pattern(endung)
            d.add_filter(f)
        if feld.get_text():
            d.set_filename(feld.get_text())
        if d.run() == Gtk.ResponseType.OK:
            feld.set_text(d.get_filename())
        d.destroy()

    def _laden(self):
        try:
            with open(MERKER, encoding="utf-8") as f:
                gemerkt = json.load(f)
                self.ablage = gemerkt.pop("ablage", "")
                for k, v in gemerkt.items():
                    if k in self.dateien:
                        self.dateien[k].set_text(v)
        except (OSError, ValueError):
            pass

    def _merken(self):
        try:
            with open(MERKER, "w", encoding="utf-8") as f:
                json.dump({"ablage": self.ablage, **{k: v.get_text() for k, v in self.dateien.items()}}, f, ensure_ascii=False)
        except OSError:
            pass

    def _veraltet(self, *_a):
        self.buch = None
        self.b_los.set_sensitive(False)
        self.b_neu.set_sensitive(False)

    # -- Ablauf --
    def pruefen(self, *_a):
        db = self.dbstate.db
        self._veraltet()
        self.liste.clear()
        if not self.dbstate.is_open():
            ErrorDialog(_("No family tree open"), parent=self.window)
            return
        try:
            buch = kern.Hausbuch(self.dateien["buch"].get_text())
            name = buch.dorf
            kern.vorschlagen(db, buch, kern.Bestand(db))
        except kern.Fehler as err:
            ErrorDialog(_("The house book cannot be read"), str(err), parent=self.window)
            return
        self._merken()
        self.buch = buch
        orte = kern.doerfer(db, name)
        alt = self.dorf.get_active_id()
        self.dorf.remove_all()
        for h, t in orte:
            self.dorf.append(h, t)
        self.dorf.append("neu", _("Create new: %s (village)") % name)
        if alt and self.dorf.set_active_id(alt) and alt != "neu":
            pass
        elif len(orte) < 2:
            self.dorf.set_active(0)
        else:
            self.dorf.set_active(-1)      # mehrere gleichnamige Orte: der Nutzer entscheidet
        self.wahl = sorted(buch.menschen.values(), key=lambda m: (not m.pflicht, m.kennung[:4], m.kennung[5:6] == "P",
                                                                  int(m.kennung[6:])))
        for nr, m in enumerate(self.wahl):
            moegl = Gtk.ListStore(str, str)
            for _p, h, t, g in m.vorschlaege[:12]:
                moegl.append([t, h])
            if not m.fest:
                moegl.append([NEU, "neu"])
                if not m.pflicht:
                    moegl.append([TEXT, "text"])
            self.liste.append([m.kennung, m.anzeige, m.rolle, str(m.jahr or ""), "", "", "", nr, moegl])
        self._zeigen()

    def _zeigen(self):
        for z in self.liste:
            m = self.wahl[z[7]]
            treffer = next((v for v in m.vorschlaege if v[1] == m.wahl), None)
            z[4] = treffer[2] if treffer else {"neu": NEU, "text": TEXT}.get(m.wahl, OFFEN)
            if treffer:
                z[5] = treffer[3]
            elif m.wahl is None:
                z[5] = _("%d similar found, best: %s") % (len(m.vorschlaege), m.vorschlaege[0][3])
            else:
                z[5] = _("%d similar exist") % len(m.vorschlaege) if m.vorschlaege else ""
            z[6] = "#FFF3B0" if m.wahl is None else "#D8F0D8" if treffer else None
        offen = sum(m.wahl is None for m in self.wahl)
        neu = sum(m.wahl == "neu" for m in self.wahl)
        text = sum(m.wahl == "text" for m in self.wahl)
        self.meldung.set_text(_("%d transfers, %d annotations. Persons: %d new, %d found in the family tree, %d "
                                "only in the text%s") % (
            len(self.buch.folge), len(self.buch.vermerke), neu, len(self.wahl) - neu - text - offen, text,
            _(". Please decide for %d yellow rows.") % offen if offen else _(". Everything decided.")))
        self.b_los.set_sensitive(not offen)
        self.b_neu.set_sensitive(bool(offen))

    def _gewaehlt(self, _r, weg, it):
        z = self.liste[weg]
        m, wert = self.wahl[z[7]], z[8][it][1]
        if wert not in ("neu", "text"):
            doppelt = next((x for x in self.wahl if x is not m and x.wahl == wert), None)
            if doppelt:
                ErrorDialog(_("This person is already assigned"), _("The person already belongs to %s (%s).") % (
                    doppelt.anzeige, doppelt.kennung), parent=self.window)
                return
        m.wahl = wert
        self._zeigen()

    def _alle_neu(self, *_a):
        for m in self.wahl:
            if m.wahl is None:
                m.wahl = "neu"
        self._zeigen()

    def close(self, *a):
        if self.laeuft:         # erst die Seitenbilder fertig schreiben
            return True
        return ManagedWindow.close(self, *a)

    def _ablage(self):
        """Basis-Medienpfad von Gramps; ist keiner eingestellt, wird gefragt. None bei Abbruch."""
        basis = kern.medienpfad(self.dbstate.db)
        if basis:
            return basis
        name = kern.bilderordner(self.dbstate.db)
        d = Gtk.FileChooserDialog(title=_("Where should the page images be stored?"), transient_for=self.window,
                                  action=Gtk.FileChooserAction.SELECT_FOLDER)
        d.add_buttons(_("Cancel"), Gtk.ResponseType.CANCEL, _("Store here"), Gtk.ResponseType.OK)
        d.set_extra_widget(Gtk.Label(xalign=0, wrap=True, label=(
            _("No base media path is set in Gramps, or the folder is missing. Please choose a folder. The folder "
              "“%s” will be created in it.\nTo set it permanently: Edit → Preferences, “Base media path”.")
            % name)))
        if os.path.isdir(self.ablage):
            d.set_current_folder(self.ablage)
        wahl = d.get_filename() if d.run() == Gtk.ResponseType.OK else None
        d.destroy()
        if wahl:
            self.ablage = wahl
            self._merken()
        return wahl

    def _pdf_bilder(self, pdf):
        """Seitenbilder aus der PDF holen und dabei den Stand anzeigen. None, wenn es nicht weitergeht."""
        db, inhalt = self.dbstate.db, self.window.get_child()
        if not os.path.isfile(pdf):
            ErrorDialog(_("PDF not found"), pdf + _("\n\nNothing was entered."), parent=self.window)
            return None
        ablage = self._ablage()
        if not ablage:
            self.meldung.set_text(_("Canceled, nothing was entered: a folder for the page images is missing."))
            return None
        ziel = os.path.join(ablage, kern.bilderordner(db))

        def melden(i, von, seite):
            self.meldung.set_text(_("Page images from the PDF: %d of %d (PDF page %d) …") % (i, von, seite))
            while Gtk.events_pending():
                Gtk.main_iteration()

        self.laeuft = True
        inhalt.set_sensitive(False)
        try:
            ordner = kern.pdf_seitenbilder(pdf, ziel, {s for r in self.buch.folge for s in self.buch.seiten(r)}, melden)
        except kern.Fehler as err:
            ErrorDialog(_("Page images from the PDF"), str(err) + _("\n\nNothing was entered."), parent=self.window)
            return None
        finally:
            self.laeuft = False
            inhalt.set_sensitive(True)
            self._zeigen()
        if self.dbstate.db is not db or not self.dbstate.is_open():
            ErrorDialog(_("The family tree was changed in the meantime"), _("Nothing was entered. Please check again."),
                        parent=self.window)
            self._veraltet()
            return None
        return ordner

    def eintragen(self, *_a):
        ort = self.dorf.get_active_id()
        if not ort:
            ErrorDialog(_("Which village?"), _("The family tree contains several places with this name. Please "
                                           "choose one above."),
                        parent=self.window)
            return
        bilder = self.dateien["bilder"].get_text().strip()
        if bilder.lower().endswith(".pdf"):
            bilder = self._pdf_bilder(bilder)
            if bilder is None:
                return
        elif bilder and not os.path.isdir(bilder):
            ErrorDialog(_("Page images not found"), _("Please choose a PDF or a folder:\n") + bilder, parent=self.window)
            return
        e = kern.Einleser(self.dbstate.db, self.buch, None if ort == "neu" else ort, bilder, self.unsicher.get_active(), self.alle.get_active())
        try:
            zahl, hinweise = e.lauf()
        except kern.Fehler as err:
            ErrorDialog(_("Nothing was entered"), str(err), parent=self.window)
            return
        text = "\n".join("%s: %d" % x for x in zahl.items())
        if hinweise:
            text += _("\n\nPlease look at:\n") + "\n".join("– " + h for h in hinweise[:25])
            if len(hinweise) > 25:
                text += _("\n… and %d more") % (len(hinweise) - 25)
        OkDialog(_("The house book has been entered"), text + _("\n\nTo undo: Edit → Undo."), parent=self.window)
        self.pruefen()


class HaeuserbuchOptionen(tool.ToolOptions):
    """Das Fenster merkt sich seine Dateien selbst."""
