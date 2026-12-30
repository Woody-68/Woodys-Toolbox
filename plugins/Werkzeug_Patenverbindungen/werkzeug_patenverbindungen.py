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
# Werkzeug Patenverbindungen – für Gramps 5.2, 6.0 und 6.1
#
# Datei:  werkzeug_patenverbindungen.py   (Ordner Werkzeug_Patenverbindungen)
# In Gramps: Werkzeuge > Woodys Toolbox > "Patenverbindungen"
#
# Frage: Ein Pate (oder Trauzeuge) steht bei mehreren Familien. Hängen
# diese Familien auch anders zusammen – über gemeinsame Vorfahren, über
# Nachkommen oder über Ehen –, und wenn nicht: was spricht für eine
# Verbindung?
#
# 1. Familien finden: bei welchen Taufen ist die Person Pate, bei welchen
#    Hochzeiten Trauzeuge (Rolle des Ereignisses, z. B. "Pate", "Patin",
#    "Taufpate", "Zeuge", "Trauzeuge").
# 2. Für jedes Familienpaar eine Verbindung suchen – ausdrücklich NICHT
#    über den Paten selbst:
#      a) Blutsverwandtschaft (nur Eltern-Kind-Schritte, also gemeinsame
#         Vorfahren oder Nachkommen),
#      b) sonst Verschwägerung (auch über Ehen).
# 3. Wie ist der Pate selbst mit jeder Familie verbunden?
# 4. Hinweise, wenn nichts gefunden wurde (oder zusätzlich): gleiche oder
#    ähnlich klingende Namen (Kölner Phonetik), Geburtsname der Mutter wie
#    Pate, gleicher Ort, Alter des Paten, Gegenpatenschaften, weitere
#    gemeinsame Paten, fehlende Eltern (wo man weitersuchen sollte).
# 5. Das Ergebnis als kleiner Stammbaum: die Verbindungslinie zwischen
#    beiden Familien, ihre Kinder und der Pate; als Bild speicherbar.
#

import math
from collections import deque
from itertools import combinations

from gi.repository import Gdk, GLib, Gtk, Pango

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.datehandler import get_date
from gramps.gen.display.name import displayer as name_displayer
from gramps.gen.display.place import displayer as place_displayer
from gramps.gen.lib import EventRoleType, EventType, Person
from gramps.gen.utils.db import get_birth_or_fallback, get_death_or_fallback
from gramps.gui.managedwindow import ManagedWindow
from gramps.gui.plug import tool

from patenverbindungen_info import info_knopf

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:  # Sprache ohne Übersetzung: Englisch
    _trans = glocale.translation
_ = _trans.gettext

try:
    from gi.repository import PangoCairo
except ImportError:  # pragma: no cover
    PangoCairo = None

# Rollen erkennen (Teile des Rollennamens, klein geschrieben)
_GODPARENT_WORDS = ("pate", "patin", "göd", "goedel", "godparent", "godfather", "godmother",
                    "sponsor", "parrain", "marraine", "peet", "meter", "fadder", "gudfar",
                    "gudmor", "kummi", "kmotr", "chrzest", "padrin", "madrin", "guðfor")
_WITNESS_WORDS = ("zeuge", "zeugin", "witness", "témoin", "temoin", "getuige", "vittne",
                  "vidne", "vitne", "todistaja", "svědek", "świadek", "testimon", "testigo",
                  "vottur", "beistand")

KIND_PATE, KIND_ZEUGE = "pate", "zeuge"


def _safe_get(db, kind, handle):
    if not handle or db is None:
        return None
    try:
        return getattr(db, "get_%s_from_handle" % kind)(handle)
    except Exception:
        return None


def role_kind(role):
    """'pate', 'zeuge' oder None."""
    if role.is_primary() or role.is_family():
        return None
    text = str(role).lower()
    if any(word in text for word in _GODPARENT_WORDS):
        return KIND_PATE
    if int(role) == EventRoleType.WITNESS or any(word in text for word in _WITNESS_WORDS):
        return KIND_ZEUGE
    return None


# ------------------------------------------------------------------------
# Kölner Phonetik (für ähnlich klingende Familiennamen)
# ------------------------------------------------------------------------
def koelner_phonetik(word):
    word = (word or "").upper()
    for a, b in (("Ä", "A"), ("Ö", "O"), ("Ü", "U"), ("ß", "S"), ("PH", "F")):
        word = word.replace(a, b)
    word = "".join(c for c in word if c.isalpha())
    if not word:
        return ""
    codes = []
    for i, c in enumerate(word):
        prev = word[i - 1] if i > 0 else ""
        nxt = word[i + 1] if i + 1 < len(word) else ""
        if c in "AEIJOUY":
            code = "0"
        elif c == "H":
            code = ""
        elif c == "B":
            code = "1"
        elif c == "P":
            code = "3" if nxt == "H" else "1"
        elif c in "DT":
            code = "8" if nxt in "CSZ" else "2"
        elif c in "FVW":
            code = "3"
        elif c in "GKQ":
            code = "4"
        elif c == "C":
            if i == 0:
                code = "4" if nxt in "AHKLOQRUX" else "8"
            else:
                code = "8" if prev in "SZ" or nxt not in "AHKOQUX" else "4"
        elif c == "X":
            code = "8" if prev in "CKQ" else "48"
        elif c == "L":
            code = "5"
        elif c in "MN":
            code = "6"
        elif c == "R":
            code = "7"
        elif c in "SZ":
            code = "8"
        else:
            code = ""
        codes.append(code)
    result = ""
    for code in "".join(codes):
        if not result or code != result[-1]:
            result += code
    return result[0] + result[1:].replace("0", "") if result else ""


# ------------------------------------------------------------------------
# Daten sammeln (ohne GTK, damit testbar)
# ------------------------------------------------------------------------
def roles_of(db, person, kinds=(KIND_PATE, KIND_ZEUGE)):
    """Familien, bei denen die Person Pate/Trauzeuge war.

    Ergebnis: [(Familien-Handle, Art, Rolle, Ereignis, Kind-Handle oder None)]
    Pate: Familie = Eltern des Täuflings; Trauzeuge: Familie = Brautpaar.
    """
    found = []
    for ref in person.get_event_ref_list():
        kind = role_kind(ref.get_role())
        if kind not in kinds:
            continue
        event = _safe_get(db, "event", ref.ref)
        if event is None:
            continue
        families = [h for cls, h in db.find_backlink_handles(event.get_handle(), include_classes=["Family"])]
        if families:  # Familienereignis (Heirat …): das Paar selbst
            for fam in families:
                found.append((fam, kind, str(ref.get_role()), event, None))
            continue
        for cls, h in db.find_backlink_handles(event.get_handle(), include_classes=["Person"]):
            other = _safe_get(db, "person", h)
            if other is None or h == person.get_handle():
                continue
            for oref in other.get_event_ref_list():
                if oref.ref == event.get_handle() and oref.get_role().is_primary():
                    fam = other.get_main_parents_family_handle()
                    if fam:
                        found.append((fam, kind, str(ref.get_role()), event, h))
    return found


def all_sponsors(db, kinds=(KIND_PATE, KIND_ZEUGE), progress=None):
    """Alle Personen, die bei mindestens zwei Familien Pate/Zeuge waren.

    Ergebnis: [(Person-Handle, Zahl der Familien)] absteigend.
    """
    result = []
    people = list(db.iter_person_handles())
    if progress:
        progress.set_pass(_("Searching godparents"), len(people))
    for handle in people:
        if progress and progress.step():
            break
        person = _safe_get(db, "person", handle)
        if person is None:
            continue
        if not any(role_kind(ref.get_role()) in kinds for ref in person.get_event_ref_list()):
            continue
        families = {fam for fam, *_rest in roles_of(db, person, kinds)}
        if len(families) >= 2:
            result.append((handle, len(families)))
    result.sort(key=lambda item: -item[1])
    return result


def parents_of_family(db, fam_handle):
    family = _safe_get(db, "family", fam_handle)
    if family is None:
        return []
    return [h for h in (family.get_father_handle(), family.get_mother_handle()) if h]


def neighbours(db, handle, with_spouses):
    """Direkte Nachbarn im Stammbaum: [(Handle, Schritt)].
    Schritt: 'up' (zu Vater/Mutter), 'down' (zum Kind), 'spouse'."""
    person = _safe_get(db, "person", handle)
    if person is None:
        return []
    out = []
    for fam_handle in person.get_parent_family_handle_list():
        for parent in parents_of_family(db, fam_handle):
            out.append((parent, "up"))
    for fam_handle in person.get_family_handle_list():
        family = _safe_get(db, "family", fam_handle)
        if family is None:
            continue
        for ref in family.get_child_ref_list():
            out.append((ref.ref, "down"))
        if with_spouses:
            for partner in (family.get_father_handle(), family.get_mother_handle()):
                if partner and partner != handle:
                    out.append((partner, "spouse"))
    return out


