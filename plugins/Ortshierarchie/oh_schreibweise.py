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
"""Richtiger Name statt Mundart oder Schreibfehler: Der alte Name bleibt am Ort erhalten."""

import html
import re

from gi.repository import Gtk

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import Note, NoteType, PlaceName

import oh_gleiche as gleiche
import oh_kern as kern

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

RICHTIG, WEITERER, ZUSAMMEN, LASSEN = "richtig", "weiterer", "zusammen", "lassen"
WAR = (  # (Knopf, Satz für die Notiz)
    (_("Dialect"), _("“%s” is a dialect name for “%s”.")),
    (_("Spelling in the source"), _("“%s” is the spelling in the source for “%s”.")),
    (_("Spelling mistake"), _("“%s” is a spelling mistake, correct is “%s”.")),
)


class Fund:
    """Gefundene Namen: [(Name, Sprache im GOV oder '')], Fundstelle in Worten, Adresse"""

    def __init__(self, namen=(), quelle="", adresse=""):
        self.namen, self.quelle, self.adresse = list(namen), quelle, adresse

    def sprache(self, name):
        return next((s for n, s in self.namen if kern.norm(n) == kern.norm(name)), "")


def aus_gov(place, hierarchie):
    """Fund, wenn das GOV keinen der Namen des Ortes kennt, sonst None"""
    obj = hierarchie.objekte[hierarchie.wurzel]
    if kern.ortsnamen(place) & {kern.norm(n[0]) for n in obj.namen}:
        return None
    moeglich = kern.sprachen.erlaubte([obj.hauptname(), *obj.namen])
    namen = {kern.norm(n[0]): (n[0], n[1] or "") for n in moeglich}
    return namen and Fund(namen.values(), "GOV", kern.gov_link(hierarchie.wurzel).get_path()) or None


def aus_artikeln(place, artikel, gesucht=""):
    """
    Fund, wenn kein Artikel über den Ort einen seiner Namen nennt, sonst None. gesucht:
    der eingetippte Name; er steht vorn, der Titel ist oft der heutige fremde Name.
    """
    artikel = [a for a in artikel if a.seite is not None]  # sonst ist der Titel kein Name
    muster = "|".join(re.escape(n) for n in kern.ortsnamen(place))
    if not artikel or not muster:
        return None
    for eintrag in artikel:
        if re.search(r"(?<!\w)(?:%s)(?!\w)" % muster, kern.norm(eintrag.titel + " " + eintrag.text)):
            return None
    name = re.sub(r"\s*\(.*\)$", "", artikel[0].titel).split("/")[0].strip()
    namen = {kern.norm(n): (n, "") for n in (gesucht, name) if n}
    namen = [e for n, e in namen.items() if n not in kern.ortsnamen(place)]
    return namen and Fund(namen, artikel[0].herkunft, artikel[0].link() or "") or None


def gleichnamige(db, handle):
    """{Name: [Handles]} aller anderen Orte"""
    ergebnis = {}
    for place in db.iter_places():
        if place.handle != handle:
            for name in kern.ortsnamen(place):
                ergebnis.setdefault(name, []).append(place.handle)
    return ergebnis


def notiztext(alt, neu, war, quelle, adresse):
    """Was am Ort vermerkt wird; war: Nummer in WAR oder None"""
    text = WAR[war][1] % (alt, neu) if war is not None else _("Additional name: “%s”.") % neu
    fund = ", ".join(t for t in (quelle, adresse) if t)
    return text + (_("\nReference: %s") % fund if fund else "")


def _notiere(db, place, text, trans):
    notiz = Note(text)
    notiz.set_type(NoteType.PLACE)
    place.add_note(db.add_note(notiz, trans))


def trage_ein(db, handle, neu, war, fund, adresse, rueckgaengig):
    """
    Namen eintragen, True wenn geändert. war: Nummer in WAR, der alte Name wird dann ein
    weiterer Name; None: der neue wird nur ein weiterer Name. Gelöscht wird kein Name.
    """
    place = kern.ort(db, handle)
    alt = place.get_name()
    if not neu or neu == alt.get_value():
        return False
    weitere = place.get_alternative_names()
    if war is None:
        if any(n.get_value() == neu for n in weitere):
            return False
        name = PlaceName()
        name.set_value(neu)
        name.set_language(kern.ISO.get(fund.sprache(neu), ""))
        place.add_alternative_name(name)
    else:
        # der Zeitraum gehört zum Ort, nicht zur Schreibweise: Er gilt für beide Namen
        name = PlaceName(alt)
        name.set_value(neu)
        name.set_language(kern.ISO.get(fund.sprache(neu), alt.get_language()))
        rest = [
            n
            for n in weitere
            if n.get_value() != neu or not n.get_date_object().is_equal(name.get_date_object())
        ]
        if alt.get_value() and not any(n.is_equal(alt) for n in rest):
            rest.insert(0, alt)
        place.set_alternative_names(rest)
        place.set_name(name)
        if place.get_title() == alt.get_value():
            place.set_title(neu)
    text = notiztext(alt.get_value(), neu, war, fund.quelle, adresse)

    def tun():
        with kern.DbTxn(_("Name of the place"), db) as trans:
            _notiere(db, place, text, trans)
            db.commit_place(place, trans)

    rueckgaengig.ausfuehren(db, _("Name of %s") % kern.bezeichnung(place), tun)
    return True


