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
            return punkt, "Lage laut GOV."
    plan.meldung.set_text("Suche die Lage in Wikipedia …")
    process_pending_events()
    funde, eindeutig = fen.lagen(place)
    if funde and not eindeutig:
        nummer = fen._auswahl(
            "Welcher Ort ist es?",
            [("Artikel", 260), ("Beschreibung", 400), ("Breite", 80), ("Länge", 80)],
            [[t, text, "%.2f" % b, "%.2f" % l] for t, text, b, l in funde],
            "Diesen nehmen",
        )
        funde = [] if nummer is None else [funde[nummer]]
    if funde:
        return funde[0][2:], "Lage laut Wikipedia-Artikel „%s“." % funde[0][0]
    # ersatzweise der nächste Oberort mit Koordinaten
    for handle in frueh.bezugsorte(db, fen.place)[0]:
        oben = kern.ort(db, handle)
        if frueh.lage(oben):
            return frueh.lage(oben), "Ohne eigene Koordinaten, darum gilt die Lage von „%s“." % (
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
        plan.meldung.set_text("Suche Herrschaften und Ämter bei %s …" % text)
        process_pending_events()

    seiten = {s: fen.netz[s] for s in fen.seiten_zuerst if s in fen.netz}
    ergebnis = stufen.Suche(fen.dbstate.db, kern.ort(fen.dbstate.db, fen.place), seiten, melden)
    if not ergebnis.fehler:
        gemerkt[fen.place] = ergebnis
    return ergebnis


def _frage_stufe(eltern, ortsname, stufe=None):
    """Name und Jahre einer Herrschaft erfragen; Stufe oder None"""
    dialog = Gtk.Dialog(
        title="Jahre ändern" if stufe else "Herrschaft oder Amt eintragen",
        transient_for=eltern, modal=True,
    )  # fmt: skip
    dialog.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
    dialog.add_button("Vorschlagen", Gtk.ResponseType.OK)
    dialog.set_default_response(Gtk.ResponseType.OK)
    gitter = Gtk.Grid(row_spacing=8, column_spacing=8, border_width=12)
    felder = []
    for zeile, (text, wert, hinweis) in enumerate((
        ("„%s“ gehörte zu:" % ortsname, stufe.name if stufe else "", "zum Beispiel Herrschaft Joslowitz"),
        ("vom Jahr:", str(stufe.von or "") if stufe else "", "leer, wenn unbekannt"),
        ("bis zum Jahr:", str(stufe.bis or "") if stufe else "", "leer, wenn unbekannt"),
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
                meldung.set_text("Bitte einen Namen eintragen.")
            elif any(j and not (j.isdigit() and 1 <= int(j) <= stufen.LETZTES) for j in (von, bis)):
                meldung.set_text("Bitte nur Jahreszahlen bis %d eintragen." % stufen.LETZTES)
            elif von and bis and int(von) > int(bis):
                meldung.set_text("Das erste Jahr liegt nach dem letzten.")
            else:
                von, bis = int(von) if von else None, int(bis) if bis else None
                if stufe is None:
                    return stufen.Stufe(name, von, bis, "", None)
                if (von, bis) != (stufe.von, stufe.bis):
                    stufe.von, stufe.bis = von, bis
                    stufe.hinweis = "Jahre von dir geändert."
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
        punkt, herkunft, fehler = None, "", "Die Abfrage hat nicht geklappt: %s" % err
    finally:
        fen.inhalt.set_sensitive(True)
        plan.meldung.set_text("")
    if fen._signal is None or fen.dbstate.db is not db or fen.place != stand:
        return  # Fenster oder Ort während der Abfrage gewechselt
    if punkt is None:
        fen._fehler(
            "Lage unbekannt",
            "Für die Geschichtskarte braucht der Ort Koordinaten (Breite und Länge). Trage "
            "sie mit „Ort bearbeiten“ ein oder ordne den Ort im Reiter „Aus GOV aufbauen“ "
            "zu. " + fehler,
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
                fen._fehler("Geht nicht", hindernis)
        else:
            break
    if antwort == WIKIPEDIA:
        fen.inhalt.set_current_page(1)
        fen._netz_suchen(None)
    elif antwort == Gtk.ResponseType.OK:
        geaendert, neu = rueckgaengig.ausfuehren(
            db, "Zeit vor 1806 bei %s" % kern.bezeichnung(suche.ort), suche.ausfuehren
        )
        fen.auffrischen()
        plan.meldung.set_text(
            "%d %s übernommen, %d %s neu angelegt. Zurück geht es mit „Rückgängig“ oben "
            "rechts."
            % (
                geaendert, "Eintrag" if geaendert == 1 else "Einträge",
                neu, "Ort" if neu == 1 else "Orte",
            )
            + _rest(db, suche, fen.place)
        )  # fmt: skip
        return True
    return False


def _rest(db, suche, wurzel):
    """Ein Satz zu den Lücken, die nach dem Übernehmen noch da sind"""
    offen = vorschau.luecken(db, wurzel, suche.handle)
    if not offen:
        return " Die Hierarchie hat keine Lücken mehr."
    text = ", ".join(
        "%s %s" % (kern.ort(db, l.ort).get_name().get_value(), l.zeit())
        for l in offen[:ZEILEN]
    )
    return " Noch offen: %s%s." % (text, " …" if len(offen) > ZEILEN else "")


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
        return "Die Suche hat nicht ganz geklappt: %s" % " ".join(dict.fromkeys(zwischen.fehler))
    if not zwischen.quellen:
        return "In den Einstellungen ist keine Webseite zum Suchen angehakt."
    if zwischen.stufen:
        return "Alles Gefundene steht schon in Gramps."
    gelesen = ", ".join("„%s“" % a.titel for a in zwischen.gelesen[:3])
    return "%s für „%s“ keine Herrschaft und kein Amt mit Jahr. Weißt du mehr, dann „%s“." % (
        "Gelesen: %s. Dort steht" % gelesen if gelesen else "Die Webseiten nennen", name,
        "Herrschaft selbst eintragen …",
    )  # fmt: skip


def baue(fen, suche, orte, herkunft, fein):
    """(Dialog, Auswahl des Ortes, Haken für kleine Herrschaften)"""
    db = fen.dbstate.db
    zwischen = getattr(suche, "zwischen", None)
    suche.aendern = None
    dialog = Gtk.Dialog(
        title="Zeit vor 1806 bei „%s“" % kern.ort(db, fen.place).get_name().get_value(),
        transient_for=fen.window, modal=True,
    )  # fmt: skip
    dialog.add_button("In Wikipedia und Webseiten suchen", WIKIPEDIA)
    if zwischen is not None:
        dialog.add_button("Herrschaft selbst eintragen …", EIGENE).set_tooltip_text(
            "Wenn du aus einem Buch oder einer Urkunde weißt, wozu der Ort gehörte"
        )
    if suche.leer:
        dialog.add_button("Oberort selbst wählen …", SELBST).set_tooltip_text(
            "Für die Zeit ohne Angabe (%s) einen vorhandenen Ort aus Gramps setzen"
            % lueckensuche.zeiten(suche.leer)
        )
    dialog.add_button("Schließen", Gtk.ResponseType.CANCEL)
    ok = dialog.add_button("Angehaktes übernehmen", Gtk.ResponseType.OK)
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

    absatz("Wozu gehörte der Ort bis zum Jahr %d?" % suche.letztes, True, box=kopf)
    wahl = Gtk.ComboBoxText()
    for handle in orte:
        wahl.append(handle, kern.bezeichnung(kern.ort(db, handle)))
    wahl.set_active_id(suche.handle)
    wahl.set_tooltip_text(
        "Bei einem Oberort wie „Mähren“ gelten die Einträge auch für alle anderen Orte darin."
    )
    wahl.connect("changed", lambda _w: dialog.response(NEU))
    haken = Gtk.CheckButton(label="Auch kleinere Herrschaften innerhalb eines Reiches")
    haken.set_active(fein)
    haken.set_tooltip_text(
        "Zum Beispiel Königreich Böhmen im Heiligen Römischen Reich. Hier ist die Karte "
        "deutlich ungenauer, bitte besonders gut prüfen."
    )
    haken.connect("toggled", lambda _h: dialog.response(NEU))
    kuerzen = Gtk.CheckButton(label="Lange Namen kürzen")
    kuerzen.set_active(namen.KUERZEN)
    kuerzen.set_tooltip_text(
        "Neue Orte heißen dann „Kgr. Böhmen“ oder „HRR“. Der ausgeschriebene Name bleibt "
        "als weiterer Name am Ort. Für vorhandene Orte gibt es „Namen kürzen …“ "
        "im Reiter „Hierarchie prüfen“."
    )
    kopf.pack_start(fen._zeile(fen._text("Reiche eintragen bei:"), wahl, haken, kuerzen), False, False, 0)
    absatz(
        "Die Karte ist grob und enthält Fehler. Darum ist nichts vorab angehakt. Prüfe jeden "
        "Vorschlag, bevor du ihn übernimmst. " + herkunft,
        klein=True, box=kopf,
    )  # fmt: skip
    pause = suche.unterbrochen(fen.place)
    if pause:
        absatz(
            "Achtung: In der Zeit %s führt in Gramps kein Weg von „%s“ zu „%s“. Einträge "
            "dort wirken dann nicht für deinen Ort."
            % (
                lueckensuche.zeiten(pause),
                kern.ort(db, fen.place).get_name().get_value(), suche.name,
            ),
            box=kopf,
        )  # fmt: skip

    def zaehle():
        anzahl = len(suche.gewaehlt())
        ok.set_label("Angehaktes übernehmen (%d)" % anzahl)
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
        titel = "Abgleich mit deinen Daten (Bestand und Angehaktes, bis heute): "
        if not offen:
            text = "<b>%sKeine Lücke mehr.</b>" % titel
        else:
            zeilen = vorschau.abgleich(suche, offen)
            text = "<b>%snoch %d %s</b>\n<small>%s</small>" % (
                titel, len(zeilen), "Lücke" if len(zeilen) == 1 else "Lücken",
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
    gruppen = [("Herrschaften, Klöster und Ämter zwischen Ort und Land", dazwischen)]
    for aendert, titel in (
        (False, "Große Reiche: fehlt in Gramps"),
        (True, "Große Reiche: anders als jetzt in Gramps"),
    ):
        gruppen.append(
            (titel, [v for v in suche.vorschlaege if v.aendert == aendert and not v.zwischen])
        )
    for titel, gruppe in gruppen:
        if gruppe:
            absatz(titel, True)
        if gruppe is dazwischen and gruppe:
            absatz(
                "Gelesen in den Artikeln, der Satz steht dabei. Fehlt ein Jahr oder ist es nur "
                "angenommen, kannst du es ändern. Hakst du mehrere für dieselbe Zeit an, gilt das "
                "kleinere Gebiet, bei gleich großen das spätere.",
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
                    "Nachlesen",
                    lambda _k, v=vorschlag, f=fundstelle: _lies_nach(fen, suche, orte, v, f),
                    "Öffnet Wikipedia an der Stelle, an der etwas über den Ort oder diese "
                    "Zeit steht. Der Browser markiert den Satz farbig",
                )
                knopf.set_valign(Gtk.Align.START)
                reihe.pack_start(knopf, False, False, 0)
            if vorschlag.stufe is not None:
                knopf = fen._knopf("Jahre ändern …", lambda _k, v=vorschlag: aendere(v))
                knopf.set_valign(Gtk.Align.START)
                reihe.pack_start(knopf, False, False, 0)
            if vorschlag.unklar:
                fen._klaer_knopf(reihe, suche, vorschlag, dialog, KLAEREN)
            box.pack_start(reihe, False, False, 2)
            if vorschlag.adresse:
                box.pack_start(fundstelle, False, False, 0)
    if not any(not v.zwischen for v in suche.vorschlaege):
        absatz("Die Karte hat hier keinen Vorschlag, der nicht schon in Gramps steht.")
    if suche.stimmt:
        absatz(
            "Stimmt schon mit Gramps überein: %s."
            % lueckensuche.zeiten(lueckensuche._vereint(suche.stimmt)),
            klein=True,
        )
    if suche.leer:
        absatz("Ohne Angabe", True)
        absatz(
            "Für %s zeigt die Karte hier kein Reich. Oft lebten dort Stämme ohne festen "
            "Staat, oder es ist nichts überliefert. Weißt du mehr, dann „Oberort selbst "
            "wählen …“." % lueckensuche.zeiten(suche.leer)
        )
    quelle = Gtk.Box(spacing=8)
    text = fen._text()
    text.set_max_width_chars(85)
    text.set_markup("<small>%s</small>" % html.escape(frueh.NENNUNG))
    quelle.pack_start(text, True, True, 0)
    knopf = fen._knopf("Zur Quelle", lambda _k: display_url(frueh.ADRESSE))
    knopf.set_valign(Gtk.Align.START)
    quelle.pack_start(knopf, False, False, 0)
    legende = fen._text()
    legende.set_max_width_chars(110)
    legende.set_markup(
        "<small>Grün: fehlt in Gramps. Blau: anders als jetzt in Gramps. Grau: steht schon "
        "in Gramps. Orange: bitte klären. ⚠: besonders gut prüfen, die Erklärung erscheint "
        "beim Daraufzeigen. Klick auf ein Kästchen wählt eine Zeit, Klick auf ein Gebiet "
        "alle seine Zeiten.</small>"
    )
    knoepfe = fen._zeile(
        fen._knopf(
            "Alles Fehlende anhaken",
            lambda _k: setze([v for v in suche.vorschlaege if not v.aendert and not v.zwischen], True),
            "Hakt alle fehlenden Reiche an. Herrschaften und Ämter wählst du einzeln, weil du "
            "dort den Satz und die Jahre prüfen solltest",
        ),
        fen._knopf("Nichts anhaken", lambda _k: setze(suche.vorschlaege, False)),
    )
    for text, tun in (
        ("Alles zeigen", lambda _k: bild.alles_zeigen()),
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
    buch.append_page(seite, Gtk.Label(label="Flussdiagramm"))
    buch.append_page(rahmen, Gtk.Label(label="Liste mit Erklärungen"))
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
