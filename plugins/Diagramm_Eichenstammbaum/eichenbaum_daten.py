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
# Stammbaum – Daten: Wer steht im Baum?
#
# Der Stamm ist die Mannesstammlinie vom Stammvater (unten) bis zur
# Endperson (oben). An jeder Stufe wachsen die Geschwister als Äste
# heraus, mit Partnern und – je nach Einstellung – ihren Nachkommen.
# Dieses Modul kennt Gramps nur über eine kleine "Quelle" (siehe
# GrampsQuelle); so lässt es sich auch mit erfundenen Daten testen.
#

try:
    from gramps.gen.const import GRAMPS_LOCALE as glocale
    try:
        _trans = glocale.get_addon_translator(__file__)
    except ValueError:  # Sprache ohne Übersetzung: Englisch
        _trans = glocale.translation
    _ = _trans.gettext
except ImportError:  # Tests ohne Gramps
    def _(text, _context=""):
        return text

MAENNLICH, WEIBLICH, UNBEKANNT = "m", "w", "u"

# Schutz vor riesigen Bildern (Gramps bleibt bedienbar)
MAX_PERSONEN = 2500


class Mensch:
    """Eine Person, so wie sie auf einem Schild steht."""

    def __init__(self, handle, vorname="", nachname="", geschlecht=UNBEKANNT,
                 geburt="", tod="", jahr=None, gramps_id="", geburtsort="", privat=False):
        self.handle = handle
        self.vorname = vorname
        self.nachname = nachname
        self.geschlecht = geschlecht
        self.geburt = geburt      # fertiger Text, z. B. "* 12.3.1734" oder "~ 1734"
        self.tod = tod            # z. B. "† 1790"
        self.jahr = jahr          # Geburtsjahr zum Sortieren (oder None)
        self.gramps_id = gramps_id
        self.geburtsort = geburtsort   # Ort der Geburt (bzw. Taufe), nur der Ortsname
        self.privat = privat      # Name verborgen (nur bei „ohne private Personen“)


class Partner:
    def __init__(self, mensch, heirat=""):
        self.mensch = mensch      # kann None sein (Partner unbekannt)
        self.heirat = heirat      # z. B. "⚭ 1760"


class Knoten:
    """Eine Person im Baum mit ihren Partnern und den gezeigten Kindern."""

    def __init__(self, mensch, stamm=False):
        self.mensch = mensch
        self.partner = []         # Liste von Partner
        self.kinder = []          # Liste von Knoten
        self.stamm = stamm        # gehört zur Stammlinie
        self.generation = 0       # 0 = Stammvater
        # wird von der Anordnung gesetzt
        self.x = 0.0
        self.rel = 0.0
        self.kontur = None
        self.anzahl = 1           # Personen im Teilbaum (für die Astdicke)

    def schilde(self):
        """Alle Schilde dieses Knotens: Person und Partner."""
        leute = [(self.mensch, None, False)]
        for p in self.partner:
            if p.mensch is not None:
                leute.append((p.mensch, p.heirat, True))
        return leute


class Fehler(Exception):
    pass


class Einstellungen:
    """Was im Baum gezeigt wird."""

    def __init__(self, **werte):
        self.ast_generationen = 2     # 1 = nur Geschwister, 2 = mit Kindern …
        self.krone_generationen = 1   # Nachkommen der Endperson in der Krone
        self.toechter = False         # Töchter zeigen
        self.toechter_kinder = False  # Kinder der Töchter zeigen
        self.partner = True           # Ehepartner zeigen
        for k, v in werte.items():
            setattr(self, k, v)


def stammlinie(quelle, start, ende):
    """Handles vom Stammvater bis zur Endperson (über die Väter)."""
    linie = [ende]
    h = ende
    for _schritt in range(200):
        if h == start:
            linie.reverse()
            return linie
        h = quelle.vater(h)
        if h is None:
            break
        if h in linie:
            break
        linie.append(h)
    raise Fehler("keine_linie")


