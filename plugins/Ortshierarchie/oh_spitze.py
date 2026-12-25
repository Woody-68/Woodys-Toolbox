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

from gramps.gen.lib import PlaceType

import oh_frueh as frueh
import oh_kern as kern
import oh_luecke as luecke
import oh_namen as namen
from oh_diagramm import Blase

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
            int(place.get_type()) != PlaceType.COUNTRY  # sonst meldet es schon die Prüfung
            or handle in merker.oberste
            or namen.reichsform(place.get_name().get_value())  # stand immer ganz oben
        ):
            continue
        ergebnis[handle] = (
            "Zeitweise kein Oberort: anklicken"
            if place.get_placeref_list()
            else "Kein Oberort: anklicken"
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
                "Ohne Oberort: %s. %s"
                % (
                    luecke.zeiten(teile),
                    "Du hast ihn als obersten Ort bestätigt."
                    if oberster
                    else "Bei vielen Ländern ist das richtig.",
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
            "Vorschläge aus der Geschichtskarte …",
            lambda: fen._fruehe_zeit(handle),
            "Zu welchem Reich gehörte das Gebiet? Vom Jahr 1 bis %d, ohne Internet"
            % frueh.LETZTES,
        )
    eintrag(
        "Vorschläge aus dem GOV …",
        lambda: fen._schliesse_luecke(_luecken(handle, teile), plan),
        "Sucht im Internet beim GOV nach Oberorten mit Jahreszahlen",
    )
    eintrag(
        "Oberort selbst wählen …",
        lambda: waehle(plan, handle),
        "Einen vorhandenen Ort aus Gramps nehmen und die Jahre eintragen",
    )
    if oberster:
        eintrag(
            "Doch wieder auf den Oberort hinweisen",
            lambda: _bestaetige(plan, handle, False),
            "Der Hinweis erscheint wieder im Kasten",
        )
    else:
        eintrag(
            "Das ist der oberste Ort",
            lambda: _bestaetige(plan, handle, True),
            "Hier fehlt nichts. Der Hinweis im Kasten verschwindet, Gramps bleibt unverändert",
        )
    eintrag(
        "Art des Ortes ändern …",
        lambda: aendere_art(plan, handle),
        "Zum Beispiel, wenn ein Herzogtum als „%s“ eingetragen ist"
        % PlaceType(PlaceType.COUNTRY),
    )
    eintrag(
        "Richtigen Namen eintragen …",
        lambda: fen.richtiger_name(handle, plan),
        "Wenn der Name Mundart oder ein Schreibfehler ist. Der alte Name bleibt erhalten",
    )
    eintrag("Ort bearbeiten …", lambda: fen._bearbeite(handle), "Öffnet den Ort in Gramps")
    blase = Blase(plan.jetzt, handle, rechteck, box)
    return blase


def _luecken(handle, teile):
    ergebnis = [kern.Luecke(handle, "oberort", *luecke._aussen(t), []) for t in teile]
    for eintrag in ergebnis:
        eintrag.spitze = True  # nur hier suchen, nicht bei den Orten darunter
    return ergebnis


def _bestaetige(plan, handle, ja):
    fen = plan.fenster
    (fen.merker.oberste.add if ja else fen.merker.oberste.discard)(handle)
    fen.merker.sichern()
    fen.auffrischen()
    plan.meldung.set_text(
        "Gemerkt: „%s“ ist der oberste Ort. Ein Klick auf den Kasten ändert das wieder."
        % kern.ort(plan.db, handle).get_name().get_value()
        if ja
        else "Der Hinweis steht wieder im Kasten."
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
        return False, "Bitte nur eine Jahreszahl eintragen, zum Beispiel 1198."
    if von is not None and bis is not None and von > bis:
        return False, "Das Ende liegt vor dem Anfang."
    teil = _teil(von, bis)
    if teil == luecke.IMMER:
        if refs:
            return False, "Es gibt schon andere Oberorte. Bitte mindestens ein Jahr eintragen."
        return True, "„%s“ gehört dann zu allen Zeiten zu „%s“." % (name, ziel)
    text = "So steht es dann in Gramps: %s → %s, %s." % (name, ziel, luecke.zeit(teil))
    for ref in refs:
        if luecke._stoert(kern.wirksam(ref.get_date_object()), teil):
            anderer = kern.ort(db, ref.ref)
            text += " Deine Angabe „%s, %s“ wird in dieser Zeit ausgespart." % (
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
        db, types.SimpleNamespace(herkunft="eigener Angabe"),
        {oben: kern.Treffer(oben, kern.SICHER, "von dir gewählt")},
    )  # fmt: skip
    aktion = kern.Aktion(
        handle, kern.bezeichnung(place), "Oberort ergänzen", "", "", True,
        luecke._mache_vorrang(oben, _teil(lies_jahr(von), lies_jahr(bis))),
    )  # fmt: skip
    return bool(
        ortshierarchie.RUECKGAENGIG.ausfuehren(
            db, "Oberort für %s" % kern.bezeichnung(place), lambda: planer.ausfuehren([aktion])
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
        fen._fehler("Geht nicht", "Dieser Ort liegt selbst in „%s“." % name)
        return
    jahre = frage_jahre(fen, handle, oben.handle)
    if jahre and trage_ein(fen, handle, oben.handle, *jahre):
        fen.auffrischen()
        plan.meldung.set_text(
            "„%s“ gehört jetzt zu „%s“. Zurück geht es mit „Rückgängig“ oben rechts."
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
    dialog = Gtk.Dialog(title="Von wann bis wann?", transient_for=fen.window, modal=True)
    dialog.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
    ok = dialog.add_button("Eintragen", Gtk.ResponseType.OK)
    dialog.set_default_response(Gtk.ResponseType.OK)
    box = fen._seite()
    kopf = fen._text()
    kopf.set_markup(
        "<b>%s</b>"
        % html.escape(
            "„%s“ gehörte zu „%s“"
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
        fen._zeile(fen._text("vom Jahr"), von, fen._text("bis zum Jahr"), bis), False, False, 0
    )
    klein = fen._text()
    klein.set_max_width_chars(60)
    klein.set_markup(
        "<small>Ein leeres Feld heißt: Anfang oder Ende offen. Vorgeschlagene Jahre stammen "
        "aus deinen Einträgen und aus Wikidata, bitte prüfen.</small>"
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
    dialog = Gtk.Dialog(title="Art des Ortes", transient_for=fen.window, modal=True)
    dialog.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
    dialog.add_button("Ändern", Gtk.ResponseType.OK)
    box = fen._seite()
    wahl = Gtk.ComboBoxText()
    for art in ARTEN:
        wahl.append(str(int(art)), str(PlaceType(art)))
    wahl.set_active_id(str(int(place.get_type())))
    box.pack_start(
        fen._zeile(fen._text("„%s“ ist ein(e)" % place.get_name().get_value()), wahl),
        False, False, 0,
    )  # fmt: skip
    text = fen._text(
        "Bei „%s“ darf die Hierarchie enden. Bei allen anderen Arten meldet das Plugin, "
        "wenn ein Oberort fehlt. Weitere Arten gibt es unter „Ort bearbeiten …“."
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
            "Art geändert: %s ist jetzt „%s“. Zurück geht es mit „Rückgängig“ oben rechts."
            % (kern.bezeichnung(kern.ort(plan.db, handle)), PlaceType(int(art)))
        )


def setze_art(fen, handle, art):
    import ortshierarchie

    db = fen.dbstate.db
    place = kern.ort(db, handle)
    if place is None or int(place.get_type()) == art:
        return False

    def tun():
        with kern.DbTxn("Art des Ortes ändern", db) as trans:
            place.set_type(PlaceType(art))
            db.commit_place(place, trans)

    ortshierarchie.RUECKGAENGIG.ausfuehren(db, "Art von %s" % kern.bezeichnung(place), tun)
    return True
