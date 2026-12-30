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
"""
Dasselbe Gebiet unter neuem Rang: „Herzogtum Böhmen“ wurde „Königreich Böhmen“. Das ist EIN
Ort mit zwei Namen, jeder in seiner Zeit. Nur ein Vorschlag, entscheiden muss der Nutzer.
"""

import html

from gi.repository import Gtk

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.db import DbTxn

import oh_frueh as frueh
import oh_kern as kern
import oh_namen as namen
from oh_zeiten import ZEITEN

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

GEHT = kern.WAHRSCHEINLICH, _("perhaps only renamed")
JA, NEIN = 1, 2
WIKI = "https://de.wikipedia.org/wiki/"


class Wechsel:
    def __init__(self, frueher, spaeter, jahr, quelle, adresse=None):
        self.frueher, self.spaeter = frueher, spaeter  # ausgeschriebene Namen
        self.jahr = jahr  # erstes Jahr des späteren Namens oder None
        self.quelle, self.adresse = quelle, adresse

    def tausche(self):
        self.frueher, self.spaeter = self.spaeter, self.frueher

    def text(self):
        if self.jahr is None:
            return _("“%s” and “%s”, year unknown") % (self.frueher, self.spaeter)
        return _("“%s” until %d, “%s” from %d") % (
            self.frueher, self.jahr - 1, self.spaeter, self.jahr,
        )  # fmt: skip


def aus_namen(eigene, andere):
    """Wechsel zwischen zwei Namenslisten oder None"""
    eigene = {namen.voll(n) for n in eigene}
    andere = {namen.voll(n) for n in andere}
    if {kern.norm(n) for n in eigene} & {kern.norm(n) for n in andere}:
        return None  # schlicht gleichnamig
    for eins in sorted(eigene):
        for zwei in sorted(andere):
            r1, r2 = namen.rang(eins), namen.rang(zwei)
            if r1 and r2 and r1[1] == r2[1] and r1[0] != r2[0]:
                return _zeitlich(eins, zwei, r1, r2)
    return None


def _zeitlich(eins, zwei, r1, r2):
    b1, b2 = ZEITEN.get(kern.norm(eins)), ZEITEN.get(kern.norm(zwei))
    if b1 and b2 and b1[0] and b2[0]:
        if b1[0] > b2[0]:
            eins, zwei, b1, b2 = zwei, eins, b2, b1
        if b1[1] is None or b1[1] > b2[0] + 1:
            return None  # beide bestanden nebeneinander, zum Beispiel in Hessen
        text = _("Year according to Wikidata.")
        if b2[0] - b1[1] > 1:
            text += _(" After that “%s” existed only until %d.") % (eins, b1[1])
        return Wechsel(eins, zwei, b2[0], text, "https://www.wikidata.org/wiki/%s#P571" % b2[2])
    zeiten = frueh.karte().lebenszeit()
    z1, z2 = zeiten.get(kern.norm(eins)), zeiten.get(kern.norm(zwei))
    if z1 and z2:
        if z1[0] > z2[0]:
            eins, zwei, z1, z2 = zwei, eins, z2, z1
        if z1[1] >= z2[0]:
            return None  # beide bestanden nebeneinander, zum Beispiel in Hessen
        text = _("Year according to the historical map (Cliopatria), often only approximate there.")
        if z2[0] - z1[1] > 1:
            text += _(" There “%s” is given only until %d.") % (eins, z1[1])
        return Wechsel(eins, zwei, z2[0], text, WIKI + zwei.replace(" ", "_"))
    if namen.STUFEN.index(r1[0]) > namen.STUFEN.index(r2[0]):
        eins, zwei = zwei, eins
    return Wechsel(
        eins, zwei, None,
        _(
            "I found no year for this. Please look it up and enter it. The order is also "
            "only assumed."
        ),
        WIKI + zwei.replace(" ", "_"),
    )  # fmt: skip


def _gross(place):
    return kern.RANG.get(kern.grund(place.get_type()), 1) <= 5


def _werte(place):
    return [n.get_value() for n in place.get_all_names() if n.get_value()]


def finde(db, eins, zwei):
    """Wechsel zwischen zwei Orten der Datenbank oder None"""
    p1, p2 = kern.ort(db, eins), kern.ort(db, zwei)
    if eins == zwei or not p1 or not p2 or not (_gross(p1) and _gross(p2)):
        return None
    k1, k2 = kern.gov_kennung(p1), kern.gov_kennung(p2)
    if k1 and k2 and k1 != k2:
        return None
    wechsel = aus_namen(_werte(p1), _werte(p2))
    return wechsel if wechsel and kern.trennbar(db, eins, zwei) else None


def paare(db, merker, handles=None):
    """[(bleibt, geht, Wechsel)]: umbenannte Orte unter 'handles' oder in allen"""
    nach_name = {}
    orte = (kern.ort(db, h) for h in handles) if handles is not None else db.iter_places()
    for place in orte:
        if place and _gross(place):
            for wert in _werte(place):
                stamm = namen.rang(namen.voll(wert))
                if stamm:
                    nach_name.setdefault(stamm[1], {})[place.handle] = None
    ergebnis = []
    for gruppe in nach_name.values():
        gruppe = sorted(
            gruppe, key=lambda h: (-sum(1 for _x in db.find_backlink_handles(h)), h)
        ) if len(gruppe) > 1 else []  # fmt: skip
        for nummer, eins in enumerate(gruppe):
            for zwei in gruppe[nummer + 1 :]:
                wechsel = not merker.getrennt(eins, zwei) and finde(db, eins, zwei)
                if wechsel and (eins, zwei) not in [p[:2] for p in ergebnis]:
                    ergebnis.append((eins, zwei, wechsel))
    return ergebnis


