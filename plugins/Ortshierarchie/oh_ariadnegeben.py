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
"""Fenster „Aus Gramps in Ariadne eintragen“: Orte aus Gramps einzeln anhaken und eintragen.

Nichts ist vorab angehakt. Der Stammbaum bleibt unverändert, geschrieben wird nur in die
Ariadne Datenbank auf diesem PC (werkzeuge/buch.py), und dort wird Vorhandenes nie geändert.
"""

import datetime
import html
import os
import re

from gi.repository import Gtk

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import Date
from gramps.gen.utils.place import conv_lat_lon
from gramps.gui.dialog import ErrorDialog
from gramps.gui.utils import process_pending_events

import oh_ariadne as ariadne
import oh_buch as buch
import oh_kern as kern
import oh_namen as namen

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

PT = kern.PT
GEPRUEFT, UNGEPRUEFT = "geprüft", "ungeprüft"
EIGEN, GOV = "Eigene Forschung", "GOV"
HOECHSTENS = 400  # Orte in der Liste
# Gramps nennt den Staat auf Deutsch „Land“, in Ariadne ist ein „Land“ ein Teil des Staates
# In Ariadne stehen die Arten immer auf Deutsch, auch wenn Gramps eine andere Sprache zeigt
ART = {
    PT.COUNTRY: "Staat", PT.STATE: "Bundesland", PT.COUNTY: "Kreis", PT.CITY: "Stadt",
    PT.PARISH: "Kirchengemeinde", PT.LOCALITY: "Ortschaft", PT.STREET: "Straße",
    PT.PROVINCE: "Provinz", PT.REGION: "Region", PT.DEPARTMENT: "Gebiet",
    PT.NEIGHBORHOOD: "Viertel", PT.DISTRICT: "Bezirk", PT.BOROUGH: "Stadtbezirk",
    PT.MUNICIPALITY: "Gemeinde", PT.TOWN: "Kleinstadt", PT.VILLAGE: "Dorf",
    PT.HAMLET: "Weiler", PT.FARM: "Hof", PT.BUILDING: "Gebäude", PT.NUMBER: "Nummer",
}  # fmt: skip


def iso(tag, ende):
    """Tageszahl als 1850 (ganzes Jahr) oder 1850-05-03"""
    if tag is None:
        return None
    wert = datetime.date.fromordinal(tag)
    if (wert.month, wert.day) == ((12, 31) if ende else (1, 1)):
        return "%04d" % wert.year
    return wert.isoformat()


def zeitraum(datum):
    """Gramps-Datum -> (von, bis) für Ariadne; None, wenn es sich nicht übertragen lässt"""
    if datum.get_modifier() == Date.MOD_NONE and not datum.is_empty():
        if datum.get_calendar() != Date.CAL_GREGORIAN or not datum.get_year():
            return None
        teile = [datum.get_year(), datum.get_month(), datum.get_day()]
        text = "%04d" % teile[0]
        for teil in teile[1:]:
            if not teil:
                break
            text += "-%02d" % teil
        return text, text
    spanne = kern.gemeint(datum)
    if not spanne:
        return None
    try:
        return iso(spanne[0], False), iso(spanne[1], True)
    except (ValueError, OverflowError):
        return None


def zeit_text(von, bis):
    def schoen(text):
        return ".".join(str(int(t)) for t in reversed(text.split("-")))

    if von and von == bis:
        return schoen(von)
    if von and bis:
        return "%s–%s" % (schoen(von), schoen(bis))
    return _("from ") + schoen(von) if von else _("until ") + schoen(bis) if bis else _("undated")


def quelle_von(db, place):
    """Fundstelle aus den Quellenangaben des Ortes; Privates bleibt weg"""
    for handle in place.get_citation_list():
        zitat = db.get_citation_from_handle(handle)
        werk = zitat and db.get_source_from_handle(zitat.get_reference_handle())
        if not werk or zitat.get_privacy() or werk.get_privacy():
            continue
        text = ", ".join(t.strip() for t in (werk.get_title(), zitat.get_page()) if t.strip())
        if text and "wikidata.org" not in text:
            return text
    return ""


class Angabe:
    """Eine Zeile: der Ort selbst, ein Name, ein Oberort, die Lage oder die GOV-Kennung"""

    def __init__(self, feld, text, daten=None, oben=None):
        self.feld, self.text, self.daten, self.oben = feld, text, daten or {}, oben
        self.an, self.frei, self.stand, self.hinweis = False, True, "", ""


