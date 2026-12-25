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
# Co-authored-by: Claude Opus 5.5 <noreply@anthropic.com>
#
# Gramplet Ereigniskarte – Registrierung für Gramps 5.2 und 6.x
# (Namen und Beschreibungen in der Sprache von Gramps)
#

from gramps.gen.const import GRAMPS_LOCALE as _ek_locale

_ek_texts = {'de': ('Ereigniskarte',
        'Landkarte mit allen Ereignissen der aktiven Person (auf Wunsch mit Familie), verbunden als '
        'Lebensweg.'),
 'en': ('Event map',
        'Map with all events of the active person (optionally with family), connected as a life path.'),
 'fr': ('Carte des événements',
        'Carte avec tous les événements de la personne active (avec la famille au choix), reliés comme un '
        'parcours de vie.'),
 'nl': ('Gebeurtenissenkaart',
        'Kaart met alle gebeurtenissen van de actieve persoon (desgewenst met gezin), verbonden als '
        'levensloop.'),
 'pl': ('Mapa wydarzeń',
        'Mapa ze wszystkimi wydarzeniami aktywnej osoby (opcjonalnie z rodziną), połączonymi jako droga '
        'życia.'),
 'cs': ('Mapa událostí',
        'Mapa se všemi událostmi aktivní osoby (volitelně s rodinou), propojenými jako životní cesta.'),
 'it': ('Mappa degli eventi',
        'Mappa con tutti gli eventi della persona attiva (a scelta con la famiglia), collegati come percorso '
        'di vita.'),
 'es': ('Mapa de eventos',
        'Mapa con todos los eventos de la persona activa (opcionalmente con la familia), unidos como '
        'trayectoria vital.'),
 'sv': ('Händelsekarta',
        'Karta med alla händelser för den aktiva personen (valfritt med familjen), förbundna som en '
        'livsväg.'),
 'da': ('Begivenhedskort',
        'Kort med alle begivenheder for den aktive person (eventuelt med familien), forbundet som en '
        'livsvej.'),
 'nb': ('Hendelseskart',
        'Kart med alle hendelser for den aktive personen (eventuelt med familien), forbundet som en '
        'livsvei.'),
 'fi': ('Tapahtumakartta',
        'Kartta, jossa aktiivisen henkilön kaikki tapahtumat (halutessa perheen kanssa) yhdistettynä '
        'elämänpoluksi.'),
 'pt': ('Mapa de eventos',
        'Mapa com todos os eventos da pessoa ativa (opcionalmente com a família), ligados como percurso de '
        'vida.'),
 'hu': ('Eseménytérkép',
        'Térkép az aktív személy összes eseményével (igény szerint a családdal), életútként összekötve.'),
 'sl': ('Zemljevid dogodkov',
        'Zemljevid z vsemi dogodki aktivne osebe (po želji z družino), povezanimi kot življenjska pot.'),
 'is': ('Atburðakort',
        'Kort með öllum atburðum virka einstaklingsins (ef vill með fjölskyldu), tengdum sem lífsleið.')}

_ek_lang = (getattr(_ek_locale, "lang", "") or "de")[:2].lower()
_ek_lang = {"nn": "nb", "no": "nb"}.get(_ek_lang, _ek_lang)
_ek = _ek_texts.get(_ek_lang, _ek_texts["en"])

# Passende Gramps-Version (6.0, 6.1, …): so lädt das Plugin in jeder 6.x-Version
try:
    import gramps.version as _gv
    _ek_target = getattr(_gv, "major_version", "") or ".".join(_gv.VERSION.split(".")[:2])
except Exception:
    _ek_target = "6.0"
if not _ek_target.startswith(("5.2", "6.")):
    _ek_target = "6.0"

# Die Kennung (id) bleibt wie bisher, damit das Gramplet an seinem Platz bleibt.
register(
    GRAMPLET,
    id="grampsmodern_eventmap",
    name=_ek[0],
    description=_ek[1],
    version="0.29.0",
    gramps_target_version=_ek_target,
    status=STABLE,
    fname="gramplet_ereigniskarte.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    height=320,
    expand=True,
    gramplet="EventMapGramplet",
    gramplet_title=_ek[0],
    navtypes=["Person"],
)
