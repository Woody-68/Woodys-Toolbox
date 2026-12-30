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
Vorschau für „Frühe Zeit“ (ohne GTK): Vorschläge und Bestand als ein Flussdiagramm und
der Abgleich, welche Lücken mit den angehakten Vorschlägen noch bleiben.
"""

import math

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import Place

import oh_ansicht as ansicht
import oh_kern as kern
from oh_diagramm import Knoten, Zeile
from oh_luecke import _innen, _ohne, _schnitt, zeit

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext


class Probe:
    """Datenbank, in der Änderungen an Orten nur vorgemerkt werden."""

    def __init__(self, db):
        self._db, self._orte = db, {}

    def __getattr__(self, name):
        if name.startswith(("add_", "commit_", "remove_", "transaction")):
            raise AttributeError(name)  # in der Vorschau wird nie gespeichert
        return getattr(self._db, name)

    def has_place_handle(self, handle):
        return handle in self._orte or self._db.has_place_handle(handle)

    def get_place_from_handle(self, handle):
        if handle in self._orte:
            return Place(self._orte[handle])
        return self._db.get_place_from_handle(handle)

    def commit_place(self, place, _trans):
        self._orte[place.handle] = Place(place)

    def add_place(self, place, trans):
        place.set_handle("vorschau %d" % len(self._orte))
        self.commit_place(place, trans)
        return place.handle


def probiere(suche, vorschlaege):
    """So sähe die Datenbank mit diesen Vorschlägen aus."""
    probe = Probe(suche.db)
    planer = kern.Planer(probe, suche.hier, suche.treffer)
    for v in vorschlaege:
        place = kern.ort(probe, v.aktion.handle)
        if v.aktion.tun and place and v.aktion.tun(place, planer):
            kern.sortiere_refs(place)
            probe.commit_place(place, None)
    return probe


def luecken(db, wurzel, bezug, verwendung=None):
    """Alle Lücken auf dem Weg nach oben, vom Jahr 1 bis heute."""
    neu = kern.Verwendung(db, wurzel)
    if verwendung is not None and verwendung.wurzel == wurzel:
        neu.tage = verwendung.tage
    return neu.luecken({wurzel, bezug})


def _spanne(luecke):
    return _innen(luecke.von, luecke.bis)


def abgleich(suche, offen):
    """[Text] zu jeder verbliebenen Lücke, mit dem nächsten Schritt"""
    ende = kern.gov_tag(str(suche.letztes), True)
    ergebnis = []
    for luecke in offen:
        teil = _spanne(luecke)
        text = "%s, %s: %s" % (
            kern.bezeichnung(kern.ort(suche.db, luecke.ort)) if kern.ort(suche.db, luecke.ort)
            else _("new place"),
            zeit(teil),
            _("no enclosing place") if luecke.art == "oberort" else _("no valid name"),
        )  # fmt: skip
        anzahl = len(luecke.ereignisse)
        if anzahl:
            text += _(" (%d %s affected)") % (
                anzahl, _("event") if anzahl == 1 else _("events"),
            )  # fmt: skip
        passend = [
            v.ziel_name
            for v in suche.vorschlaege
            if v.aktion.handle == luecke.ort and not v.aktion.an
            and luecke.art == "oberort" and _schnitt([v.teil], [teil])
        ]  # fmt: skip
        if passend:
            namen = list(dict.fromkeys(passend))
            text += _(". Not checked yet: ") + ", ".join(namen[:4])
            text += " …" if len(namen) > 4 else ""
        elif teil[0] > ende:
            text += _(". After applying, click the gap in the main window")
        elif luecke.art == "oberort" and luecke.ort == suche.handle:
            text += _(". The map knows no realm here")
        elif luecke.art == "oberort":
            text += _(". To fill it, choose this place above under “Enter at”")
        ergebnis.append(text if text.endswith("…") else text + ".")
    return ergebnis


def _anfang(zeile):
    spanne = zeile.zeit
    if isinstance(zeile.daten, kern.Luecke):
        spanne = (zeile.daten.von, zeile.daten.bis)
    if not spanne or spanne[0] is None:
        return -math.inf
    return spanne[0]


def diagramm(suche, wurzel, offen):
    """
    (Knoten, Kanten, {Kasten: [Vorschlag]}). 'offen': Lücken, für die es keinen
    Vorschlag gibt. Anhaken ändert nur Farben und Texte, damit die Kästen stehen bleiben.
    """
    db, ende = suche.db, kern.gov_tag(str(suche.letztes), True)
    knoten, roh = ansicht.bestand(
        db, wurzel,
        [l for l in offen if _spanne(l)[0] <= ende and kern.ort(db, l.ort)],
    )  # fmt: skip
    linien = {}
    for von, nach, zeilen in roh:
        # Einträge aus späterer Zeit gehören nicht in dieses Bild
        zeilen = [z for z in zeilen if _anfang(z) <= ende]
        if zeilen:
            linien[von, nach] = zeilen
    for kasten in knoten.values():
        if kasten.titel == _("Gap"):
            kasten.zeilen = [_("no suggestion available"), _("click")]
            kasten.hinweis = _("Click to see what you can do here")
    _markiere_gekuerztes(suche, linien)
    ziele = {}

    def kasten_fuer(ziel):
        treffer = suche.treffer[ziel]
        schluessel = treffer.handle or ziel
        if schluessel in knoten:
            return schluessel
        if treffer.handle:
            pruefen = treffer.guete == kern.PRUEFEN
            place = kern.ort(db, treffer.handle)
            knoten[schluessel] = Knoten(
                place.get_name().get_value(),
                [(_("please check: %s") if pruefen else _("in Gramps: %s")) % place.gramps_id],
                "pruefen" if pruefen else "vorhanden",
                treffer.grund,
            )
            return schluessel
        unklar = treffer.guete == kern.MEHRDEUTIG
        obj = suche.hier.objekte[ziel]
        name = obj.namen[0][0]
        titel = kern.neuer_name(name, suche.hier.einordnung.gramps_typ(obj))
        knoten[schluessel] = Knoten(
            name if unklar else titel,
            [_("⚠ %s: click") % treffer.grund if unklar else _("not yet in Gramps")],
            "pruefen" if unklar else "neu",
        )
        for oben, von, bis in suche.hier.leisten.get(ziel, ()):
            linien.setdefault((schluessel, kasten_fuer(oben)), []).append(
                Zeile(
                    kern.kurz_datum(kern.als_datum(von, bis)), (von, bis), "folgt",
                    hinweis=_("Is included when the territory is created"),
                )
            )  # fmt: skip
        return schluessel

    for v in suche.vorschlaege:
        if v.aktion.handle not in knoten:  # nicht mit dem gewählten Ort verbunden
            place = kern.ort(db, v.aktion.handle)
            knoten[v.aktion.handle] = Knoten(
                place.get_name().get_value(), [_("in Gramps: ") + place.gramps_id]
            )
        nach = kasten_fuer(v.ziel)
        ziele.setdefault(nach, []).append(v)
        zeile = Zeile(
            zeit(v.teil) + (" ⚠" if v.achtung else ""), v.teil,
            "offen" if v.aktion.tun is None else "aendern" if v.aendert else "neu",
            v.aktion.an if v.aktion.tun else None, v, "%s\n%s" % (v.text, v.grund),
        )  # fmt: skip
        zeile.klickbar = True
        linien.setdefault((v.aktion.handle, nach), []).append(zeile)
    for schluessel, vs in ziele.items():
        if any(v.aktion.tun for v in vs):
            knoten[schluessel].hinweis = (
                _("Click to check or uncheck all periods of this territory")
            )
            if knoten[schluessel].art == "neu":
                knoten[schluessel].blass = not any(v.aktion.an for v in vs)
    # was mit einem angehakten neuen Gebiet angelegt wird, ist nicht mehr blass
    offen = [k for k, vs in ziele.items() if knoten[k].art == "neu" and not knoten[k].blass]
    while offen:
        stelle = offen.pop()
        for (von, nach), zeilen in linien.items():
            if von == stelle and knoten[nach].blass and any(z.art == "folgt" for z in zeilen):
                knoten[nach].blass = False
                offen.append(nach)
    # nur, was mit dem Ort verbunden ist, in zeitlicher Folge
    for zeilen in linien.values():
        zeilen.sort(key=_anfang)
    kanten = sorted(
        ((von, nach, z) for (von, nach), z in linien.items()), key=lambda k: _anfang(k[2][0])
    )
    da, stapel = set(), [wurzel] + [v.aktion.handle for v in suche.vorschlaege]
    while stapel:
        stelle = stapel.pop()
        if stelle not in da:
            da.add(stelle)
            stapel += [nach for von, nach, _z in kanten if von == stelle]
    return (
        {k: n for k, n in knoten.items() if k in da},
        [k for k in kanten if k[0] in da],
        ziele,
    )


def _markiere_gekuerztes(suche, linien):
    """Vorhandene Einträge zeigen, die einem angehakten Vorschlag weichen."""
    an = [v for v in suche.vorschlaege if v.aktion.an and v.aendert]
    if not an:
        return
    handles = {v.aktion.handle for v in an}
    for (von, _nach), zeilen in linien.items():
        if von not in handles:
            continue
        for zeile in zeilen:
            if zeile.daten is not None or not zeile.zeit or zeile.zeit == (None, None):
                continue  # Einträge ohne Datum bleiben und gelten nur für den Rest
            rest = [_innen(*zeile.zeit)]
            for v in an:
                if v.aktion.handle == von:
                    rest = _ohne(rest, [v.teil])
            if rest == [_innen(*zeile.zeit)]:
                continue
            if rest:
                zeile.text = _("%s\ninstead of %s") % (", ".join(zeit(t) for t in rest), zeile.text)
                zeile.art = "aendern"
            else:
                zeile.text, zeile.art = _("dropped: ") + zeile.text, "weg"
            zeile.hinweis = _("Gives way to the checked suggestions")