def mannesstamm(quelle, start, grenze=200):
    """Alle Nachkommen in männlicher Linie als Liste (Handle, Generation,
    Handle des Vaters, letzter seiner Linie). Der Stammvater ist
    Generation 1 und steht nicht in der Liste."""
    aus = []
    gesehen = {start}
    stapel = [(start, 1, None)]
    while stapel:
        h, gen, vater = stapel.pop()
        soehne = []
        if gen < grenze:
            for _partner, _heirat, kinder in quelle.familien(h):
                for c in kinder:
                    # nur wer über den Vater zum Stammvater zurückführt,
                    # kann oben am Stamm stehen (siehe stammlinie)
                    if c not in gesehen and quelle.person(c).geschlecht == MAENNLICH \
                            and quelle.vater(c) == h:
                        gesehen.add(c)
                        soehne.append(c)
        if vater is not None:
            aus.append((h, gen, vater, not soehne))
        stapel.extend((c, gen + 1, h) for c in reversed(soehne))
    return aus


def laengste_linie(quelle, start, grenze=60):
    """Der Nachkomme in männlicher Linie, der am weitesten vom Stammvater
    entfernt ist (bei Gleichstand der zuerst gefundene)."""
    bester, beste_tiefe = start, 0
    stapel = [(start, 0)]
    gesehen = {start}
    while stapel:
        h, tiefe = stapel.pop()
        if tiefe > beste_tiefe:
            bester, beste_tiefe = h, tiefe
        if tiefe >= grenze:
            continue
        for _partner, _heirat, kinder in quelle.familien(h):
            for c in kinder:
                if c in gesehen:
                    continue
                if quelle.person(c).geschlecht != MAENNLICH:
                    continue
                gesehen.add(c)
                stapel.append((c, tiefe + 1))
    return bester


def _kind_zeigen(mensch, einst):
    if mensch.geschlecht == WEIBLICH:
        return einst.toechter
    return True


def _sortiere(kinder):
    # stabile Sortierung nach Geburtsjahr; ohne Jahr bleibt die Gramps-Reihenfolge
    pos = {id(k): i for i, k in enumerate(kinder)}
    last = [None]

    def schluessel(k):
        j = k.mensch.jahr
        if j is None:
            # zwischen die Nachbarn einordnen
            return (last[0] if last[0] is not None else -10 ** 6, pos[id(k)])
        last[0] = j
        return (j, pos[id(k)])

    return sorted(kinder, key=schluessel)


class _Zaehler:
    def __init__(self):
        self.n = 0
        self.gekappt = False


def _knoten(quelle, h, tiefe, einst, zaehler, gen, gesehen, stamm_kind=None,
            ist_stamm=False):
    """Baut den Knoten für Handle h. tiefe = wie viele Generationen
    darüber noch gezeigt werden (0 = keine Kinder)."""
    mensch = quelle.person(h)
    k = Knoten(mensch, stamm=ist_stamm)
    k.generation = gen
    gesehen.add(h)
    zaehler.n += 1
    kinder_handles = []
    for partner_h, heirat, kinder in quelle.familien(h):
        if einst.partner and partner_h is not None:
            k.partner.append(Partner(quelle.person(partner_h), heirat))
            zaehler.n += 1
        for c in kinder:
            if c not in kinder_handles:
                kinder_handles.append(c)
    darf_kinder = (ist_stamm or mensch.geschlecht != WEIBLICH
                   or einst.toechter_kinder)
    liste = []
    for c in kinder_handles:
        if c == stamm_kind:
            continue  # der Stammnachfolger wird vom Aufrufer eingehängt
        if c in gesehen:
            continue
        if tiefe <= 0 or not darf_kinder:
            continue
        cm = quelle.person(c)
        if not _kind_zeigen(cm, einst):
            continue
        if zaehler.n >= MAX_PERSONEN:
            zaehler.gekappt = True
            continue
        liste.append(("ast", c))
    for _art, c in liste:
        kind = _knoten(quelle, c, tiefe - 1, einst, zaehler, gen + 1, gesehen)
        k.kinder.append(kind)
    return k


