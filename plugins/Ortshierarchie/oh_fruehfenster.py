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
"""Fenster „Zeit vor 1806“: Vorschläge aus der Geschichtskarte zum Anhaken."""

import html

from gi.repository import Gtk

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gui.display import display_url
from gramps.gui.utils import process_pending_events

import oh_frueh as frueh
import oh_kern as kern
import oh_luecke as lueckensuche
import oh_namen as namen
import oh_stelle as stelle
import oh_stufen as stufen
import oh_vorschau as vorschau
from oh_diagramm import Diagramm

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

GRENZE = kern.gov_tag("1806", False)  # Lücken, die davor beginnen, führen hierher
WIKIPEDIA, SELBST, NEU, KLAEREN, EIGENE = 2, 3, 5, 6, 7
RAHMEN = 640  # Höhe
ZEILEN = 5  # so viele Lücken nennt die Meldung nach dem Übernehmen höchstens


def _punkt(fen, place, plan):
    """(Breite, Länge), Herkunft in Worten; notfalls aus dem GOV"""
    db = fen.dbstate.db
    punkt = frueh.lage(place)
    if punkt:
        return punkt, ""
    geladen = fen.gov_plan.hierarchie
    obj = geladen.objekte[geladen.wurzel] if geladen else None
    if obj is None or fen.place != place.handle:
        obj = None
        kennung = kern.gov_kennung(place)
        if kennung:
            obj = fen.quelle.objekt(kennung)
    if obj is not None and obj.lat and obj.lon:
        place = kern.Place()
        place.set_latitude(str(obj.lat))
        place.set_longitude(str(obj.lon))
        punkt = frueh.lage(place)
        if punkt:
            return punkt, _("Location according to GOV.")
    plan.meldung.set_text(_("Looking up the location in Wikipedia …"))
    process_pending_events()
    funde, eindeutig = fen.lagen(place)
    if funde and not eindeutig:
        nummer = fen._auswahl(
            _("Which place is it?"),
            [(_("Article"), 260), (_("Description"), 400), (_("Latitude", "field label"), 80), (_("Longitude", "field label"), 80)],
            [[t, text, "%.2f" % b, "%.2f" % l] for t, text, b, l in funde],
            _("Use this one"),
        )
        funde = [] if nummer is None else [funde[nummer]]
    if funde:
        return funde[0][2:], _("Location according to the Wikipedia article “%s”.") % funde[0][0]
    # ersatzweise der nächste Oberort mit Koordinaten
    for handle in frueh.bezugsorte(db, fen.place)[0]:
        oben = kern.ort(db, handle)
        if frueh.lage(oben):
            return frueh.lage(oben), _(
                "Has no coordinates of its own, so the location of “%s” applies."
            ) % (
                oben.get_name().get_value()
            )
    return None, ""


def _suche_stufen(fen, plan):
    """
    Herrschaften, Klöster und Ämter des Ortes aus den angehakten Webseiten. Bleibt bis zum
    Schließen des Fensters gemerkt, damit der Reiter danach sofort aufgeht.
    """
    gemerkt = fen.zwischenstufen
    if fen.place in gemerkt:
        return gemerkt[fen.place]

    def melden(text):
        plan.meldung.set_text(_("Looking for dominions and offices near %s …") % text)
        process_pending_events()

    seiten = {s: fen.netz[s] for s in fen.seiten_zuerst if s in fen.netz}
    ergebnis = stufen.Suche(fen.dbstate.db, kern.ort(fen.dbstate.db, fen.place), seiten, melden)
    if not ergebnis.fehler:
        gemerkt[fen.place] = ergebnis
    return ergebnis