def ausfuehren(dbstate, bleibt, geht, wechsel):
    """Orte verschmelzen ('geht' darf None sein) und beide Namen mit Zeitraum eintragen."""
    db = dbstate.db
    if geht:
        paar = kern.Paar(bleibt, geht, kern.SICHER, "")
        paar.wechsel = wechsel
        return kern.zusammenfuehren(dbstate, [paar])
    with DbTxn(_("Give renamed place two names"), db) as trans:
        place = kern.ort(db, bleibt)
        kern.setze_namensfolge(place, wechsel.frueher, wechsel.spaeter, wechsel.jahr)
        db.commit_place(place, trans)
    return 0


class Fenster:
    def __init__(self, fen, bleibt, geht, wechsel):
        self.wechsel = wechsel
        db = fen.dbstate.db
        self.dialog = Gtk.Dialog(
            title=_("The same place, just renamed?"), transient_for=fen.window, modal=True
        )
        self.dialog.set_default_size(680, -1)
        self.dialog.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        self.dialog.add_button(_("No, two different places"), NEIN).set_tooltip_text(
            _("The question no longer appears for these two")
        )
        self.ok = self.dialog.add_button(_("Yes, one place with two names"), JA)
        box = fen._seite()

        def absatz(text):
            zeile = fen._text()
            zeile.set_max_width_chars(80)
            zeile.set_markup(text)
            box.pack_start(zeile, False, False, 3)
            return zeile

        absatz(
            "<b>%s</b>\n%s"
            % (
                html.escape(
                    _("Are “%s” and “%s” the same territory?") % (wechsel.frueher, wechsel.spaeter)
                ),
                _(
                    "A country often just received a new rank and with it a new name. Then "
                    "it is one place in Gramps, and each name applies in its own time."
                ),
            )
        )
        ort = html.escape(kern.bezeichnung(kern.ort(db, bleibt)))
        if geht:
            weg = html.escape(kern.bezeichnung(kern.ort(db, geht)))
            absatz(
                _(
                    "Both are already in Gramps: <b>%s</b> is kept, <b>%s</b> is merged into "
                    "it, with events, notes and assignments."
                ) % (ort, weg)
            )
        else:
            absatz(_("The names are added to the place <b>%s</b>. No new place is created.") % ort)
        self.zuerst = Gtk.ComboBoxText()
        for name in (wechsel.frueher, wechsel.spaeter):
            self.zuerst.append(name, name)
        self.zuerst.set_active_id(wechsel.frueher)
        self.jahr = Gtk.SpinButton.new_with_range(1, 2000, 1)
        self.jahr.set_value(wechsel.jahr or 1)
        box.pack_start(
            fen._zeile(
                fen._text(_("First it was called")), self.zuerst,
                fen._text(_("and the new name applies from the year")), self.jahr,
            ),
            False, False, 0,
        )  # fmt: skip
        reihe = Gtk.Box(spacing=8)
        quelle = fen._text(wechsel.quelle)
        quelle.set_max_width_chars(60)
        reihe.pack_start(quelle, True, True, 0)
        if wechsel.adresse:
            fundstelle = fen._text()
            fundstelle.set_max_width_chars(60)
            lesen = fen._knopf(
                _("Read up"),
                lambda _k: fen._lies_nach(
                    fundstelle, wechsel.adresse, [wechsel.frueher, wechsel.spaeter], wechsel.jahr
                ),
            )
            lesen.set_valign(Gtk.Align.CENTER)
            reihe.pack_start(lesen, False, False, 0)
        box.pack_start(reihe, False, False, 0)
        if wechsel.adresse:
            box.pack_start(fundstelle, False, False, 0)
        self.vorschau = absatz("")
        absatz(
            _(
                "<small>Periods you have entered yourself for these names are kept. You can "
                "go back with “Undo” as long as Gramps is open.</small>"
            )
        )
        self.zuerst.connect("changed", self._stand)
        self.jahr.connect("value-changed", self._stand)
        self._stand()
        self.dialog.get_content_area().pack_start(box, True, True, 0)
        self.dialog.show_all()

    def _stand(self, *_args):
        if self.zuerst.get_active_id() != self.wechsel.frueher:
            self.wechsel.tausche()
        jahr = self.jahr.get_value_as_int()
        self.wechsel.jahr = jahr if jahr > 1 else None
        self.ok.set_sensitive(self.wechsel.jahr is not None)
        self.vorschau.set_markup(_("<b>Result:</b> ") + html.escape(self.wechsel.text()))


def frage(fen, bleibt, geht, wechsel, merker, rueckgaengig, titel=None):
    """
    Fragen und ausführen; Meldung oder None beim Abbrechen. 'titel': Gebiet der Karte, das es
    in Gramps noch nicht gibt.
    """
    fenster = Fenster(fen, bleibt, geht, wechsel)
    antwort = fenster.dialog.run()
    fenster.dialog.destroy()
    if antwort == NEIN:
        for anderer in filter(None, (geht, titel and kern.norm(titel))):
            merker.trenne([bleibt, anderer])
        return _("The places stay separate.")
    if antwort != JA or wechsel.jahr is None:
        return None
    rueckgaengig.ausfuehren(
        fen.dbstate.db, _("One place with two names: ") + wechsel.text(),
        lambda: ausfuehren(fen.dbstate, bleibt, geht, wechsel),
    )  # fmt: skip
    if kern.ort(fen.dbstate.db, fen.place) is None:
        fen._setze_ort(kern.ort(fen.dbstate.db, bleibt))
    return _("One place with two names: %s. You can go back with “Undo” at the top right.") % (
        wechsel.text()
    )
