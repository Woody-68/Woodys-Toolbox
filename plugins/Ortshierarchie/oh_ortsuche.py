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
"""Fenster „Ort suchen und anlegen“: für Orte, die noch nicht in Gramps stehen.

Wird im Fenster Ortshierarchie und am Ortsfeld eines Ereignisses gebraucht (oh_menue).
Zuerst stehen immer die gleichnamigen Orte aus Gramps da, damit keine Doppelten entstehen.
Die Vorschau rechnet mit einer `Probe`; gespeichert wird erst mit „Ort anlegen“.
"""

import html
import os

from gi.repository import Gtk

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.const import USER_DATA
from gramps.gen.db import DbTxn
from gramps.gen.lib import Place, PlaceName, PlaceType
from gramps.gui.dialog import ErrorDialog
from gramps.gui.utils import process_pending_events

import oh_ansicht as ansicht
import oh_ariadne as ariadne
import oh_einstellungen as einstellungen
import oh_kern as kern
from oh_diagramm import Diagramm
from oh_vorschau import Probe

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

GRAMPS, GOV, ARIADNE = "Gramps", "GOV", "Ariadne"
WEITER, WIKIPEDIA = 1, 2


def in_gramps(db, name):
    """Orte in Gramps mit diesem Namen: [(Handle, Name, Art, gehört zu, Kennung)]"""
    gesucht = kern.norm(name)
    ergebnis = []
    for place in db.iter_places():
        if gesucht and gesucht in kern.ortsnamen(place):
            oben = [kern.ort(db, r.ref) for r in place.get_placeref_list()]
            namen = dict.fromkeys(p.get_name().get_value() for p in oben if p)
            ergebnis.append(
                (place.handle, place.get_name().get_value(), str(place.get_type()),
                 ", ".join(namen), place.gramps_id)
            )  # fmt: skip
    return sorted(ergebnis, key=lambda z: (kern.norm(z[1]) != gesucht, z[1], z[4]))


class Entwurf:
    """Der neue Ort mit den Vorschlägen seiner Quelle, noch nicht gespeichert"""

    def __init__(self, db, hierarchie):
        self.db, self.hier = db, hierarchie
        self.probe = Probe(db)
        leer = kern.Planer(db, hierarchie, {})
        self.place = leer.neuer_ort(hierarchie.wurzel)
        muster = Place(self.place)
        muster.set_gramps_id("neu")
        self.handle = self.probe.add_place(muster, None)
        self.treffer = kern.gleiche_ab(self.probe, hierarchie, self.handle)
        self.treffer[hierarchie.wurzel].grund = _("new place")
        self.aktionen = []
        self.rechne()

    def rechne(self):
        an = {(a.handle, a.art, a.kante): a.an for a in self.aktionen}
        self.planer = kern.Planer(self.probe, self.hier, self.treffer)
        # Hier geht es um den neuen Ort. Angaben zu vorhandenen Orten bleiben außen vor.
        self.aktionen = [
            a for a in self.planer.aktionen() if a.kante and a.handle == self.handle
        ]
        for a in self.aktionen:
            a.an = an.get((a.handle, a.art, a.kante), a.an)

    def vorhanden(self):
        """Ort in Gramps, der dieselbe Kennung hat"""
        for place in self.db.iter_places():
            if self.hier.kennung(place) == self.hier.wurzel:
                return place.handle
        return None

    def bild(self):
        knoten, kanten = ansicht.vorschlaege(
            self.probe, self.hier, self.treffer, self.aktionen, self.planer.frueher
        )
        kasten = knoten[self.hier.wurzel]
        art = [z for z in kasten.zeilen[:1] if not z.startswith(_("in Gramps"))]
        kasten.zeilen[:] = art + [_("will be created")]
        return knoten, kanten

    def lege_an(self, rueckgaengig, art=None):
        """Ort und angehakte Oberorte speichern, als ein Schritt rückgängig machbar"""
        db, place = self.db, Place(self.place)
        place.set_handle(None)
        if art is not None:
            place.set_type(art)
        auswahl = [a for a in self.aktionen if a.an and a.tun]

        def tun():
            with DbTxn(_("Create place: %s") % place.get_name().get_value(), db) as trans:
                handle = db.add_place(place, trans)
            treffer = dict(self.treffer)
            treffer[self.hier.wurzel] = kern.Treffer(handle, kern.SICHER, _("newly created"))
            for a in auswahl:
                a.handle = handle
            if auswahl:
                kern.Planer(db, self.hier, treffer).ausfuehren(auswahl)
            return handle

        return rueckgaengig.ausfuehren(
            db, _("New place “%s”") % place.get_name().get_value(), tun
        )