def _frage_stufe(eltern, ortsname, stufe=None):
    """Name und Jahre einer Herrschaft erfragen; Stufe oder None"""
    dialog = Gtk.Dialog(
        title=_("Change years") if stufe else _("Enter dominion or office"),
        transient_for=eltern, modal=True,
    )  # fmt: skip
    dialog.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
    dialog.add_button(_("Suggest"), Gtk.ResponseType.OK)
    dialog.set_default_response(Gtk.ResponseType.OK)
    gitter = Gtk.Grid(row_spacing=8, column_spacing=8, border_width=12)
    felder = []
    for zeile, (text, wert, hinweis) in enumerate((
        (_("“%s” belonged to:") % ortsname, stufe.name if stufe else "", _("for example Herrschaft Joslowitz")),
        (_("from the year:"), str(stufe.von or "") if stufe else "", _("empty if unknown")),
        (_("to the year:"), str(stufe.bis or "") if stufe else "", _("empty if unknown")),
    )):  # fmt: skip
        feld = Gtk.Entry(text=wert, placeholder_text=hinweis, activates_default=True)
        feld.set_width_chars(36 if not zeile else 22)
        feld.set_sensitive(bool(zeile) or stufe is None)
        gitter.attach(Gtk.Label(label=text, xalign=0), 0, zeile, 1, 1)
        gitter.attach(feld, 1, zeile, 1, 1)
        felder.append(feld)
    meldung = Gtk.Label(xalign=0)
    gitter.attach(meldung, 0, 3, 2, 1)
    dialog.get_content_area().add(gitter)
    dialog.show_all()
    try:
        while dialog.run() == Gtk.ResponseType.OK:
            name, von, bis = (" ".join(f.get_text().split()) for f in felder)
            if not name:
                meldung.set_text(_("Please enter a name."))
            elif any(j and not (j.isdigit() and 1 <= int(j) <= stufen.LETZTES) for j in (von, bis)):
                meldung.set_text(_("Please enter only years up to %d.") % stufen.LETZTES)
            elif von and bis and int(von) > int(bis):
                meldung.set_text(_("The first year is after the last one."))
            else:
                von, bis = int(von) if von else None, int(bis) if bis else None
                if stufe is None:
                    return stufen.Stufe(name, von, bis, "", None)
                if (von, bis) != (stufe.von, stufe.bis):
                    stufe.von, stufe.bis = von, bis
                    stufe.hinweis = _("Years changed by you.")
                return stufe
        return None
    finally:
        dialog.destroy()


def zeige(fen, plan, rueckgaengig, spitze=None):
    """
    Vorschläge suchen, zeigen und Angehaktes übernehmen. spitze: Handle eines obersten
    Ortes, für den nur die Zeit ohne Oberort zählt (siehe oh_spitze).
    """
    db, stand = fen.dbstate.db, fen.place
    fen.inhalt.set_sensitive(False)
    fehler, zwischen = "", None
    try:
        punkt, herkunft = _punkt(fen, kern.ort(db, stand), plan)
        if punkt and not spitze:
            zwischen = _suche_stufen(fen, plan)
    except kern.GovFehler as err:
        punkt, herkunft, fehler = None, "", _("The query did not work: %s") % err
    finally:
        fen.inhalt.set_sensitive(True)
        plan.meldung.set_text("")
    if fen._signal is None or fen.dbstate.db is not db or fen.place != stand:
        return  # Fenster oder Ort während der Abfrage gewechselt
    if punkt is None:
        fen._fehler(
            _("Location unknown"),
            _(
                "The historical map needs coordinates (latitude and longitude) for the "
                "place. Enter them with “Edit place” or assign the place on the “Build from "
                "GOV” tab. "
            ) + fehler,
        )
        return
    def bezug():
        orte, ziel = frueh.bezugsorte(db, fen.place)
        if spitze and kern.ort(db, spitze):
            return [h for h in orte if h != spitze] + [spitze], spitze
        return orte, ziel

    orte, ziel = bezug()
    fein, suche = False, None
    while True:
        if suche is None:
            suche = frueh.Suche(
                db, ziel, punkt, fein, getrennt=fen.merker.getrennt,
                nur=fen.spitzen.get(ziel) if ziel == spitze else None,
                unten=fen.place, stufen=zwischen.stufen if zwischen else (),
            )
            suche.zwischen = zwischen
        dialog, wahl, haken = baue(fen, suche, orte, herkunft, fein)
        antwort = dialog.run()
        ziel, fein = wahl.get_active_id() or ziel, haken.get_active()
        dialog.destroy()
        if antwort == NEU:
            suche = None
        elif antwort == KLAEREN:
            if fen._klaere(suche, plan):
                orte, sonst = bezug()
                ziel = ziel if ziel in orte else sonst
                suche = None
        elif antwort == EIGENE:
            stufe = _frage_stufe(
                fen.window, kern.ort(db, fen.place).get_name().get_value(), suche.aendern
            )
            if stufe is not None:
                if stufe not in zwischen.stufen:
                    zwischen.stufen.append(stufe)
                suche = None
        elif antwort == SELBST:
            oben = fen._waehle_ort()
            hindernis = oben and suche.eigener(oben.handle)
            if hindernis:
                fen._fehler(_("Not possible"), hindernis)
        else:
            break
    if antwort == WIKIPEDIA:
        fen.inhalt.set_current_page(1)
        fen._netz_suchen(None)
    elif antwort == Gtk.ResponseType.OK:
        geaendert, neu = rueckgaengig.ausfuehren(
            db, _("Before 1806 for %s") % kern.bezeichnung(suche.ort), suche.ausfuehren
        )
        fen.auffrischen()
        plan.meldung.set_text(
            _("%d %s applied, %d %s created. You can go back with “Undo” at the top right.")
            % (
                geaendert, _("entry") if geaendert == 1 else _("entries"),
                neu, _("place", "one") if neu == 1 else _("places"),
            )
            + _rest(db, suche, fen.place)
        )  # fmt: skip
        return True
    return False


