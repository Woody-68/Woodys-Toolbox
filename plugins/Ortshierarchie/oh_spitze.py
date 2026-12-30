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
"""Oberste Orte ohne Oberort: Hinweis am Kasten und kleines Fenster zum Ergänzen."""

import datetime
import html
import math
import types

from gi.repository import Gtk

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import PlaceType

import oh_frueh as frueh
import oh_kern as kern
import oh_luecke as luecke
import oh_namen as namen
from oh_diagramm import Blase

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

ARTEN = (
    PlaceType.COUNTRY, PlaceType.STATE, PlaceType.PROVINCE, PlaceType.REGION,
    PlaceType.DEPARTMENT, PlaceType.COUNTY, PlaceType.DISTRICT,
)  # fmt: skip


def offene(db, wurzel, kenner):
    """{Handle: Zeiten}, in denen die Hierarchie an diesem Ort endet, ohne dass es auffällt"""
    verwendung = kern.Verwendung(db, wurzel)
    heute = datetime.date.today().toordinal()
    ergebnis = {}
    for von, bis in frueh._raster(verwendung, wurzel, [(-math.inf, heute)]):
        weg, fehler = verwendung.gang(wurzel, frueh._mitte(von, bis))
        if weg and (weg[-1], "oberort") not in fehler:  # das wäre schon ein Kasten „Lücke“
            teil = (von, math.inf if bis == heute else bis)
            ergebnis.setdefault(weg[-1], []).append(teil)
    for handle, teile in list(ergebnis.items()):
        teile = luecke._vereint(teile)
        gab_es = kenner.frage(kern.ort(db, handle))
        if gab_es:
            teile = luecke._schnitt(teile, [gab_es.spanne()]) or teile
        teile = [t for t in teile if t[1] - t[0] >= luecke.KURZ]
        if teile:
            ergebnis[handle] = teile
        else:
            del ergebnis[handle]
    return ergebnis


def hinweise(db, spitzen, merker):
    """{Handle: Zeile im Kasten} für Länder, zu denen noch nichts entschieden ist"""
    ergebnis = {}
    for handle in spitzen:
        place = kern.ort(db, handle)
        if (
            kern.grund(place.get_type()) != PlaceType.COUNTRY  # sonst meldet es schon die Prüfung
            or handle in merker.oberste
            or namen.reichsform(place.get_name().get_value())  # stand immer ganz oben
        ):
            continue
        ergebnis[handle] = (
            _("At times no enclosing place: click")
            if place.get_placeref_list()
            else _("No enclosing place: click")
        )
    return ergebnis


def menue(plan, handle, rechteck):
    """Kleines Fenster am Kasten eines obersten Ortes"""
    fen, place = plan.fenster, kern.ort(plan.db, handle)
    teile = fen.spitzen.get(handle)
    if place is None or not teile:
        return None
    oberster = handle in fen.merker.oberste
    box = fen._seite()
    kopf = fen._text()
    kopf.set_max_width_chars(52)
    kopf.set_markup(
        "<b>%s</b>\n<small>%s</small>"
        % (
            html.escape(place.get_name().get_value()),
            html.escape(
                _("Without enclosing place: %s. %s")
                % (
                    luecke.zeiten(teile),
                    _("You have confirmed it as the topmost place.")
                    if oberster
                    else _("For many countries this is correct."),
                )
            ),
        )
    )
    box.pack_start(kopf, False, False, 0)

    def eintrag(text, tun, hinweis):
        def geklickt(_knopf):
            blase.schliesse()
            tun()

        knopf = fen._knopf(text, geklickt, hinweis)
        knopf.get_child().set_xalign(0)
        box.pack_start(knopf, False, False, 0)

    if teile[0][0] < kern.gov_tag(str(frueh.LETZTES), True):
        eintrag(
            _("Suggestions from the historical map …"),
            lambda: fen._fruehe_zeit(handle),
            _("Which realm did the territory belong to? From the year 1 to %d, without internet")
            % frueh.LETZTES,
        )
    eintrag(
        _("Suggestions from GOV …"),
        lambda: fen._schliesse_luecke(_luecken(handle, teile), plan),
        _("Searches GOV on the internet for enclosing places with years"),
    )
    eintrag(
        _("Choose enclosing place yourself …"),
        lambda: waehle(plan, handle),
        _("Take an existing place from Gramps and enter the years"),
    )
    if oberster:
        eintrag(
            _("Remind me about the enclosing place again"),
            lambda: _bestaetige(plan, handle, False),
            _("The hint appears in the box again"),
        )
    else:
        eintrag(
            _("This is the topmost place"),
            lambda: _bestaetige(plan, handle, True),
            _("Nothing is missing here. The hint in the box disappears, Gramps stays unchanged"),
        )
    eintrag(
        _("Change type of the place …"),
        lambda: aendere_art(plan, handle),
        _("For example if a duchy is entered as “%s”")
        % PlaceType(PlaceType.COUNTRY),
    )
    eintrag(
        _("Enter correct name …"),
        lambda: fen.richtiger_name(handle, plan),
        _("If the name is dialect or a spelling mistake. The old name is kept"),
    )
    eintrag(_("Edit place …"), lambda: fen._bearbeite(handle), _("Opens the place in Gramps"))
    box.pack_start(plan.such_zeile(handle, lambda: blase.schliesse()), False, False, 4)
    blase = Blase(plan.jetzt, handle, rechteck, box)
    return blase