def baue_baum(quelle, start, ende, einst=None):
    """Liefert die Liste der Stammknoten (unten → oben) und eine Info.

    Jeder Stammknoten hat in .kinder seine Geschwister-Äste der nächsten
    Generation; der Stammnachfolger steckt in .nachfolger und steht in
    .kinder_mit_stamm an seinem Platz in der Geburtsreihenfolge."""
    einst = einst or Einstellungen()
    linie = stammlinie(quelle, start, ende)
    zaehler = _Zaehler()
    gesehen = set(linie)
    stamm = []
    for i, h in enumerate(linie):
        letzte = i == len(linie) - 1
        nachfolger = None if letzte else linie[i + 1]
        tiefe = einst.krone_generationen if letzte else einst.ast_generationen
        k = _knoten(quelle, h, tiefe, einst, zaehler, i, gesehen,
                    stamm_kind=nachfolger, ist_stamm=True)
        k.stamm = True
        k.nachfolger = None
        stamm.append(k)
    # Kinder in Geburtsreihenfolge, Stammnachfolger an seinem Platz
    for i, k in enumerate(stamm):
        if i + 1 < len(stamm):
            nf = stamm[i + 1]
            k.nachfolger = nf
            alle = _sortiere(k.kinder + [nf])
        else:
            alle = _sortiere(k.kinder)
        k.kinder_mit_stamm = alle
        for kind in k.kinder:
            _sortiere_rekursiv(kind)
    return stamm, {"personen": zaehler.n, "gekappt": zaehler.gekappt}


def _sortiere_rekursiv(k):
    k.kinder = _sortiere(k.kinder)
    for c in k.kinder:
        _sortiere_rekursiv(c)


# ---------------------------------------------------------------------------
# Anbindung an die Gramps-Datenbank
# ---------------------------------------------------------------------------

