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
Vorschläge für eine zeitliche Lücke (ohne GTK).

Zuerst wird beim Ort mit der Lücke gesucht. Gab es ihn damals nicht oder kennt das
GOV keinen Oberort, geht es eine Stufe zurück: Wozu gehörte der Ort darunter?
"""

import datetime
import math

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import PlaceRef

import oh_kern as kern

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

IMMER = (-math.inf, math.inf)
KURZ = 31  # Reste unter einem Monat stammen von ungenauen Jahresangaben


def _innen(von, bis):
    return (-math.inf if von is None else von, math.inf if bis is None else bis)


def _aussen(zeit):
    return tuple(None if math.isinf(w) else int(w) for w in zeit)


def _schnitt(liste1, liste2):
    teile = [(max(a, c), min(b, d)) for a, b in liste1 for c, d in liste2]
    return sorted(t for t in teile if t[0] <= t[1])


def _ohne(liste, weg):
    for c, d in weg:
        liste = [
            teil
            for a, b in liste
            for teil in ((a, min(b, c - 1)), (max(a, d + 1), b))
            if teil[0] <= teil[1]
        ]
    return liste


def _vereint(liste):
    ergebnis = []
    for a, b in sorted(liste):
        if ergebnis and a <= ergebnis[-1][1] + 1:
            ergebnis[-1] = (ergebnis[-1][0], max(b, ergebnis[-1][1]))
        else:
            ergebnis.append((a, b))
    return ergebnis


def zeit(teil):
    if teil == IMMER:
        return _("always")
    text = kern.kurz_datum(kern.als_datum(*_aussen(teil)))
    von, _strich, bis = text.partition("–")
    return von if von == bis else text


def zeiten(liste):
    return ", ".join(zeit(t) for t in liste)


def bestehen(obj):
    """Zeiten, in denen es das Gebiet laut GOV gab (Typen und datierte Oberorte)."""
    spannen = [(v, b) for _n, v, b in obj.typen]
    if not spannen or (None, None) in spannen:
        return [IMMER]
    spannen += [(v, b) for _z, v, b in obj.eltern if None not in (v, b)]
    return _vereint([t for t in (_innen(*s) for s in spannen) if t[0] <= t[1]])


def _grenzjahre(liste):
    """„bis 1938“ und „ab 1938“: das Grenzjahr dem neuen Gebiet geben."""
    ergebnis = []
    for ziel, (von, bis), genannt in liste:
        for _ziel, (von2, bis2), genannt2 in liste:
            if genannt and genannt2 and von < von2 <= bis < bis2:
                if bis - von2 < kern.JAHR:
                    bis = von2 - 1
        ergebnis.append((ziel, (von, bis), genannt))
    return ergebnis


class LueckenHierarchie(kern.GovHierarchie):
    """Wie GovHierarchie, behält aber alle Oberorte und nicht nur den genauesten."""

    def _baue(self):
        self._zusatz = getattr(self, "_zusatz", [])
        leisten, offen = {}, [self.wurzel] + self._zusatz
        while offen:
            gov_id = offen.pop(0)
            if gov_id in leisten:
                continue
            leisten[gov_id] = self._gekuerzt(gov_id, {gov_id})
            offen += [z for z, _v, _b in leisten[gov_id]]
            offen += self.oberorte(gov_id)
        leisten[None] = [(g, None, None) for g in leisten]
        self.leisten = kern.ohne_kreise(leisten, None)
        del self.leisten[None]

    def oberorte(self, gov_id):
        return [
            z
            for z, _v, _b in self.objekte[gov_id].eltern
            if z != gov_id
            and self._lade(z)
            and self.einordnung.passt(self.objekte[z], self.art)
        ]

    def ergaenze(self, gov_id):
        self._lade(gov_id, pflicht=True)
        self._zusatz.append(gov_id)
        self._baue()

    def zuordnungen(self, gov_id, weg=()):
        """[(Oberort, Zeitraum, GOV nennt ihn selbst)], Gleichnamiges übersprungen"""
        ergebnis = []
        erlaubt = set(self.oberorte(gov_id))
        for ziel, von, bis in self.objekte[gov_id].eltern:
            if ziel not in erlaubt or ziel in weg:
                continue
            teile, genannt = [_innen(von, bis)], von is not None and bis is not None
            if teile[0][0] > teile[0][1]:
                continue
            if not genannt:  # offene Angabe: nur solange es beide Orte gab
                teile = _schnitt(teile, bestehen(self.objekte[ziel]))
                teile = _schnitt(teile, bestehen(self.objekte[gov_id]))
            if self.kuerzen and self._gleichnamig(gov_id, ziel):
                for ziel2, teil2, genannt2 in self.zuordnungen(ziel, {gov_id, *weg}):
                    ergebnis += [
                        (ziel2, t, genannt and genannt2)
                        for t in _schnitt(teile, [teil2])
                    ]
            else:
                ergebnis += [(ziel, t, genannt) for t in teile]
        return _grenzjahre(ergebnis)


class Vorschlag:
    """Ein Eintrag, der die Lücke ganz oder teilweise schließt."""

    def __init__(self, handle, text, grund, aktion, quelle):
        self.handle = handle
        self.text = text
        self.grund = grund
        self.aktion = aktion  # kern.Aktion; ohne tun nicht auswählbar
        self.quelle = quelle  # GOV-Kennung der Fundstelle
        self.unklar = None  # Kennung mit mehreren gleichnamigen Orten


def weg_zu(db, wurzel, ziel, tage=()):
    """Orte vom gewählten Ort bis zu dem mit der Lücke, [wurzel, …, ziel]."""
    for tag in tage:
        weg = kern.Verwendung(db, wurzel).gang(wurzel, tag)[0]
        if ziel in weg:
            return weg[: weg.index(ziel) + 1]
    offen, gesehen = [[wurzel]], {wurzel}
    while offen:
        weg = offen.pop(0)
        if weg[-1] == ziel:
            return weg
        place = kern.ort(db, weg[-1])
        for ref in place.get_placeref_list() if place else ():
            if ref.ref not in gesehen:
                gesehen.add(ref.ref)
                offen.append(weg + [ref.ref])
    return [ziel]


def _mache_vorrang(ziel, teil, links=()):
    """Neuen Oberort eintragen; datierte eigene Angaben weichen in dieser Zeit."""
    ergaenze = kern.Planer._mache_ref(ziel, kern.als_datum(*_aussen(teil)), links)

    def tun(place, planer):
        if not ergaenze(place, planer):
            return False
        refs = place.get_placeref_list()
        neu, behalten = refs[-1], []
        for ref in refs[:-1]:
            alt = kern.wirksam(ref.get_date_object())
            if not _stoert(alt, teil):
                behalten.append(ref)
                continue
            for rest in _ohne([_innen(*alt)], [teil]):
                kopie = PlaceRef(ref)
                kopie.set_date_object(kern.als_datum(*_aussen(rest)))
                behalten.append(kopie)
        place.set_placeref_list(behalten + [neu])
        return True

    return tun


def _stoert(alt, teil):
    return (
        alt is not False
        and alt != (None, None)
        and bool(_schnitt([_innen(*alt)], [teil]))
    )


class Suche:
    """
    Sucht zu den Lücken eines Ortes passende Einträge im GOV.

    waehle(place) fragt nach der GOV-Kennung, wenn ein Ort nicht zu erkennen ist.
    """

    def __init__(self, db, hierarchie, wurzel, luecken, waehle=lambda place: None):
        self.db, self.hier, self.wurzel = db, hierarchie, wurzel
        self.ort, self.art = luecken[0].ort, luecken[0].art
        self.waehle = waehle
        self.nur_hier = getattr(luecken[0], "spitze", False)  # oberster Ort, siehe oh_spitze
        self.luecke = _vereint([_innen(x.von, x.bis) for x in luecken])
        tage = [
            e[0].sortval - kern.SDN_NULL for x in luecken for e in x.ereignisse[:1]
        ] + [x.von if x.von is not None else x.bis for x in luecken]
        self.weg = weg_zu(db, wurzel, self.ort, [t for t in tage if t is not None])
        self.vorschlaege = []
        self.schritte = []  # was gesucht und gefunden wurde, in Worten
        self.kennungen = {}
        self.unten = self.ort  # bekommt einen selbst gewählten Oberort
        self.treffer = {}
        self._gleiche_ab()
        self.planer = kern.Planer(db, hierarchie, self.treffer)
        if self.art == "name":
            self.rest = self._namen()
        else:
            self.rest = self._oberorte()

    # --- welcher Ort ist welcher
    def _gleiche_ab(self):
        self.treffer = kern.gleiche_ab(self.db, self.hier, self.wurzel)
        for kennung, handle in self.kennungen.items():
            for treffer in self.treffer.values():
                if treffer.handle == handle:
                    treffer.handle, treffer.guete = None, kern.NEU
            self.treffer[kennung] = kern.Treffer(handle, kern.SICHER, _("chosen by you"))

    def _kennung(self, handle, darunter):
        """GOV-Kennung zu einem Gramps-Ort auf dem Weg, notfalls nachfragen."""
        for kennung, treffer in self.treffer.items():
            if treffer.handle == handle:
                return kennung
        place = kern.ort(self.db, handle)
        kennung = kern.gov_kennung(place)
        if not kennung and darunter:
            # „Znaim“ in Gramps, „Znaim Land“ im GOV: einziger passender Oberort
            worte = set(kern.norm(kern.suchname(place)).split())
            passend = {
                z
                for z in self.hier.oberorte(darunter)
                if self.treffer.get(z) and not self.treffer[z].handle
                and any(
                    worte <= set(kern.norm(n[0]).split())
                    for n in self.hier.objekte[z].namen
                )
            }  # fmt: skip
            if worte and len(passend) == 1:
                kennung = passend.pop()
                self.schritte.append(
                    _("“%s” is probably “%s” in GOV. Please check.")
                    % (self._name(handle), self.hier.objekte[kennung].hauptname()[0])
                )
                self.treffer[kennung] = kern.Treffer(handle, kern.PRUEFEN, _("Similar name"))
                return kennung
        kennung = kennung or self.waehle(place)
        if kennung:
            self.kennungen[kennung] = handle
            self.hier.ergaenze(kennung)
            self._gleiche_ab()
            self.planer = kern.Planer(self.db, self.hier, self.treffer)
        return kennung

    def _name(self, handle):
        place = kern.ort(self.db, handle)
        return place.get_name().get_value() if place else "?"

    # --- Oberorte
    def _oberorte(self):
        kennungen, darunter = {}, None
        for handle in self.weg:  # von unten, damit die Oberorte bekannt sind
            if handle == self.wurzel:
                kennungen[handle] = self.hier.wurzel
            else:
                kennungen[handle] = self._kennung(handle, darunter)
            darunter = kennungen[handle]
        for handle in reversed(self.weg):  # der erste, den es damals gab
            self.unten = handle
            if self.nur_hier or not kennungen[handle] or not _ohne(
                self.luecke[:1], bestehen(self.hier.objekte[kennungen[handle]])
            ):
                break
        offen, oben = self.luecke, None
        for stufe, handle in enumerate(reversed(self.weg)):
            if not offen or (stufe and self.nur_hier):
                break
            kennung = kennungen[handle]
            if not kennung:
                self.schritte.append(
                    _("“%s” is not assigned in GOV.") % self._name(handle)
                )
                oben = kennung
                continue
            offen = self._stufe(stufe, handle, kennung, oben, offen)
            oben = kennung
        if offen:
            self._hinweis(offen)
        return offen

    def _stufe(self, stufe, handle, kennung, oben, offen):
        obj, name = self.hier.objekte[kennung], self._name(handle)
        gab_es = bestehen(obj)
        fehlte = [t for t in _ohne(offen, gab_es) if t[1] - t[0] >= KURZ]
        funde = []
        for ziel, zeitraum, genannt in self.hier.zuordnungen(kennung):
            if ziel == oben or self.treffer[ziel].handle in self.weg:
                continue
            for teil in _schnitt([zeitraum], offen):
                if teil[1] - teil[0] >= KURZ:
                    funde.append((ziel, teil, genannt))
        funde.sort(
            key=lambda f: (
                -self.hier.einordnung.genauigkeit(self.hier.objekte[f[0]], self.hier.art),
                not f[2],
                f[1],
            )
        )
        vergeben = []
        for ziel, teil, genannt in funde:
            frei = not _schnitt([teil], vergeben)
            if self._anlegen(stufe, handle, kennung, ziel, teil, genannt, frei):
                vergeben.append(teil)
        if stufe:
            text = _("One step back, to “%s”: ") % name
        else:
            text = _("Searched for “%s”: ") % name
        if fehlte:
            text += _("According to GOV this place did not exist %s. ") % zeiten(fehlte)
        if funde:
            text += _("%d %s found.") % (
                len(funde), _("suggestion") if len(funde) == 1 else _("suggestions"),
            )  # fmt: skip
        else:
            text += _("GOV gives no%s enclosing place for this period.") % (
                _(" other") if stufe else ""
            )
        self.schritte.append(text)
        rest = _ohne(offen, [t for _z, t, _g in funde])
        return [t for t in rest if t[1] - t[0] >= KURZ]

    def _anlegen(self, stufe, handle, kennung, ziel, teil, genannt, frei):
        """Vorschlag anhängen; True, wenn er vorab angehakt ist."""
        db, treffer = self.db, self.treffer[ziel]
        place, obj = kern.ort(db, handle), self.hier.objekte[ziel]
        gruende = [
            _("GOV gives exactly this assignment with years.")
            if genannt
            else _(
                "GOV gives the assignment without complete years. The period is derived from "
                "when “%s” existed (%s)."
            )
            % (obj.hauptname()[0], zeiten(bestehen(obj)))
        ]
        eigene = [
            ref
            for ref in place.get_placeref_list()
            if _stoert(kern.wirksam(ref.get_date_object()), teil)
        ]
        for ref in eigene:
            gruende.append(
                _("For this your entry “%s, %s” is left out in this period.")
                % (self._name(ref.ref), kern.kurz_datum(ref.get_date_object()))
            )
        sicher = self.treffer[kennung].guete in (kern.SICHER, kern.WAHRSCHEINLICH)
        an = genannt and frei and not stufe and not eigene and sicher
        an = an and not self.nur_hier  # oberste Orte: nichts vorab anhaken
        if treffer.handle:
            gruende.append(_("In Gramps: %s.") % kern.bezeichnung(kern.ort(db, treffer.handle)))
            if treffer.guete == kern.PRUEFEN:
                gruende.append(_("Please check whether this is the same place."))
                an = False
        aussen = _aussen(teil)
        for beleg in self.hier.belege(kennung, ziel, *aussen):
            gruende.append(_("Source according to GOV: %s.") % beleg.titel.rstrip("."))
        links = self.planer._quellenlinks(kennung, ziel, *aussen)
        tun = _mache_vorrang(ziel, teil, links)
        if self.planer.offen(ziel):
            an, tun = False, None
            gruende.append(
                _(
                    "Cannot be selected: there are several places of the same name for this "
                    "in Gramps. Please first click “Clarify …” on the right."
                )
            )
        elif not treffer.handle:
            gruende.append(_("Will be created."))
        jahr, kette = self._kette(ziel, teil)
        text = "%s  →  %s,  %s" % (self._name(handle), kette[0], zeit(teil))
        if len(kette) > 1:
            gruende.insert(0, _("Further up (%s): %s.") % (jahr, " → ".join(kette[1:])))
        aktion = kern.Aktion(
            handle, kern.bezeichnung(place), _("Add enclosing place"), "", text, an, tun
        )
        self.vorschlaege.append(
            Vorschlag(handle, text, " ".join(gruende), aktion, kennung)
        )
        self.vorschlaege[-1].unklar = self.planer.unklar(ziel)
        return an

    def eigener(self, handle):
        """Selbst gewählten Oberort für die offene Zeit vorschlagen; Fehlertext oder None"""
        db, unten = self.db, self.unten
        if handle == unten or unten in kern.vorfahren(db, handle):
            return _("This place itself lies in “%s”.") % self._name(unten)
        self.planer.treffer.setdefault(handle, kern.Treffer(handle, kern.SICHER, ""))
        place = kern.ort(db, unten)
        for teil in self.rest:
            grund = _("Chosen by you, without a reference.")
            for ref in place.get_placeref_list():
                if _stoert(kern.wirksam(ref.get_date_object()), teil):
                    grund += _(" Your entry “%s, %s” is left out in this period.") % (
                        self._name(ref.ref), kern.kurz_datum(ref.get_date_object()),
                    )  # fmt: skip
            text = "%s  →  %s,  %s" % (self._name(unten), self._name(handle), zeit(teil))
            aktion = kern.Aktion(
                unten, kern.bezeichnung(place), _("Add enclosing place"), "", text, True,
                _mache_vorrang(handle, teil),
            )  # fmt: skip
            self.vorschlaege.append(Vorschlag(unten, text, grund, aktion, None))
        self.rest = []
        return None

    def _kette(self, ziel, teil):
        """(Jahr, Namen vom Vorschlag nach oben) in der Mitte seines Zeitraums"""
        von, bis = teil
        if math.isinf(von):
            von = 1 if math.isinf(bis) else max(1, bis - 366)
        tag = int(von if math.isinf(bis) else (von + bis) // 2)
        namen, stelle = [], ziel
        while stelle and len(namen) < 8:
            namen.append(self.hier.objekte[stelle].name_am(tag))
            stelle = next(
                (
                    z
                    for z, v, b in self.hier.leisten[stelle]
                    if (v is None or v <= tag) and (b is None or tag <= b)
                ),
                None,
            )
        return datetime.date.fromordinal(tag).year, namen

    def _hinweis(self, offen):
        """Was es damals gab, ausdrücklich ohne eine Zuordnung zu behaupten."""
        self.schritte.append(_("Still without a suggestion: %s.") % zeiten(offen))
        eigene = {k for k, t in self.treffer.items() if t.handle in self.weg}
        damals = []
        for kennung in self.hier.leisten:
            zeitraeume = bestehen(self.hier.objekte[kennung])
            if kennung in eigene or IMMER in zeitraeume or not _schnitt(zeitraeume, offen):
                continue
            damals.append(
                "%s (%s)"
                % (self.hier.objekte[kennung].hauptname()[0], zeiten(zeitraeume))
            )
        if damals:
            self.schritte.append(
                _(
                    "These territories from the later hierarchy already or still existed at "
                    "that time: %s. GOV does not say whether the place belonged to them."
                ) % ", ".join(damals[:5])
            )

    # --- Namen
    def _namen(self):
        darunter = None
        for handle in self.weg:
            kennung = (
                self.hier.wurzel
                if handle == self.wurzel
                else self._kennung(handle, darunter)
            )
            darunter = kennung
        if not kennung:
            self.schritte.append(
                _("“%s” is not assigned in GOV.") % self._name(self.ort)
            )
            return self.luecke
        place, offen = kern.ort(self.db, self.ort), self.luecke
        alle = self.hier.objekte[kennung].namen
        namen = kern.sprachen.erlaubte(alle)
        if alle and not namen:
            self.schritte.append(
                _("GOV gives names only in languages that are not checked in the settings.")
            )
        namen = [n for n in namen if n[1] in ("deu", "ger")] or namen
        for name, sprache, von, bis in sorted(
            namen, key=lambda n: (n[2], n[3]) == (None, None)
        ):
            genannt = (von, bis) != (None, None)
            for teil in _schnitt([_innen(von, bis)], offen):
                text = _("Name “%s”,  %s") % (name, zeit(teil))
                eintrag = kern._ortsname((name, sprache, *_aussen(teil)))
                aktion = kern.Aktion(
                    self.ort, kern.bezeichnung(place), _("Additional name"), "", text,
                    genannt, kern.Planer._mache_name(eintrag),
                )  # fmt: skip
                grund = (
                    _("GOV gives the name for this period.")
                    if genannt
                    else _("GOV gives the name without years.")
                )
                self.vorschlaege.append(Vorschlag(self.ort, text, grund, aktion, kennung))
                offen = _ohne(offen, [teil])
        self.schritte.append(
            _("Looking for a name of “%s” for %s.")
            % (self._name(self.ort), zeiten(self.luecke))
        )
        if offen:
            self.schritte.append(_("Still without a suggestion: %s.") % zeiten(offen))
        return offen

    def ausfuehren(self):
        """Angehaktes in einem Schritt übernehmen: (Änderungen, neue Orte)"""
        return self.planer.ausfuehren(
            [v.aktion for v in self.vorschlaege if v.aktion.an and v.aktion.tun]
        )