def find_path(db, starts, goals, exclude=(), with_spouses=False, max_steps=12, cache=None):
    """Kürzester Weg von einer Person aus 'starts' zu einer aus 'goals'
    (Suche von beiden Seiten gleichzeitig). 'exclude' wird nie betreten.

    Ergebnis: [(Handle, Schritt-zum-nächsten)] oder None.
    """
    starts, goals, exclude = set(starts) - set(exclude), set(goals) - set(exclude), set(exclude)
    if not starts or not goals:
        return None
    if starts & goals:
        h = next(iter(starts & goals))
        return [(h, None)]
    cache = cache if cache is not None else {}

    def nb(h):
        key = (h, with_spouses)
        if key not in cache:
            cache[key] = neighbours(db, h, with_spouses)
        return cache[key]

    back = {"up": "down", "down": "up", "spouse": "spouse"}
    # je Seite: Handle -> (Vorgänger, Schritt vom Vorgänger zu diesem)
    seen_a = {h: (None, None) for h in starts}
    seen_b = {h: (None, None) for h in goals}
    front_a, front_b = list(starts), list(goals)
    steps = 0
    while front_a and front_b and steps < max_steps:
        if len(seen_a) + len(seen_b) > 80000:   # Schutz bei sehr großen Datenbanken
            return None
        steps += 1
        expand_a = len(front_a) <= len(front_b)
        front, seen, other = (front_a, seen_a, seen_b) if expand_a else (front_b, seen_b, seen_a)
        new_front = []
        meet = None
        for h in front:
            for n, step in nb(h):
                if n in exclude or n in seen:
                    continue
                seen[n] = (h, step)
                if n in other:
                    meet = n
                    break
                new_front.append(n)
            if meet:
                break
        if meet:
            # Weg zusammensetzen: Start … meet … Ziel
            left = []
            h = meet
            while h is not None:
                prev, step = seen_a[h]
                left.append((h, step))
                h = prev
            left.reverse()   # [(start, None), (x, Schritt start->x), …, (meet, …)]
            path_a = []
            for i, (h, _step) in enumerate(left):
                nxt = left[i + 1][1] if i + 1 < len(left) else None
                path_a.append([h, nxt])
            h = meet
            tail = []
            while True:
                prev, step = seen_b[h]
                if prev is None:
                    break
                # Schritt prev->h auf der Zielseite; wir gehen h->prev
                tail.append((prev, back[step]))
                h = prev
            if tail:
                path_a[-1][1] = tail[0][1]
                for i, (h, _s) in enumerate(tail):
                    nxt = tail[i + 1][1] if i + 1 < len(tail) else None
                    path_a.append([h, nxt])
            return [tuple(item) for item in path_a]
        if expand_a:
            front_a = new_front
        else:
            front_b = new_front
    return None


def path_levels(path):
    """Generationen-Ebene je Person entlang des Weges (oben = kleiner)."""
    levels = [0]
    for _h, step in path[:-1]:
        levels.append(levels[-1] + {"up": -1, "down": 1, "spouse": 0}[step])
    return levels


def person_years(db, handle):
    person = _safe_get(db, "person", handle)
    if person is None:
        return ""

    def year(event):
        if event is None:
            return ""
        date = event.get_date_object()
        return str(date.get_year()) if date and date.get_year() else ""

    b, d = year(get_birth_or_fallback(db, person)), year(get_death_or_fallback(db, person))
    if b and d:
        return "%s – %s" % (b, d)
    if b:
        return "* " + b
    if d:
        return "† " + d
    return ""


def birth_year(db, handle):
    person = _safe_get(db, "person", handle)
    if person is None:
        return None
    event = get_birth_or_fallback(db, person)
    if event is None:
        return None
    return event.get_date_object().get_year() or None


def display(db, handle):
    person = _safe_get(db, "person", handle)
    return name_displayer.display(person) if person else "?"


def surnames(db, handle):
    """Alle Familiennamen einer Person (auch Geburts-/Nebennamen)."""
    person = _safe_get(db, "person", handle)
    if person is None:
        return set()
    names = [person.get_primary_name()] + person.get_alternate_names()
    result = set()
    for name in names:
        for surname in name.get_surname_list():
            if surname.get_surname():
                result.add(surname.get_surname().strip())
    return result


def family_label(db, fam_handle):
    names = [display(db, h) for h in parents_of_family(db, fam_handle)]
    return " ⚭ ".join(names) if names else "?"


def family_places(db, fam_handle):
    """Orte der Familie (Ereignisse der Eltern und der Familie)."""
    places = set()
    family = _safe_get(db, "family", fam_handle)
    if family is None:
        return places
    refs = list(family.get_event_ref_list())
    for h in parents_of_family(db, fam_handle):
        person = _safe_get(db, "person", h)
        if person is not None:
            refs.extend(person.get_event_ref_list())
    for ref in refs:
        event = _safe_get(db, "event", ref.ref)
        if event is not None and event.get_place_handle():
            place = _safe_get(db, "place", event.get_place_handle())
            if place is not None:
                places.add(place_displayer.display(db, place))
    return places


def family_sponsors(db, fam_handle):
    """Paten/Zeugen aller Kinder einer Familie: {Handle: Rolle}."""
    result = {}
    family = _safe_get(db, "family", fam_handle)
    if family is None:
        return result
    events = [ref.ref for ref in family.get_event_ref_list()]
    for ref in family.get_child_ref_list():
        child = _safe_get(db, "person", ref.ref)
        if child is not None:
            events.extend(r.ref for r in child.get_event_ref_list() if r.get_role().is_primary())
    for event_handle in events:
        for cls, h in db.find_backlink_handles(event_handle, include_classes=["Person"]):
            person = _safe_get(db, "person", h)
            if person is None:
                continue
            for r in person.get_event_ref_list():
                if r.ref == event_handle and role_kind(r.get_role()):
                    result[h] = str(r.get_role())
    return result


# ------------------------------------------------------------------------
# Auswertung eines Familienpaares
# ------------------------------------------------------------------------
class PairResult:
    def __init__(self, fam_a, fam_b):
        self.fam_a, self.fam_b = fam_a, fam_b
        self.path = None          # Verbindung der Familien
        self.blood = False        # Blutsverwandtschaft?
        self.relation = ""        # Beschreibung
        self.sponsor_paths = {}   # Familie -> (Weg, blutsverwandt)
        self.hints = []           # [(Gewicht 1–3, Text)]

    @property
    def found(self):
        return self.path is not None


def describe_path(db, path):
    """Weg in Worten: 'A – Vater von → B – Sohn von → …'."""
    words = {"up": _("child of"), "down": _("parent of"), "spouse": _("married to")}
    parts = []
    for h, step in path:
        parts.append(display(db, h))
        if step:
            parts.append(words[step])
    return " → ".join(parts)


def relationship_text(db, a, b):
    """Gramps-Verwandtschaftsbezeichnung (in der Sprache von Gramps)."""
    try:
        from gramps.gen.const import GRAMPS_LOCALE as glocale
        from gramps.gen.relationship import get_relationship_calculator

        calc = get_relationship_calculator(glocale)
        pa, pb = _safe_get(db, "person", a), _safe_get(db, "person", b)
        if pa is None or pb is None:
            return ""
        return calc.get_one_relationship(db, pa, pb) or ""
    except Exception:
        return ""


def analyse_pair(db, sponsor, fam_a, fam_b, max_steps=12, cache=None):
    """Sucht Verbindungen zwischen zwei Familien (ohne den Paten)."""
    cache = cache if cache is not None else {}
    result = PairResult(fam_a, fam_b)
    pa, pb = parents_of_family(db, fam_a), parents_of_family(db, fam_b)
    exclude = {sponsor}
    path = find_path(db, pa, pb, exclude, with_spouses=False, max_steps=max_steps, cache=cache)
    if path:
        result.path, result.blood = path, True
    else:
        path = find_path(db, pa, pb, exclude, with_spouses=True, max_steps=max_steps, cache=cache)
        if path:
            result.path = path
    if result.path:
        a, b = result.path[0][0], result.path[-1][0]
        rel = relationship_text(db, a, b) if result.blood else ""
        steps = len(result.path) - 1
        if result.blood:
            result.relation = _("Blood relatives: %s (steps: %d)") % (rel or _("related"), steps)
        else:
            result.relation = _("Related by marriage (steps: %d)") % steps
    else:
        result.relation = _("no connection found")
    # Wie hängt der Pate mit beiden Familien zusammen?
    for fam, parents in ((fam_a, pa), (fam_b, pb)):
        sp = find_path(db, [sponsor], parents, (), with_spouses=False, max_steps=8, cache=cache)
        blood = sp is not None
        if sp is None:
            sp = find_path(db, [sponsor], parents, (), with_spouses=True, max_steps=8, cache=cache)
        if sp:
            result.sponsor_paths[fam] = (sp, blood)
    result.hints = make_hints(db, sponsor, fam_a, fam_b, result)
    return result


