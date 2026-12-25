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

from gramps.gen.db import DbTxn

import oh_frueh as frueh
import oh_kern as kern
import oh_namen as namen
from oh_zeiten import ZEITEN

GEHT = kern.WAHRSCHEINLICH, "vielleicht nur umbenannt"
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
            return "„%s“ und „%s“, Jahr unbekannt" % (self.frueher, self.spaeter)
        return "„%s“ bis %d, „%s“ ab %d" % (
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
        text = "Jahr laut Wikidata."
        if b2[0] - b1[1] > 1:
            text += " „%s“ gab es danach nur bis %d." % (eins, b1[1])
        return Wechsel(eins, zwei, b2[0], text, "https://www.wikidata.org/wiki/%s#P571" % b2[2])
    zeiten = frueh.karte().lebenszeit()
    z1, z2 = zeiten.get(kern.norm(eins)), zeiten.get(kern.norm(zwei))
    if z1 and z2:
        if z1[0] > z2[0]:
            eins, zwei, z1, z2 = zwei, eins, z2, z1
        if z1[1] >= z2[0]:
            return None  # beide bestanden nebeneinander, zum Beispiel in Hessen
        text = "Jahr laut Geschichtskarte (Cliopatria), dort oft nur ungefähr."
        if z2[0] - z1[1] > 1:
            text += " „%s“ steht darin nur bis %d." % (eins, z1[1])
        return Wechsel(eins, zwei, z2[0], text, WIKI + zwei.replace(" ", "_"))
    if namen.STUFEN.index(r1[0]) > namen.STUFEN.index(r2[0]):
        eins, zwei = zwei, eins
    return Wechsel(
        eins, zwei, None,
        "Dafür habe ich kein Jahr gefunden. Bitte nachsehen und eintragen. Auch die "
        "Reihenfolge ist nur vermutet.",
        WIKI + zwei.replace(" ", "_"),
    )  # fmt: skip


def _gross(place):
    return kern.RANG.get(int(place.get_type()), 1) <= 5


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
    with DbTxn("Umbenannten Ort mit zwei Namen versehen", db) as trans:
        place = kern.ort(db, bleibt)
        kern.setze_namensfolge(place, wechsel.frueher, wechsel.spaeter, wechsel.jahr)
        db.commit_place(place, trans)
    return 0


class Fenster:
    def __init__(self, fen, bleibt, geht, wechsel):
        self.wechsel = wechsel
        db = fen.dbstate.db
        self.dialog = Gtk.Dialog(
            title="Derselbe Ort, nur umbenannt?", transient_for=fen.window, modal=True
        )
        self.dialog.set_default_size(680, -1)
        self.dialog.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
        self.dialog.add_button("Nein, zwei verschiedene Orte", NEIN).set_tooltip_text(
            "Die Frage kommt für diese beiden nicht mehr"
        )
        self.ok = self.dialog.add_button("Ja, ein Ort mit zwei Namen", JA)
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
                    "Sind „%s“ und „%s“ dasselbe Gebiet?" % (wechsel.frueher, wechsel.spaeter)
                ),
                "Oft bekam ein Land nur einen neuen Rang und damit einen neuen Namen. Dann "
                "ist es in Gramps ein Ort, und jeder Name gilt in seiner Zeit.",
            )
        )
        ort = html.escape(kern.bezeichnung(kern.ort(db, bleibt)))
        if geht:
            weg = html.escape(kern.bezeichnung(kern.ort(db, geht)))
            absatz(
                "Beide stehen schon in Gramps: <b>%s</b> bleibt, <b>%s</b> geht darin auf, "
                "mit Ereignissen, Notizen und Zuordnungen." % (ort, weg)
            )
        else:
            absatz("Die Namen kommen an den Ort <b>%s</b>. Es entsteht kein neuer Ort." % ort)
        self.zuerst = Gtk.ComboBoxText()
        for name in (wechsel.frueher, wechsel.spaeter):
            self.zuerst.append(name, name)
        self.zuerst.set_active_id(wechsel.frueher)
        self.jahr = Gtk.SpinButton.new_with_range(1, 2000, 1)
        self.jahr.set_value(wechsel.jahr or 1)
        box.pack_start(
            fen._zeile(
                fen._text("Zuerst hieß er"), self.zuerst,
                fen._text("und der neue Name gilt ab dem Jahr"), self.jahr,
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
                "Nachlesen",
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
            "<small>Zeiträume, die du selbst an diesen Namen eingetragen hast, bleiben. Zurück "
            "geht es mit „Rückgängig“, solange Gramps offen ist.</small>"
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
        self.vorschau.set_markup("<b>Ergebnis:</b> " + html.escape(self.wechsel.text()))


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
        return "Die Orte bleiben getrennt."
    if antwort != JA or wechsel.jahr is None:
        return None
    rueckgaengig.ausfuehren(
        fen.dbstate.db, "Ein Ort mit zwei Namen: " + wechsel.text(),
        lambda: ausfuehren(fen.dbstate, bleibt, geht, wechsel),
    )  # fmt: skip
    if kern.ort(fen.dbstate.db, fen.place) is None:
        fen._setze_ort(kern.ort(fen.dbstate.db, bleibt))
    return "Ein Ort mit zwei Namen: %s. Zurück geht es mit „Rückgängig“ oben rechts." % (
        wechsel.text()
    )