def _rest(db, suche, wurzel):
    """Ein Satz zu den Lücken, die nach dem Übernehmen noch da sind"""
    offen = vorschau.luecken(db, wurzel, suche.handle)
    if not offen:
        return _(" The hierarchy has no more gaps.")
    text = ", ".join(
        "%s %s" % (kern.ort(db, l.ort).get_name().get_value(), l.zeit())
        for l in offen[:ZEILEN]
    )
    return _(" Still open: %s%s.") % (text, " …" if len(offen) > ZEILEN else "")


def _lies_nach(fen, suche, orte, vorschlag, meldung):
    """Zur Stelle im Artikel, die vom Ort und der Zeit des Vorschlags handelt"""
    db = fen.dbstate.db
    von, bis = (
        kern.datetime.date.fromordinal(int(max(1, tag))).year for tag in vorschlag.teil
    )
    nah = stelle.ortsnamen(suche.ort) + stelle.ortsnamen(kern.ort(db, fen.place))
    weitere = [n for h in orte for n in stelle.ortsnamen(kern.ort(db, h))]
    fen._lies_nach(meldung, vorschlag.adresse, nah, von, bis, weitere)


def _passe_an(fen, dialog, bild):
    """Fenster so groß wie das Diagramm, höchstens 90 % des Bildschirms"""
    flaeche = fen.window.get_window()
    anzeige = fen.window.get_display()
    if flaeche:
        schirm = anzeige.get_monitor_at_window(flaeche).get_workarea()
    else:
        schirm = (anzeige.get_primary_monitor() or anzeige.get_monitor(0)).get_workarea()
    rest = dialog.get_child().get_preferred_height_for_width(860)[1]
    dialog.set_default_size(
        min(max(860, bild.wunschbreite() + 50), int(schirm.width * 0.9)),
        min(max(RAHMEN, rest + bild.wunschhoehe()), int(schirm.height * 0.9)),
    )


def _ohne_stufen(zwischen, name):
    """Was die Suche nach Herrschaften ergab, wenn es keinen Vorschlag gibt"""
    if zwischen.fehler:
        return _("The search did not work completely: %s") % " ".join(dict.fromkeys(zwischen.fehler))
    if not zwischen.quellen:
        return _("No website for searching is checked in the settings.")
    if zwischen.stufen:
        return _("Everything found is already in Gramps.")
    gelesen = ", ".join(_("“%s”") % a.titel for a in zwischen.gelesen[:3])
    return _(
        "%s no dominion and no administrative office with a year for “%s”. If you know more, "
        "then use “%s”."
    ) % (
        _("Read: %s. There is") % gelesen if gelesen else _("On the websites there is"), name,
        _("Enter dominion yourself …"),
    )  # fmt: skip