class Eintrag:
    """Ein Ort aus Gramps und sein Gegenstück in Ariadne (kennung, None = neu)"""

    def __init__(self, auswahl, place):
        self.handle, self.place = place.handle, place
        self.name = namen.voll(place.get_name().get_value())
        self.titel = "%s, %s" % (kern.bezeichnung(place), place.get_type())
        self.quelle = quelle_von(auswahl.db, place)
        self.gov = kern.gov_kennung(place)
        self.art = ART.get(int(place.get_type()), str(place.get_type()))
        if int(place.get_type()) == PT.UNKNOWN:
            self.art = ""
        bestand = auswahl.bestand
        self.kennung = bestand.kennung(place)
        self.sicher, self.kandidaten = bool(self.kennung), []
        if not self.kennung:
            self.kandidaten = [
                k
                for k in dict.fromkeys(
                    k
                    for wort in (kern.norm(place.get_name().get_value()), kern.norm(self.name))
                    for k in auswahl.woerter.get(wort, ())
                )
                if kern.vertraeglich(
                    place.get_type(), ariadne.Einordnung.gramps_typ(bestand.objekt(k))
                )
            ]
            if len(self.kandidaten) == 1:
                self.kennung = self.kandidaten[0]
        # Mehrere kommen in Frage: erst wählen
        self.offen = not self.kennung and bool(self.kandidaten)

    def waehle(self, kennung):
        self.kennung, self.sicher, self.offen = kennung, True, False