def fuehre_zusammen(fen, handle, ziel, war, fund, adresse, merker, rueckgaengig):
    """Mit dem vorhandenen richtigen Ort zusammenführen; Meldung oder None"""
    db = fen.dbstate.db
    alt, neu = (kern.ort(db, h).get_name().get_value() for h in (handle, ziel))
    vorher = len(rueckgaengig.schritte)
    meldung = gleiche.gezogen(fen, handle, ziel, merker, rueckgaengig)
    if not meldung:
        return None
    bleibt = next((h for h in (ziel, handle) if kern.ort(db, h)), None)
    if war is not None and alt and alt != neu and bleibt:
        place = kern.ort(db, bleibt)

        def tun():
            with kern.DbTxn(_("Note on the place name"), db) as trans:
                _notiere(db, place, notiztext(alt, neu, war, fund.quelle, adresse), trans)
                db.commit_place(place, trans)

        rueckgaengig.ausfuehren(db, _("Note", "text"), tun)
        neue = rueckgaengig.schritte[vorher:]
        if len(neue) > 1:  # beides mit einem Klick zurücknehmen
            rueckgaengig.schritte[vorher:] = [(neue[0][0], [t for s in neue for t in s[1]])]
    return meldung


class Fenster:
    """Fragt, was mit den beiden Namen geschehen soll. Vorab gewählt ist nichts."""

    def __init__(self, fen, handle, fund):
        self.fen, self.db, self.handle = fen, fen.dbstate.db, handle
        self.andere = gleichnamige(self.db, handle)
        self.alt = kern.ort(self.db, handle).get_name().get_value()
        self.dialog = Gtk.Dialog(title=_("Correct name"), transient_for=fen.window, modal=True)
        self.dialog.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        self.ok = self.dialog.add_button(_("Apply", "button"), Gtk.ResponseType.OK)
        box = fen._seite()
        kopf = fen._text()
        kopf.set_markup(
            _("Gramps has <b>%s</b>%s")
            % (
                html.escape(self.alt),
                _(", in the source found (%s) the place has a different name.") % html.escape(fund.quelle)
                if fund.namen
                else _(". What is the correct name of the place?"),
            )
        )
        box.pack_start(kopf, False, False, 0)
        self.wahl = Gtk.ComboBoxText.new_with_entry()
        for name, _sprache in fund.namen:
            self.wahl.append_text(name)
        self.feld = self.wahl.get_child()
        self.feld.set_width_chars(34)
        self.feld.set_text(fund.namen[0][0] if fund.namen else "")
        self.adresse = Gtk.Entry()
        self.adresse.set_width_chars(50)
        self.adresse.set_placeholder_text(_("https://… (website where you found it)"))
        self.adresse.set_text(fund.adresse)
        gitter = Gtk.Grid(column_spacing=8, row_spacing=6)
        for reihe, (text, teil) in enumerate(
            ((_("Correct name"), self.wahl), (_("Reference", "source passage"), self.adresse))
        ):
            gitter.attach(Gtk.Label(label=text, xalign=0), 0, reihe, 1, 1)
            gitter.attach(teil, 1, reihe, 1, 1)
        box.pack_start(gitter, False, False, 0)
        box.pack_start(Gtk.Separator(), False, False, 4)

        self._ohne = Gtk.RadioButton()  # unsichtbar: am Anfang ist nichts gewählt
        self.knoepfe = {}
        self._zeile(box, RICHTIG, _("Use the correct name, keep the old one"),
                    _("The old name is kept as an additional name of the place."))  # fmt: skip
        self._zeile(box, ZUSAMMEN, _("Merge with the existing place"), "")
        self.ziel = Gtk.ComboBoxText()
        self.ziel.set_margin_start(24)
        box.pack_start(self.ziel, False, False, 0)
        self.war_text = fen._text(_("What was the old name?"))
        self.war_text.set_margin_start(24)
        box.pack_start(self.war_text, False, False, 0)
        self.war_zeile = Gtk.Box(spacing=12)
        self.war_zeile.set_margin_start(24)
        self._war_ohne = Gtk.RadioButton()
        self.war_knoepfe = []
        for text, _satz in WAR:
            knopf = Gtk.RadioButton.new_with_label_from_widget(self._war_ohne, text)
            knopf.connect("toggled", self._stand)
            self.war_knoepfe.append(knopf)
            self.war_zeile.pack_start(knopf, False, False, 0)
        box.pack_start(self.war_zeile, False, False, 0)
        self._zeile(box, WEITERER, _("Only add it as an additional name"),
                    _("“%s” remains the main name.") % self.alt)  # fmt: skip
        if fund.namen:
            self._zeile(box, LASSEN, _("Change nothing"),
                        _("You will not be asked about this name again."))  # fmt: skip
        self.folge = fen._text()
        self.folge.set_max_width_chars(70)
        box.pack_start(self.folge, False, False, 6)
        self.dialog.get_content_area().pack_start(box, True, True, 0)
        self.feld.connect("changed", self._name_geaendert)
        self.adresse.connect("changed", self._stand)
        self.dialog.show_all()
        for teil in (self.knoepfe[ZUSAMMEN], self.ziel):  # nur, wenn es so einen Ort gibt
            teil.set_no_show_all(True)
        self._name_geaendert()

    def _zeile(self, box, art, text, hinweis):
        knopf = Gtk.RadioButton.new_with_label_from_widget(self._ohne, text)
        if hinweis:
            knopf.set_tooltip_text(hinweis)
        knopf.connect("toggled", self._stand)
        self.knoepfe[art] = knopf
        box.pack_start(knopf, False, False, 0)

    # --- was gewählt ist
    @property
    def art(self):
        return next((a for a, k in self.knoepfe.items() if k.get_active()), None)

    @property
    def war(self):
        return next((i for i, k in enumerate(self.war_knoepfe) if k.get_active()), None)

    @property
    def neu(self):
        return " ".join(self.feld.get_text().split())

    def _name_geaendert(self, *_args):
        gleich = self.andere.get(kern.norm(self.neu), [])[:20]
        self.ziel.remove_all()
        for handle in gleich:
            erste = gleiche.beschreibung(self.db, handle).splitlines()[0]
            self.ziel.append(
                handle, "%s, %s" % (kern.bezeichnung(kern.ort(self.db, handle)), erste[:70])
            )
        self.ziel.set_active(0 if len(gleich) == 1 else -1)
        for teil in (self.knoepfe[ZUSAMMEN], self.ziel):
            teil.set_visible(bool(gleich))
        if not gleich and self.art == ZUSAMMEN:
            self._ohne.set_active(True)
        self._stand()

    def _stand(self, *_args):
        art, neu = self.art, self.neu
        fragen = art in (RICHTIG, ZUSAMMEN)
        for teil in (self.war_text, self.war_zeile):
            teil.set_sensitive(fragen)
        self.ziel.set_sensitive(art == ZUSAMMEN)
        geht, text = art == LASSEN, ""
        adresse = self.adresse.get_text().strip()
        if art == LASSEN:
            text = _("Nothing changes in Gramps.")
        elif not neu or neu == self.alt:
            text = _("Please enter the correct name.")
        elif adresse and not re.match(r"https?://\S+$", adresse):
            text = _("The reference must begin with http:// or https://.")
        elif art == ZUSAMMEN and not self.ziel.get_active_id():
            text = _("Please choose which place is the same one.")
        elif fragen and self.war is None:
            text = _("Please also choose what the old name was.")
        elif art == RICHTIG:
            geht = True
            text = _("The place is then called “%s”. “%s” is kept as an additional name.") % (
                neu, self.alt,
            )  # fmt: skip
        elif art == ZUSAMMEN:
            geht = True
            text = _("In the next window you see both places and confirm it.")
        elif art == WEITERER:
            geht = True
            text = _("The place is still called “%s”, “%s” is added as an additional name.") % (
                self.alt, neu,
            )  # fmt: skip
        if art == RICHTIG and geht and self.andere.get(kern.norm(neu)):
            text += _(" Caution, “%s” already exists, then there are two with the same name.") % neu
        self.folge.set_text(text)
        self.ok.set_sensitive(geht)


