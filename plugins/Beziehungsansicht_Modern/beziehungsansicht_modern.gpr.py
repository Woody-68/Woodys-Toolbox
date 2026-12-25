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
# Beziehungsansicht Modern – Registrierung für Gramps 5.2 und 6.x
# (Namen und Beschreibungen in der Sprache von Gramps)
#

from gramps.gen.const import GRAMPS_LOCALE as _bm_locale

_bm_texts = {'de': ('Modern view',
        'Beziehungsansicht in drei Darstellungen: Karten (Großeltern, Eltern, Familie, Kinder), Netz und '
        'drehbare Kugel mit allen Verbindungen. Rechts Ereignisse, Paten, Quellen.',
        'Beziehungsnetz und drehbare Beziehungskugel um die aktive Person.'),
 'en': ('Modern view',
        'Relationship view in three styles: cards (grandparents, parents, family, children), network and a '
        'rotatable sphere with all connections. Events, godparents and sources on the right.',
        'Relationship network and rotatable relationship sphere around the active person.'),
 'fr': ('Modern view',
        'Vue des relations en trois styles : cartes (grands-parents, parents, famille, enfants), réseau et '
        'sphère orientable avec tous les liens. À droite : événements, parrains, sources.',
        'Réseau et sphère orientable des relations autour de la personne active.'),
 'nl': ('Modern view',
        'Relatieweergave in drie vormen: kaarten (grootouders, ouders, gezin, kinderen), netwerk en '
        'draaibare bol met alle verbindingen. Rechts gebeurtenissen, peetouders, bronnen.',
        'Relatienetwerk en draaibare relatiebol rond de actieve persoon.'),
 'pl': ('Modern view',
        'Widok relacji w trzech formach: karty (dziadkowie, rodzice, rodzina, dzieci), sieć i obracana kula '
        'ze wszystkimi powiązaniami. Po prawej wydarzenia, chrzestni, źródła.',
        'Sieć i obracana kula powiązań wokół aktywnej osoby.'),
 'cs': ('Modern view',
        'Pohled na vztahy ve třech podobách: karty (prarodiče, rodiče, rodina, děti), síť a otočná koule se '
        'všemi vazbami. Vpravo události, kmotři, prameny.',
        'Síť vztahů a otočná koule vztahů kolem aktivní osoby.'),
 'it': ('Modern view',
        'Vista delle relazioni in tre forme: schede (nonni, genitori, famiglia, figli), rete e sfera '
        'girevole con tutti i collegamenti. A destra eventi, padrini, fonti.',
        'Rete e sfera girevole delle relazioni attorno alla persona attiva.'),
 'es': ('Modern view',
        'Vista de relaciones en tres formas: tarjetas (abuelos, padres, familia, hijos), red y esfera '
        'giratoria con todas las conexiones. A la derecha eventos, padrinos, fuentes.',
        'Red y esfera giratoria de relaciones en torno a la persona activa.'),
 'sv': ('Modern view',
        'Relationsvy i tre former: kort (mor- och farföräldrar, föräldrar, familj, barn), nätverk och ett '
        'vridbart klot med alla kopplingar. Till höger händelser, faddrar, källor.',
        'Relationsnätverk och vridbart relationsklot kring den aktiva personen.'),
 'da': ('Modern view',
        'Relationsvisning i tre former: kort (bedsteforældre, forældre, familie, børn), netværk og en '
        'drejelig kugle med alle forbindelser. Til højre begivenheder, faddere, kilder.',
        'Relationsnetværk og drejelig relationskugle omkring den aktive person.'),
 'nb': ('Modern view',
        'Relasjonsvisning i tre former: kort (besteforeldre, foreldre, familie, barn), nettverk og en '
        'roterbar kule med alle forbindelser. Til høyre hendelser, faddere, kilder.',
        'Relasjonsnettverk og roterbar relasjonskule rundt den aktive personen.'),
 'fi': ('Modern view',
        'Suhdenäkymä kolmessa muodossa: kortit (isovanhemmat, vanhemmat, perhe, lapset), verkosto ja '
        'pyöritettävä pallo kaikkine yhteyksineen. Oikealla tapahtumat, kummit, lähteet.',
        'Suhdeverkosto ja pyöritettävä suhdepallo aktiivisen henkilön ympärillä.'),
 'pt': ('Modern view',
        'Vista de relações em três formas: cartões (avós, pais, família, filhos), rede e esfera giratória '
        'com todas as ligações. À direita eventos, padrinhos, fontes.',
        'Rede e esfera giratória de relações em torno da pessoa ativa.'),
 'hu': ('Modern view',
        'Kapcsolati nézet három formában: kártyák (nagyszülők, szülők, család, gyermekek), háló és '
        'forgatható gömb minden kapcsolattal. Jobbra események, keresztszülők, források.',
        'Kapcsolati háló és forgatható kapcsolati gömb az aktív személy körül.'),
 'sl': ('Modern view',
        'Pogled odnosov v treh oblikah: kartice (stari starši, starši, družina, otroci), mreža in vrtljiva '
        'krogla z vsemi povezavami. Desno dogodki, botri, viri.',
        'Mreža odnosov in vrtljiva krogla odnosov okoli aktivne osebe.'),
 'is': ('Modern view',
        'Tengslasýn í þremur myndum: spjöld (afi og amma, foreldrar, fjölskylda, börn), net og snúanleg kúla '
        'með öllum tengslum. Til hægri atburðir, guðforeldrar, heimildir.',
        'Tengslanet og snúanleg tengslakúla umhverfis virka einstaklinginn.')}

