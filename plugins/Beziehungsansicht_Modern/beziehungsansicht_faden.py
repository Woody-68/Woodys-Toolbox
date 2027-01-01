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
# Co-authored-by: Claude Opus 5.6 <noreply@anthropic.com>
#
# Faden: der Weg von der Ausgangsperson zur gerade gezeigten Person.
# Ausgangsperson ist, wer beim Öffnen der Ansicht gewählt war. Jeder Klick auf
# eine andere Person verlängert den Faden; geht man zu jemandem zurück, der
# schon darauf liegt, wird er dort abgeschnitten. (Ohne GTK, nur die Logik.)
#

import weakref

_KEINE_FAMILIE = ("role", "assoc", "link")      # Paten, Zeugen, Verknüpfungen


def verbinder(personen, kanten, wer=lambda knoten: knoten):
    """Verbindungslinien auf dem Weg durch die Personen, als Menge von frozenset((a, b)).

    kanten: [(Knoten a, Knoten b, Art)], wer(Knoten) -> Handle (im Netz kann eine
    Person mehrmals stehen). Liegen zwischen zwei Personen des Fadens andere
    Kästchen (Klick gleich auf den Urgroßvater), gehören alle Linien dazwischen
    dazu: der kürzeste Weg, möglichst über die Familie statt über Paten."""
    nachbarn, stellen = {}, {}
    for a, b, art in kanten:
        nachbarn.setdefault(a, []).append((b, art))
        nachbarn.setdefault(b, []).append((a, art))
    for knoten in nachbarn:
        stellen.setdefault(wer(knoten), []).append(knoten)
    sichtbar = [h for h in personen if h in stellen]
    linien = set()
    for von, nach in zip(sichtbar, sichtbar[1:]):
        direkt = {frozenset((a, b)) for a, b, _art in kanten if {wer(a), wer(b)} == {von, nach}}
        linien |= (direkt or _weg(stellen[von], set(stellen[nach]), nachbarn, True)
                   or _weg(stellen[von], set(stellen[nach]), nachbarn, False))
    return linien


def _weg(start, ziele, nachbarn, nur_familie):
    """Kürzester Weg (Breitensuche) als Menge von Linien, leer wenn es keinen gibt."""
    woher = {knoten: None for knoten in start}
    reihe = list(start)
    for knoten in reihe:            # wächst beim Durchlaufen
        if knoten in ziele:
            linien = set()
            while woher[knoten] is not None:
                linien.add(frozenset((knoten, woher[knoten])))
                knoten = woher[knoten]
            return linien
        for anderer, art in nachbarn[knoten]:
            if anderer not in woher and not (nur_familie and art in _KEINE_FAMILIE):
                woher[anderer] = knoten
                reihe.append(anderer)
    return set()


class Faden:
    """Weg der angeklickten Personen (Handles), die Ausgangsperson zuerst."""

    def __init__(self):
        self.personen = []
        self._db = None

    def _gilt_fuer(self, db):
        """Anderer Stammbaum: von vorn anfangen."""
        if self._db is None or self._db() is not db:
            self.personen = []
            self._db = weakref.ref(db)

    def ankunft(self, db, handle):
        """Ansicht geöffnet: Wurde inzwischen eine andere Person gewählt,
        ist sie die neue Ausgangsperson. Sonst bleibt der Faden liegen."""
        self._gilt_fuer(db)
        if handle and self.personen[-1:] != [handle]:
            self.personen = [handle]

    def schritt(self, db, handle):
        """Eine Person wird gezeigt."""
        self._gilt_fuer(db)
        if handle in self.personen:
            del self.personen[self.personen.index(handle) + 1:]
        else:
            self.personen.append(handle)

    def neu(self):
        """Die gezeigte Person wird die neue Ausgangsperson."""
        del self.personen[:-1]

    def entfernen(self, fehlt):
        """Gelöschte Personen aus dem Faden nehmen (fehlt: Handle → bool)."""
        self.personen = [h for h in self.personen if not fehlt(h)]

    def ausschnitt(self, ende=3):
        """Was in eine Zeile passt: (Ausgangsperson, Ausgelassene, letzte Personen)."""
        rest = self.personen[1:]
        schnitt = len(rest) - ende
        if schnitt <= 1:            # eine einzelne Person nicht hinter „…“ verstecken
            schnitt = 0
        return self.personen[:1], rest[:schnitt], rest[schnitt:]
