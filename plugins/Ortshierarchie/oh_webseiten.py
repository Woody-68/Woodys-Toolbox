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
"""Welche Webseiten durchsucht werden: feste, abgeschaltete und selbst eingetragene (ohne GTK)."""

import json
import re
import urllib.parse

from gramps.gen.const import GRAMPS_LOCALE as glocale

import oh_kern as kern
import oh_suche as suche
import oh_wiki as wiki

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

# (Kennung, Name, Rechnername, wofür)
FEST = (
    ("gov", "GOV", "gov.genealogy.net", _("places and affiliations for the GOV tab")),
    ("ariadne", _("Ariadne Database"), "raw.githubusercontent.com",
     _("territories and affiliations for the Ariadne tab")),
    ("wikipedia", "Wikipedia", "de.wikipedia.org", _(
        "articles about places and territories, location"
    )),
    ("genwiki", "GenWiki", "wiki.genealogy.net", _("genealogists' pages about places")),
    ("wikisource", "Wikisource", "de.wikisource.org",
     _("old encyclopedias if Wikipedia finds nothing")),
    ("wikidata", "Wikidata", "www.wikidata.org", _("from when to when a territory existed")),
)  # fmt: skip
SUCHSEITEN = {
    "wikipedia": suche.WIKIPEDIA, "genwiki": suche.GENWIKI, "wikisource": suche.WIKISOURCE
}  # fmt: skip
_eigene = {}  # {technik: Seite}, damit dieselbe Webseite dasselbe Objekt bleibt


def _adresse(text):
    return isinstance(text, str) and re.match(r"https?://[^/\s@]+/", text) is not None


def bereinigt(werte):
    """(abgeschaltete Kennungen, eigene Webseiten) aus gelesenen Einstellungen"""
    aus, eigene = werte.get("webseiten_aus"), werte.get("webseiten")
    bekannt = [f[0] for f in FEST]
    aus = [k for k in bekannt if k in aus] if isinstance(aus, list) else []
    gut = []
    for eintrag in eigene if isinstance(eigene, list) else ():
        if (
            isinstance(eintrag, dict)
            and isinstance(eintrag.get("name"), str)
            and _adresse(eintrag.get("technik"))
            and _adresse(eintrag.get("lesen"))
            and eintrag["technik"] not in [e["technik"] for e in gut]
        ):
            gut.append(
                {
                    "name": eintrag["name"][:60], "technik": eintrag["technik"],
                    "lesen": eintrag["lesen"], "an": eintrag.get("an") is not False,
                }  # fmt: skip
            )
    return aus, gut


def anwenden(werte):
    """Abgeschaltetes sperren; liefert (immer durchsuchte, nur ersatzweise durchsuchte)."""
    aus, eigene = bereinigt(werte)
    kern.ABGESCHALTET = {rechner: name for k, name, rechner, _w in FEST if k in aus}
    neu = []
    for eintrag in eigene:
        if eintrag["an"]:
            seite = _eigene.setdefault(
                eintrag["technik"],
                wiki.Seite(eintrag["name"], eintrag["technik"], eintrag["lesen"]),
            )
            neu.append(seite)

    def an(seiten):
        return [s for k, s in SUCHSEITEN.items() if s in seiten and k not in aus]

    return an(suche.ZUERST) + neu, an(suche.WEITERE)


def erkenne(adresse, holen=None):
    """
    Eine eingetippte Adresse prüfen. Durchsuchen lassen sich Seiten mit MediaWiki-Technik,
    sie sagen selbst, wo ihre Suche liegt. Liefert den Eintrag oder wirft GovFehler.
    """
    adresse = adresse.strip()
    if "://" not in adresse:
        adresse = "https://" + adresse
    teile = urllib.parse.urlsplit(adresse)
    if (
        teile.scheme not in ("http", "https")
        or not teile.hostname
        or "." not in teile.hostname
        or "@" in teile.netloc
        or re.search(r"\s", adresse)
    ):
        raise kern.GovFehler(_(
            "This is not an internet address. Example: https://wiki.genealogy.net"
        ))
    rechner = teile.hostname.lower()
    for _kennung, name, fest, _wofuer in FEST:
        if rechner == fest:
            raise kern.GovFehler(_("%s is already in the list.") % name)
    holen = holen or (lambda a: kern.netz_holen(a, _("server of %s") % rechner))
    grund = "%s://%s" % (teile.scheme, teile.netloc)
    ordner = teile.path.rsplit("/", 1)[0]
    for pfad in dict.fromkeys(("/w", "", ordner, "/wiki", "/mediawiki")):
        frage = "%s%s/api.php?action=query&meta=siteinfo&format=json&formatversion=2"
        try:
            antwort = json.loads(holen(frage % (grund, pfad)))
            angaben = antwort["query"]["general"]
            if not str(angaben["generator"]).startswith("MediaWiki"):
                continue
        except kern.NichtErreichbar:
            raise
        except (kern.GovFehler, ValueError, KeyError, TypeError):
            continue
        artikel = str(angaben.get("articlepath") or "/index.php?title=$1").split("$1")[0]
        if not artikel.startswith("/"):
            artikel = "/index.php?title="
        return {
            "name": str(angaben.get("sitename") or rechner)[:60],
            "technik": "%s%s/" % (grund, pfad), "lesen": grund + artikel, "an": True,
        }  # fmt: skip
    raise kern.GovFehler(
        _(
            "%s cannot be searched automatically because the site does not use wiki "
            "technology like Wikipedia or GenWiki. You can evaluate individual texts from "
            "there on the “From Wikipedia and websites” tab under “More” with “Paste text "
            "from a website …”."
        ) % rechner
    )