def lege_leer_an(db, name, rueckgaengig):
    """Nur den Namen anlegen, für die weitere Suche in Wikipedia"""
    place = Place()
    place.set_name(PlaceName(value=name))
    place.set_title(name)

    def tun():
        with DbTxn(_("Create place: %s") % name, db) as trans:
            return db.add_place(place, trans)

    return rueckgaengig.ausfuehren(db, _("New place “%s”") % name, tun)


ARTEN = (
    PlaceType.UNKNOWN, PlaceType.VILLAGE, PlaceType.HAMLET, PlaceType.FARM, PlaceType.CITY,
    PlaceType.MUNICIPALITY, PlaceType.LOCALITY, PlaceType.PARISH, PlaceType.COUNTY,
)  # fmt: skip


class Fenster:
    def __init__(self, dbstate, uistate, track, eltern, name="", quelle=None, bestand=None):
        import ortshierarchie as haupt

        klasse = haupt.Ortshierarchie
        self._knopf, self._zeile, self._text = klasse._knopf, klasse._zeile, klasse._text
        self._seite, self._tabelle = klasse._seite, klasse._tabelle
        self._auswahl = lambda *a, **k: klasse._auswahl(self, *a, **k)
        self._treffer = lambda name: klasse._gov_treffer(self, name, None)
        self.rueckgaengig = haupt.RUECKGAENGIG
        self.dbstate, self.uistate, self.track = dbstate, uistate, track
        werte = einstellungen.laden()
        kern.sprachen.anwenden(werte)
        self.werte, self.verwaltung = werte, werte["verwaltung"]
        self.quelle = quelle or kern.GovQuelle(os.path.join(USER_DATA, "ortshierarchie_gov"))
        self.ariadne = bestand
        if bestand is None:
            self.ariadne = ariadne.AriadneQuelle(einstellungen.ARIADNE)
            self.ariadne.einstellen(werte)
        self.zeilen = []  # [(Quelle, Kennung)]
        self.entwurf = self.ergebnis = None
        self.wikipedia = False

        self.window = Gtk.Dialog(
            title=_("Search and create place"), transient_for=eltern, modal=True
        )
        self.window.set_default_size(980, 600)
        self.feld = Gtk.Entry()
        self.feld.set_width_chars(34)
        self.feld.set_placeholder_text(_("Name of the place"))
        self.feld.set_text(name)
        self.feld.connect("activate", self._suchen)
        self.im_gov = Gtk.CheckButton(label="GOV")
        self.im_gov.set_tooltip_text(_("Asks GOV on the internet. Only the name is transmitted"))
        self.in_ariadne = Gtk.CheckButton(label="Ariadne")
        for haken in (self.im_gov, self.in_ariadne):
            haken.set_active(True)
        self.stapel = Gtk.Stack()
        self.stapel.add_named(self._seite_suche(), "suche")
        self.stapel.add_named(self._seite_vorschau(), "vorschau")
        self.window.get_content_area().pack_start(self.stapel, True, True, 0)
        self.window.show_all()
        self._knoepfe()

    # --- Aufbau
    def _seite_suche(self):
        seite = self._seite()
        such = self._knopf(_("Search", "button"), self._suchen)
        such.get_style_context().add_class("suggested-action")
        seite.pack_start(
            self._zeile(self.feld, such, self._text(_("in Gramps and:")), self.im_gov, self.in_ariadne),
            False, False, 0,
        )  # fmt: skip
        self.status = self._text(
            _("Enter the name. First you will see whether the place already exists in Gramps.")
        )
        self.status.set_max_width_chars(110)
        seite.pack_start(self.status, False, False, 0)
        self.rahmen, self.modell = self._tabelle(
            [(_("Source"), 80), (_("Name"), 200), (_("Type"), 140), (_("Belongs to"), 260), (_("ID", "identifier"), 140)],
            aktiviert=lambda _i: self._nehmen(None),
        )
        self.rahmen.set_shadow_type(Gtk.ShadowType.IN)
        self.markiert = self.rahmen.get_child().get_selection()
        self.markiert.connect("changed", lambda *_a: self._knoepfe())
        seite.pack_start(self.rahmen, True, True, 0)
        self.nehmen = self._knopf(_("Select"), self._nehmen)
        self.darin = self._knopf(
            _("My place lies in it"), lambda _k: self._nehmen(None, True),
            _(
                "Ariadne knows hardly any villages yet. Creates your place with the name in "
                "the field above, inside this territory"
            ),
        )  # fmt: skip
        self.wiki = self._knopf(
            _("Create and search Wikipedia …"), self._wikipedia,
            _(
                "Creates the place with its name only and then searches for it in Wikipedia "
                "and on the websites in the Place Hierarchy window"
            ),
        )  # fmt: skip
        zeile = self._zeile(self.nehmen, self.darin, self.wiki)
        zeile.pack_end(self._knopf(_("Cancel"), self._abbrechen), False, False, 0)
        seite.pack_start(zeile, False, False, 0)
        return seite

    def _seite_vorschau(self):
        seite = self._seite()
        self.kopf = self._text()
        self.kopf.set_max_width_chars(110)
        seite.pack_start(self.kopf, False, False, 0)
        self.art = Gtk.ComboBoxText()
        seite.pack_start(self._zeile(self._text(_("Type of the place:")), self.art), False, False, 0)
        self.bild = Diagramm(bei_ort=self._kasten, bei_zeile=self._umschalten)
        seite.pack_start(self.bild.widget, True, True, 0)
        self.anlegen = self._knopf(_("Create place"), self._anlegen)
        self.anlegen.get_style_context().add_class("suggested-action")
        zeile = self._zeile(
            self.anlegen,
            self._knopf(_("Check all enclosing places"), lambda _k: self._alle(True)),
            self._knopf(_("None"), lambda _k: self._alle(False)),
            self._knopf(_("← Back to the search"), self._zurueck),
        )
        zeile.pack_end(self._knopf(_("Cancel"), self._abbrechen), False, False, 0)
        seite.pack_start(zeile, False, False, 0)
        return seite

    def _nummer(self):
        _modell, stelle = self.markiert.get_selected()
        return None if stelle is None else self.modell.get_path(stelle).get_indices()[0]

    def _knoepfe(self):
        nummer = self._nummer()
        quelle = self.zeilen[nummer][0] if nummer is not None and nummer < len(self.zeilen) else ""
        self.nehmen.set_sensitive(bool(quelle))
        self.nehmen.set_label(
            _("Use this place from Gramps") if quelle == GRAMPS else _("Next: show enclosing places")
        )
        self.darin.set_sensitive(quelle == ARIADNE)
        self.wiki.set_sensitive(bool(self.feld.get_text().strip()))

    # --- Suchen
    def _melde(self, text):
        self.status.set_text(_("Loading %s …") % text)
        process_pending_events()

    def _suchen(self, _widget):
        name = self.feld.get_text().strip()
        if not name:
            return
        db = self.dbstate.db
        self.modell.clear()
        self.zeilen, texte, vorhanden = [], [], in_gramps(db, name)
        for handle, *spalten in vorhanden:
            self._dazu(GRAMPS, handle, spalten)
        if self.in_ariadne.get_active():
            try:
                self._gesperrt(lambda: self.ariadne.bereite_vor(self._melde))
                for kennung in self.ariadne.suche(name)[:40]:
                    titel, art, zeit, oben = self.ariadne.zeile(kennung)
                    self._dazu(ARIADNE, kennung, [titel, " ".join((art, zeit)).strip(), oben, kennung])
            except kern.GovFehler as err:
                texte.append("Ariadne: %s" % err)
        if self.im_gov.get_active():
            self._melde(_("“%s” from GOV") % name)
            try:
                for titel, art, oben, plz, _km, kennung in self._gesperrt(lambda: self._treffer(name)):
                    self._dazu(GOV, kennung, [titel, art, " ".join((plz, oben)).strip(), kennung])
            except kern.GovFehler as err:
                texte.append("GOV: %s" % err)
        if self.zeilen:
            text = _("%d results.") % len(self.zeilen)
            if vorhanden:
                text += (
                    _(
                        " The name already exists %d times in Gramps, see the top of the "
                        "list. If it is the same place, please use that one, otherwise you "
                        "get a duplicate."
                    ) % len(vorhanden)
                )
            self.markiert.select_path("0")
        else:
            text = _("Nothing found for “%s”. Perhaps a different spelling helps.") % name
        self.status.set_text("\n".join([text] + texte))
        self._knoepfe()

    def _dazu(self, quelle, kennung, spalten):
        self.zeilen.append((quelle, kennung))
        self.modell.append([quelle] + spalten)

    def _gesperrt(self, tun):
        self.stapel.set_sensitive(False)
        process_pending_events()
        try:
            return tun()
        finally:
            self.stapel.set_sensitive(True)

    # --- Vorschau
    def _nehmen(self, _knopf, darin=False):
        nummer = self._nummer()
        if nummer is None:
            return
        quelle, kennung = self.zeilen[nummer]
        if quelle == GRAMPS:
            self._fertig(kennung)
            return
        try:
            if quelle == GOV:
                hier = self._gesperrt(
                    lambda: kern.GovHierarchie(
                        self.quelle, kennung, self.verwaltung,
                        self.werte["gemeinde_ueberspringen"], self._melde,
                    )
                )  # fmt: skip
            else:
                hier = ariadne.AriadneHierarchie(
                    self.ariadne, kennung,
                    ortsname=(self.feld.get_text().strip() or "?") if darin else None,
                )  # fmt: skip
        except kern.GovFehler as err:
            self.status.set_text("")
            ErrorDialog(_("Place not loaded"), str(err), parent=self.window)
            return
        self.zeige(hier)

    def zeige(self, hier):
        entwurf = Entwurf(self.dbstate.db, hier)
        vorhanden = entwurf.vorhanden()
        if vorhanden:
            self.status.set_text(
                _(
                    "This place already exists in Gramps: %s. Its row is now selected, "
                    "please use this one, otherwise you get a duplicate."
                )
                % kern.bezeichnung(kern.ort(self.dbstate.db, vorhanden))
            )
            if (GRAMPS, vorhanden) not in self.zeilen:
                place = kern.ort(self.dbstate.db, vorhanden)
                self._dazu(
                    GRAMPS, vorhanden,
                    [place.get_name().get_value(), str(place.get_type()), "", place.gramps_id],
                )  # fmt: skip
            self.markiert.select_path(str(self.zeilen.index((GRAMPS, vorhanden))))
            return
        self.entwurf = entwurf
        typ = entwurf.place.get_type()
        self.art.remove_all()
        self.arten = [PlaceType(a) for a in ARTEN]
        if int(typ) == PlaceType.CUSTOM and not typ.string:  # „liegt darin“: Art unbekannt
            typ = PlaceType(PlaceType.UNKNOWN)
        if typ not in self.arten:
            self.arten.insert(0, typ)
        for art in self.arten:
            self.art.append_text(str(art))
        self.art.set_active(self.arten.index(typ))
        self._zeichne()
        self.stapel.set_visible_child_name("vorschau")

    def _zeichne(self):
        entwurf = self.entwurf
        entwurf.rechne()
        self.bild.setze(*entwurf.bild(), entwurf.hier.wurzel)
        anzahl = sum(bool(a.an and a.tun) for a in entwurf.aktionen)
        name = entwurf.place.get_name().get_value()
        text = (
            _(
                "<b>%s</b>\n"
                "Checked enclosing places (%d) are entered as well. Whatever does not exist "
                "in Gramps yet is created. A click on a year changes the check mark."
            )
            % (html.escape(_("Create “%s”, according to %s") % (name, entwurf.hier.herkunft)), anzahl)
        )
        if any(a.tun is None for a in entwurf.aktionen):
            text += _(
                " Please click boxes with ⚠ first: there are several places with the same name."
            )
        if not entwurf.aktionen:
            text += _(" The source gives no enclosing place.")
        self.kopf.set_markup(text)

    def _umschalten(self, zeile):
        if zeile.daten is not None and zeile.daten.tun:
            zeile.daten.an = not zeile.daten.an
            self._zeichne()

    def _alle(self, an):
        for a in self.entwurf.aktionen:
            a.an = bool(an and a.tun)
        self._zeichne()

    def _kasten(self, schluessel, _rechteck):
        """Unsichere Zuordnung klären: einen der gleichnamigen Orte nehmen oder neu anlegen"""
        db, treffer = self.dbstate.db, self.entwurf.treffer.get(schluessel)
        if treffer is None or treffer.guete not in (kern.MEHRDEUTIG, kern.PRUEFEN):
            return None
        handles = treffer.kandidaten or [treffer.handle]
        name = self.entwurf.hier.objekte[schluessel].hauptname()[0]
        zeilen = []
        for handle in handles:
            place = kern.ort(db, handle)
            oben = [kern.ort(db, r.ref) for r in place.get_placeref_list()]
            zeilen.append(
                [kern.bezeichnung(place), str(place.get_type()),
                 ", ".join(dict.fromkeys(p.get_name().get_value() for p in oben if p))]
            )  # fmt: skip
        nummer = self._auswahl(
            _("Which place in Gramps is “%s”?") % name,
            [(_("Place"), 280), (_("Type"), 140), (_("Belongs to"), 300)],
            zeilen + [[_("None of these, create new"), "", ""]],
        )
        if nummer is not None:
            self.entwurf.treffer[schluessel] = (
                kern.Treffer(handles[nummer], kern.SICHER, _("chosen by you"))
                if nummer < len(handles)
                else kern.Treffer(None, kern.NEU, _("chosen by you"))
            )
            self._zeichne()
        return None

    # --- Ende
    def _zurueck(self, _knopf):
        self.entwurf = None
        self.stapel.set_visible_child_name("suche")

    def _anlegen(self, _knopf):
        if self.rueckgaengig.laeuft:
            return
        nummer = self.art.get_active()
        self._fertig(
            self.entwurf.lege_an(self.rueckgaengig, self.arten[nummer] if nummer >= 0 else None)
        )

    def _wikipedia(self, _knopf):
        name = self.feld.get_text().strip()
        if not name or self.rueckgaengig.laeuft:
            return
        gleich = in_gramps(self.dbstate.db, name)
        if gleich and not any(q == GRAMPS for q, _k in self.zeilen):
            self._suchen(None)  # erst zeigen, dass es ihn schon gibt
            return
        self.wikipedia = True
        self._fertig(lege_leer_an(self.dbstate.db, name, self.rueckgaengig))

    def _fertig(self, handle):
        self.ergebnis = handle
        self.window.response(Gtk.ResponseType.OK)

    def _abbrechen(self, _knopf):
        self.window.response(Gtk.ResponseType.CANCEL)


def frage(dbstate, uistate, track, eltern, name="", quelle=None, bestand=None, hier=None):
    """
    Fenster zeigen; liefert (Handle oder None, danach in Wikipedia suchen?). Mit 'hier' ist
    die Quelle schon bekannt, etwa eine Textdatei: gleich die Vorschau zeigen.
    """
    fenster = Fenster(dbstate, uistate, track, eltern, name, quelle, bestand)
    if hier is not None:
        fenster.zeige(hier)
    elif name:
        fenster._suchen(None)
    fenster.window.run()
    ergebnis = fenster.ergebnis, fenster.wikipedia
    fenster.window.destroy()
    return ergebnis
