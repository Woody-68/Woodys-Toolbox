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
"""Übersetzt Gramps-Bestand und Vorschläge in Kästen und Linien (ohne GTK-Aufrufe)."""

from gramps.gen.const import GRAMPS_LOCALE as glocale

import oh_kern as kern
from oh_diagramm import Knoten, Zeile

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext


def bestand(db, wurzel, luecken=(), befunde=None, spitzen=None):
    """
    Alle Oberorte eines Ortes, wie sie jetzt in Gramps stehen, dazu die zeitlichen
    Lücken und je Ort die Ergebnisse der Prüfung {Handle: [Befund]}. spitzen:
    {Handle: Zeile}, siehe oh_spitze.
    """
    knoten, kanten, offen = {}, [], [wurzel]
    while offen:
        handle = offen.pop(0)
        if handle in knoten:
            continue
        place = kern.ort(db, handle)
        if place is None:
            knoten[handle] = Knoten("?", [_("missing from the database")], "fremd")
            continue
        knoten[handle] = Knoten(
            place.get_name().get_value() or "?",
            ["%s · %s" % (place.get_type(), place.gramps_id)],
            "ort" if handle == wurzel else "vorhanden",
            _("Double-click opens the place"),
        )
        funde = (befunde or {}).get(handle)
        if funde:
            kasten = knoten[handle]
            kasten.zeilen.append(
                _("⚠ %d %s: click")
                % (len(funde), _("issue") if len(funde) == 1 else _("issues"))
            )
            kasten.hinweis = "\n".join("• " + f.text for f in funde)
            doppelt = next((f.gleiche for f in funde if f.gleiche), None)
            if doppelt:
                kasten.zeilen.append(_("%d places with the same name") % len(doppelt))
            stufen = {f.stufe for f in funde}
            if handle != wurzel and kern.FEHLER in stufen:
                kasten.art = "fremd"
            elif handle != wurzel and kern.WARNUNG in stufen:
                kasten.art = "pruefen"
        if spitzen and handle in spitzen:
            knoten[handle].zeilen.append(spitzen[handle])
            knoten[handle].hinweis += (
                _(
                    "\n"
                    "Click: get suggestions for an enclosing place, choose one yourself or "
                    "confirm this as the topmost place"
                )
            )
        linien = {}
        for rang, ref in enumerate(place.get_placeref_list()):
            datum = ref.get_date_object()
            zeile = Zeile(kern.kurz_datum(datum), kern.wirksam(datum))
            zeile.rang = rang
            linien.setdefault(ref.ref, []).append(zeile)
            offen.append(ref.ref)
        kanten += [(handle, ziel, zeilen) for ziel, zeilen in linien.items()]
    zusatz = {}
    for luecke in luecken:
        if luecke.ort not in knoten:
            continue
        anzahl = len(luecke.ereignisse)
        art = "weg" if anzahl else "offen"
        zeile = Zeile(
            "%s\n%s"
            % (
                luecke.zeit() if luecke.von or luecke.bis else _("always"),
                "%d %s" % (anzahl, _("event") if anzahl == 1 else _("events"))
                if anzahl
                else _("no event"),
            ),
            # ohne gültigen Namen geht der Weg nach oben trotzdem weiter
            luecke.art == "oberort" and (luecke.von, luecke.bis),
            art,
            None,
            luecke,
            _("Click to look for suggestions for this period"),
        )
        zeile.klickbar = True
        zeile.rang = 10**6  # gilt nur, wenn kein Eintrag passt
        zusatz.setdefault((luecke.ort, luecke.art), []).append(zeile)
    for schluessel, zeilen in zusatz.items():
        handle, art = schluessel
        betroffen = any(z.art == "weg" for z in zeilen)
        knoten[schluessel] = Knoten(
            _("Gap"),
            [
                _("no enclosing place entered") if art == "oberort" else _("no valid name: “?”"),
                _("click: look for suggestions"),
            ],
            "fremd" if betroffen else "pruefen",
            _(
                "“%s” has no entry for this period.\n"
                "Click to look for suggestions in GOV and to see the affected events."
            )
            % knoten[handle].titel,
            True,
        )
        kanten.append((handle, schluessel, zeilen))
    return knoten, kanten


WEITERE = ("weitere", "orte")  # Kasten für Unterorte, die nicht mehr hineinpassen