def make_hints(db, sponsor, fam_a, fam_b, result):
    """Hinweise, wie die Familien zusammengehören könnten: [(Gewicht, Text)]."""
    hints = []
    pa, pb = parents_of_family(db, fam_a), parents_of_family(db, fam_b)
    sponsor_names = surnames(db, sponsor)
    sponsor_name = display(db, sponsor)

    # 1. Pate ist mit einer Familie verwandt
    for fam, label in ((fam_a, "A"), (fam_b, "B")):
        if fam in result.sponsor_paths:
            sp, blood = result.sponsor_paths[fam]
            rel = relationship_text(db, sponsor, sp[-1][0]) if blood else ""
            text = _("Godparent is connected to family %s: %s") % (
                label, rel + " – " if rel else "") + describe_path(db, sp)
            hints.append((3, text))

    # 2. gleiche Familiennamen Pate / Eltern (auch Geburtsnamen)
    for fam, parents, label in ((fam_a, pa, "A"), (fam_b, pb, "B")):
        for h in parents:
            common = sponsor_names & surnames(db, h)
            if common:
                person = _safe_get(db, "person", h)
                role = _("Mother") if person and person.get_gender() == Person.FEMALE else _("Father")
                hints.append((2, _("Godparent %s has the name %s like %s %s in family %s – perhaps siblings or "
                                   "uncle/aunt.")
                              % (sponsor_name, ", ".join(sorted(common)), role, display(db, h), label)))

    # 3. Namen beider Familien gleich oder ähnlich klingend – mit den Personen
    for ha in pa:
        for hb in pb:
            ya, yb = birth_year(db, ha), birth_year(db, hb)
            close = ya and yb and abs(ya - yb) <= 15
            for na in surnames(db, ha):
                for nb_ in surnames(db, hb):
                    who = "%s (A%s) / %s (B%s)" % (display(db, ha), ", *%d" % ya if ya else "",
                                                   display(db, hb), ", *%d" % yb if yb else "")
                    if na == nb_:
                        text = (_("Same name %s: %s – perhaps siblings.") if close
                                else _("Same name %s: %s – perhaps related.")) % (na, who)
                        hints.append((3 if close else 2, text))
                    elif koelner_phonetik(na) and koelner_phonetik(na) == koelner_phonetik(nb_):
                        hints.append((1, _("Similar sounding names %s / %s: %s – spelling variants?")
                                      % (na, nb_, who)))

    # 4. gleiche Orte
    common_places = family_places(db, fam_a) & family_places(db, fam_b)
    if common_places:
        shown = " · ".join(sorted(common_places)[:4])
        hints.append((1, _("Common places: %s – neighbors or relatives in the place?") % shown))

    # 5. Alter des Paten im Vergleich zu den Eltern (zusammengefasst)
    year = birth_year(db, sponsor)
    if year:
        same, older = [], []
        for h in pa + pb:
            other = birth_year(db, h)
            if other and abs(other - year) <= 12:
                same.append("%s (*%d)" % (display(db, h), other))
            elif other and 18 <= other - year <= 45:
                older.append("%s (*%d)" % (display(db, h), other))
        if same:
            hints.append((1, _("Godparent (*%d) about the same age as %s – siblings or cousins possible.")
                          % (year, ", ".join(same))))
        if older:
            hints.append((1, _("Godparent (*%d) a generation older than %s – uncle/aunt or grandparent "
                               "possible.") % (year, ", ".join(older))))

    # 6. Gegenpatenschaften und weitere gemeinsame Paten
    spons_a, spons_b = family_sponsors(db, fam_a), family_sponsors(db, fam_b)
    for h in pa:
        if h in spons_b:
            hints.append((3, _("%s (family A) was %s at family B.") % (display(db, h), spons_b[h])))
    for h in pb:
        if h in spons_a:
            hints.append((3, _("%s (family B) was %s at family A.") % (display(db, h), spons_a[h])))
    others = (set(spons_a) & set(spons_b)) - {sponsor}
    for h in sorted(others, key=lambda x: display(db, x))[:5]:
        hints.append((2, _("%s was also godparent/witness for both families.") % display(db, h)))

    # 7. fehlende Eltern: hier lohnt das Weitersuchen
    if not result.found:
        for fam, parents, label in ((fam_a, pa, "A"), (fam_b, pb, "B")):
            for h in parents:
                person = _safe_get(db, "person", h)
                if person is not None and not person.get_parent_family_handle_list():
                    y = birth_year(db, h)
                    when = _(" (look for a baptism around %d)") % y if y else ""
                    hints.append((1, _("Parents of %s (family %s) are not recorded%s.")
                                  % (display(db, h), label, when)))
    hints.sort(key=lambda item: -item[0])
    return hints


# ------------------------------------------------------------------------
# Zeichnen als Stammbaum
# ------------------------------------------------------------------------
BOX_W, BOX_H, COL, ROW = 158.0, 46.0, 178.0, 96.0


def build_tree(db, sponsor, result, children):
    """Knoten und Linien für den Stammbaum der Verbindung.

    children: {Familie: [Kind-Handle]} (Täuflinge des Paten)
    Ergebnis: (Knoten {Handle: (x, y, Art)}, Linien [(a, b, Art)], Breite, Höhe)
    Art der Knoten: 'path', 'a', 'b', 'child', 'sponsor', 'spouse'
    """
    nodes, lines = {}, []
    fam_a, fam_b = result.fam_a, result.fam_b
    pa, pb = parents_of_family(db, fam_a), parents_of_family(db, fam_b)
    if result.path:
        path = result.path
        levels = path_levels(path)
        top = min(levels)
        col = 0
        for i, (h, step) in enumerate(path):
            nodes[h] = (col * COL, (levels[i] - top) * ROW, "path")
            if i + 1 < len(path):
                lines.append((h, path[i + 1][0], step))
            col += 1
        base_row = max(levels) - top
        start, end = path[0][0], path[-1][0]
        # Ehepartner der beiden Endpunkte (die anderen Elternteile)
        for parents, anchor, side in ((pa, start, -1), (pb, end, 1)):
            x, y, _kind = nodes[anchor]
            for h in parents:
                if h not in nodes:
                    nodes[h] = (x + side * COL, y, "spouse")
                    lines.append((anchor, h, "spouse"))
        # Endpunkte färben
        for h in pa:
            if h in nodes:
                x, y, k = nodes[h]
                nodes[h] = (x, y, "a")
        for h in pb:
            if h in nodes:
                x, y, k = nodes[h]
                nodes[h] = (x, y, "b")
    else:
        # keine Verbindung: beide Familien nebeneinander
        for i, h in enumerate(pa):
            nodes[h] = (i * COL, 0, "a")
        if len(pa) == 2:
            lines.append((pa[0], pa[1], "spouse"))
        offset = (len(pa) + 1) * COL
        for i, h in enumerate(pb):
            nodes[h] = (offset + i * COL, 0, "b")
        if len(pb) == 2:
            lines.append((pb[0], pb[1], "spouse"))
        base_row = 0
    # Kinder (Täuflinge) eine Reihe unter ihre Eltern
    for fam, parents in ((fam_a, pa), (fam_b, pb)):
        xs = [nodes[h][0] for h in parents if h in nodes]
        if not xs:
            continue
        centre = sum(xs) / len(xs)
        kids = [k for k in children.get(fam, []) if k not in nodes][:3]
        for i, kid in enumerate(kids):
            x = centre + (i - (len(kids) - 1) / 2.0) * COL * 0.95
            nodes[kid] = (x, y_of(nodes, parents) + ROW, "child")
            lines.append((tuple(h for h in parents if h in nodes), kid, "child"))
    # Pate ganz unten in der Mitte, gestrichelt zu den Kindern bzw. Familien
    xs = [p[0] for p in nodes.values()]
    centre = (min(xs) + max(xs)) / 2.0 if xs else 0
    sponsor_y = max(p[1] for p in nodes.values()) + ROW * 1.1 if nodes else 0
    if sponsor not in nodes:
        nodes[sponsor] = (centre, sponsor_y, "sponsor")
    else:
        x, y, _k = nodes[sponsor]
        nodes[sponsor] = (x, y, "sponsor")
    for fam, parents in ((fam_a, pa), (fam_b, pb)):
        kids = [k for k in children.get(fam, []) if k in nodes]
        targets = kids or [h for h in parents if h in nodes][:1]
        for k in targets[:1]:
            lines.append((sponsor, k, "sponsor"))
    # auf positive Koordinaten verschieben
    min_x = min(p[0] for p in nodes.values())
    min_y = min(p[1] for p in nodes.values())
    nodes = {h: (x - min_x + 20, y - min_y + 20, k) for h, (x, y, k) in nodes.items()}
    width = max(p[0] for p in nodes.values()) + BOX_W + 20
    height = max(p[1] for p in nodes.values()) + BOX_H + 20
    return nodes, lines, width, height


def y_of(nodes, handles):
    ys = [nodes[h][1] for h in handles if h in nodes]
    return max(ys) if ys else 0


_COLOURS = {
    "path": (0.55, 0.57, 0.62), "spouse": (0.55, 0.57, 0.62), "a": (0.23, 0.44, 0.85),
    "b": (0.18, 0.62, 0.42), "child": (0.75, 0.55, 0.20), "sponsor": (0.80, 0.27, 0.48),
}