_bm_lang = (getattr(_bm_locale, "lang", "") or "de")[:2].lower()
_bm_lang = {"nn": "nb", "no": "nb"}.get(_bm_lang, _bm_lang)
_bm = _bm_texts.get(_bm_lang, _bm_texts["en"])

# Passende Gramps-Version (6.0, 6.1, …): so lädt das Plugin in jeder 6.x-Version
try:
    import gramps.version as _gv
    _bm_target = getattr(_gv, "major_version", "") or ".".join(_gv.VERSION.split(".")[:2])
except Exception:
    _bm_target = "6.0"
if not _bm_target.startswith(("5.2", "6.")):
    _bm_target = "6.0"

# Die Kennung (id) bleibt wie bei "Gramps Modern", damit Gramps die
# gespeicherten Einstellungen der Ansicht weiter findet.
register(
    VIEW,
    id="grampsmodern_relview",
    name=_bm[0],
    description=_bm[1],
    version="0.29.0",
    gramps_target_version=_bm_target,
    status=STABLE,
    fname="beziehungsansicht_modern.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    category=("Relationships", _("Relationships")),
    viewclass="ModernRelationshipView",
    stock_icon="gramps-family",
)

# Netz und Kugel zusätzlich als eigene Ansicht "Sphere" unter Diagramme
register(
    VIEW,
    id="beziehungsansicht_sphere",
    name="Sphere",
    description=_bm[2],
    version="0.29.0",
    gramps_target_version=_bm_target,
    status=STABLE,
    fname="beziehungsansicht_modern.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    category=("Ancestry", _("Charts")),
    viewclass="SphereView",
    stock_icon="gramps-pedigree",
)

# Rechtsklick "Netzdiagramm öffnen" in den Referenzen-Listen von Gramps
register(
    GENERAL,
    id="beziehungsansicht_referenzen",
    name="%s – %s" % (_bm[0], _("References")),
    description=_bm[1],
    version="0.29.0",
    gramps_target_version=_bm_target,
    status=STABLE,
    fname="beziehungsansicht_referenzen.py",
    authors=["Stefan Fleischmann", "Claude (Anthropic)"],
    authors_email=[""],
    load_on_reg=True,
)
