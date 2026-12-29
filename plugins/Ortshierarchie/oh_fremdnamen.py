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
"""Fenster „Namen in abgewählten Sprachen“: weitere Ortsnamen zum Anhaken und Entfernen."""

import html

from gi.repository import Gtk

from gramps.gen.db import DbTxn

import oh_kern as kern
import oh_sprachen as sprachen


def sprachname(kuerzel):
    kurz = sprachen.ISO.get(kuerzel.lower(), kuerzel.lower())
    return dict(sprachen.SPRACHEN).get(kurz, kuerzel)


def fremd(name):
    """Steht dieser Name in einer abgewählten Sprache? Ohne Sprachangabe weiß es niemand: nein"""
    sprache = (name.get_language() or "").strip()
    return bool(sprache) and not sprachen.erlaubt(sprache)


class Zeile:
    def __init__(self, place, name):
        self.handle, self.inhalt = place.handle, name.serialize()
        self.name, self.sprache = name.get_value(), sprachname(name.get_language())
        datum = name.get_date_object()
        self.zeit = "" if datum.is_empty() else kern.kurz_datum(datum)
        self.ort = "%s, %s" % (kern.bezeichnung(place), place.get_type())
        self.an = False  # Entfernen nie vorab


def suche(db):
    """([Zeile], [Ort, dessen Hauptname in einer abgewählten Sprache steht])"""
    zeilen, haupt = [], []
    if not sprachen.AUS:
        return zeilen, haupt
    for place in db.iter_places():
        zeilen += [Zeile(place, n) for n in place.get_alternative_names() if fremd(n)]
        if fremd(place.get_name()):
            haupt.append(kern.bezeichnung(place))
    zeilen.sort(key=lambda z: (kern.norm(z.ort), z.ort, z.sprache, z.name))
    return zeilen, sorted(haupt, key=kern.norm)


def entferne(db, zeilen):
    """Nur genau diese weiteren Namen; was inzwischen geändert wurde, bleibt"""
    je_ort, anzahl = {}, 0
    for zeile in zeilen:
        je_ort.setdefault(zeile.handle, []).append(zeile.inhalt)
    with DbTxn("Namen in abgewählten Sprachen entfernen", db) as trans:
        for handle, weg in je_ort.items():
            place = kern.ort(db, handle)
            if place is None:
                continue
            bleibt = []
            for name in place.get_alternative_names():
                if name.serialize() in weg:
                    weg.remove(name.serialize())
                    anzahl += 1
                else:
                    bleibt.append(name)
            if len(bleibt) < len(place.get_alternative_names()):
                place.set_alternative_names(bleibt)
                db.commit_place(place, trans)
    return anzahl


class Fenster:
    def __init__(self, fen):
        self.zeilen, haupt = suche(fen.dbstate.db)
        self.dialog = Gtk.Dialog(
            title="Namen in abgewählten Sprachen", transient_for=fen.window, modal=True
        )
        self.dialog.set_default_size(860, 560)
        self.dialog.add_button("Schließen", Gtk.ResponseType.CANCEL)
        self.ok = self.dialog.add_button("Angehakte entfernen", Gtk.ResponseType.OK)
        box = fen._seite()
        text = fen._text()
        text.set_max_width_chars(100)
        text.set_markup(
            "<b>Welche Namen sollen weg?</b>\n"
            + html.escape(
                "Hier stehen die weiteren Ortsnamen aus allen Orten, deren Sprache du unter "
                "„Einstellungen …“, Reiter „Sprachen“, abgewählt hast. Der Hauptname und Namen "
                "ohne Sprachangabe bleiben immer. Der Ort selbst wird nie gelöscht."
            )
        )
        box.pack_start(text, False, False, 0)
        box.pack_start(
            fen._zeile(
                fen._knopf("Alle anhaken", lambda _k: self._setze(True)),
                fen._knopf("Keine", lambda _k: self._setze(False)),
            ),
            False, False, 0,
        )  # fmt: skip
        rahmen, self.modell = fen._tabelle(
            [("Name", 210), ("Sprache", 110), ("Zeitraum", 120), ("Ort", 320)],
            haken=self._umschalten,
        )
        for z in self.zeilen:
            self.modell.append([False, True, z.name, z.sprache, z.zeit, z.ort])
        rahmen.set_shadow_type(Gtk.ShadowType.IN)
        box.pack_start(rahmen, True, True, 0)
        self.status = fen._text(self._stand(haupt))
        self.status.set_max_width_chars(100)
        box.pack_start(self.status, False, False, 0)
        self.dialog.get_content_area().pack_start(box, True, True, 0)
        self._zaehle()
        self.dialog.show_all()

    def _stand(self, haupt):
        if not sprachen.AUS:
            return (
                "Zurzeit sind alle Sprachen angehakt, darum ist die Liste leer. Wähle zuerst in den "
                "Einstellungen die Sprachen ab, die du nicht möchtest."
            )
        orte = len({z.handle for z in self.zeilen})
        text = "Keine solchen Namen gefunden."
        if self.zeilen:
            text = "%d %s an %d %s." % (
                len(self.zeilen), "Name" if len(self.zeilen) == 1 else "Namen",
                orte, "Ort" if orte == 1 else "Orten",
            )  # fmt: skip
        if haupt:
            text += " Hier ist schon der Hauptname in einer abgewählten Sprache, er bleibt: %s%s" % (
                ", ".join(haupt[:6]),
                " und %d weitere." % (len(haupt) - 6) if len(haupt) > 6 else ".",
            )
        return text

    def _zaehle(self):
        anzahl = sum(z.an for z in self.zeilen)
        self.ok.set_label("Angehakte entfernen (%d)" % anzahl)
        self.ok.set_sensitive(anzahl > 0)

    def _setze(self, an):
        for nummer, zeile in enumerate(self.zeilen):
            zeile.an = self.modell[nummer][0] = an
        self._zaehle()

    def _umschalten(self, modell, nummer):
        zeile = self.zeilen[nummer]
        zeile.an = modell[nummer][0] = not zeile.an
        self._zaehle()


def zeige(fen, rueckgaengig):
    """Fragen und ausführen; liefert die Meldung oder None"""
    if rueckgaengig.laeuft:
        return None
    fenster = Fenster(fen)
    antwort = fenster.dialog.run()
    auswahl = [z for z in fenster.zeilen if z.an]
    fenster.dialog.destroy()
    if antwort != Gtk.ResponseType.OK or not auswahl:
        return None
    db = fen.dbstate.db
    anzahl = rueckgaengig.ausfuehren(
        db, "Namen in abgewählten Sprachen entfernt", lambda: entferne(db, auswahl)
    )
    return "%d %s entfernt. Zurück geht es mit „Rückgängig“ oben rechts." % (
        anzahl, "Name" if anzahl == 1 else "Namen"
    )  # fmt: skip