def _luecken(handle, teile):
    ergebnis = [kern.Luecke(handle, "oberort", *luecke._aussen(t), []) for t in teile]
    for eintrag in ergebnis:
        eintrag.spitze = True  # nur hier suchen, nicht bei den Orten darunter
    return ergebnis


def fehlt(fen, handle):
    """Steht an diesem Ort ein Hinweis, dass der Oberort fehlt?"""
    place = kern.ort(fen.dbstate.db, handle)
    return any(l.ort == handle and l.art == "oberort" for l in fen.luecken) or (
        place is not None
        and handle not in fen.merker.oberste
        and kern.grund(place.get_type()) != PlaceType.COUNTRY
        and not place.get_placeref_list()
    )


def _bestaetige(plan, handle, ja):
    fen = plan.fenster
    (fen.merker.oberste.add if ja else fen.merker.oberste.discard)(handle)
    fen.merker.sichern()
    fen.auffrischen()
    plan.meldung.set_text(
        _("Remembered: “%s” is the topmost place. A click on the box changes this again.")
        % kern.ort(plan.db, handle).get_name().get_value()
        if ja
        else _("The hint is back in the box.")
    )


# ---------------------------------------------------------------- Oberort selbst wählen
def lies_jahr(text):
    """Jahr oder None bei leerem Feld; ValueError, wenn es keines ist"""
    text = text.strip()
    if not text:
        return None
    if not (text.isascii() and text.isdigit() and 1 <= int(text) <= 2100):
        raise ValueError(text)
    return int(text)


def _teil(von, bis):
    return luecke._innen(
        None if von is None else kern.gov_tag("%04d" % von, False),
        None if bis is None else kern.gov_tag("%04d" % bis, True),
    )


def pruefe(db, handle, oben, von, bis):
    """(geht, was dann in Gramps steht oder warum es nicht geht)"""
    place = kern.ort(db, handle)
    name, ziel = (kern.ort(db, h).get_name().get_value() for h in (handle, oben))
    refs = place.get_placeref_list()
    try:
        von, bis = lies_jahr(von), lies_jahr(bis)
    except ValueError:
        return False, _("Please enter only a year, for example 1198.")
    if von is not None and bis is not None and von > bis:
        return False, _("The end is before the beginning.")
    teil = _teil(von, bis)
    if teil == luecke.IMMER:
        if refs:
            return False, _(
                "There are already other enclosing places. Please enter at least one year."
            )
        return True, _("“%s” then belongs at all times to “%s”.") % (name, ziel)
    text = _("This is how it will be in Gramps: %s → %s, %s.") % (name, ziel, luecke.zeit(teil))
    for ref in refs:
        if luecke._stoert(kern.wirksam(ref.get_date_object()), teil):
            anderer = kern.ort(db, ref.ref)
            text += _(" Your entry “%s, %s” is left out in this period.") % (
                anderer.get_name().get_value() if anderer else "?",
                kern.kurz_datum(ref.get_date_object()),
            )
    return True, text


def vorgabe(fen, handle, oben):
    """Jahre für die beiden Felder: solange es beide gab, sonst leer"""
    db = fen.dbstate.db
    teile = fen.spitzen.get(handle) or [luecke.IMMER]
    gab_es = fen.kenner.frage(kern.ort(db, oben))
    if gab_es:
        teile = luecke._schnitt(teile, [gab_es.spanne()])
    if not teile:
        return "", ""
    return tuple(
        "" if math.isinf(tag) or tag < 1 else str(datetime.date.fromordinal(int(tag)).year)
        for tag in teile[0]
    )


def trage_ein(fen, handle, oben, von, bis):
    """Oberort mit Zeitraum eintragen (rückgängig machbar); True, wenn geändert"""
    import ortshierarchie

    db = fen.dbstate.db
    place = kern.ort(db, handle)
    planer = kern.Planer(
        db, types.SimpleNamespace(herkunft=_("your own entry")),
        {oben: kern.Treffer(oben, kern.SICHER, _("chosen by you"))},
    )  # fmt: skip
    aktion = kern.Aktion(
        handle, kern.bezeichnung(place), _("Add enclosing place"), "", "", True,
        luecke._mache_vorrang(oben, _teil(lies_jahr(von), lies_jahr(bis))),
    )  # fmt: skip
    return bool(
        ortshierarchie.RUECKGAENGIG.ausfuehren(
            db, _("Enclosing place for %s") % kern.bezeichnung(place), lambda: planer.ausfuehren([aktion])
        )[0]
    )