def verbindungen(db, wurzel, grenze):
    """
    Der Ort mit allen Oberorten und den Orten, die unmittelbar zu ihm gehören
    (höchstens 'grenze'): (Knoten, Kanten, Zahl der Oberorte, Zahl der Unterorte).
    """
    knoten, kanten = bestand(db, wurzel)
    oben = len({nach for von, nach, _z in kanten if von == wurzel})
    kinder = {h for _k, h in db.find_backlink_handles(wurzel, ["Place"])} - {wurzel}
    kinder = [p for p in (kern.ort(db, h) for h in kinder) if p]
    kinder.sort(key=lambda p: (kern.norm(p.get_name().get_value()), p.gramps_id))
    vorhanden = {(von, nach) for von, nach, _z in kanten}
    for place in kinder[:grenze]:
        zeilen = [
            Zeile(kern.kurz_datum(r.get_date_object()), kern.wirksam(r.get_date_object()))
            for r in place.get_placeref_list()
            if r.ref == wurzel
        ]
        if place.handle not in knoten:
            knoten[place.handle] = Knoten(
                place.get_name().get_value() or "?",
                ["%s · %s" % (place.get_type(), place.gramps_id)],
                "vorhanden",
                _("Double-click opens the place"),
            )
        if zeilen and (place.handle, wurzel) not in vorhanden:
            kanten.append((place.handle, wurzel, zeilen))
    rest = len(kinder) - grenze
    if grenze and rest > 0:
        knoten[WEITERE] = Knoten(
            _("… %d more places") % rest, [_("click to show more of them")], blass=True
        )
        kanten.append((WEITERE, wurzel, [Zeile("…", False)]))
    return knoten, kanten, oben, len(kinder)


def entstehende(hierarchie, treffer, aktionen):
    """Orte, die mit den angehakten Vorschlägen neu angelegt würden."""
    offen = [a.kante[1] for a in aktionen if a.an and a.tun and a.kante]
    neu = set()
    while offen:
        ziel = offen.pop()
        if ziel in neu or ziel not in treffer or treffer[ziel].handle:
            continue
        neu.add(ziel)
        offen += [z for z, _v, _b in hierarchie.leisten[ziel]]
    return neu


ART = {
    _("Add enclosing place"): "neu",
    _("Change period"): "aendern",
    _("Remove enclosing place"): "weg",
    _("Assignment open"): "offen",
}


def angaben(schluessel, treffer, aktionen):
    """Vorschläge zum Ort selbst: Namen, Koordinaten, Links."""
    handle = treffer[schluessel].handle
    return [a for a in aktionen if a.kante is None and handle and a.handle == handle]


UNBEKANNT = _("Time unknown")