class GrampsQuelle:
    """Liest Personen und Familien aus der Gramps-Datenbank.

    datum: "jahr" oder "voll"; vornamen: "ruf" (Rufname oder erster
    Vorname) oder "alle".

    privat: was mit dem geschieht, was in Gramps als „Privat“ markiert ist.
    "zeigen": alles wie sonst. "verdecken": Auf dem Schild steht nur „Privat“
    statt Name und Daten, Partner und Nachkommen bleiben. "weglassen": Private
    Kinder und Partner (und damit ihre Äste) fehlen ganz; nur in der Stammlinie
    bleibt das Schild „Privat“. Private Ereignisse, Namen und Familien sind bei
    beiden verborgen."""

    def __init__(self, db, datum="jahr", vornamen="alle", privat="zeigen"):
        self.db = db              # ungefiltert, nur für die Verwandtschaft
        self.sicht = db           # daraus kommen Namen, Daten und Orte
        self.schutz = privat != "zeigen"
        self.weglassen = privat == "weglassen"
        if self.schutz:
            from gramps.gen.proxy import PrivateProxyDb
            self.sicht = PrivateProxyDb(db)
        self.datum = datum
        self.vornamen = vornamen
        self._cache = {}

    def _datumtext(self, ev):
        from gramps.gen.datehandler import get_date
        if ev is None:
            return ""
        d = ev.get_date_object()
        if d is None or d.is_empty():
            return ""
        if self.datum == "jahr":
            j = d.get_year()
            if not j:
                return ""
            text = str(j)
            try:
                from gramps.gen.lib import Date
                if d.get_modifier() in (Date.MOD_ABOUT,):
                    text = _("c. %s") % text
                elif d.get_modifier() == Date.MOD_BEFORE:
                    text = _("before %s") % text
                elif d.get_modifier() == Date.MOD_AFTER:
                    text = _("after %s") % text
            except Exception:
                pass
            return text
        return get_date(ev)

    def _verborgen(self, h):
        if not self.schutz:
            return False
        p = self.db.get_person_from_handle(h)
        return p is not None and p.get_privacy()

    def person(self, h):
        if h in self._cache:
            return self._cache[h]
        from gramps.gen.lib import EventType, Person
        from gramps.gen.utils.db import (get_birth_or_fallback,
                                         get_death_or_fallback)
        if self._verborgen(h):
            # das Geschlecht entscheidet, ob Töchter und ihre Kinder gezeigt werden
            g = self.db.get_person_from_handle(h).get_gender()
            m = Mensch(h, _("Private", "person"), privat=True,
                       geschlecht={Person.MALE: MAENNLICH, Person.FEMALE: WEIBLICH}.get(g, UNBEKANNT))
            self._cache[h] = m
            return m
        p = self.sicht.get_person_from_handle(h)
        if p is None:
            m = Mensch(h, "?")
            self._cache[h] = m
            return m
        name = p.get_primary_name()
        # privater Name: Gramps setzt selbst einen Ersatz ein, hier der eigene
        name_privat = self.schutz and \
            self.db.get_person_from_handle(h).get_primary_name().get_privacy()
        vorname = name.get_first_name() or ""
        if self.vornamen == "ruf":
            ruf = name.get_call_name()
            vorname = ruf or (vorname.split()[0] if vorname else "")
        nachname = name.get_surname() or ""
        if name_privat:
            vorname, nachname = _("Private", "person"), ""
        g = p.get_gender()
        geschlecht = {Person.MALE: MAENNLICH, Person.FEMALE: WEIBLICH}.get(g, UNBEKANNT)
        geb = get_birth_or_fallback(self.sicht, p)
        tod = get_death_or_fallback(self.sicht, p)
        gtext = self._datumtext(geb)
        if gtext:
            zeichen = "*" if geb.get_type() == EventType.BIRTH else "~"
            gtext = zeichen + " " + gtext
        ttext = self._datumtext(tod)
        if ttext:
            zeichen = "†" if tod.get_type() == EventType.DEATH else "▭"
            ttext = zeichen + " " + ttext
        ort = ""
        if geb is not None and geb.get_place_handle():
            try:
                from gramps.gen.display.place import displayer as _ortanzeige
                ort = _ortanzeige.display_event(self.sicht, geb) or ""
            except Exception:
                ort = ""
            # nur der eigentliche Ort, ohne Kreis, Land usw.
            ort = ort.split(",")[0].strip()
        jahr = None
        if geb is not None and geb.get_date_object():
            jahr = geb.get_date_object().get_year() or None
        m = Mensch(h, vorname, nachname, geschlecht, gtext, ttext, jahr,
                   p.get_gramps_id(), ort, bool(name_privat))
        self._cache[h] = m
        return m

    def vater(self, h):
        p = self.db.get_person_from_handle(h)
        if p is None:
            return None
        fh = p.get_main_parents_family_handle()
        if not fh:
            lst = p.get_parent_family_handle_list()
            fh = lst[0] if lst else None
        if not fh:
            return None
        fam = self.db.get_family_from_handle(fh)
        return fam.get_father_handle() if fam else None

    def _heirat(self, fam):
        from gramps.gen.lib import EventType
        for ref in fam.get_event_ref_list():
            if self.schutz and ref.get_privacy():
                continue
            ev = self.sicht.get_event_from_handle(ref.ref)
            if ev and ev.get_type() == EventType.MARRIAGE:
                t = self._datumtext(ev)
                return ("⚭ " + t) if t else "⚭"
        return ""

    def familien(self, h):
        p = self.db.get_person_from_handle(h)
        if p is None:
            return []
        aus = []
        for fh in p.get_family_handle_list():
            fam = self.db.get_family_from_handle(fh)
            if fam is None or (self.schutz and fam.get_privacy()):
                continue
            if fam.get_father_handle() == h:
                partner = fam.get_mother_handle()
            else:
                partner = fam.get_father_handle()
            if self.weglassen and partner and self._verborgen(partner):
                partner = None
            kinder = [cr.ref for cr in fam.get_child_ref_list()
                      if not (self.schutz and cr.get_privacy())
                      and not (self.weglassen and self._verborgen(cr.ref))]
            aus.append((partner or None, self._heirat(fam), kinder))
        return aus