class Auswahl:
    """Was sich eintragen lässt, ohne Oberfläche"""

    def __init__(self, db, bestand, handle, darin=False):
        self.db, self.bestand = db, bestand
        self.eintraege, self.ausgelassen, self.zu_viele = {}, 0, False
        # Name -> Kennungen; „Znaim“ findet so auch den „Bezirk Znaim“
        self.woerter = {}
        for kennung in bestand.orte:
            obj = bestand.objekt(kennung)
            for wort in [n[0] for n in obj.namen] + obj.suchnamen:
                self.woerter.setdefault(kern.norm(wort), []).append(kennung)
        handles = [handle] + self._oben(handle)
        if darin:
            handles += self._unten(handle, set(handles))
        for h in handles:
            place = kern.ort(db, h)
            if place is None:
                continue
            if place.get_privacy() or kern.grund(place.get_type()) in kern.KLEINSTE:
                self.ausgelassen += 1
                continue
            self.eintraege[h] = Eintrag(self, place)
        self.angaben = {}
        for eintrag in self.eintraege.values():
            self.neu_lesen(eintrag)

    def _oben(self, handle):
        """Oberorte, die näheren zuerst"""
        ergebnis, offen = [], [handle]
        while offen:
            place = kern.ort(self.db, offen.pop(0))
            for ref in place.get_placeref_list() if place else ():
                if ref.ref != handle and ref.ref not in ergebnis:
                    ergebnis.append(ref.ref)
                    offen.append(ref.ref)
        return ergebnis

    def _unten(self, handle, gesehen):
        ergebnis, offen = [], [handle]
        while offen:
            for _art, unten in self.db.find_backlink_handles(offen.pop(0), ["Place"]):
                if unten in gesehen:
                    continue
                gesehen.add(unten)
                place = kern.ort(self.db, unten)
                if place is None or kern.grund(place.get_type()) in kern.KLEINSTE:
                    continue
                if len(ergebnis) >= HOECHSTENS:
                    self.zu_viele = True
                    return ergebnis
                ergebnis.append(unten)
                offen.append(unten)
        return ergebnis

    # --- Angaben
    def neu_lesen(self, eintrag):
        """Zeilen eines Ortes bilden und mit Ariadne vergleichen"""
        place, da = eintrag.place, self.bestand.orte.get(eintrag.kennung) or {}
        kopf = Angabe("ort", _("Place"))
        if eintrag.offen:
            kopf.frei, kopf.stand = False, _("several possible, please use “Choose assignment …”")
        elif eintrag.kennung:
            obj = self.bestand.objekt(eintrag.kennung)
            kopf.frei = False
            kopf.stand = "%s%s, %s (%s)" % (
                "" if eintrag.sicher else _("probably: "), obj.hauptname()[0], obj.art, eintrag.kennung
            )  # fmt: skip
        else:
            kopf.stand = _("does not exist yet")
            kopf.text = _("Create as “%s”, %s") % (eintrag.name, eintrag.art or _("Type missing"))
            kopf.frei = bool(eintrag.art and eintrag.name)
            if not eintrag.art:
                kopf.stand = _("The place type is missing in Gramps, please enter it there first")
        zeilen = [kopf]
        for nummer, name in enumerate(place.get_all_names()):
            zeit = zeitraum(name.get_date_object())
            sprache = (name.get_language() or "").strip().lower()
            wert = namen.voll(name.get_value())
            if not wert:
                continue
            daten = {"feld": "namen", "name": wert, "sprache": sprache or "de"}
            if nummer == 0 and not eintrag.kennung:
                if zeit:  # der Hauptname kommt mit dem neuen Ort
                    kopf.daten = {"sprache": daten["sprache"], "von": zeit[0], "bis": zeit[1]}
                continue
            text = _("Name: %s (%s)") % (wert, sprache or _("no language, treated as German"))
            zeilen.append(self._zeitlich(text, daten, zeit))
        for ref in place.get_placeref_list():
            oben = kern.ort(self.db, ref.ref)
            if oben is None:
                continue
            zeile = self._zeitlich(
                _("Belongs to: ") + kern.bezeichnung(oben), {"feld": "oberorte"},
                zeitraum(ref.get_date_object()), ref.ref,
            )  # fmt: skip
            if ref.ref not in self.eintraege:
                zeile.frei, zeile.stand = False, _("Enclosing place is private and is left out")
            zeilen.append(zeile)
        lage = conv_lat_lon(place.get_latitude(), place.get_longitude(), "D.D8")
        if lage and lage[0] and lage[1]:
            breite, laenge = (round(float(w), 5) for w in lage)
            zeile = Angabe(
                "lage", _("Location: %s, %s") % (breite, laenge),
                {"feld": "lage", "breite": str(breite), "laenge": str(laenge)},
            )  # fmt: skip
            if "lage" in da:
                zeile.frei, zeile.stand = False, _("Location already there")
            zeilen.append(zeile)
        if eintrag.gov and eintrag.gov not in da.get("gov", ()):
            anderer = self.bestand.nach_gov.get(eintrag.gov)
            zeile = Angabe("gov", _("GOV ID: ") + eintrag.gov)
            if anderer:
                zeile.frei, zeile.stand = False, _("is already used there by another place (%s)") % anderer
            zeilen.append(zeile)
        for zeile in zeilen[1:]:
            zeile.frei = zeile.frei and not eintrag.offen and (bool(eintrag.kennung) or kopf.frei)
        self.angaben[eintrag.handle] = zeilen

    @staticmethod
    def _zeitlich(text, daten, zeit, oben=None):
        zeile = Angabe(daten["feld"], text, daten, oben)
        if zeit is None:
            zeile.frei, zeile.stand = False, _("Date cannot be transferred")
        else:
            zeile.daten.update(von=zeit[0], bis=zeit[1])
            zeile.text += ", " + zeit_text(*zeit)
        return zeile

    def vergleiche(self):
        """Was steht in Ariadne schon? Hängt auch von der Zuordnung der Oberorte ab"""
        for handle, zeilen in self.angaben.items():
            da = self.bestand.orte.get(self.eintraege[handle].kennung) or {}
            for zeile in zeilen:
                if zeile.feld not in ("namen", "oberorte") or "von" not in zeile.daten:
                    continue
                if zeile.oben:
                    if zeile.oben not in self.eintraege:
                        continue
                    oben = self.eintraege[zeile.oben]
                    schluessel = {"id": oben.kennung} if oben.kennung else None
                    if oben.offen:
                        zeile.an, zeile.stand = False, _(
                            "first choose the assignment for the enclosing place"
                        )
                        zeile.gesperrt = True
                        continue
                else:
                    schluessel = {f: zeile.daten[f] for f in ("name", "sprache")}
                zeile.gesperrt, zeile.stand, zeile.hinweis = False, "", ""
                gleich = [
                    x for x in da.get(zeile.feld, ())
                    if schluessel and all(x.get(f) == w for f, w in schluessel.items())
                ]  # fmt: skip
                zeit = zeile.daten["von"], zeile.daten["bis"]
                if any((x.get("von"), x.get("bis")) == zeit for x in gleich):
                    zeile.an, zeile.gesperrt = False, True
                    falsch = any(
                        x.get("status") == "abgelehnt" and (x.get("von"), x.get("bis")) == zeit
                        for x in gleich
                    )
                    zeile.stand = _("marked as wrong there") if falsch else _("already there")
                elif gleich:
                    andere = ", ".join(zeit_text(x.get("von"), x.get("bis")) for x in gleich[:3])
                    zeile.stand = _("Ariadne says: ") + andere
                    if zeit != (None, None) and any(x.get("von") or x.get("bis") for x in gleich):
                        zeile.hinweis = _("Contradiction, so far: ") + andere

    @staticmethod
    def moeglich(zeile):
        return zeile.frei and not getattr(zeile, "gesperrt", False)

    # --- Haken
    def setze(self, handle, zeile, an):
        """Haken setzen; ein neuer Ort und neue Oberorte kommen von selbst mit"""
        if an and not self.moeglich(zeile):
            return
        zeile.an = an
        eintrag, kopf = self.eintraege[handle], self.angaben[handle][0]
        if an:
            if not eintrag.kennung:
                kopf.an = True
            if zeile.oben:
                oben = self.eintraege[zeile.oben]
                if not oben.kennung:
                    if self.moeglich(self.angaben[zeile.oben][0]):
                        self.angaben[zeile.oben][0].an = True
                    else:
                        zeile.an = False
                        zeile.stand = _("The enclosing place cannot be created yet")
        elif zeile is kopf:
            for z in self.angaben[handle]:
                z.an = False
            for zeilen in self.angaben.values():
                for z in zeilen:
                    if z.oben == handle:
                        z.an = False

    def alle(self, an):
        for handle, zeilen in self.angaben.items():
            for zeile in zeilen:
                self.setze(handle, zeile, an)

    def anzahl(self):
        return sum(z.an for zeilen in self.angaben.values() for z in zeilen)

    # --- Eintragen
    def quelle(self, eintrag, sonst):
        if eintrag.quelle:
            return eintrag.quelle
        if sonst == GOV:
            return "https://gov.genealogy.net/item/show/" + eintrag.gov if eintrag.gov else ""
        return sonst

    def ohne_quelle(self, sonst):
        return [
            self.eintraege[h].titel for h, zeilen in self.angaben.items()
            if any(z.an for z in zeilen) and not self.quelle(self.eintraege[h], sonst)
        ]  # fmt: skip

    def auftraege(self, sonst, geprueft):
        """Aufträge für buch.py, Oberorte zuerst"""
        reihe, gesehen = [], set()

        def rein(handle):
            if handle in gesehen:
                return
            gesehen.add(handle)
            for z in self.angaben[handle]:
                if z.an and z.oben:
                    rein(z.oben)
            if any(z.an for z in self.angaben[handle]):
                reihe.append(handle)

        for handle in self.angaben:
            rein(handle)
        marken = {h: "#%d" % nr for nr, h in enumerate(reihe, 1)}
        ergebnis = []
        for handle in reihe:
            eintrag = self.eintraege[handle]
            fest = {
                "quelle": self.quelle(eintrag, sonst),
                "status": GEPRUEFT if geprueft else UNGEPRUEFT,
            }
            auftrag = {"marke": marken[handle], "angaben": []}
            kopf = self.angaben[handle][0]
            if eintrag.kennung:
                auftrag["id"] = eintrag.kennung
            else:
                # gleiche Namen hat die Liste schon gezeigt
                auftrag["neu"] = {
                    "name": eintrag.name, "art": eintrag.art, "trotzdem": True, **kopf.daten, **fest
                }  # fmt: skip
            for z in self.angaben[handle][1:]:
                if not z.an:
                    continue
                if z.feld == "gov":
                    auftrag["gov"] = eintrag.gov
                    continue
                daten = {**z.daten, **fest}
                if z.oben:
                    daten["id"] = self.eintraege[z.oben].kennung or marken[z.oben]
                if z.hinweis:
                    daten.update(hinweis=z.hinweis, status=UNGEPRUEFT)
                auftrag["angaben"].append(daten)
            ergebnis.append(auftrag)
        return ergebnis