def draw_tree(cr, db, tree, fg, base, layout_factory=None):
    """Zeichnet den Stammbaum auf einen cairo-Kontext."""
    nodes, lines, width, height = tree

    def centre(h):
        x, y, _k = nodes[h]
        return x + BOX_W / 2.0, y + BOX_H / 2.0

    # Linien
    for a, b, kind in lines:
        if isinstance(a, tuple):  # von einem Elternpaar zum Kind
            pts = [centre(h) for h in a if h in nodes]
            if not pts or b not in nodes:
                continue
            ax = sum(p[0] for p in pts) / len(pts)
            ay = max(p[1] for p in pts) + BOX_H / 2.0
        else:
            if a not in nodes or b not in nodes:
                continue
            ax, ay = centre(a)
        bx, by = centre(b)
        if kind == "sponsor":
            cr.set_source_rgba(*_COLOURS["sponsor"], 0.9)
            cr.set_dash([5.0, 4.0])
            cr.set_line_width(1.6)
        elif kind == "spouse":
            cr.set_source_rgba(0.78, 0.27, 0.48, 0.8)
            cr.set_dash([])
            cr.set_line_width(2.0)
        else:
            cr.set_source_rgba(fg[0], fg[1], fg[2], 0.55)
            cr.set_dash([])
            cr.set_line_width(1.6)
        if kind in ("up", "down", "child"):
            # rechtwinklig wie in einem Stammbaum
            mid = (ay + by) / 2.0
            cr.move_to(ax, ay)
            cr.line_to(ax, mid)
            cr.line_to(bx, mid)
            cr.line_to(bx, by)
        else:
            cr.move_to(ax, ay)
            cr.line_to(bx, by)
        cr.stroke()
    cr.set_dash([])
    # Kästchen
    for h, (x, y, kind) in nodes.items():
        col = _COLOURS.get(kind, _COLOURS["path"])
        r = 7.0
        cr.new_sub_path()
        cr.arc(x + BOX_W - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + BOX_W - r, y + BOX_H - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + BOX_H - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        cr.close_path()
        cr.set_source_rgba(base[0], base[1], base[2], 1.0)
        cr.fill_preserve()
        cr.set_source_rgba(col[0], col[1], col[2], 1.0)
        cr.set_line_width(2.4 if kind in ("a", "b", "sponsor") else 1.4)
        cr.stroke()
        cr.rectangle(x, y + 4, 4, BOX_H - 8)
        cr.fill()
        if layout_factory is not None:
            layout_factory(cr, display(db, h), person_years(db, h), x + 10, y + 5, BOX_W - 16, fg)


# ------------------------------------------------------------------------
# Ergebnisse festhalten: Notiz am Paten, Etikett an den Familien
# ------------------------------------------------------------------------
def note_text(db, sponsor, result):
    """Text der Notiz für ein Familienpaar."""
    lines = ["%s: %s" % (_("Godparent connections"), display(db, sponsor)),
             "%s  ↔  %s" % (family_label(db, result.fam_a), family_label(db, result.fam_b)),
             result.relation]
    if result.path:
        lines.append(describe_path(db, result.path))
    if result.hints:
        lines.append("")
        lines.append(_("Hints") + ":")
        for weight, text in result.hints:
            lines.append("%s %s" % ("★" * weight, text))
    return "\n".join(lines)


def attach_note(db, sponsor, result):
    """Hängt die Hinweise als Notiz (Typ Recherche) an den Paten.

    Gibt es schon eine Notiz zu genau diesem Familienpaar, wird sie
    ersetzt. Ergebnis: True = neu angelegt, False = ersetzt, None = Fehler.
    """
    from gramps.gen.db import DbTxn
    from gramps.gen.lib import Note, NoteType

    person = _safe_get(db, "person", sponsor)
    if person is None:
        return None
    text = note_text(db, sponsor, result)
    head = "\n".join(text.split("\n")[:2])
    with DbTxn(_("Godparent connections: note"), db) as trans:
        for note_handle in person.get_note_list():
            note = _safe_get(db, "note", note_handle)
            if note is not None and note.get().startswith(head):
                note.set(text)
                db.commit_note(note, trans)
                return False
        note = Note()
        note.set(text)
        note.set_type(NoteType.RESEARCH)
        db.add_note(note, trans)
        person.add_note(note.get_handle())
        db.commit_person(person, trans)
    return True


def mark_objects(db, families, people, tag_name, colour="#C2185B"):
    """Setzt ein Etikett an Familien und Personen (legt es bei Bedarf an).

    Ergebnis: Zahl der neu markierten Objekte.
    """
    from gramps.gen.db import DbTxn
    from gramps.gen.lib import Tag

    changed = 0
    with DbTxn(_("Godparent connections: tag"), db) as trans:
        tag = db.get_tag_from_name(tag_name)
        if tag is None:
            tag = Tag()
            tag.set_name(tag_name)
            tag.set_color(colour)
            db.add_tag(tag, trans)
        tag_handle = tag.get_handle()
        for kind, handles in (("family", families), ("person", people)):
            for handle in handles:
                obj = _safe_get(db, kind, handle)
                if obj is None or tag_handle in obj.get_tag_list():
                    continue
                obj.add_tag(tag_handle)
                getattr(db, "commit_" + kind)(obj, trans)
                changed += 1
    return changed


# ------------------------------------------------------------------------
# Patennetz eines Ortes: welche Familien haben sich gegenseitig Paten
# und Trauzeugen gestellt?
# ------------------------------------------------------------------------
NET_W, NET_H = 156.0, 42.0       # Kästchen
NET_PX_YEAR = 9.0                # Pixel je Jahr
NET_LANE = 74.0                  # Abstand der Zeilen
NET_LEFT, NET_TOP = 30.0, 110.0  # Rand (oben Platz für Zeitleiste und Bögen)


def event_year(event):
    try:
        return event.get_date_object().get_year() or 0
    except Exception:
        return 0


def place_chain(db, place_handle, cache):
    """Ort und alle übergeordneten Orte (Handles)."""
    if not place_handle:
        return ()
    if place_handle in cache:
        return cache[place_handle]
    result, todo, seen = [], [place_handle], set()
    while todo:
        handle = todo.pop()
        if not handle or handle in seen:
            continue
        seen.add(handle)
        result.append(handle)
        place = _safe_get(db, "place", handle)
        try:
            todo.extend(ref.ref for ref in place.get_placeref_list())
        except Exception:
            pass
    cache[place_handle] = tuple(result)
    return cache[place_handle]


def family_year(db, fam_handle, cache=None):
    """Jahr der Familie: Heirat (Familienereignis), sonst erstes Kind."""
    if cache is not None and fam_handle in cache:
        return cache[fam_handle]
    year = 0
    family = _safe_get(db, "family", fam_handle)
    if family is not None:
        years = []
        for ref in family.get_event_ref_list():
            event = _safe_get(db, "event", ref.ref)
            if event is not None and event_year(event):
                years.append(event_year(event))
        if not years:
            for ref in family.get_child_ref_list():
                y = birth_year(db, ref.ref)
                if y:
                    years.append(y - 1)
        year = min(years) if years else 0
    if cache is not None:
        cache[fam_handle] = year
    return year


def sponsor_home(db, handle, year, cache=None):
    """Aus welcher Familie kommt der Pate zum Zeitpunkt des Ereignisses?

    War er schon verheiratet: seine eigene Familie; sonst sein Elternhaus.
    Ohne beides: None (dann steht er als einzelne Person im Netz).
    """
    person = _safe_get(db, "person", handle)
    if person is None:
        return None
    own = list(person.get_family_handle_list())
    best = None
    for fam in own:
        fy = family_year(db, fam, cache)
        if year and fy and fy > year:
            continue  # erst später geheiratet
        if best is None or fy > best[1]:
            best = (fam, fy)
    if best is not None:
        return best[0]
    parents = person.get_main_parents_family_handle()
    if parents:
        return parents
    return own[0] if own else None


def collect_records(db, progress=None):
    """Alle Paten- und Zeugenschaften der Datenbank.

    Ergebnis: [(Jahr, Ort-Handle, Art, Pate, Familie, Kind, Ereignis, Rolle)]
    """
    records = []
    people = list(db.iter_person_handles())
    if progress:
        progress.set_pass(_("Collecting godparenthoods"), len(people))
    for handle in people:
        if progress and progress.step():
            break
        person = _safe_get(db, "person", handle)
        if person is None:
            continue
        if not any(role_kind(ref.get_role()) for ref in person.get_event_ref_list()):
            continue
        for fam, kind, role, event, child in roles_of(db, person):
            records.append((event_year(event), event.get_place_handle(), kind, handle, fam, child,
                            event.get_handle(), role))
    return records


def place_counts(db, records, cache):
    """Wie viele Paten-/Zeugenschaften je Ort (übergeordnete Orte mitgezählt)."""
    counts = {}
    for rec in records:
        for handle in place_chain(db, rec[1], cache):
            counts[handle] = counts.get(handle, 0) + 1
    return counts


def build_network(db, records, place=None, kinds=(KIND_PATE, KIND_ZEUGE), year_from=0, year_to=9999,
                  only_mutual=False, place_cache=None, year_cache=None):
    """Kanten zwischen Familien: Herkunft des Paten -> Familie des Täuflings.

    Ergebnis: {(von, nach): [Datensätze]}; Personen ohne Familie als "P:Handle".
    """
    place_cache = {} if place_cache is None else place_cache
    edges = {}
    for rec in records:
        year, place_handle, kind, sponsor, fam = rec[:5]
        if kind not in kinds:
            continue
        if place and place not in place_chain(db, place_handle, place_cache):
            continue
        if year and not (year_from <= year <= year_to):
            continue
        source = sponsor_home(db, sponsor, year, year_cache) or "P:" + sponsor
        if source == fam:
            continue  # Geschwister als Pate: gleiche Familie
        edges.setdefault((source, fam), []).append(rec)
    if only_mutual:
        edges = {key: recs for key, recs in edges.items() if (key[1], key[0]) in edges}
    return edges


def net_label(db, node):
    """Zwei Zeilen für ein Kästchen: Familiennamen und Vornamen."""
    if node.startswith("P:"):
        return display(db, node[2:]), _("no family of their own")
    sur, given = [], []
    for h in parents_of_family(db, node):
        person = _safe_get(db, "person", h)
        if person is None:
            continue
        name = person.get_primary_name()
        try:
            sur.append(name.get_surname_list()[0].get_surname() or "?")
        except Exception:
            sur.append("?")
        try:
            given.append(name.get_first_name() or "?")
        except Exception:
            given.append("?")
    if not sur:
        return "?", ""
    return " ⚭ ".join(sur), " · ".join(given)


def layout_network(db, edges, year_cache=None):
    """Ordnet die Familien auf einer Zeitleiste an.

    x = Jahr der Familie, Zeilen werden so vergeben, dass sich die Kästchen
    nicht überdecken; verbundene Familien landen möglichst nah beieinander.
    Ergebnis: dict mit nodes {Knoten: (x, y)}, years, edges, width, height.
    """
    nodes = set()
    for a, b in edges:
        nodes.update((a, b))
    years = {}
    for node in nodes:
        year = 0 if node.startswith("P:") else family_year(db, node, year_cache)
        if not year:  # Jahr aus den Patenschaften schätzen
            found = [r[0] for (a, b), recs in edges.items() if node in (a, b) for r in recs if r[0]]
            year = min(found) if found else 0
        years[node] = year
    known = [y for y in years.values() if y]
    y0 = (min(known) // 10) * 10 if known else 1800
    y1 = max(known) if known else y0 + 10
    unknown = any(not y for y in years.values())
    offset = NET_LEFT + (NET_W + 50 if unknown else 0)

    def xpos(node):
        return NET_LEFT if not years[node] else offset + (years[node] - y0) * NET_PX_YEAR

    neighbours = {}
    for a, b in edges:
        neighbours.setdefault(a, set()).add(b)
        neighbours.setdefault(b, set()).add(a)
    lane_end, lane_of = [], {}
    for node in sorted(nodes, key=lambda n: (xpos(n), -len(neighbours.get(n, ())))):
        x = xpos(node)
        free = [i for i, end in enumerate(lane_end) if end + 14 <= x]
        placed = [lane_of[n] for n in neighbours.get(node, ()) if n in lane_of]
        target = sum(placed) / len(placed) if placed else 0
        if free:
            lane = min(free, key=lambda i: (abs(i - target), i))
            if placed and abs(len(lane_end) - target) < abs(lane - target) - 1:
                lane = len(lane_end)
                lane_end.append(0)
        else:
            lane = len(lane_end)
            lane_end.append(0)
        lane_end[lane] = x + NET_W
        lane_of[node] = lane
    positions = {n: (xpos(n), NET_TOP + lane_of[n] * NET_LANE) for n in nodes}
    width = max([x for x, _y in positions.values()] + [offset + (y1 - y0) * NET_PX_YEAR]) + NET_W + NET_LEFT
    height = NET_TOP + max(1, len(lane_end)) * NET_LANE + 20
    return {"nodes": positions, "years": years, "edges": edges, "y0": y0, "y1": y1,
            "offset": offset, "unknown": unknown, "width": width, "height": height}


def edge_info(edges):
    """Fasst Hin- und Rückrichtung zusammen: [(a, b, Datensätze, gegenseitig)]."""
    done, result = set(), []
    for (a, b), recs in edges.items():
        if (a, b) in done:
            continue
        back = edges.get((b, a))
        done.update(((a, b), (b, a)))
        result.append((a, b, list(recs) + list(back or ()), back is not None))
    return result


_NET_COLOURS = {"pate": (0.83, 0.23, 0.53), "zeuge": (0.10, 0.55, 0.62), "beide": (0.93, 0.52, 0.08)}


def _edge_curve(pa, pb):
    """Anfang, zwei Stützpunkte und Ende eines Bogens von Kästchen a nach b."""
    (ax, ay), (bx, by) = pa, pb
    sx, tx = ax + NET_W / 2.0, bx + NET_W / 2.0
    if abs(ay - by) < 1:  # gleiche Zeile: Bogen oben drüber
        lift = min(90.0, 22.0 + abs(tx - sx) * 0.22)
        return (sx, ay), (sx, ay - lift), (tx, by - lift), (tx, by)
    if abs(by - ay) > NET_LANE + 1:  # über mehrere Zeilen: seitlich herum
        right = tx >= sx
        edge = NET_W if right else 0.0
        start, end = (ax + edge, ay + NET_H / 2.0), (bx + edge, by + NET_H / 2.0)
        bulge = (1 if right else -1) * (34.0 + 9.0 * abs(by - ay) / NET_LANE)
        far = max(start[0], end[0]) if right else min(start[0], end[0])
        return start, (far + bulge, start[1]), (far + bulge, end[1]), end
    if by > ay:
        start, end = (sx, ay + NET_H), (tx, by)
    else:
        start, end = (sx, ay), (tx, by + NET_H)
    dy = (end[1] - start[1]) / 2.0
    return start, (sx, start[1] + dy), (tx, end[1] - dy), end


def _arrow(cr, tip, before, size=8.0):
    angle = math.atan2(tip[1] - before[1], tip[0] - before[0])
    cr.move_to(*tip)
    cr.line_to(tip[0] - size * math.cos(angle - 0.42), tip[1] - size * math.sin(angle - 0.42))
    cr.line_to(tip[0] - size * math.cos(angle + 0.42), tip[1] - size * math.sin(angle + 0.42))
    cr.close_path()
    cr.fill()


def draw_network(cr, db, net, fg, base, layout_factory=None, selected=None, labels=None):
    """Zeichnet das Patennetz: Zeitleiste, Bögen, Kästchen."""
    nodes = net["nodes"]
    height = net["height"]
    # Zeitleiste
    cr.set_line_width(1.0)
    first = (net["y0"] // 10) * 10
    for year in range(first, net["y1"] + 11, 10):
        x = net["offset"] + (year - net["y0"]) * NET_PX_YEAR
        cr.set_source_rgba(fg[0], fg[1], fg[2], 0.09 if year % 50 else 0.18)
        cr.move_to(x, 34)
        cr.line_to(x, height)
        cr.stroke()
        if layout_factory is not None:
            layout_factory(cr, str(year), "", x + 3, 14, 60, fg)
    if net["unknown"] and layout_factory is not None:
        layout_factory(cr, _("no year"), "", NET_LEFT, 14, NET_W, fg)
    related = None
    if selected in nodes:
        related = {selected}
        for a, b in net["edges"]:
            if selected in (a, b):
                related.update((a, b))
    # Bögen
    for a, b, recs, mutual in edge_info(net["edges"]):
        kinds = {r[2] for r in recs}
        colour = _NET_COLOURS["beide" if mutual else ("zeuge" if kinds == {KIND_ZEUGE} else "pate")]
        alpha = 0.85 if related is None or selected in (a, b) else 0.10
        width = min(6.0, 1.3 + 0.9 * (len(recs) - 1)) + (0.8 if mutual else 0.0)
        p0, c1, c2, p3 = _edge_curve(nodes[a], nodes[b])
        cr.set_source_rgba(colour[0], colour[1], colour[2], alpha)
        cr.set_line_width(width)
        cr.move_to(*p0)
        cr.curve_to(c1[0], c1[1], c2[0], c2[1], p3[0], p3[1])
        cr.stroke()
        _arrow(cr, p3, c2, 7.0 + width)
        if mutual:
            _arrow(cr, p0, c1, 7.0 + width)
        if len(recs) > 1 and layout_factory is not None and alpha > 0.5:
            mx = (p0[0] + 3 * c1[0] + 3 * c2[0] + p3[0]) / 8.0
            my = (p0[1] + 3 * c1[1] + 3 * c2[1] + p3[1]) / 8.0
            layout_factory(cr, "×%d" % len(recs), "", mx + 4, my - 9, 40, colour)
    # Kästchen
    for node, (x, y) in nodes.items():
        person = node.startswith("P:")
        dim = related is not None and node not in related
        r = 7.0
        cr.new_sub_path()
        cr.arc(x + NET_W - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + NET_W - r, y + NET_H - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + NET_H - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        cr.close_path()
        cr.set_source_rgba(base[0], base[1], base[2], 1.0)
        cr.fill_preserve()
        cr.set_source_rgba(fg[0], fg[1], fg[2], 0.2 if dim else (0.95 if node == selected else 0.55))
        cr.set_line_width(2.6 if node == selected else 1.2)
        cr.set_dash([4.0, 3.0] if person else [])
        cr.stroke()
        cr.set_dash([])
        if layout_factory is not None:
            line1, line2 = labels[node] if labels and node in labels else net_label(db, node)
            year = net["years"].get(node)
            if year and not person:
                line2 = ("%s  ·  %d" % (line2, year)) if line2 else str(year)
            colour = fg if not dim else (fg[0], fg[1], fg[2], 0.3)
            layout_factory(cr, line1, line2, x + 8, y + 3, NET_W - 14, colour)


# ------------------------------------------------------------------------
# Aufruf aus anderen Ansichten (Rechtsklick "Patenverbindungen dieser Person")
# ------------------------------------------------------------------------
def open_for(dbstate, uistate, handle):
    """Öffnet das Werkzeug gleich mit dieser Person (oder zeigt sie im
    schon offenen Fenster)."""
    from gramps.gen.errors import WindowActiveError
    from gramps.gui.user import User

    try:
        existing = uistate.gwm.get_item_from_id(PatenTool)
    except Exception:
        existing = None
    if existing is not None and hasattr(existing, "_set_sponsor"):
        existing.notebook.set_current_page(0)
        existing._set_sponsor(handle)
        existing.window.present()
        return existing
    PatenTool.start_person = handle
    try:
        return PatenTool(dbstate, User(uistate=uistate), PatenToolOptions, "werkzeug_patenverbindungen")
    except WindowActiveError:
        return None
    finally:
        PatenTool.start_person = None


# ------------------------------------------------------------------------
# Werkzeug-Fenster
# ------------------------------------------------------------------------
class PatenTool(tool.Tool, ManagedWindow):
    start_person = None  # von open_for gesetzt

    def __init__(self, dbstate, user, options_class, name, callback=None):
        uistate = user.uistate
        tool.Tool.__init__(self, dbstate, options_class, name)
        ManagedWindow.__init__(self, uistate, [], self.__class__)
        self.dbstate, self.uistate = dbstate, uistate
        self.sponsor = None
        self.results = []
        self.children = {}
        self.cache = {}
        self.tree = None
        self.net = None
        self.net_sel = None
        self.records = None
        self.place_cache, self.year_cache = {}, {}
        self.net_labels = {}
        self._net_timer = None

        window = Gtk.Window()
        window.set_default_size(1250, 820)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        for side in ("start", "end", "top", "bottom"):
            getattr(outer, "set_margin_" + side)(8)
        self.notebook = Gtk.Notebook()
        page1 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        for side in ("start", "end", "top", "bottom"):
            getattr(page1, "set_margin_" + side)(6)

        # Kopfzeile: Person, Rolle, Tiefe
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.person_label = Gtk.Label(xalign=0)
        self.person_label.set_markup("<b>%s</b>" % GLib.markup_escape_text(_("No person selected", "godparents")))
        top.pack_start(self.person_label, True, True, 0)
        active = Gtk.Button(label=_("Active person"))
        active.connect("clicked", self._use_active)
        top.pack_start(active, False, False, 0)
        choose = Gtk.Button(label=_("Choose person …"))
        choose.connect("clicked", self._choose_person)
        top.pack_start(choose, False, False, 0)
        top.pack_start(Gtk.Label(label=_("Role")), False, False, 6)
        self.kind_combo = Gtk.ComboBoxText()
        self.kind_combo.append("beide", _("Godparents and witnesses"))
        self.kind_combo.append(KIND_PATE, _("godparents only"))
        self.kind_combo.append(KIND_ZEUGE, _("witnesses only"))
        self.kind_combo.set_active_id("beide")
        self.kind_combo.connect("changed", lambda _c: self._analyse())
        top.pack_start(self.kind_combo, False, False, 0)
        top.pack_start(Gtk.Label(label=_("Search depth")), False, False, 6)
        self.depth = Gtk.SpinButton.new_with_range(4, 20, 1)
        self.depth.set_value(12)
        self.depth.set_tooltip_text(_("Maximum number of steps (parents, children, marriages) in a connection"))
        self.depth.connect("value-changed", lambda _s: self._analyse())
        top.pack_start(self.depth, False, False, 0)
        scan = Gtk.Button(label=_("Search all godparents"))
        scan.set_tooltip_text(_("Lists everyone who was godparent or witness for at least two families"))
        scan.connect("clicked", self._scan_all)
        top.pack_start(scan, False, False, 0)
        page1.pack_start(top, False, False, 0)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        # links: Paten (nach "Alle Paten durchsuchen")
        self.sponsor_store = Gtk.ListStore(str, int, str)
        sponsor_view = Gtk.TreeView(model=self.sponsor_store)
        for index, title in ((0, _("Godparent / witness")), (1, _("Families"))):
            column = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=index)
            column.set_sort_column_id(index)
            column.set_resizable(True)
            sponsor_view.append_column(column)
        sponsor_view.get_selection().connect("changed", self._sponsor_selected)
        left = Gtk.ScrolledWindow()
        left.set_size_request(240, -1)
        left.add(sponsor_view)
        paned.pack1(left, False, True)

        right = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL)
        # oben: Familienpaare
        self.pair_store = Gtk.ListStore(str, str, str, int, int)
        pair_view = Gtk.TreeView(model=self.pair_store)
        for index, title in ((0, _("Family A")), (1, _("Family B")), (2, _("Connection"))):
            column = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=index)
            column.set_resizable(True)
            column.set_expand(index == 2)
            pair_view.append_column(column)
        column = Gtk.TreeViewColumn(_("Hints"), Gtk.CellRendererText(), text=3)
        pair_view.append_column(column)
        pair_view.get_selection().connect("changed", self._pair_selected)
        pairs = Gtk.ScrolledWindow()
        pairs.set_size_request(-1, 180)
        pairs.add(pair_view)
        right.pack1(pairs, False, True)

        # unten: Stammbaum links, Hinweise rechts
        bottom = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self._on_draw)
        self.area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.area.connect("button-press-event", self._area_press)
        tree_scroll = Gtk.ScrolledWindow()
        tree_scroll.add(self.area)
        bottom.pack1(tree_scroll, True, True)
        self.hint_view = Gtk.TextView()
        self.hint_view.set_editable(False)
        self.hint_view.set_wrap_mode(Gtk.WrapMode.WORD)
        self.hint_view.set_left_margin(8)
        self.hint_view.set_right_margin(8)
        hint_scroll = Gtk.ScrolledWindow()
        hint_scroll.set_size_request(380, -1)
        hint_scroll.add(self.hint_view)
        hint_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        hint_box.pack_start(hint_scroll, True, True, 0)
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.note_button = Gtk.Button(label=_("Note on the godparent"))
        self.note_button.set_tooltip_text(_("Saves the connection and hints for this pair as a research note "
                                            "on the godparent"))
        self.note_button.connect("clicked", self._attach_note)
        buttons.pack_start(self.note_button, True, True, 0)
        self.tag_button = Gtk.Button(label=_("Tag families"))
        self.tag_button.set_tooltip_text(_("Adds the tag “%s” to both families and the godparent") % _("Godparent link"))
        self.tag_button.connect("clicked", self._mark_pair)
        buttons.pack_start(self.tag_button, True, True, 0)
        hint_box.pack_start(buttons, False, False, 0)
        self.note_button.set_sensitive(False)
        self.tag_button.set_sensitive(False)
        bottom.pack2(hint_box, False, True)
        right.pack2(bottom, True, True)
        paned.pack2(right, True, True)
        page1.pack_start(paned, True, True, 0)
        self.notebook.append_page(page1, Gtk.Label(label=_("One godparent or witness")))
        self.notebook.append_page(self._build_net_page(), Gtk.Label(label=_("Godparent network of a place")))
        self.notebook.connect("switch-page", self._page_switched)
        outer.pack_start(self.notebook, True, True, 0)

        foot = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.status = Gtk.Label(xalign=0)
        self.status.set_ellipsize(Pango.EllipsizeMode.END)
        foot.pack_start(self.status, True, True, 0)
        save = Gtk.Button(label=_("Save as image …"))
        save.connect("clicked", self._save_png)
        foot.pack_start(save, False, False, 0)
        foot.pack_start(info_knopf(window, "werkzeug_patenverbindungen"), False, False, 0)
        close = Gtk.Button(label=_("Close"))
        close.connect("clicked", lambda _b: self.close())
        foot.pack_start(close, False, False, 0)
        outer.pack_start(foot, False, False, 0)

        self.current = None
        self.font = self.area.get_pango_context().get_font_description()
        window.add(outer)
        self.set_window(window, None, _("Godparent connections"))
        self.show()
        if PatenTool.start_person:
            self._set_sponsor(PatenTool.start_person)
        else:
            self._use_active(None)

    def build_menu_names(self, obj):
        # Der zweite Name meldet das Fenster bei Gramps als eines mit Unterfenstern an (Personenauswahl);
        # mit None bricht Gramps beim Öffnen der Auswahl ab ("Is parent not a leaf?").
        return (_("Godparent connections"), _("Godparent connections"))

    # ---------------- Auswahl
    def _kinds(self):
        value = self.kind_combo.get_active_id()
        return (KIND_PATE, KIND_ZEUGE) if value == "beide" else (value,)

    def _use_active(self, _button):
        handle = self.uistate.get_active("Person")
        if handle:
            self._set_sponsor(handle)

    def _choose_person(self, _button):
        from gramps.gui.selectors import SelectorFactory

        select = SelectorFactory("Person")(self.dbstate, self.uistate, self.track, _("Choose godparent or witness"))
        person = select.run()
        if person is not None:
            self._set_sponsor(person.get_handle())

    def _set_sponsor(self, handle):
        self.sponsor = handle
        self.person_label.set_markup("<b>%s</b>  %s" % (
            GLib.markup_escape_text(display(self.db, handle)),
            GLib.markup_escape_text(person_years(self.db, handle))))
        self._analyse()

    def _scan_all(self, _button):
        from gramps.gui.utils import ProgressMeter

        progress = ProgressMeter(_("Godparent connections"), can_cancel=True, parent=self.window)
        found = all_sponsors(self.db, self._kinds(), progress)
        progress.close()
        self.sponsor_store.clear()
        for handle, count in found:
            self.sponsor_store.append([display(self.db, handle), count, handle])
        self.status.set_text(_("%d people were godparent or witness for at least two families.") % len(found))

    def _sponsor_selected(self, selection):
        model, it = selection.get_selected()
        if it is not None:
            self._set_sponsor(model[it][2])

    # ---------------- Auswertung
    def _analyse(self):
        self.current = None
        self.note_button.set_sensitive(False)
        self.tag_button.set_sensitive(False)
        self.area.set_size_request(-1, -1)
        self.pair_store.clear()
        self.results, self.tree = [], None
        self.area.queue_draw()
        self._show_hints([])
        if not self.sponsor:
            return
        person = _safe_get(self.db, "person", self.sponsor)
        if person is None:
            return
        roles = roles_of(self.db, person, self._kinds())
        families = []
        self.children = {}
        for fam, kind, role, event, child in roles:
            if fam not in families:
                families.append(fam)
            if child:
                self.children.setdefault(fam, []).append(child)
        if len(families) < 2:
            self.status.set_text(_("%s was godparent/witness for only %d family(ies) – at least two are needed "
                                   "to compare.")
                                 % (display(self.db, self.sponsor), len(families)))
            return
        max_steps = int(self.depth.get_value())
        pairs = list(combinations(families, 2))
        progress = None
        if len(pairs) > 3:
            from gramps.gui.utils import ProgressMeter

            progress = ProgressMeter(_("Godparent connections"), can_cancel=True, parent=self.window)
            progress.set_pass(_("Searching connections"), len(pairs))
        for index, (fa, fb) in enumerate(pairs):
            if progress is not None and progress.step():
                break
            result = analyse_pair(self.db, self.sponsor, fa, fb, max_steps, self.cache)
            self.results.append(result)
            self.pair_store.append([family_label(self.db, fa), family_label(self.db, fb),
                                    result.relation, len(result.hints), index])
        if progress is not None:
            progress.close()
        found = sum(1 for r in self.results if r.found)
        self.status.set_text(_("Families: %d, pairs: %d, connected: %d.")
                             % (len(families), len(pairs), found))
        self.cache = {}  # beim nächsten Mal frische Daten

    def _pair_selected(self, selection):
        model, it = selection.get_selected()
        if it is None:
            return
        result = self.results[model[it][4]]
        self.current = result
        self.note_button.set_sensitive(True)
        self.tag_button.set_sensitive(True)
        self.tree = build_tree(self.db, self.sponsor, result, self.children)
        _nodes, _lines, width, height = self.tree
        self.area.set_size_request(int(width), int(height))
        self.area.queue_draw()
        lines = [(3, "<b>%s</b>" % GLib.markup_escape_text(result.relation))]
        if result.path:
            lines.append((3, GLib.markup_escape_text(describe_path(self.db, result.path))))
        if result.hints:
            lines.append((3, "\n<b>%s</b>" % GLib.markup_escape_text(_("Hints"))))
        for weight, text in result.hints:
            lines.append((weight, "%s %s" % ("★" * weight, GLib.markup_escape_text(text))))
        self._show_hints(lines)

    def _show_hints(self, lines):
        buffer = self.hint_view.get_buffer()
        buffer.set_text("")
        it = buffer.get_end_iter()
        for _w, markup in lines:
            buffer.insert_markup(it, markup + "\n", -1)

    # ---------------- Zeichnen
    def _colours(self):
        ctx = self.area.get_style_context()
        fg = ctx.get_color(Gtk.StateFlags.NORMAL)
        found, base = ctx.lookup_color("theme_base_color")
        base = (base.red, base.green, base.blue) if found else (1, 1, 1)
        return (fg.red, fg.green, fg.blue), base

    def _text(self, cr, name, years, x, y, width, fg):
        for text, bold, dy, alpha in ((name, True, 0, 1.0), (years, False, 19, 0.75)):
            if not text:
                continue
            layout = PangoCairo.create_layout(cr)
            desc = self.font.copy()
            desc.set_size(int(9 * Pango.SCALE))
            desc.set_weight(Pango.Weight.BOLD if bold else Pango.Weight.NORMAL)
            layout.set_font_description(desc)
            layout.set_text(text, -1)
            layout.set_width(int(width * Pango.SCALE))
            layout.set_ellipsize(Pango.EllipsizeMode.END)
            cr.set_source_rgba(fg[0], fg[1], fg[2], alpha * (fg[3] if len(fg) > 3 else 1.0))
            cr.move_to(x, y + dy)
            PangoCairo.show_layout(cr, layout)

    def _on_draw(self, _widget, cr):
        if self.tree is None:
            return False
        fg, base = self._colours()
        draw_tree(cr, self.db, self.tree, fg, base, self._text)
        return False

    def _area_press(self, _widget, event):
        """Doppelklick auf ein Kästchen öffnet die Person."""
        if self.tree is None or event.type != getattr(Gdk.EventType, "_2BUTTON_PRESS", None):
            return False
        for h, (x, y, _k) in self.tree[0].items():
            if x <= event.x <= x + BOX_W and y <= event.y <= y + BOX_H:
                from gramps.gen.errors import WindowActiveError
                from gramps.gui.editors import EditPerson

                person = _safe_get(self.db, "person", h)
                if person is not None:
                    try:
                        EditPerson(self.dbstate, self.uistate, [], person)
                    except WindowActiveError:
                        pass
                return True
        return False

    def _save_png(self, _button):
        if self.notebook.get_current_page() == 1:
            if self.net is None:
                return
            width, height = self.net["width"], self.net["height"]
            name = "patennetz.png"

            def paint(cr):
                draw_network(cr, self.db, self.net, (0.1, 0.1, 0.12), (1, 1, 1), self._text, None,
                             self.net_labels)
        else:
            if self.tree is None:
                return
            _nodes, _lines, width, height = self.tree
            name = "patenverbindung.png"

            def paint(cr):
                draw_tree(cr, self.db, self.tree, (0.1, 0.1, 0.12), (1, 1, 1), self._text)
        dialog = Gtk.FileChooserDialog(title=_("Save as image …"), transient_for=self.window,
                                       action=Gtk.FileChooserAction.SAVE)
        dialog.add_buttons(_("Cancel"), Gtk.ResponseType.CANCEL, _("Save"), Gtk.ResponseType.OK)
        dialog.set_current_name(name)
        dialog.set_do_overwrite_confirmation(True)
        if dialog.run() == Gtk.ResponseType.OK:
            import cairo

            surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(width), int(height))
            cr = cairo.Context(surface)
            cr.set_source_rgb(1, 1, 1)
            cr.paint()
            paint(cr)
            surface.write_to_png(dialog.get_filename())
            self.status.set_text(_("Saved: %s") % dialog.get_filename())
        dialog.destroy()

    # ---------------- Notiz und Etikett
    def _attach_note(self, _button):
        result = getattr(self, "current", None)
        if result is None or not self.sponsor:
            return
        done = attach_note(self.db, self.sponsor, result)
        if done is None:
            return
        self.status.set_text((_("Note added to %s.") if done else _("Note updated for %s."))
                             % display(self.db, self.sponsor))

    def _mark_pair(self, _button):
        result = getattr(self, "current", None)
        if result is None or not self.sponsor:
            return
        count = mark_objects(self.db, [result.fam_a, result.fam_b], [self.sponsor], _("Godparent link"))
        self.status.set_text(_("Tag “%s” added to %d objects.") % (_("Godparent link"), count))

    # ---------------- Patennetz eines Ortes
    def _build_net_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        for side in ("start", "end", "top", "bottom"):
            getattr(page, "set_margin_" + side)(6)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bar.pack_start(Gtk.Label(label=_("Place")), False, False, 0)
        self.place_combo = Gtk.ComboBoxText()
        self.place_combo.set_size_request(320, -1)
        self.place_combo.set_tooltip_text(_("Enclosed places (hamlets, farms, church …) are included"))
        self.place_combo.connect("changed", self._net_changed)
        bar.pack_start(self.place_combo, False, False, 0)
        bar.pack_start(Gtk.Label(label=_("from", "godparents")), False, False, 6)
        self.year_from = Gtk.SpinButton.new_with_range(1000, 2100, 1)
        self.year_from.set_value(1000)
        self.year_from.connect("value-changed", self._net_changed)
        bar.pack_start(self.year_from, False, False, 0)
        bar.pack_start(Gtk.Label(label=_("to")), False, False, 0)
        self.year_to = Gtk.SpinButton.new_with_range(1000, 2100, 1)
        self.year_to.set_value(2100)
        self.year_to.connect("value-changed", self._net_changed)
        bar.pack_start(self.year_to, False, False, 0)
        bar.pack_start(Gtk.Label(label=_("Role")), False, False, 6)
        self.net_kind = Gtk.ComboBoxText()
        self.net_kind.append("beide", _("Godparents and witnesses"))
        self.net_kind.append(KIND_PATE, _("godparents only"))
        self.net_kind.append(KIND_ZEUGE, _("witnesses only"))
        self.net_kind.set_active_id("beide")
        self.net_kind.connect("changed", self._net_changed)
        bar.pack_start(self.net_kind, False, False, 0)
        self.only_mutual = Gtk.CheckButton(label=_("mutual only"))
        self.only_mutual.set_tooltip_text(_("Only families that provided godparents or witnesses for each other"))
        self.only_mutual.connect("toggled", self._net_changed)
        bar.pack_start(self.only_mutual, False, False, 6)
        reload = Gtk.Button(label=_("Reload", "godparents"))
        reload.set_tooltip_text(_("Reads all godparenthoods and witnesses again from the database"))
        reload.connect("clicked", lambda _b: self._load_records(force=True))
        bar.pack_end(reload, False, False, 0)
        page.pack_start(bar, False, False, 0)

        legend = Gtk.Label(xalign=0)
        legend.set_markup('<span foreground="#d43b87">━━▶</span> %s    <span foreground="#1a8c9e">━━▶</span> %s    '
                          '<span foreground="#ed850f">◀━━▶</span> %s    ┄┄ %s    %s' % tuple(
                              GLib.markup_escape_text(t) for t in (
                                  _("godparent from this family"), _("Wedding witness"), _("mutual"),
                                  _("person without own family"),
                                  _("Click: highlight family · double-click: edit"))))
        page.pack_start(legend, False, False, 0)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.net_area = Gtk.DrawingArea()
        self.net_area.connect("draw", self._net_draw)
        self.net_area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.net_area.connect("button-press-event", self._net_press)
        scroll = Gtk.ScrolledWindow()
        scroll.add(self.net_area)
        paned.pack1(scroll, True, True)
        # Jahr, Art, Pate, von Familie, bei Familie, Ereignis-Handle
        self.edge_store = Gtk.ListStore(int, str, str, str, str, str)
        edge_view = Gtk.TreeView(model=self.edge_store)
        for index, title in ((0, _("Year")), (1, _("Role")), (2, _("Godparent / witness")), (3, _("from family")),
                             (4, _("for family"))):
            column = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=index)
            column.set_sort_column_id(index)
            column.set_resizable(True)
            edge_view.append_column(column)
        edge_view.connect("row-activated", self._edge_activated)
        edge_view.set_tooltip_text(_("Double-click opens the event"))
        edges = Gtk.ScrolledWindow()
        edges.set_size_request(430, -1)
        edges.add(edge_view)
        paned.pack2(edges, False, True)
        page.pack_start(paned, True, True, 0)
        self.net_info = Gtk.Label(xalign=0)
        page.pack_start(self.net_info, False, False, 0)
        return page

    def _page_switched(self, _notebook, _page, number):
        if number == 1 and self.records is None:
            GLib.idle_add(self._load_records)

    def _load_records(self, force=False):
        if self.records is not None and not force:
            return False
        from gramps.gui.utils import ProgressMeter

        progress = ProgressMeter(_("Godparent connections"), can_cancel=True, parent=self.window)
        self.records = collect_records(self.db, progress)
        progress.close()
        self.place_cache, self.year_cache = {}, {}
        counts = place_counts(self.db, self.records, self.place_cache)
        years = [r[0] for r in self.records if r[0]]
        self._loading = True
        self.place_combo.remove_all()
        self.place_combo.append("", _("all places (%d)") % len(self.records))
        entries = []
        for handle, count in counts.items():
            if count < 2:
                continue
            place = _safe_get(self.db, "place", handle)
            if place is None:
                continue
            entries.append((count, place_displayer.display(self.db, place), handle))
        entries.sort(key=lambda e: (-e[0], e[1]))
        for count, name, handle in entries[:400]:
            self.place_combo.append(handle, "%s (%d)" % (name, count))
        if years:
            self.year_from.set_value(min(years))
            self.year_to.set_value(max(years))
        # Ort mit den meisten Patenschaften vorwählen, sonst alle
        self.place_combo.set_active_id(entries[0][2] if entries else "")
        self._loading = False
        self._net_rebuild()
        return False

    def _net_changed(self, *_args):
        if getattr(self, "_loading", False) or self.records is None:
            return
        if self._net_timer is not None:
            GLib.source_remove(self._net_timer)
        self._net_timer = GLib.timeout_add(250, self._net_rebuild)

    def _net_rebuild(self):
        self._net_timer = None
        if self.records is None:
            return False
        kind = self.net_kind.get_active_id()
        kinds = (KIND_PATE, KIND_ZEUGE) if kind in (None, "beide") else (kind,)
        place = self.place_combo.get_active_id() or None
        edges = build_network(self.db, self.records, place, kinds, int(self.year_from.get_value()),
                              int(self.year_to.get_value()), self.only_mutual.get_active(),
                              self.place_cache, self.year_cache)
        self.net_sel = None
        if not edges:
            self.net = None
            self.net_area.set_size_request(-1, -1)
            self.net_area.queue_draw()
            self._fill_edges()
            self.net_info.set_text(_("No godparents or witnesses between different families found."))
            return False
        self.net = layout_network(self.db, edges, self.year_cache)
        self.net_labels = {node: net_label(self.db, node) for node in self.net["nodes"]}
        self.net_area.set_size_request(int(self.net["width"]), int(self.net["height"]))
        self.net_area.queue_draw()
        self._fill_edges()
        mutual = sum(1 for e in edge_info(edges) if e[3])
        families = sum(1 for n in self.net["nodes"] if not n.startswith("P:"))
        self.net_info.set_text(_("%d families, %d connections, %d of them mutual.")
                               % (families, len(edge_info(edges)), mutual))
        return False

    def _node_name(self, node):
        line1, line2 = self.net_labels.get(node) or net_label(self.db, node)
        return "%s (%s)" % (line1, line2) if line2 else line1

    def _fill_edges(self):
        self.edge_store.clear()
        if self.net is None:
            return
        rows = []
        for (a, b), recs in self.net["edges"].items():
            if self.net_sel and self.net_sel not in (a, b):
                continue
            for rec in recs:
                year, _place, _kind, sponsor, _fam, child, event, role = rec
                target = self._node_name(b)
                if child:
                    target += " – " + display(self.db, child)
                rows.append([year, role, display(self.db, sponsor), self._node_name(a), target, event])
        rows.sort(key=lambda r: (r[0] or 9999, r[2]))
        for row in rows:
            self.edge_store.append(row)

    def _net_draw(self, _widget, cr):
        if self.net is None:
            return False
        fg, base = self._colours()
        draw_network(cr, self.db, self.net, fg, base, self._text, self.net_sel, self.net_labels)
        return False

    def _net_node_at(self, x, y):
        if self.net is None:
            return None
        for node, (nx, ny) in self.net["nodes"].items():
            if nx <= x <= nx + NET_W and ny <= y <= ny + NET_H:
                return node
        return None

    def _net_press(self, _widget, event):
        node = self._net_node_at(event.x, event.y)
        if event.type == getattr(Gdk.EventType, "_2BUTTON_PRESS", None):
            if node:
                self._edit_node(node)
            return True
        self.net_sel = node if node != self.net_sel else None
        self._fill_edges()
        self.net_area.queue_draw()
        return True

    def _edit_node(self, node):
        from gramps.gen.errors import WindowActiveError
        from gramps.gui.editors import EditFamily, EditPerson

        try:
            if node.startswith("P:"):
                person = _safe_get(self.db, "person", node[2:])
                if person is not None:
                    EditPerson(self.dbstate, self.uistate, [], person)
            else:
                family = _safe_get(self.db, "family", node)
                if family is not None:
                    EditFamily(self.dbstate, self.uistate, [], family)
        except WindowActiveError:
            pass

    def _edge_activated(self, view, path, _column):
        from gramps.gen.errors import WindowActiveError
        from gramps.gui.editors import EditEvent

        event = _safe_get(self.db, "event", view.get_model()[path][5])
        if event is not None:
            try:
                EditEvent(self.dbstate, self.uistate, [], event)
            except WindowActiveError:
                pass


class PatenToolOptions(tool.ToolOptions):
    def __init__(self, name, person_id=None):
        tool.ToolOptions.__init__(self, name, person_id)