def vorschlaege(db, hierarchie, treffer, aktionen, frueher=None, gedeckt=None):
    """
    Die Hierarchie der Quelle samt dem, was sich übernehmen lässt. 'frueher': Einträge
    aus der Zeit, zu der die Quelle nichts sagt {Schlüssel: [PlaceRef]}. 'gedeckt':
    Zeiträume der Quelle, die eine eigene Angabe schon einschließt {Kante: [Datum]}.
    """
    neu = entstehende(hierarchie, treffer, aktionen)
    knoten, linien = {}, {}
    for schluessel in hierarchie.leisten:
        obj, stand = hierarchie.objekte[schluessel], treffer[schluessel]
        place = kern.ort(db, stand.handle)
        typ = hierarchie.einordnung.name(obj)
        zeilen, art, blass = [typ], "vorhanden", False
        if place is None:
            blass = schluessel not in neu
            if stand.guete == kern.MEHRDEUTIG:
                art = "pruefen"
                zeilen.append(_("⚠ %s: click") % stand.grund)
            else:
                art = "neu"
                zeilen.append(_("will be created") if not blass else _("not yet in Gramps"))
                name = obj.hauptname()[0]
                kurz = kern.neuer_name(name, hierarchie.einordnung.gramps_typ(obj))
                if kurz != name:
                    zeilen.append(_("as “%s”") % kurz)
        else:
            name = place.get_name().get_value()
            gleich = kern.norm(name) == kern.norm(obj.hauptname()[0])
            text = _("in Gramps: ") + (
                place.gramps_id if gleich else kern.bezeichnung(place)
            )
            if schluessel == hierarchie.wurzel:
                art = "ort"
            elif stand.guete == kern.PRUEFEN:
                art, text = "pruefen", _("please check: ") + kern.bezeichnung(place)
            zeilen.append(text)
            weiterer = next(
                (n for n in place.get_alternative_names()
                 if kern.norm(n.get_value()) == kern.norm(obj.hauptname()[0])), None,
            )  # fmt: skip
            if not gleich and weiterer:
                zeit = weiterer.get_date_object()
                zeilen.append(
                    _("additional name there")
                    + ("" if zeit.is_empty() else ": " + kern.kurz_datum(zeit))
                )
            extra = angaben(schluessel, treffer, aktionen)
            if extra:
                zeilen.append(
                    _("Details: %d of %d checked") % (sum(a.an for a in extra), len(extra))
                )
        hinweis = "%s (%s)" % (stand.guete, stand.grund)
        if hasattr(hierarchie, "hinweis"):
            hinweis = "%s\n%s" % (hierarchie.hinweis(schluessel), hinweis)
        knoten[schluessel] = Knoten(
            obj.hauptname()[0], zeilen, art, hinweis + _("\nClick for more"), blass
        )
    nach_handle = {t.handle: s for s, t in treffer.items() if t.handle}
    nach_kante = {a.kante: a for a in aktionen if a.kante}
    for schluessel, leiste in hierarchie.leisten.items():
        weitere = hierarchie.weitere.get(schluessel, [])
        for rang, (ziel, von, bis) in enumerate(leiste + weitere):
            zusatz = rang >= len(leiste)
            text = kern.kurz_datum(kern.als_datum(von, bis))
            if (von, bis) == (None, None):
                text = UNBEKANNT
            elif hierarchie.stichjahr(schluessel, ziel, von, bis):
                text = _("recorded ") + text
            aktion = nach_kante.get((schluessel, ziel, von, bis))
            if aktion:
                if aktion.art == _("Change period"):
                    text += "\n%s %s" % (_("instead of") if aktion.tun else _("in Gramps:"), aktion.alt)
                zeile = Zeile(
                    text, (von, bis), ART[aktion.art],
                    aktion.an if aktion.tun else None, aktion,
                    "\n".join(t for t in (aktion.art, aktion.hinweis) if t),
                )  # fmt: skip
            elif (schluessel, ziel, von, bis) in (gedeckt or {}):
                eigen = ", ".join(
                    kern.kurz_datum(d) for d in gedeckt[(schluessel, ziel, von, bis)]
                )
                zeile = Zeile(
                    "%s\n%s %s" % (text, _("in Gramps:"), eigen), (von, bis),
                    hinweis=_("Your entry in Gramps already includes this period."),
                )  # fmt: skip
            elif treffer[schluessel].handle:
                zeile = Zeile(text, (von, bis), hinweis=_("Already in Gramps"))
            elif zusatz:
                zeile = Zeile(
                    text, (von, bis), "offen",
                    hinweis=_(
                        "Also recorded %s. Can be selected individually once the lower place "
                        "exists in Gramps"
                    ) % hierarchie.wo,
                )  # fmt: skip
            else:
                zeile = Zeile(
                    text, (von, bis), "folgt",
                    hinweis=_("Is included when the place is created"),
                )  # fmt: skip
            zeile.rang = rang
            if text.startswith(_("recorded ")):
                zeile.hinweis += (
                    _("\nGOV gives only this one year. How long it applied is unknown.")
                )
            belege = hierarchie.belege(schluessel, ziel, von, bis)
            for beleg in belege:
                zeile.hinweis += _("\nSource %s: %s") % (hierarchie.laut, beleg.titel)
            if zeile.haken is not None and any(b.adressen for b in belege):
                zeile.hinweis += _("\nWhen you apply this, its link is added to the place.")
            if text.startswith(UNBEKANNT):
                zeile.vermerk = UNBEKANNT
            if zusatz:
                zeile.zeit = False  # „Wozu gehörte …?“ folgt der Zeitleiste
            linien.setdefault((schluessel, ziel), []).append(zeile)
    for aktion in aktionen:
        if aktion.art != _("Remove enclosing place"):
            continue
        unten, handle, von, _bis = aktion.kante
        ziel = nach_handle.get(handle, handle)
        if ziel not in knoten:
            place = kern.ort(db, handle)
            knoten[ziel] = Knoten(
                place.get_name().get_value() if place else "?",
                [_("only in Gramps, not in the source")], "fremd",
                _("Is kept if you do not check anything"),
            )  # fmt: skip
        linien.setdefault((unten, ziel), []).append(
            Zeile(_("remove: ") + von, False, "weg", aktion.an, aktion, aktion.hinweis)
        )
    for unten, refs in (frueher or {}).items():
        for ref in refs:
            ziel, place = nach_handle.get(ref.ref, ref.ref), kern.ort(db, ref.ref)
            if place is None:
                continue
            if ziel not in knoten:
                knoten[ziel] = Knoten(
                    place.get_name().get_value(), [_("in Gramps: ") + place.gramps_id],
                    "vorhanden", _("Already in Gramps"),
                )  # fmt: skip
            linien.setdefault((unten, ziel), []).append(
                Zeile(
                    kern.kurz_datum(ref.get_date_object()), False,
                    hinweis=_("Already in Gramps. The source says nothing about this period."),
                )
            )  # fmt: skip
    return knoten, [(von, nach, z) for (von, nach), z in linien.items()]
