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
Von wann bis wann gab es einen Oberort? Das Heilige Römische Reich gilt sonst ohne Datum
auch noch 1900. Die Jahre kommen aus dem GOV oder aus Wikidata, nie aus Vermutungen.
"""

import json
import re
import urllib.parse

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.lib import PlaceRef

import oh_kern as kern
import oh_luecke as luecke
import oh_namen as namen
from oh_zeiten import ZEITEN

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

WIKIDATA = "https://www.wikidata.org/wiki/"
TECHNIK = "https://www.wikidata.org/w/api.php?"
JAHRGENAU = 9  # Genauigkeit in Wikidata: 9 = Jahr, 7 = Jahrhundert
SPIEL = 1  # so viele Jahre Abweichung sind noch keine Meldung


class Bestand:
    """Erstes und letztes Jahr (None = unbekannt oder bis heute) mit Fundstelle"""

    def __init__(self, von, bis, quelle, adresse, unsicher=False):
        self.von, self.bis = von, bis
        self.quelle, self.adresse = quelle, adresse
        self.unsicher = unsicher  # die Fundstelle nennt mehrere Jahre

    def text(self):
        if self.von is None:
            return _("until %d") % self.bis
        return _("from %d") % self.von if self.bis is None else "%d–%d" % (self.von, self.bis)

    def beleg(self):
        text = _("according to %s") % self.quelle
        return text + _(", several years are given there") if self.unsicher else text

    def spanne(self):
        """Zeitraum in Tagen, das ganze erste und letzte Jahr zählen mit"""
        return luecke._innen(
            None if self.von is None else kern.gov_tag("%04d" % self.von, False),
            None if self.bis is None else kern.gov_tag("%04d" % self.bis, True),
        )

    def stelle(self):
        """Adresse zum Nachlesen, bei der Auflösung oder sonst der Gründung"""
        return _marke(self.adresse, "P571" if self.bis is None else "P576")


def _marke(adresse, merkmal):
    """Bei Wikidata gleich zur Zeile mit dem Jahr springen"""
    return adresse + "#" + merkmal if adresse.startswith(WIKIDATA) else adresse


def lies_wikidata(gebiet):
    """(erstes Jahr, letztes Jahr, mehrere Angaben?) aus einem Wikidata-Eintrag"""

    def jahre(merkmal):
        alle = [
            a for a in (gebiet.get("claims") or {}).get(merkmal, [])
            if a.get("rank") != "deprecated"
        ]  # fmt: skip
        alle = [a for a in alle if a.get("rank") == "preferred"] or alle
        ergebnis = []
        for angabe in alle:
            wert = (angabe.get("mainsnak", {}).get("datavalue") or {}).get("value") or {}
            fund = re.match(r"\+(\d+)-", wert.get("time", ""))
            if fund and wert.get("precision", 0) >= JAHRGENAU and 0 < int(fund[1]) < 9999:
                ergebnis.append(int(fund[1]))
            else:
                return []  # nur ungefähr bekannt: keine Grenze behaupten
        return ergebnis

    anfang, ende = jahre("P571"), jahre("P576")
    von, bis = min(anfang, default=None), max(ende, default=None)
    if von is not None and bis is not None and von > bis:
        return None, None, False
    return von, bis, len(set(anfang)) > 1 or len(set(ende)) > 1


def _brauchbar(name, von, bis):
    """
    „Österreich“ gibt es laut Wikidata erst seit 1918 oder 1955. Gemeint ist das Land aber
    auch davor. Ein Anfang ohne Ende zählt darum nur bei Namen wie „Tschechische Republik“.
    """
    return bis is not None or (von is not None and " " in name)


def _gross(place):
    return kern.RANG.get(kern.grund(place.get_type()), 9) <= 5


def _volle_namen(place):
    werte = [n.get_value() for n in place.get_all_names() if n.get_value()]
    return list(dict.fromkeys(namen.reichsform(w) or namen.voll(w) for w in werte))


def _vereint(liste):
    """Mehrere Namen eines Ortes (Herzogtum, dann Königreich Böhmen): die ganze Zeit"""
    von = None if any(b.von is None for b in liste) else min(b.von for b in liste)
    bis = None if any(b.bis is None for b in liste) else max(b.bis for b in liste)
    if von is None and bis is None:
        return None
    quellen = _(" and ").join(dict.fromkeys(b.quelle for b in liste))
    return Bestand(von, bis, quellen, liste[0].adresse, any(b.unsicher for b in liste))


class Kenner:
    """Kennt die Lebenszeit von Orten: Nachgeschlagenes zuerst, dann die Tabelle"""

    def __init__(self):
        self.gefunden = {}  # {Handle: (Namen, Bestand oder None)}

    def frage(self, place):
        worte = _volle_namen(place)
        if place.handle in self.gefunden and self.gefunden[place.handle][0] == worte:
            return self.gefunden[place.handle][1]
        if not worte or not _gross(place):
            return None
        funde = [ZEITEN.get(kern.norm(w)) for w in worte]
        if funde[0] is None:
            return None
        return _vereint(
            [
                Bestand(von, bis, "Wikidata", WIKIDATA + kennung, unsicher)
                for von, bis, kennung, unsicher in filter(None, funde)
            ]
        )

    def suche(self, orte, gov, wiki, holen=None, melden=lambda text: None):
        """Im GOV und bei Wikipedia nachschlagen; liefert die Namen ohne Ergebnis."""
        holen = holen or (lambda adresse: kern.netz_holen(adresse, _("Wikidata server")))
        offen, ohne = {}, []
        for place in orte:
            if not _gross(place):
                continue
            worte = _volle_namen(place)
            kennung = kern.gov_kennung(place)
            if kennung and "gov.genealogy.net" not in kern.ABGESCHALTET:
                melden(place.get_name().get_value())
                teile = luecke.bestehen(gov.objekt(kennung))
                von, bis = luecke._aussen((teile[0][0], teile[-1][1])) if teile else (None,) * 2
                if von is not None or bis is not None:
                    fund = Bestand(
                        von and kern.datetime.date.fromordinal(von).year,
                        bis and kern.datetime.date.fromordinal(bis).year,
                        "GOV", kern.gov_link(kennung).get_path(),
                    )  # fmt: skip
                    self.gefunden[place.handle] = worte, fund
                    continue
            if self.frage(place) is None and worte:
                offen[place.handle] = worte
        alle = sorted({w for worte in offen.values() for w in worte if not set(w) & set("|#<>[]{}")})
        artikel = {}
        for nummer in range(0, len(alle), 40):
            melden(_("Wikipedia and Wikidata"))
            artikel.update(_aus_wikipedia(alle[nummer : nummer + 40], wiki, holen))
        for handle, worte in offen.items():
            funde = [artikel.get(kern.norm(w)) for w in worte]
            fund = _vereint(list(filter(None, funde))) if funde[0] else None
            self.gefunden[handle] = worte, fund
            if fund is None:
                ohne.append(worte[0])
        return ohne


def _aus_wikipedia(worte, wiki, holen):
    """{Name: Bestand} für Artikel, die genau so heißen"""
    antwort = wiki._frage(
        action="query", prop="pageprops", titles="|".join(worte), redirects="1"
    )
    kennungen = {}
    for seite in (antwort.get("query") or {}).get("pages") or []:
        werte = seite.get("pageprops") or {}
        if "wikibase_item" in werte and "disambiguation" not in werte:
            kennungen[werte["wikibase_item"]] = kern.norm(seite["title"])
    if not kennungen:
        return {}
    adresse = TECHNIK + urllib.parse.urlencode(
        {"action": "wbgetentities", "ids": "|".join(kennungen), "props": "claims",
         "format": "json"}
    )  # fmt: skip
    try:
        gebiete = json.loads(holen(adresse)).get("entities") or {}
    except ValueError:
        raise kern.GovFehler(_("The answer from Wikidata cannot be read."))
    ergebnis = {}
    for kennung, name in kennungen.items():
        von, bis, unsicher = lies_wikidata(gebiete.get(kennung) or {})
        if _brauchbar(name, von, bis):
            ergebnis[name] = Bestand(von, bis, "Wikidata", WIKIDATA + kennung, unsicher)
    return ergebnis


def _zeit(ref):
    zeit = kern.wirksam(ref.get_date_object())
    return zeit and luecke._innen(*zeit)


def _ueber(zeit, spanne):
    """Gilt der Eintrag merklich länger, als es den Oberort gab?"""
    spiel = SPIEL * kern.JAHR
    return zeit[0] < spanne[0] - spiel or zeit[1] > spanne[1] + spiel


def _teile(refs, ref, spanne):
    """Was vom Eintrag übrig bleibt; Undatiertes weicht den datierten Einträgen"""
    teile = luecke._schnitt([_zeit(ref)], [spanne])
    if ref.get_date_object().is_empty():
        teile = luecke._ohne(
            teile,
            [_zeit(r) for r in refs if not r.get_date_object().is_empty() and _zeit(r)],
        )
    return [t for t in teile if t[1] - t[0] >= luecke.KURZ]


def _begrenze(oben, spanne):
    def tun(place):
        refs, neu, geaendert = place.get_placeref_list(), [], False
        for ref in refs:
            zeit = _zeit(ref)
            teile = ref.ref == oben and zeit and _ueber(zeit, spanne) and _teile(refs, ref, spanne)
            if not teile:
                neu.append(ref)
                continue
            geaendert = True
            for teil in teile:
                kopie = PlaceRef(ref)
                kopie.set_date_object(kern.als_datum(*luecke._aussen(teil)))
                neu.append(kopie)
        # Gramps nimmt den ersten passenden Eintrag: Undatiertes bleibt am Ende
        place.set_placeref_list(sorted(neu, key=lambda r: r.get_date_object().is_empty()))
        return geaendert

    return tun


def _datiere_namen(spanne):
    def tun(place):
        for name in place.get_all_names():
            if name.get_date_object().is_empty():
                name.set_date_object(kern.als_datum(*luecke._aussen(spanne)))
        return True

    return tun


def pruefe(db, place, kenner, auch_namen=False):
    """Befunde: Oberorte, die länger gelten, als es sie gab. Nie vorab angehakt."""
    befunde, refs = [], place.get_placeref_list()
    for oben in dict.fromkeys(r.ref for r in refs):
        ziel = kern.ort(db, oben)
        bestand = ziel and kenner.frage(ziel)
        if not bestand:
            continue
        spanne = bestand.spanne()
        lang = [r for r in refs if r.ref == oben and _zeit(r) and _ueber(_zeit(r), spanne)]
        if not lang:
            continue
        teile = [t for r in lang for t in _teile(refs, r, spanne)]
        # Eigene Angaben mit Anfang und Ende: nur ein Hinweis, die Quellen sind oft uneins
        offen = any(None in kern.wirksam(r.get_date_object()) for r in lang)
        befund = kern.Befund(
            kern.WARNUNG if offen else kern.HINWEIS, place,
            _("“%s” existed only %s (%s). Here it is entered: %s.")
            % (
                ziel.get_name().get_value(), bestand.text(), bestand.beleg(),
                ", ".join(kern.kurz_datum(r.get_date_object()) for r in lang),
            ),
            _(
                "Let this enclosing place apply only %s. The right one is then still missing "
                "for the rest of the time"
            ) % luecke.zeiten(teile)
            if teile
            else _(
                "Something else is already entered for this time, or it did not exist. "
                "Please check the entry by hand"
            ),
            _begrenze(oben, spanne) if teile else None,
        )  # fmt: skip
        befund.an = False
        befund.adresse = bestand.stelle()
        befunde.append(befund)
    if auch_namen and all(n.get_date_object().is_empty() for n in place.get_all_names()):
        bestand = kenner.frage(place)
        if bestand and bestand.bis is not None:
            befund = kern.Befund(
                kern.HINWEIS, place,
                _("The name has no date. The territory existed %s (%s).")
                % (bestand.text(), bestand.beleg()),
                _(
                    "Give the name this period as well. Outside of it and for events without "
                    "a date, Gramps then shows a question mark"
                ),
                _datiere_namen(bestand.spanne()),
            )  # fmt: skip
            befund.an = False
            befund.adresse = bestand.stelle()
            befunde.append(befund)
    return befunde