def frage(fen, handle, fund, merker, rueckgaengig):
    """Fragen und ausführen; Meldung oder None, wenn nichts geändert wurde"""
    db = fen.dbstate.db
    place = kern.ort(db, handle)
    if place is None or rueckgaengig.laeuft:
        return None
    if fund.namen and merker.name_bleibt(handle, fund.namen):
        return None
    fenster = Fenster(fen, handle, fund)
    antwort = fenster.dialog.run()
    art, war, neu = fenster.art, fenster.war, fenster.neu
    ziel, adresse = fenster.ziel.get_active_id(), fenster.adresse.get_text().strip()
    fenster.dialog.destroy()
    if antwort != Gtk.ResponseType.OK or art is None:
        return None
    if art == LASSEN:
        merker.behalte_namen(handle, fund.namen)
        return None
    if art == ZUSAMMEN:
        return ziel and fuehre_zusammen(
            fen, handle, ziel, war, fund, adresse, merker, rueckgaengig
        )
    alt = place.get_name().get_value()
    if not trage_ein(db, handle, neu, war if art == RICHTIG else None, fund, adresse, rueckgaengig):
        return _("“%s” is already recorded for the place.") % neu
    return (
        _("The place is now called “%s”, “%s” is kept as an additional name.") % (neu, alt)
        if art == RICHTIG
        else _("“%s” is now an additional name of the place.") % neu
    ) + _(" You can go back with “Undo” at the top right.")
