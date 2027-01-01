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
#
# Blutsverwandtschaft zwischen Ehepartnern: gemeinsame Vorfahren suchen.
# (Ohne GTK, nur die Logik; eigener Code, den Namen der Verwandtschaft
# liefert der Verwandtschaftsrechner von Gramps.)
#

import weakref
from collections import namedtuple

from gramps.gen.lib import ChildRefType

GENERATIONEN = 12       # so weit zurück wird gesucht
HOECHSTENS = 3000       # Vorfahren je Partner, damit die Ansicht schnell bleibt

# Generationen bis zum gemeinsamen Vorfahren (a, b), Wege als "ffm", die nächsten
# gemeinsamen Vorfahren, und ob es über andere Linien weitere gibt
Fund = namedtuple("Fund", "gen_a gen_b weg_a weg_b vorfahren weitere")

_NICHT_LEIBLICH = (ChildRefType.ADOPTED, ChildRefType.STEPCHILD, ChildRefType.SPONSORED, ChildRefType.FOSTER)
_SIGNALE = ("person-update", "person-delete", "person-rebuild",
            "family-add", "family-update", "family-delete", "family-rebuild")


class Verwandtschaft:
    """Gemeinsame Vorfahren zweier Personen. Merkt sich Eltern und Ergebnisse,
    bis sich an Personen oder Familien etwas ändert."""

    _letzte = None

    def __init__(self, db):
        self._db = weakref.ref(db)
        self._eltern, self._funde = {}, {}
        for signal in _SIGNALE:
            db.connect(signal, self.vergessen)

    @classmethod
    def fuer(cls, db):
        if cls._letzte is None or cls._letzte._db() is not db:
            cls._letzte = cls(db)
        return cls._letzte

    def vergessen(self, *_args):
        self._eltern.clear()
        self._funde.clear()

    def _leibliche_eltern(self, handle):
        """[(Handle, "f" oder "m")], ohne Adoptiv-, Stief- und Pflegeeltern."""
        if handle in self._eltern:
            return self._eltern[handle]
        db, eltern = self._db(), []
        person = _holen(db.get_person_from_handle, handle)
        for fam_handle in person.get_parent_family_handle_list() if person is not None else ():
            familie = _holen(db.get_family_from_handle, fam_handle)
            if familie is None:
                continue
            for ref in familie.get_child_ref_list():
                if ref.ref == handle:
                    for elternteil, art, code in (
                        (familie.get_father_handle(), ref.get_father_relation(), "f"),
                        (familie.get_mother_handle(), ref.get_mother_relation(), "m"),
                    ):
                        if elternteil and int(art) not in _NICHT_LEIBLICH:
                            eltern.append((elternteil, code))
                    break
        self._eltern[handle] = eltern
        return eltern

    def _ahnen(self, handle, halt=()):
        """{Vorfahr: (Generation, Weg, Kind auf dem Weg)}, die Person selbst mit 0.
        An den Personen in halt geht es nicht weiter hinauf."""
        gefunden = {handle: (0, "", None)}
        reihe = [handle]
        for person in reihe:            # wächst beim Durchlaufen
            generation, weg, _kind = gefunden[person]
            if generation >= GENERATIONEN or person in halt:
                continue
            for elternteil, code in self._leibliche_eltern(person):
                if elternteil not in gefunden and len(gefunden) < HOECHSTENS:
                    gefunden[elternteil] = (generation + 1, weg + code, person)
                    reihe.append(elternteil)
        return gefunden

    def suche(self, a, b):
        """Nächste gemeinsame Vorfahren von a und b als Fund, sonst None."""
        if not a or not b or a == b:
            return None
        if (a, b) not in self._funde:
            self._funde[(a, b)] = self._suche(a, b)
        return self._funde[(a, b)]

    def _suche(self, a, b):
        gemeinsam = set(self._ahnen(a)) & set(self._ahnen(b))
        if not gemeinsam:
            return None
        # nur die nächsten: deren eigene Vorfahren sind immer auch gemeinsam
        ahnen_a, ahnen_b = self._ahnen(a, gemeinsam), self._ahnen(b, gemeinsam)
        naechste = sorted(gemeinsam & set(ahnen_a) & set(ahnen_b),
                          key=lambda h: (ahnen_a[h][0] + ahnen_b[h][0], ahnen_a[h][0], ahnen_a[h][1]))
        erster = naechste[0]
        # das Ehepaar: beide Eltern derselben Kinder
        paar = [h for h in naechste if ahnen_a[h][2] == ahnen_a[erster][2]
                and ahnen_b[h][2] == ahnen_b[erster][2]]
        gen_a, weg_a, _kind = ahnen_a[erster]
        gen_b, weg_b, _kind = ahnen_b[erster]
        if len(paar) > 1 and weg_a and weg_b:
            weg_a, weg_b = weg_a[:-1] + "a", weg_b[:-1] + "a"     # über beide Eltern (Gramps: REL_FAM_BIRTH)
        return Fund(gen_a, gen_b, weg_a, weg_b, paar, len(naechste) > len(paar))


def _holen(lesen, handle):
    try:
        return lesen(handle)
    except Exception:       # Gramps meldet fehlende Datensätze mit HandleError
        return None
