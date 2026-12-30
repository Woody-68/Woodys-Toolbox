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
Vorschläge zur Richtigstellung eines Ortes mit Auffälligkeiten (ohne GTK).

Überschneiden sich zwei Oberorte, hilft oft, wann es die Gebiete laut GOV gab: Was
ohne Anfang eingetragen ist, kann erst mit dem Gebiet selbst beginnen. Bleibt ein Rest,
gibt es mehrere Möglichkeiten zur Auswahl. Vorab gewählt ist nie etwas.
"""

import math
import types

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import PlaceRef
from gramps.gen.lib import PlaceType as PT

import oh_kern as kern
from oh_luecke import (
    IMMER, KURZ, _aussen, _innen, _mache_vorrang, _ohne, _schnitt, bestehen, zeit,
)  # fmt: skip

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

GERECHNET = _("Only calculated from your years, without a source.")


class Eintrag:
    """Ein Oberort, wie er jetzt in Gramps steht."""

    def __init__(self, ref, name, gov):
        self.handle = ref.ref
        self.datum = ref.get_date_object()
        roh = kern.gemeint(self.datum)
        self.zeit = _innen(*roh) if roh else None
        self.undatiert = self.datum.is_empty()
        self.name = name
        self.gov = gov  # GOV-Kennung oder None


class Moeglichkeit:
    def __init__(self, text, grund, aktion, quellen=()):
        self.text, self.grund, self.aktion = text, grund, aktion
        self.unklar = None  # Kennung mit mehreren gleichnamigen Orten
        self.quellen = [q for q in quellen if q]  # GOV-Kennungen der Fundstellen


class Frage:
    """Zwei Oberorte zur gleichen Zeit; höchstens eine Möglichkeit wird übernommen."""

    def __init__(self, text, moeglichkeiten):
        self.text, self.moeglichkeiten = text, moeglichkeiten


def _ersetze(aenderungen):
    """[(Eintrag, neue Zeiträume)] am Ort eintragen, ganz oder gar nicht"""

    def tun(place, _planer):
        refs = place.get_placeref_list()
        neu = {}
        for eintrag, teile in aenderungen:
            stelle = next(
                (
                    i
                    for i, r in enumerate(refs)
                    if i not in neu
                    and r.ref == eintrag.handle
                    and r.get_date_object().is_equal(eintrag.datum)
                ),
                None,
            )
            if stelle is None:
                return False  # inzwischen geändert
            neu[stelle] = []
            for teil in teile:
                kopie = PlaceRef(refs[stelle])
                kopie.set_date_object(kern.als_datum(*_aussen(teil)))
                neu[stelle].append(kopie)
        place.set_placeref_list(
            [k for i, r in enumerate(refs) for k in neu.get(i, [r])]
        )
        return True

    return tun


def _setze_typ(typ):
    def tun(place, _planer):
        place.set_type(typ)
        return True

    return tun


class Richtigstellung:
    """hierarchie: LueckenHierarchie mit diesem Ort als Wurzel oder None (ohne GOV)"""

    def __init__(self, db, place, hierarchie=None, leben=None):
        """leben: {Handle: (von, bis, Fundstelle)} für Oberorte, die das GOV hier nicht nennt"""
        self.leben = leben or {}
        self.db, self.hier, self.handle = db, hierarchie, place.handle
        self.ort = kern.bezeichnung(place)
        self.name = place.get_name().get_value()
        self.fragen, self.zusaetze, self.schritte = [], [], []
        self.treffer = kern.gleiche_ab(db, hierarchie, place.handle) if hierarchie else {}
        self.planer = kern.Planer(
            db, hierarchie or types.SimpleNamespace(herkunft=_("check")), self.treffer
        )
        self.laut_gov = hierarchie.zuordnungen(hierarchie.wurzel) if hierarchie else []
        nach_handle = {t.handle: k for k, t in self.treffer.items() if t.handle}
        self.eintraege = []
        for ref in place.get_placeref_list():
            oben = kern.ort(db, ref.ref)
            if oben:
                self.eintraege.append(
                    Eintrag(ref, oben.get_name().get_value(), nach_handle.get(ref.ref))
                )
        self.fertig = set()
        strittig = self._ueberschneidungen()
        if hierarchie:
            self._laut_gov(place, strittig)
            self._schritte(place)
        for eintrag in self.eintraege:
            if eintrag not in strittig and eintrag not in self.fertig:
                self._anfang(eintrag)

    def _aktion(self, text, tun):
        return kern.Aktion(self.handle, self.ort, _("Correction"), "", text, False, tun)

    # --- Überschneidungen
    def _ueberschneidungen(self):
        strittig = set()
        datiert = [e for e in self.eintraege if e.zeit and not e.undatiert]
        for nummer, eins in enumerate(datiert):
            for zwei in datiert[nummer + 1 :]:
                doppelt = _schnitt([eins.zeit], [zwei.zeit])
                if (
                    eins.handle == zwei.handle
                    or not doppelt
                    or doppelt[0][1] - doppelt[0][0] < kern.JAHR
                ):
                    continue
                strittig |= {eins, zwei}
                self.fragen.append(
                    Frage(
                        _(
                            "What did “%s” belong to in the period %s? Entered are “%s” (%s) "
                            "and “%s” (%s)."
                        )
                        % (
                            self.name, zeit(doppelt[0]), eins.name, zeit(eins.zeit),
                            zwei.name, zeit(zwei.zeit),
                        ),
                        self._moeglichkeiten(eins, zwei),
                    )  # fmt: skip
                )
        return strittig

    def _leben(self, eintrag):
        """(Anfang, Ende) des Gebiets laut GOV oder None, wenn unbekannt"""
        if not eintrag.gov:
            return None
        spannen = bestehen(self.hier.objekte[eintrag.gov])
        return None if IMMER in spannen else (spannen[0][0], spannen[-1][1])

    def _klemme(self, paar):
        """
        Grenzen, die zur Überschneidung führen, auf die Lebenszeit der Gebiete kürzen:
        zuerst offene, dann bei Bedarf auch eingetragene.
        """
        teile = {e: e.zeit for e in paar}
        gruende, weich = [], set()
        for nur_offene in (True, False):
            for eintrag in paar:
                doppelt = _schnitt([teile[paar[0]]], [teile[paar[1]]])
                leben = self._leben(eintrag)
                if not doppelt or not leben:
                    continue
                von, bis = teile[eintrag]
                passt = math.isinf(von) if nur_offene else von == doppelt[0][0]
                if passt and leben[0] - von >= KURZ and leben[0] <= bis:
                    von = leben[0]
                    weich.add((eintrag, 0))
                    gruende.append(
                        _("According to GOV “%s” existed only %s.")
                        % (eintrag.name, zeit((von, math.inf)))
                    )
                passt = math.isinf(bis) if nur_offene else bis == doppelt[0][1]
                if passt and bis - leben[1] >= KURZ and leben[1] >= von:
                    bis = leben[1]
                    weich.add((eintrag, 1))
                    gruende.append(
                        _("According to GOV “%s” existed no longer than %s.")
                        % (eintrag.name, zeit((-math.inf, bis)))
                    )
                teile[eintrag] = (von, bis)
        return teile, gruende, weich

    def _moeglichkeiten(self, eins, zwei):
        teile, gruende, weich = self._klemme((eins, zwei))
        ergebnis = []

        def dazu(neu, erklaerung=""):
            aenderungen = [
                (e, [t for t in teil if t[1] - t[0] >= KURZ]) for e, teil in neu.items()
            ]
            aenderungen = [(e, t) for e, t in aenderungen if t != [e.zeit]]
            if not all(t for _e, t in aenderungen):
                return
            text = "\n".join(
                _("%s: %s  (instead of %s)")
                % (e.name, _(" and ").join(zeit(t) for t in teil), zeit(e.zeit))
                for e, teil in aenderungen
            )
            if any(m.text == text for m in ergebnis):
                return
            grund = " ".join(gruende + [erklaerung] * bool(erklaerung))
            if not gruende:
                grund += " " + GERECHNET
            ergebnis.append(
                Moeglichkeit(
                    text, grund.strip(), self._aktion(text, _ersetze(aenderungen)),
                    [e.gov for e, _t in aenderungen] if gruende else (),
                )  # fmt: skip
            )

        # „frueh“ beginnt zuerst
        frueh, spaet = sorted((eins, zwei), key=lambda e: (teile[e][0], teile[e][1]))
        a, b = teile[frueh], teile[spaet]
        if not _schnitt([a], [b]):
            dazu({frueh: [a], spaet: [b]})
        elif a[1] < b[1]:  # die Zeiträume greifen ineinander
            danach = lambda: dazu(  # noqa: E731
                {frueh: [a], spaet: [(a[1] + 1, b[1])]},
                _("“%s” begins when “%s” ends.") % (spaet.name, frueh.name),
            )
            davor = lambda: dazu(  # noqa: E731
                {frueh: [(a[0], b[0] - 1)], spaet: [b]},
                _("“%s” ends when “%s” begins.") % (frueh.name, spaet.name),
            )
            anfang_weich, ende_weich = (spaet, 0) in weich, (frueh, 1) in weich
            # eine eingetragene Grenze geht vor einer erschlossenen
            if anfang_weich or not ende_weich:
                danach()
            if a[0] < b[0] and (ende_weich or not anfang_weich):
                davor()
        else:  # „spaet“ liegt ganz in „frueh“
            if math.isinf(a[0]) and b[1] < a[1]:
                dazu(
                    {frueh: [(b[1] + 1, a[1])], spaet: [b]},
                    _("“%s” applies only after “%s”.") % (frueh.name, spaet.name),
                )
            if math.isinf(a[1]) and a[0] < b[0]:
                dazu(
                    {frueh: [(a[0], b[0] - 1)], spaet: [b]},
                    _("“%s” applies only before “%s”.") % (frueh.name, spaet.name),
                )
            rest = _ohne([a], [b])
            if rest:
                dazu(
                    {frueh: rest, spaet: [b]},
                    _("The narrower entry “%s” takes precedence in its period.") % spaet.name,
                )
        genannt = {z for z, _t, _g in self.laut_gov}
        if genannt:
            for eintrag in (eins, zwei):
                if eintrag.gov not in genannt:
                    ergebnis.append(self._entfernen(eintrag))
        return ergebnis

    def _entfernen(self, eintrag):
        text = _("Remove “%s” (%s) as enclosing place") % (
            eintrag.name, _("undated") if eintrag.undatiert else zeit(eintrag.zeit),
        )  # fmt: skip
        grund = (
            _(
                "GOV does not list it as an enclosing place of “%s”. The place itself stays "
                "in Gramps."
            )
            % self.name
        )
        return Moeglichkeit(
            text, grund, self._aktion(text, _ersetze([(eintrag, [])])), [self.hier.wurzel]
        )

    # --- was das GOV sonst noch sagt
    def _laut_gov(self, place, strittig):
        wurzel = self.hier.wurzel
        typ = self.hier.einordnung.gramps_typ(self.hier.objekte[wurzel])
        if kern.grund(place.get_type()) == PT.UNKNOWN and int(PT(typ)) != PT.UNKNOWN:
            text = _("Place type: %s") % PT(typ)
            self.zusaetze.append(
                Moeglichkeit(
                    text, _("This is how GOV classifies the place."),
                    self._aktion(text, _setze_typ(typ)), [wurzel],
                )  # fmt: skip
            )
        rang = kern.RANG.get(kern.grund(place.get_type()))
        genannte = {z for z, _t, _g in self.laut_gov}
        for eintrag in self.eintraege:
            if eintrag in strittig:
                continue
            if eintrag.gov not in genannte:
                oben = kern.ort(self.db, eintrag.handle)
                rang_oben = kern.RANG.get(kern.grund(oben.get_type()))
                if genannte and rang and rang_oben and rang_oben - rang >= 2:
                    self.zusaetze.append(self._entfernen(eintrag))
                continue
            teile = [t for z, t, g in self.laut_gov if z == eintrag.gov and g]
            if not teile or eintrag.zeit is None and not eintrag.undatiert:
                continue
            if not eintrag.undatiert:
                teile = [t for t in teile if _schnitt([t], [eintrag.zeit])]
                if len(teile) != 1 or not self._weiter(eintrag.zeit, teile[0]):
                    continue  # gleich oder die eigene Angabe ist genauer
            alt = _("undated") if eintrag.undatiert else zeit(eintrag.zeit)
            text = _("%s: %s  (instead of %s)") % (
                eintrag.name, _(" and ").join(zeit(t) for t in teile), alt,
            )  # fmt: skip
            self.zusaetze.append(
                Moeglichkeit(
                    text, _("These are the years given by GOV."),
                    self._aktion(text, _ersetze([(eintrag, teile)])), [wurzel],
                )  # fmt: skip
            )
            self.fertig.add(eintrag)
        belegt = [e.zeit for e in self.eintraege if e.zeit and not e.undatiert]
        eigene = {e.gov for e in self.eintraege if e.undatiert}
        for ziel, teil, genannt in self.laut_gov:
            if ziel in eigene:
                continue
            for frei in _ohne([teil], belegt):
                if frei[1] - frei[0] < kern.JAHR:
                    continue
                belegt.append(frei)
                self.zusaetze.append(self._ergaenzen(ziel, frei, genannt))

    def _anfang(self, eintrag):
        """Offener Anfang: frühestens, seit es das Gebiet gab"""
        leben, quelle = self._leben(eintrag), "GOV"
        if not leben and eintrag.handle in self.leben:
            *leben, quelle = self.leben[eintrag.handle]
        if not leben or not eintrag.zeit or eintrag.undatiert:
            return
        von, bis = eintrag.zeit
        if not math.isinf(von) or math.isinf(leben[0]) or leben[0] >= bis:
            return
        teil = (leben[0], bis)
        text = _("%s: %s  (instead of %s)") % (eintrag.name, zeit(teil), zeit(eintrag.zeit))
        self.zusaetze.append(
            Moeglichkeit(
                text,
                _(
                    "“%s” existed according to %s only %s. Whether “%s” belonged to it from "
                    "the beginning is not stated there, please check."
                )
                % (eintrag.name, quelle, zeit((leben[0], math.inf)), self.name),
                self._aktion(text, _ersetze([(eintrag, [teil])])),
                [eintrag.gov] if eintrag.gov else (),
            )  # fmt: skip
        )

    @staticmethod
    def _weiter(eigen, gov):
        """Reicht die eigene Angabe mehr als ein Jahr über die des GOV hinaus?"""
        return gov[0] - eigen[0] > kern.JAHR or eigen[1] - gov[1] > kern.JAHR

    def _ergaenzen(self, ziel, teil, genannt):
        name = self.hier.objekte[ziel].hauptname()[0]
        text = _("%s: %s  (added)") % (name, zeit(teil))
        grund = (
            _("GOV gives this affiliation with years.")
            if genannt
            else _(
                "GOV gives it without complete years. The period is derived from when both "
                "territories existed."
            )
        )
        aussen, wurzel = _aussen(teil), self.hier.wurzel
        for beleg in self.hier.belege(wurzel, ziel, *aussen):
            grund += _(" Source according to GOV: %s.") % beleg.titel.rstrip(".")
        tun = _mache_vorrang(
            ziel, teil, self.planer._quellenlinks(wurzel, ziel, *aussen)
        )
        if self.planer.offen(ziel):
            tun = None
            grund += (
                _(
                    " Cannot be selected: there are several places of the same name for this "
                    "in Gramps. Please first click “Clarify …” on the right."
                )
            )
        elif not self.treffer[ziel].handle:
            grund += _(" “%s” will be created.") % name
        ergebnis = Moeglichkeit(text, grund, self._aktion(text, tun), [wurzel])
        ergebnis.unklar = self.planer.unklar(ziel)
        return ergebnis

    def _schritte(self, _place):
        self.schritte.append(
            _("For “%s” GOV gives: %s.")
            % (
                self.hier.objekte[self.hier.wurzel].hauptname()[0],
                "; ".join(
                    "%s (%s)" % (self.hier.objekte[z].hauptname()[0], self._gov_zeit(z, v, b))
                    for z, v, b in self.hier.objekte[self.hier.wurzel].eltern
                    if z in self.hier.objekte
                )
                or _("no enclosing place", "accusative"),
            )
        )
        for eintrag in self.eintraege:
            leben = self._leben(eintrag)
            if leben:
                self.schritte.append(
                    _("According to GOV “%s” existed: %s.") % (eintrag.name, zeit(leben))
                )
        fremd = [e.name for e in self.eintraege if not e.gov]
        if fremd:
            self.schritte.append(
                _("Not found among the enclosing places in GOV: %s.") % ", ".join(fremd)
            )

    @staticmethod
    def _gov_zeit(_ziel, von, bis):
        return _("without years") if (von, bis) == (None, None) else zeit(_innen(von, bis))

    # --- Übernehmen
    def gewaehlt(self):
        alle = [m for f in self.fragen for m in f.moeglichkeiten] + self.zusaetze
        return [m.aktion for m in alle if m.aktion.an and m.aktion.tun]

    def ausfuehren(self):
        return self.planer.ausfuehren(self.gewaehlt())