def baue(fen, suche, orte, herkunft, fein):
    """(Dialog, Auswahl des Ortes, Haken für kleine Herrschaften)"""
    db = fen.dbstate.db
    zwischen = getattr(suche, "zwischen", None)
    suche.aendern = None
    dialog = Gtk.Dialog(
        title=_("Before 1806 for “%s”") % kern.ort(db, fen.place).get_name().get_value(),
        transient_for=fen.window, modal=True,
    )  # fmt: skip
    dialog.add_button(_("Search Wikipedia and websites"), WIKIPEDIA)
    if zwischen is not None:
        dialog.add_button(_("Enter dominion yourself …"), EIGENE).set_tooltip_text(
            _("If you know from a book or a document what the place belonged to")
        )
    if suche.leer:
        dialog.add_button(_("Choose enclosing place yourself …"), SELBST).set_tooltip_text(
            _("Set an existing place from Gramps for the period without information (%s)")
            % lueckensuche.zeiten(suche.leer)
        )
    dialog.add_button(_("Close"), Gtk.ResponseType.CANCEL)
    ok = dialog.add_button(_("Apply checked ones"), Gtk.ResponseType.OK)
    kopf, box, unten = fen._seite(), fen._seite(), fen._seite()
    kaesten = {}  # Vorschlag -> Kästchen in der Liste

    def absatz(text, fett=False, klein=False, box=box):
        zeile = fen._text()
        zeile.set_max_width_chars(95)
        text = html.escape(text)
        zeile.set_markup(
            "<b>%s</b>" % text if fett else "<small>%s</small>" % text if klein else text
        )
        box.pack_start(zeile, False, False, 4 if fett else 0)

    absatz(_("What did the place belong to until the year %d?") % suche.letztes, True, box=kopf)
    wahl = Gtk.ComboBoxText()
    for handle in orte:
        wahl.append(handle, kern.bezeichnung(kern.ort(db, handle)))
    wahl.set_active_id(suche.handle)
    wahl.set_tooltip_text(
        _(
            "For an enclosing place such as “Mähren” the entries also apply to all other "
            "places in it."
        )
    )
    wahl.connect("changed", lambda _w: dialog.response(NEU))
    haken = Gtk.CheckButton(label=_("Also smaller dominions within a realm"))
    haken.set_active(fein)
    haken.set_tooltip_text(
        _(
            "For example the Kingdom of Bohemia in the Holy Roman Empire. The map is much "
            "less accurate here, please check very carefully."
        )
    )
    haken.connect("toggled", lambda _h: dialog.response(NEU))
    kuerzen = Gtk.CheckButton(label=_("Shorten long names"))
    kuerzen.set_active(namen.KUERZEN)
    kuerzen.set_tooltip_text(
        _(
            "New places are then called “Kgr. Böhmen” or “HRR”. The full name is kept as an "
            "additional name of the place. For existing places use “Shorten names …” on the "
            "“Check hierarchy” tab."
        )
    )
    kopf.pack_start(fen._zeile(fen._text(_("Enter realms at:")), wahl, haken, kuerzen), False, False, 0)
    absatz(
        _(
            "The map is coarse and contains errors. That is why nothing is checked in "
            "advance. Check every suggestion before you apply it. "
        ) + herkunft,
        klein=True, box=kopf,
    )  # fmt: skip
    pause = suche.unterbrochen(fen.place)
    if pause:
        absatz(
            _(
                "Caution: In the period %s there is no path in Gramps from “%s” to “%s”. "
                "Entries there then have no effect for your place."
            )
            % (
                lueckensuche.zeiten(pause),
                kern.ort(db, fen.place).get_name().get_value(), suche.name,
            ),
            box=kopf,
        )  # fmt: skip

    def zaehle():
        anzahl = len(suche.gewaehlt())
        ok.set_label(_("Apply checked ones (%d)") % anzahl)
        ok.set_sensitive(anzahl > 0)

    # Lücken, an denen auch alle Vorschläge zusammen nichts ändern
    bleibt = vorschau.luecken(
        vorschau.probiere(suche, suche.vorschlaege), fen.place, suche.handle, fen.verwendung
    )
    ziele, stand = {}, {"wartet": False}

    def zeichne():
        """Diagramm und Abgleich nach den Haken richten"""
        knoten, kanten, neu = vorschau.diagramm(suche, fen.place, bleibt)
        ziele.clear()
        ziele.update(neu)
        bild.setze(knoten, kanten, fen.place)
        an = [v for v in suche.vorschlaege if v.aktion.an]
        offen = vorschau.luecken(
            vorschau.probiere(suche, an), fen.place, suche.handle, fen.verwendung
        )
        titel = _("Comparison with your data (existing and checked, until today): ")
        if not offen:
            text = _("<b>%sNo gap left.</b>") % titel
        else:
            zeilen = vorschau.abgleich(suche, offen)
            text = _("<b>%s%d %s left</b>\n<small>%s</small>") % (
                titel, len(zeilen), _("Gap") if len(zeilen) == 1 else _("gaps"),
                "\n".join("• " + html.escape(z) for z in zeilen),
            )  # fmt: skip
        ergebnis.set_markup(text)
        zaehle()

    def umschalten(kasten, vorschlag):
        vorschlag.aktion.an = kasten.get_active()
        if not stand["wartet"]:
            zeichne()

    def setze(vorschlaege, an):
        """Mehrere Haken auf einmal, danach nur einmal zeichnen"""
        stand["wartet"] = True
        for v in vorschlaege:
            if v.aktion.tun:
                kaesten[v].set_active(an)
        stand["wartet"] = False
        zeichne()

    def klaere(vorschlag):
        suche.klaeren = vorschlag.unklar
        dialog.response(KLAEREN)

    def bei_zeile(zeile):
        daten = zeile.daten
        if isinstance(daten, kern.Luecke):
            if daten.ort == suche.handle and daten.art == "oberort" and suche.leer:
                dialog.response(SELBST)
            else:
                meldung.set_text(vorschau.abgleich(suche, [daten])[0])
        elif daten.aktion.tun:
            setze([daten], not daten.aktion.an)
        elif daten.unklar:
            klaere(daten)

    def bei_ort(schluessel, _rechteck):
        if isinstance(schluessel, tuple):  # Kasten „Lücke“
            for _von, nach, zeilen in bild.kanten:
                if nach == schluessel:
                    bei_zeile(zeilen[0])
                    return
        gruppe = ziele.get(schluessel, [])
        waehlbar = [v for v in gruppe if v.aktion.tun]
        if waehlbar:
            setze(waehlbar, not all(v.aktion.an for v in waehlbar))
        elif gruppe and gruppe[0].unklar:
            klaere(gruppe[0])

    bild = Diagramm(bei_ort=bei_ort, bei_zeile=bei_zeile)

    def kuerze(kasten):
        fen.setze_kuerzen(kasten.get_active())
        zeichne()

    kuerzen.connect("toggled", kuerze)
    dialog.kuerzen = kuerzen
    bild.widget.set_size_request(-1, 200)
    meldung = fen._text()
    ergebnis = fen._text()
    ergebnis.set_max_width_chars(110)

    def aendere(vorschlag):
        suche.aendern = vorschlag.stufe
        dialog.response(EIGENE)

    dazwischen = [v for v in suche.vorschlaege if v.zwischen]
    dazwischen.sort(key=lambda v: (v.aktion.handle != fen.place, v.teil[0]))
    gruppen = [(_("Dominions, monasteries and offices between place and country"), dazwischen)]
    for aendert, titel in (
        (False, _("Great realms: missing in Gramps")),
        (True, _("Great realms: different from what is now in Gramps")),
    ):
        gruppen.append(
            (titel, [v for v in suche.vorschlaege if v.aendert == aendert and not v.zwischen])
        )
    for titel, gruppe in gruppen:
        if gruppe:
            absatz(titel, True)
        if gruppe is dazwischen and gruppe:
            absatz(
                _(
                    "Read in the articles, the sentence is shown with it. If a year is "
                    "missing or only assumed, you can change it. If you check several for "
                    "the same period, the smaller territory applies, or the later one if "
                    "they are of equal size."
                ),
                klein=True,
            )
        elif gruppe is dazwischen and zwischen is not None:
            absatz(titel, True)
            absatz(_ohne_stufen(zwischen, kern.ort(db, fen.place).get_name().get_value()))
        for vorschlag in gruppe:
            text = fen._text()
            text.set_max_width_chars(85)
            text.set_markup(
                "%s\n<small>%s</small>"
                % (html.escape(vorschlag.text), html.escape(vorschlag.grund))
            )
            kasten = Gtk.CheckButton()
            kasten.add(text)
            kasten.set_active(vorschlag.aktion.an)
            kasten.set_sensitive(vorschlag.aktion.tun is not None)
            kasten.connect("toggled", umschalten, vorschlag)
            kaesten[vorschlag] = kasten
            reihe = Gtk.Box(spacing=8)
            reihe.pack_start(kasten, True, True, 0)
            if vorschlag.adresse:
                fundstelle = fen._text()
                fundstelle.set_max_width_chars(95)
                fundstelle.set_margin_start(28)
                fundstelle.set_no_show_all(True)  # erscheint erst nach dem Klick
                knopf = fen._knopf(
                    _("Read up"),
                    lambda _k, v=vorschlag, f=fundstelle: _lies_nach(fen, suche, orte, v, f),
                    _(
                        "Opens Wikipedia at the passage that says something about the place "
                        "or this period. The browser highlights the sentence in color"
                    ),
                )
                knopf.set_valign(Gtk.Align.START)
                reihe.pack_start(knopf, False, False, 0)
            if vorschlag.stufe is not None:
                knopf = fen._knopf(_("Change years …"), lambda _k, v=vorschlag: aendere(v))
                knopf.set_valign(Gtk.Align.START)
                reihe.pack_start(knopf, False, False, 0)
            if vorschlag.unklar:
                fen._klaer_knopf(reihe, suche, vorschlag, dialog, KLAEREN)
            box.pack_start(reihe, False, False, 2)
            if vorschlag.adresse:
                box.pack_start(fundstelle, False, False, 0)
    if not any(not v.zwischen for v in suche.vorschlaege):
        absatz(_("The map has no suggestion here that is not already in Gramps."))
    if suche.stimmt:
        absatz(
            _("Already matches Gramps: %s.")
            % lueckensuche.zeiten(lueckensuche._vereint(suche.stimmt)),
            klein=True,
        )
    if suche.leer:
        absatz(_("No information"), True)
        absatz(
            _(
                "For %s the map shows no realm here. Often tribes without a fixed state "
                "lived there, or nothing has been handed down. If you know more, then "
                "“Choose enclosing place yourself …”."
            ) % lueckensuche.zeiten(suche.leer)
        )
    quelle = Gtk.Box(spacing=8)
    text = fen._text()
    text.set_max_width_chars(85)
    text.set_markup("<small>%s</small>" % html.escape(frueh.NENNUNG))
    quelle.pack_start(text, True, True, 0)
    knopf = fen._knopf(_("To the source"), lambda _k: display_url(frueh.ADRESSE))
    knopf.set_valign(Gtk.Align.START)
    quelle.pack_start(knopf, False, False, 0)
    legende = fen._text()
    legende.set_max_width_chars(110)
    legende.set_markup(
        _(
            "<small>Green: missing in Gramps. Blue: different from what is now in Gramps. "
            "Gray: already in Gramps. Orange: please clarify. ⚠: check very carefully, the "
            "explanation appears when you point at it. Clicking a small box selects a "
            "period, clicking a territory selects all its periods.</small>"
        )
    )
    knoepfe = fen._zeile(
        fen._knopf(
            _("Check everything missing"),
            lambda _k: setze([v for v in suche.vorschlaege if not v.aendert and not v.zwischen], True),
            _(
                "Checks all missing realms. Dominions and offices are chosen one by one, "
                "because you should check the sentence and the years there"
            ),
        ),
        fen._knopf(_("Check nothing"), lambda _k: setze(suche.vorschlaege, False)),
    )
    for text, tun in (
        (_("Show all", "button"), lambda _k: bild.alles_zeigen()),
        ("+", lambda _k: bild.vergroessern(1.2)),
        ("−", lambda _k: bild.vergroessern(1 / 1.2)),
    ):
        knoepfe.pack_end(fen._knopf(text, tun), False, False, 0)
    seite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    seite.set_border_width(6)
    seite.pack_start(legende, False, False, 0)
    seite.pack_start(bild.widget, True, True, 0)
    seite.pack_start(meldung, False, False, 0)
    seite.pack_start(knoepfe, False, False, 0)
    rahmen = Gtk.ScrolledWindow()
    rahmen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    rahmen.add(box)
    buch = Gtk.Notebook()
    buch.append_page(seite, Gtk.Label(label=_("Flowchart")))
    buch.append_page(rahmen, Gtk.Label(label=_("List with explanations")))
    # feste Höhe: sonst verschiebt sich beim Anhaken das Diagramm unter der Maus
    ergebnis.set_valign(Gtk.Align.START)
    platz = Gtk.ScrolledWindow()
    platz.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    platz.set_size_request(-1, 105)
    platz.add(ergebnis)
    unten.pack_start(platz, False, False, 0)
    unten.pack_start(quelle, False, False, 0)
    inhalt = dialog.get_content_area()
    inhalt.pack_start(kopf, False, False, 0)
    inhalt.pack_start(buch, True, True, 0)
    inhalt.pack_start(unten, False, False, 0)
    zeichne()
    inhalt.show_all()
    _passe_an(fen, dialog, bild)
    dialog.bild = bild
    dialog.ergebnis = ergebnis
    dialog.show_all()
    return dialog, wahl, haken
