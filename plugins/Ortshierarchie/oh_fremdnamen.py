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

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.db import DbTxn

import oh_kern as kern
import oh_sprachen as sprachen

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext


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
    with DbTxn(_("Remove names in deselected languages"), db) as trans:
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
            title=_("Names in deselected languages"), transient_for=fen.window, modal=True
        )
        self.dialog.set_default_size(860, 560)
        self.dialog.add_button(_("Close"), Gtk.ResponseType.CANCEL)
        self.ok = self.dialog.add_button(_("Remove checked ones"), Gtk.ResponseType.OK)
        box = fen._seite()
        text = fen._text()
        text.set_max_width_chars(100)
        text.set_markup(
            _("<b>Which names should go?</b>\n")
            + html.escape(
                _(
                    "These are the additional place names from all places whose language you "
                    "have deselected under “Settings …”, “Languages” tab. The main name and "
                    "names without a language are always kept. The place itself is never "
                    "deleted."
                )
            )
        )
        box.pack_start(text, False, False, 0)
        box.pack_start(
            fen._zeile(
                fen._knopf(_("Check all"), lambda _k: self._setze(True)),
                fen._knopf(_("None"), lambda _k: self._setze(False)),
            ),
            False, False, 0,
        )  # fmt: skip
        rahmen, self.modell = fen._tabelle(
            [(_("Name"), 210), (_("Language"), 110), (_("Period", "interval"), 120), (_("Place"), 320)],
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
                _(
                    "All languages are checked at the moment, so the list is empty. First "
                    "uncheck the languages you do not want in the settings."
                )
            )
        orte = len({z.handle for z in self.zeilen})
        text = _("No such names found.")
        if self.zeilen:
            text = _("%d %s at %d %s.") % (
                len(self.zeilen), _("Name") if len(self.zeilen) == 1 else _("names"),
                orte, _("place", "one") if orte == 1 else _("places", "dative"),
            )  # fmt: skip
        if haupt:
            text += _(" Here the main name itself is in a deselected language, it is kept: %s%s") % (
                ", ".join(haupt[:6]),
                _(" and %d more.") % (len(haupt) - 6) if len(haupt) > 6 else ".",
            )
        return text

    def _zaehle(self):
        anzahl = sum(z.an for z in self.zeilen)
        self.ok.set_label(_("Remove checked ones (%d)") % anzahl)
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
        db, _("Removed names in deselected languages"), lambda: entferne(db, auswahl)
    )
    return _("%d %s removed. You can go back with “Undo” at the top right.") % (
        anzahl, _("Name") if anzahl == 1 else _("names")
    )  # fmt: skip