def waehle(plan, handle):
    """Ort aussuchen, dann die Jahre erfragen"""
    fen, db = plan.fenster, plan.db
    oben = fen._waehle_ort()
    if oben is None or kern.ort(db, handle) is None:
        return
    name = kern.ort(db, handle).get_name().get_value()
    if oben.handle == handle or handle in kern.vorfahren(db, oben.handle):
        fen._fehler(_("Not possible"), _("This place itself lies in “%s”.") % name)
        return
    jahre = frage_jahre(fen, handle, oben.handle)
    if jahre and trage_ein(fen, handle, oben.handle, *jahre):
        fen.auffrischen()
        plan.meldung.set_text(
            _("“%s” now belongs to “%s”. You can go back with “Undo” at the top right.")
            % (name, oben.get_name().get_value())
        )


def frage_jahre(fen, handle, oben):
    """(von, bis) als Text oder None"""
    dialog, von, bis = baue_jahre(fen, handle, oben)
    antwort = dialog.run()
    werte = von.get_text(), bis.get_text()
    dialog.destroy()
    if antwort != Gtk.ResponseType.OK or not pruefe(fen.dbstate.db, handle, oben, *werte)[0]:
        return None
    return werte


def baue_jahre(fen, handle, oben):
    db = fen.dbstate.db
    dialog = Gtk.Dialog(title=_("From when to when?"), transient_for=fen.window, modal=True)
    dialog.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
    ok = dialog.add_button(_("Add", "to a database"), Gtk.ResponseType.OK)
    dialog.set_default_response(Gtk.ResponseType.OK)
    box = fen._seite()
    kopf = fen._text()
    kopf.set_markup(
        "<b>%s</b>"
        % html.escape(
            _("“%s” belonged to “%s”")
            % tuple(kern.ort(db, h).get_name().get_value() for h in (handle, oben))
        )
    )
    box.pack_start(kopf, False, False, 0)
    felder = []
    for wert in vorgabe(fen, handle, oben):
        feld = Gtk.Entry()
        feld.set_width_chars(6)
        feld.set_text(wert)
        feld.set_activates_default(True)
        felder.append(feld)
    von, bis = felder
    box.pack_start(
        fen._zeile(fen._text(_("from the year")), von, fen._text(_("to the year")), bis), False, False, 0
    )
    klein = fen._text()
    klein.set_max_width_chars(60)
    klein.set_markup(
        _(
            "<small>An empty field means: beginning or end open. Suggested years come from "
            "your entries and from Wikidata, please check.</small>"
        )
    )
    box.pack_start(klein, False, False, 0)
    folge = fen._text()
    folge.set_max_width_chars(60)
    box.pack_start(folge, False, False, 4)

    def stand(*_args):
        geht, text = pruefe(db, handle, oben, von.get_text(), bis.get_text())
        folge.set_text(text)
        ok.set_sensitive(geht)

    for feld in felder:
        feld.connect("changed", stand)
    stand()
    dialog.get_content_area().pack_start(box, True, True, 0)
    dialog.show_all()
    return dialog, von, bis


# ---------------------------------------------------------------- Art des Ortes
def baue_art(fen, handle):
    place = kern.ort(fen.dbstate.db, handle)
    dialog = Gtk.Dialog(title=_("Type of the place"), transient_for=fen.window, modal=True)
    dialog.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
    dialog.add_button(_("Change"), Gtk.ResponseType.OK)
    box = fen._seite()
    wahl = Gtk.ComboBoxText()
    if int(place.get_type()) not in ARTEN:  # eigene Art wie „Herzogtum“
        wahl.append(str(int(place.get_type())), str(place.get_type()))
    for art in ARTEN:
        wahl.append(str(int(art)), str(PlaceType(art)))
    wahl.set_active_id(str(int(place.get_type())))
    box.pack_start(
        fen._zeile(fen._text(_("“%s” is a(n)") % place.get_name().get_value()), wahl),
        False, False, 0,
    )  # fmt: skip
    text = fen._text(
        _(
            "For “%s” the hierarchy may end. For all other types the plugin reports when an "
            "enclosing place is missing. More types are available under “Edit place …”."
        )
        % PlaceType(PlaceType.COUNTRY)
    )
    text.set_max_width_chars(60)
    box.pack_start(text, False, False, 0)
    dialog.get_content_area().pack_start(box, True, True, 0)
    dialog.show_all()
    return dialog, wahl


def aendere_art(plan, handle):
    fen = plan.fenster
    dialog, wahl = baue_art(fen, handle)
    antwort, art = dialog.run(), wahl.get_active_id()
    dialog.destroy()
    if antwort == Gtk.ResponseType.OK and art and setze_art(fen, handle, int(art)):
        fen.auffrischen()
        plan.meldung.set_text(
            _("Type changed: %s is now “%s”. You can go back with “Undo” at the top right.")
            % (kern.bezeichnung(kern.ort(plan.db, handle)), PlaceType(int(art)))
        )


def setze_art(fen, handle, art):
    import ortshierarchie

    db = fen.dbstate.db
    place = kern.ort(db, handle)
    if place is None or int(place.get_type()) == art:
        return False

    def tun():
        with kern.DbTxn(_("Change type of the place"), db) as trans:
            place.set_type(PlaceType(art))
            db.commit_place(place, trans)

    ortshierarchie.RUECKGAENGIG.ausfuehren(db, _("Type of %s") % kern.bezeichnung(place), tun)
    return True