def kann_eintragen(ordner):
    """Nimmt die Datenbank auf diesem PC schon Orte aus Gramps an?"""
    try:
        with open(os.path.join(ordner, "werkzeuge", "bearbeiten.py"), encoding="utf-8") as datei:
            fund = re.search(r"^FASSUNG = (\d+)", datei.read(), re.M)
    except OSError:
        return False
    return bool(fund) and int(fund[1]) >= 2


class Fenster:
    def __init__(self, fen):
        self.fen, self.db, self.bestand = fen, fen.dbstate.db, fen.ariadne
        self.zeilen = []  # [(Handle, Angabe)]
        self.dialog = Gtk.Dialog(
            title=_("Add from Gramps to Ariadne"), transient_for=fen.window, modal=True
        )
        self.dialog.set_default_size(1040, 660)
        self.window = self.dialog  # Unterfenster gehören hierher
        self.dialog.add_button(_("Close"), Gtk.ResponseType.CANCEL)
        self.ok = self.dialog.add_button(_("Add", "to a database"), Gtk.ResponseType.OK)
        box = fen._seite()
        text = fen._text()
        text.set_max_width_chars(120)
        text.set_markup(
            _("<b>What should go into the Ariadne Database?</b>\n")
            + html.escape(
                _(
                    "Check what you want to add. A new enclosing place is included "
                    "automatically. Data is written only on this computer, nothing is "
                    "uploaded, and your family tree stays unchanged. Private places, streets "
                    "and houses are not in the list."
                )
            )
        )
        box.pack_start(text, False, False, 0)
        self.darin = Gtk.CheckButton(label=_("Also show the places located in this place"))
        self.darin.connect("toggled", lambda _k: self._lade())
        box.pack_start(
            fen._zeile(
                fen._knopf(_("Check all"), lambda _k: self._alle(True)),
                fen._knopf(_("None"), lambda _k: self._alle(False)),
                fen._knopf(
                    _("Choose assignment …"), self._zuordnen,
                    _("Sets which place in Ariadne the selected place is, or that it is new there"),
                ),
                self.darin,
            ),
            False, False, 0,
        )  # fmt: skip
        self.rahmen, self.modell = fen._tabelle(
            [(_("Place in Gramps"), 250), (_("Detail", "item of information"), 330), (_("In Ariadne"), 260), (_("Source"), 180)],
            haken=self._umschalten,
        )
        self.rahmen.set_shadow_type(Gtk.ShadowType.IN)
        # Kästchen nur dort, wo sich etwas anhaken lässt
        spalte = self.rahmen.get_child().get_column(0)
        spalte.add_attribute(spalte.get_cells()[0], "visible", 1)
        box.pack_start(self.rahmen, True, True, 0)
        self.sonst = Gtk.ComboBoxText.new_with_entry()
        for wert in (EIGEN, GOV):
            self.sonst.append_text(wert)
        self.sonst.get_child().set_width_chars(46)
        self.sonst.get_child().set_placeholder_text(_("for example a book title with page number"))
        self.sonst.set_tooltip_text(
            _(
                "Applies to places without a source in Gramps. “GOV” adds the link to the "
                "place in GOV"
            )
        )
        self.sonst.connect("changed", lambda _k: self._zeige())
        box.pack_start(
            fen._zeile(fen._text(_("How do you know this? (for places without a source in Gramps)")), self.sonst),
            False, False, 0,
        )  # fmt: skip
        self.geprueft = Gtk.CheckButton(
            label=_(
                "I have verified everything checked myself (otherwise it is marked as "
                "“unverified”)"
            )
        )
        box.pack_start(self.geprueft, False, False, 0)
        self.status = fen._text()
        self.status.set_max_width_chars(120)
        box.pack_start(self.status, False, False, 0)
        self.dialog.get_content_area().pack_start(box, True, True, 0)
        self._lade()
        self.dialog.show_all()

    def _lade(self):
        self.auswahl = Auswahl(self.db, self.bestand, self.fen.place, self.darin.get_active())
        self._fuelle()

    def _fuelle(self):
        self.auswahl.vergleiche()
        self.zeilen = [(h, z) for h, liste in self.auswahl.angaben.items() for z in liste]
        self.modell.clear()
        for _zeile in self.zeilen:
            self.modell.append([False, False, "", "", "", ""])
        self._zeige()

    def _zeige(self):
        """Haken und Texte nachziehen, ohne die Liste zu verschieben"""
        auswahl, sonst, davor = self.auswahl, self._sonst(), None
        for reihe, (handle, zeile) in zip(self.modell, self.zeilen):
            eintrag = auswahl.eintraege[handle]
            quelle = auswahl.quelle(eintrag, sonst) if zeile.an else eintrag.quelle
            werte = [
                zeile.an, auswahl.moeglich(zeile), eintrag.titel if handle != davor else "",
                zeile.text, zeile.stand, quelle or ("fehlt" if zeile.an else ""),
            ]  # fmt: skip
            for nummer, wert in enumerate(werte):
                if reihe[nummer] != wert:
                    reihe[nummer] = wert
            davor = handle
        anzahl = auswahl.anzahl()
        self.ok.set_label(_("Add (%d)") % anzahl)
        self.ok.set_sensitive(anzahl > 0)
        text = _("%d places in the list.") % len(auswahl.eintraege)
        if auswahl.zu_viele:
            text += _(" There are more; at most %d places inside it are shown.") % HOECHSTENS
        if auswahl.ausgelassen:
            text += _(" %d private or too small places are left out.") % auswahl.ausgelassen
        self.status.set_text(text)

    def _sonst(self):
        return " ".join((self.sonst.get_active_text() or "").split())

    def _umschalten(self, _modell, nummer):
        handle, zeile = self.zeilen[nummer]
        self.auswahl.setze(handle, zeile, not zeile.an)
        self._zeige()

    def _alle(self, an):
        self.auswahl.alle(an)
        self._zeige()

    def _zuordnen(self, _knopf):
        _modell, stelle = self.rahmen.get_child().get_selection().get_selected()
        if stelle is None:
            self.status.set_text(_("Please select a row of the place first."))
            return
        handle = self.zeilen[self.modell.get_path(stelle).get_indices()[0]][0]
        eintrag = self.auswahl.eintraege[handle]
        kennungen = list(
            dict.fromkeys(eintrag.kandidaten + self.bestand.suche(eintrag.name)[:40])
        )
        if eintrag.kennung and eintrag.kennung not in kennungen:
            kennungen.insert(0, eintrag.kennung)
        nummer = type(self.fen)._auswahl(
            self, _("Which place in Ariadne is “%s”?") % eintrag.name,
            [(_("Name"), 230), (_("Type"), 140), (_("Period"), 110), (_("Belongs to"), 260)],
            [self.bestand.zeile(k) for k in kennungen] + [[_("None of these, create new"), "", "", ""]],
        )  # fmt: skip
        if nummer is None:
            return
        eintrag.waehle(kennungen[nummer] if nummer < len(kennungen) else None)
        self.auswahl.neu_lesen(eintrag)
        # Haken, die sich auf diesen Ort als Oberort stützen, noch einmal prüfen
        for h, zeilen in self.auswahl.angaben.items():
            for z in zeilen:
                if z.oben == handle and z.an:
                    self.auswahl.setze(h, z, True)
        self._fuelle()

    def _tabelle(self, *args, **kwargs):
        return self.fen._tabelle(*args, **kwargs)

    def trage_ein(self):
        """Liefert die Meldung oder None, wenn noch etwas fehlt"""
        sonst = self._sonst()
        ohne = self.auswahl.ohne_quelle(sonst)
        if ohne:
            grund = (
                _("These places have no GOV ID in Gramps:") if sonst == GOV
                else _("Please enter below how you know this. Still without a source:")
            )  # fmt: skip
            ErrorDialog(_("Source missing"), grund + "\n" + "\n".join(ohne[:8]), parent=self.dialog)
            return None
        self.status.set_text(_("Adding …"))
        self.dialog.set_sensitive(False)
        process_pending_events()
        try:
            antwort = buch.trage_ein(
                self.bestand.eigener,
                {"orte": self.auswahl.auftraege(sonst, self.geprueft.get_active())},
            )["orte"]
        except buch.BuchFehler as err:
            ErrorDialog(_("Not added"), str(err), parent=self.dialog)
            self._zeige()
            return None
        finally:
            self.dialog.set_sensitive(True)
        neu = sum(not e.kennung and z[0].an for e, z in (
            (e, self.auswahl.angaben[h]) for h, e in self.auswahl.eintraege.items()
        ))  # fmt: skip
        text = _("Added to Ariadne: %d new places, %d further details for %d places.") % (
            neu, sum(a["neu"] + a["bestaetigt"] for a in antwort), len(antwort)
        )  # fmt: skip
        warnungen = [w for a in antwort for w in a["warnungen"]]
        if warnungen:
            text += _(" Please look at: ") + " ".join(dict.fromkeys(warnungen[:4]))
        return text


def zeige(fen):
    """Fenster zeigen; liefert die Meldung, wenn etwas eingetragen wurde, sonst None"""
    if not kann_eintragen(fen.ariadne.eigener):
        ErrorDialog(
            _("Older Ariadne Database"),
            _("The Ariadne Database in this folder cannot accept places from Gramps yet."),
            parent=fen.window,
        )
        return None
    fenster = Fenster(fen)
    meldung = None
    while meldung is None and fenster.dialog.run() == Gtk.ResponseType.OK:
        meldung = fenster.trage_ein()
    fenster.dialog.destroy()
    return meldung
