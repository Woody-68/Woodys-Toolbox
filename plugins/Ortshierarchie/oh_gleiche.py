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
Fenster „Gleichnamige Orte“: verschmelzen, getrennt lassen oder den gemeinten wählen.

Was der Nutzer entscheidet, bleibt in `ortshierarchie_gleiche.json` gespeichert, damit
dieselbe Frage nicht wiederkommt. Die Datei enthält nur Handles, keine Namen.
"""

import html
import json
import os

from gi.repository import Gtk

from gramps.gen.const import USER_DATA

import oh_kern as kern
import oh_umbenannt as umbenannt

DATEI = os.path.join(USER_DATA, "ortshierarchie_gleiche.json")
VERSCHMELZEN, GETRENNT, NEU = 1, 2, 3


class Merker:
    """Entscheidungen des Nutzers"""

    def __init__(self):
        self.oberste = set()  # Handles: hier fehlt kein Oberort
        self.namen = set()  # {(Handle, Name)}: Hauptname soll trotz dieses Fundes bleiben
        self.verschieden = set()  # {(Handle, Handle)}, jeweils geordnet
        try:
            with open(DATEI, encoding="utf-8") as datei:
                werte = json.load(datei)
            self.verschieden = {tuple(sorted(p)) for p in werte["verschieden"]}
            self.oberste = set(werte.get("oberste", ()))
            self.namen = {tuple(p) for p in werte.get("namen", ())}
            kern.GEWAEHLT.update({k: list(v) for k, v in werte["gewaehlt"].items()})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass  # noch nichts gespeichert oder unlesbar

    def sichern(self):
        try:
            with open(DATEI, "w", encoding="utf-8") as datei:
                json.dump(
                    {
                        "verschieden": sorted(self.verschieden),
                        "gewaehlt": kern.GEWAEHLT,
                        "oberste": sorted(self.oberste),
                        "namen": sorted(self.namen),
                    },
                    datei, indent=1,
                )  # fmt: skip
        except OSError:
            pass  # gilt dann nur, bis Gramps geschlossen wird

    def getrennt(self, eins, zwei):
        return tuple(sorted((eins, zwei))) in self.verschieden

    def trenne(self, handles):
        self.verschieden |= {
            tuple(sorted((a, b))) for a in handles for b in handles if a != b
        }
        self.sichern()

    def waehle(self, schluessel, handle):
        """Nur GOV-Kennungen und Reiche der Karte sind eindeutig genug zum Merken."""
        if schluessel and not schluessel.startswith("wiki:"):
            alte = [h for h in kern.GEWAEHLT.get(schluessel, []) if h != handle]
            kern.GEWAEHLT[schluessel] = [handle] + alte[:9]
            self.sichern()

    def name_bleibt(self, handle, namen):
        return any((handle, kern.norm(n)) in self.namen for n, _sprache in namen)

    def behalte_namen(self, handle, namen):
        self.namen |= {(handle, kern.norm(n)) for n, _sprache in namen}
        self.sichern()

    def vergiss_getrennte(self):
        self.verschieden.clear()
        self.sichern()


def urteil(db, eins, zwei):
    """(Text, sicher derselbe Ort, Verschmelzen möglich)"""
    p1, p2 = kern.ort(db, eins), kern.ort(db, zwei)
    if zwei in kern.vorfahren(db, eins) or eins in kern.vorfahren(db, zwei):
        return "Geht nicht: Einer der beiden Orte liegt im anderen.", False, False
    infos = {eins: p1, zwei: p2}
    eltern = {
        h: {r.ref for r in p.get_placeref_list() if kern.ort(db, r.ref)}
        for h, p in infos.items()
    }
    namen = {h: kern.ortsnamen(kern.ort(db, h)) for h in {eins, zwei}.union(*eltern.values())}
    kennungen = {h: kern.gov_kennung(p) for h, p in infos.items()}
    fund = kern._vergleiche(infos, namen, eltern, kennungen, eins, zwei)
    if fund:
        guete, grund = fund
        anfang = {
            kern.SICHER: "Sehr wahrscheinlich derselbe Ort",
            kern.WAHRSCHEINLICH: "Wahrscheinlich derselbe Ort",
        }.get(guete, "Unklar, bitte prüfen")
        return "%s: %s." % (anfang, grund), guete == kern.SICHER, True
    weite = kern.abstand_km(p1.lat, p1.long, p2.lat, p2.long)
    if None not in kennungen.values():
        grund = "verschiedene GOV-Kennungen"
    elif not kern.vertraeglich(p1.get_type(), p2.get_type()):
        grund = "andere Art von Ort"
    elif weite is not None and weite > 25:
        grund = "%d km entfernt" % round(weite)
    else:
        grund = "außer dem Namen stimmt nichts überein"
    return "Wahrscheinlich ein anderer Ort: %s." % grund, False, True


def gruppen(db, handles, merker):
    """Gleichnamige Orte unter 'handles', die derselbe sein könnten: [[Handle, …]]"""
    ergebnis = []
    for handle in handles:
        place = kern.ort(db, handle)
        if place is None:
            continue
        for gruppe in ergebnis:
            if all(
                kern.ortsnamen(place) & kern.ortsnamen(kern.ort(db, h))
                and kern.vertraeglich(place.get_type(), kern.ort(db, h).get_type())
                and not merker.getrennt(handle, h)
                and urteil(db, handle, h)[2]
                for h in gruppe
            ):
                gruppe.append(handle)
                break
        else:
            ergebnis.append([handle])
    return [g for g in ergebnis if len(g) > 1]


def beschreibung(db, handle):
    """Was den Ort von gleichnamigen unterscheidet"""
    place = kern.ort(db, handle)
    oben = [
        "%s (%s)"
        % (
            kern.ort(db, r.ref).get_name().get_value(),
            kern.kurz_datum(r.get_date_object()),
        )
        for r in place.get_placeref_list()
        if kern.ort(db, r.ref)
    ]
    text = "Gehört zu: " + (", ".join(oben[:4]) if oben else "kein Oberort eingetragen")
    if len(oben) > 4:
        text += " und %d weitere" % (len(oben) - 4)
    zahl, unten = 0, 0
    for klasse, _handle in db.find_backlink_handles(handle):
        if klasse == "Place":
            unten += 1
        else:
            zahl += 1
    text += "\n%d × verwendet, %d %s" % (
        zahl, unten, "Unterort" if unten == 1 else "Unterorte",
    )  # fmt: skip
    if place.lat and place.long:
        text += ", Lage %s / %s" % (place.lat, place.long)
    if kern.gov_kennung(place):
        text += ", GOV " + kern.gov_kennung(place)
    return text


class Fenster:
    """
    Zeigt die gleichnamigen Orte. `bleibt` ist der gewählte Ort, `weg` sind die
    angehakten, die darin aufgehen. 'zuordnen': es wird der gemeinte Ort gesucht.
    """

    def __init__(self, fen, handles, name, zuordnen, neu, ziel=None):
        self.db = fen.dbstate.db
        self.ziel = ziel  # mit der Maus darauf gezogen: Dieser soll bleiben
        self.handles = sorted(
            handles,
            key=lambda h: (
                kern.gov_kennung(kern.ort(self.db, h)) is None,
                -sum(1 for _x in self.db.find_backlink_handles(h)),
            ),
        )
        if ziel:
            self.handles.sort(key=lambda h: h != ziel)
        self.dialog = Gtk.Dialog(
            title="Orte zusammenführen" if ziel else "Gleichnamige Orte: %s" % name,
            transient_for=fen.window, modal=True,
        )  # fmt: skip
        self.dialog.set_default_size(820, 480)
        self.dialog.add_button("Abbrechen", Gtk.ResponseType.CANCEL)
        if neu:
            self.dialog.add_button("Keiner davon, neu anlegen", NEU)
        if not ziel:
            self.dialog.add_button(
                "Nicht verschmelzen, gewählten Ort nehmen" if zuordnen else "Nicht verschmelzen",
                GETRENNT,
            ).set_tooltip_text(
                "Alle Orte bleiben, wie sie sind."
                + ("" if zuordnen else " Der Hinweis erscheint für sie nicht mehr.")
            )
        self.ok = self.dialog.add_button("Verschmelzen", VERSCHMELZEN)
        box = fen._seite()
        kopf = fen._text()
        kopf.set_max_width_chars(90)
        kopf.set_markup(
            "<b>%s</b>\n%s"
            % (
                html.escape(
                    "Diese beiden Orte zusammenführen?"
                    if ziel
                    else "In Gramps gibt es „%s“ %d Mal. Ist das derselbe Ort?"
                    % (name, len(handles))
                ),
                "Wähle vorn den Ort, der %sbleiben soll. Hake an, was darin aufgehen soll: "
                "Ereignisse, Namen, Notizen und Zuordnungen gehen auf ihn über. Zurück geht "
                "es mit „Rückgängig“, solange Gramps offen ist."
                % ("gemeint ist und " if zuordnen else ""),
            )
        )
        box.pack_start(kopf, False, False, 4)
        self.waehler, self.haken, self.texte = {}, {}, {}
        erster = None
        for handle in self.handles:
            place = kern.ort(self.db, handle)
            text = fen._text()
            text.set_markup(
                "<b>%s</b>, %s\n<small>%s</small>"
                % (
                    html.escape(kern.bezeichnung(place)),
                    html.escape(str(place.get_type())),
                    html.escape(beschreibung(self.db, handle)),
                )
            )
            text.set_max_width_chars(80)
            waehler = Gtk.RadioButton.new_from_widget(erster)
            erster = erster or waehler
            waehler.add(text)
            box.pack_start(waehler, False, False, 2)
            haken = Gtk.CheckButton()
            meinung = fen._text()
            meinung.set_max_width_chars(80)
            haken.add(meinung)
            haken.set_margin_start(28)
            box.pack_start(haken, False, False, 0)
            self.waehler[handle], self.haken[handle] = waehler, haken
            self.texte[handle] = meinung
        for handle in self.handles:
            self.waehler[handle].connect("toggled", self._gewaehlt)
            self.haken[handle].connect("toggled", self._zaehle)
        rahmen = Gtk.ScrolledWindow()
        rahmen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        rahmen.add(box)
        self.dialog.get_content_area().pack_start(rahmen, True, True, 0)
        self._bewerte()
        self.dialog.show_all()

    @property
    def bleibt(self):
        return next(
            (h for h in self.handles if self.waehler[h].get_active()), self.handles[0]
        )

    @property
    def weg(self):
        return [
            h for h in self.handles if h != self.bleibt and self.haken[h].get_active()
        ]

    def _gewaehlt(self, knopf):
        if knopf.get_active():
            self._bewerte()

    def _bewerte(self):
        """Jeden Ort mit dem gewählten vergleichen; vorab angehakt nur Sicheres."""
        bleibt = self.bleibt
        for handle in self.handles:
            haken = self.haken[handle]
            if handle == bleibt:
                text, sicher, moeglich = "Dieser Ort bleibt.", False, False
            else:
                text, sicher, moeglich = urteil(self.db, bleibt, handle)
                if self.ziel and not moeglich and kern.trennbar(self.db, bleibt, handle):
                    moeglich = True
                    text = (
                        "Einer der beiden liegt im anderen. Diese Zuordnung entfällt dabei. "
                        "Bitte nur anhaken, wenn es wirklich derselbe Ort ist."
                    )
                elif self.ziel and moeglich:
                    sicher = True  # das Ziehen war schon die Auswahl
                if moeglich:
                    text = "Verschmelzen. " + text
            self.texte[handle].set_markup("<small>%s</small>" % html.escape(text))
            haken.set_active(sicher)
            haken.set_sensitive(moeglich)
        self._zaehle()

    def _zaehle(self, *_args):
        anzahl = len(self.weg)
        self.ok.set_label(
            "Angehakte verschmelzen (%d)" % anzahl if anzahl else "Angehakte verschmelzen"
        )
        self.ok.set_sensitive(anzahl > 0)


def gezogen(fen, weg, bleibt, merker, rueckgaengig):
    """
    Ein Ort wurde mit der Maus auf einen anderen gezogen: zeigen, was passiert, und erst
    nach der Bestätigung verschmelzen. Liefert die Meldung oder None beim Abbrechen.
    """
    db = fen.dbstate.db
    if weg == bleibt or rueckgaengig.laeuft or not kern.ort(db, weg) or not kern.ort(db, bleibt):
        return None
    wechsel = umbenannt.finde(db, bleibt, weg)
    if wechsel:
        return umbenannt.frage(fen, bleibt, weg, wechsel, merker, rueckgaengig)
    fenster = Fenster(fen, [bleibt, weg], "", False, False, bleibt)
    antwort = fenster.dialog.run()
    bleibt, andere = fenster.bleibt, fenster.weg
    fenster.dialog.destroy()
    if antwort != VERSCHMELZEN or not andere:
        return None
    return _verschmelze(fen, bleibt, andere, rueckgaengig, True)


def _verschmelze(fen, bleibt, weg, rueckgaengig, loesen=False):
    db = fen.dbstate.db
    paare = [kern.Paar(bleibt, h, kern.SICHER, "") for h in weg]
    for paar in paare:
        paar.loesen = loesen
    anzahl = rueckgaengig.ausfuehren(
        db,
        "Orte verschmolzen: %s" % kern.bezeichnung(kern.ort(db, bleibt)),
        lambda: kern.zusammenfuehren(fen.dbstate, paare),
    )
    if kern.ort(db, fen.place) is None:  # der gewählte Ort ist im anderen aufgegangen
        fen._setze_ort(kern.ort(db, bleibt))
    return "%d %s mit %s verschmolzen. Zurück geht es mit „Rückgängig“ oben rechts." % (
        anzahl, "Ort" if anzahl == 1 else "Orte", kern.bezeichnung(kern.ort(db, bleibt)),
    )  # fmt: skip


def klaere(fen, handles, name, merker, rueckgaengig, schluessel=None, neu=False):
    """
    Fragen und ausführen. Liefert (Art, Handle, Meldung): VERSCHMELZEN, GETRENNT oder
    NEU; None beim Abbrechen. Mit 'schluessel' geht es um eine Zuordnung.
    """
    db = fen.dbstate.db
    handles = [h for h in dict.fromkeys(handles) if kern.ort(db, h)]
    if len(handles) < 2 or rueckgaengig.laeuft:
        return None
    fenster = Fenster(fen, handles, name, schluessel is not None, neu)
    antwort = fenster.dialog.run()
    bleibt, weg = fenster.bleibt, fenster.weg
    fenster.dialog.destroy()
    if antwort == NEU:
        return NEU, None, ""
    if antwort == GETRENNT:
        if schluessel is None:
            merker.trenne(handles)
            return GETRENNT, bleibt, "Die Orte bleiben getrennt."
        merker.waehle(schluessel, bleibt)
        return GETRENNT, bleibt, "Verwendet wird %s, die Orte bleiben getrennt." % (
            kern.bezeichnung(kern.ort(db, bleibt))
        )
    if antwort != VERSCHMELZEN or not weg:
        return None
    meldung = _verschmelze(fen, bleibt, weg, rueckgaengig)
    merker.waehle(schluessel, bleibt)
    return VERSCHMELZEN, bleibt, meldung
