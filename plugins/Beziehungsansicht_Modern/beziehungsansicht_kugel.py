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
# Beziehungsansicht Modern – Darstellung 3: "Kugel"
#
# Datei: beziehungsansicht_kugel.py   (gehört zu beziehungsansicht_modern.py)
#
# Alle Verbindungen der aktiven Person liegen auf einer Kugel:
#   - vorn (zum Betrachter) die Person selbst, um sie herum die ersten
#     drei Verbindungsstufen (Eltern/Kinder/Partner/Geschwister/Paten …,
#     dann Großeltern/Enkel …, dann Urgroßeltern …): groß und scharf
#   - weitere Stufen liegen auf der Rückseite: kleiner, blasser, unscharf
#   - mit gedrückter Maustaste dreht man die Kugel. Beim Loslassen rastet
#     die Person ein, die jetzt am weitesten vorn liegt: sie wird zur
#     Hauptperson, die Kugel ordnet sich um sie neu, und dahinter
#     erscheinen ihre weiteren Verbindungen.
#   - Klick auf eine Person: sie dreht nach vorn. Doppelklick: bearbeiten.
#     Rechtsklick: Menü. Mausrad: Kugel größer/kleiner.
#
# Die Kugel kennt keine Gramps-Datenbank; alle Daten liefert die Ansicht
# ("host") über die Methoden kugel_nachbarn, kugel_info, kugel_beschriftung,
# kugel_aktivieren, kugel_bearbeiten und kugel_menue.
#

import logging
import math
import time

from gi.repository import Gdk, GLib, Gtk

from beziehungsansicht_faden import verbinder

try:
    from gi.repository import Pango, PangoCairo
except Exception:  # nur für Tests ohne Pango
    Pango = PangoCairo = None

_LOG = logging.getLogger(".beziehungsansicht_kugel")

# Reihenfolge der Gruppen um die Hauptperson, im Uhrzeigersinn ab oben
_GROUP_ORDER = ("parent", "spouse", "child", "link", "sibling")
_FRONT_LEVELS = 3          # so viele Stufen liegen auf der Vorderseite
_MAX_NODES = 220           # höchstens so viele Personen auf der Kugel
_ANIM_SECONDS = 0.55
# Hintergrund ausdünnen: höchstens so viele Personen auf der Rückseite
# zeichnen – in Ruhe und beim Drehen (die vordersten werden behalten)
_BACK_LIMIT_REST = 70
_BACK_LIMIT_BUSY = 25
# insgesamt höchstens so viele Personen gleichzeitig zeichnen
_TOTAL_LIMIT_REST = 160
_TOTAL_LIMIT_BUSY = 90

# Grundmaße einer Karte ganz vorn (bei Zoom 1)
_CARD_W, _CARD_H = 150.0, 56.0   # Platz für zweizeiligen Namen und Daten
# Kartengröße je Stufe (vorn): Hauptperson größer, weitere Stufen kleiner
_DEPTH_SCALE = {0: 1.15, 1: 0.95, 2: 0.82, 3: 0.72}


# ------------------------------------------------------------------------
# kleine Vektorrechnung
# ------------------------------------------------------------------------
def _norm(v):
    length = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / length, v[1] / length, v[2] / length)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _mat_vec(m, v):
    return (
        m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
        m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
        m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
    )


def _identity():
    return [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def _rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return [[1, 0, 0], [0, c, -s], [0, s, c]]


def _rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, 0, s], [0, 1, 0], [-s, 0, c]]


def _rot_axis(axis, angle):
    """Drehmatrix um eine Achse (Rodrigues)."""
    x, y, z = _norm(axis)
    c, s = math.cos(angle), math.sin(angle)
    t = 1 - c
    return [[t * x * x + c, t * x * y - s * z, t * x * z + s * y],
            [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
            [t * x * z - s * y, t * y * z + s * x, t * z * z + c]]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _slerp(a, b, t):
    """Weg über die Kugeloberfläche von a nach b."""
    d = max(-1.0, min(1.0, _dot(a, b)))
    if d > 0.9995:
        return _norm(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
    if d < -0.9995:  # genau gegenüber: über den oberen Rand drehen
        mid = _norm((a[0], a[1] + 1.0, a[2] * 0.0 + 0.001))
        if t < 0.5:
            return _slerp(a, mid, t * 2)
        return _slerp(mid, b, t * 2 - 1)
    omega = math.acos(d)
    so = math.sin(omega)
    fa, fb = math.sin((1 - t) * omega) / so, math.sin(t * omega) / so
    return (a[0] * fa + b[0] * fb, a[1] * fa + b[1] * fb, a[2] * fa + b[2] * fb)


def _ease(t):
    return t * t * (3 - 2 * t)


def _rgba(spec, alpha=1.0):
    rgba = Gdk.RGBA()
    rgba.parse(spec)
    return (rgba.red, rgba.green, rgba.blue, alpha)


class _Node:
    __slots__ = ("handle", "depth", "parent", "kind", "short", "children", "weight",
                 "theta", "phi", "base", "path", "caption")

    def __init__(self, handle, depth, parent, kind, short):
        self.handle, self.depth, self.parent = handle, depth, parent
        self.kind, self.short = kind, short
        self.children = []
        self.weight = 1.0
        self.theta = self.phi = 0.0
        self.base = (0.0, 0.0, 1.0)
        self.path = []
        self.caption = None


# ------------------------------------------------------------------------
# Aufbau und Anordnung (ohne GTK, damit testbar)
# ------------------------------------------------------------------------
def build_graph(focus, neighbours, max_depth, max_nodes=_MAX_NODES):
    """Breitensuche ab der Hauptperson.

    neighbours(handle, stufe) -> [(anderer Handle, Art, Kurzbeschriftung)]
    Ergebnis: (Knoten nach Handle, Kanten {(a, b): Art}, ausgelassen)
    """
    nodes = {focus: _Node(focus, 0, None, "focus", "")}
    order = [focus]
    edges = {}
    skipped = 0
    index = 0
    cache = {}
    while index < len(order):
        handle = order[index]
        index += 1
        node = nodes[handle]
        if handle not in cache:
            cache[handle] = list(neighbours(handle, node.depth))
        for other, kind, short in cache[handle]:
            if not other or other == handle:
                continue
            key = tuple(sorted((handle, other)))
            if other in nodes:
                # Querverbindungen nur für Ehen und Paten/Zeugen zeichnen;
                # Eltern–Kind-Linien laufen über den Suchbaum (übersichtlicher)
                if kind in ("spouse", "link"):
                    edges.setdefault(key, kind)
                continue
            if node.depth >= max_depth:
                continue
            if len(nodes) >= max_nodes:
                skipped += 1
                continue
            child = _Node(other, node.depth + 1, handle, kind, short)
            child.path = node.path + [(kind, other, short)]
            nodes[other] = child
            node.children.append(other)
            order.append(other)
            edges.setdefault(key, kind)
    return nodes, edges, skipped


def ring_angles(counts, max_depth, radius_px=None, card_w=None):
    """Abstand jeder Stufe vom vorderen Pol (Bogenmaß).

    Stufe 1–3 liegen auf der Vorderseite. Hat eine Stufe viele Personen,
    rückt ihr Ring weiter nach außen, damit die Karten Platz haben.
    Weitere Stufen verteilen sich auf der Rückseite bis kurz vor den
    hinteren Pol.
    """
    angles = {0: 0.0}
    last = 0.0
    for d in range(1, _FRONT_LEVELS + 1):
        want = math.radians(26.0 * d)
        if radius_px and card_w and counts.get(d):
            need = counts[d] * card_w(d) * 0.9 / (2 * math.pi * radius_px)
            want = max(want, math.asin(min(0.98, need)) if need < 1 else math.radians(80))
        want = max(want, last + math.radians(20))
        angles[d] = want
        last = want
    front_max = math.radians(86.0)
    if angles[_FRONT_LEVELS] > front_max:  # zusammenschieben
        f = front_max / angles[_FRONT_LEVELS]
        for d in range(1, _FRONT_LEVELS + 1):
            angles[d] *= f
    start = angles[_FRONT_LEVELS]
    back = max(1, max_depth - _FRONT_LEVELS)
    step = (math.radians(172.0) - start) / (back + 0.3)
    for d in range(_FRONT_LEVELS + 1, max_depth + 2):
        angles[d] = min(math.radians(172.0), start + (d - _FRONT_LEVELS) * step)
    return angles


def layout(nodes, focus, max_depth, radius_px=None, card_w=None):
    """Radiale Baum-Anordnung auf der Kugel.

    Jeder Knoten bekommt einen Winkelbereich (Keil), seine Nachfahren im
    Suchbaum teilen ihn sich – nach Größe ihres Teilbaums. Die Gruppen
    um die Hauptperson liegen fest: Eltern oben, Partner rechts, Kinder
    unten, Paten/Zeugen links unten, Geschwister links.
    """

    def weigh(handle):
        node = nodes[handle]
        total = sum(weigh(c) for c in node.children)
        node.weight = max(1.0, total) ** 0.8 if node.children else 1.0
        return node.weight

    weigh(focus)
    root = nodes[focus]
    # Platz um die Hauptperson nach der Zahl der direkten Verbindungen
    # verteilen – große Ahnenreihen bekommen nur etwas mehr
    for child in root.children:
        node = nodes[child]
        node.weight = 1.0 + 0.6 * math.sqrt(max(0.0, node.weight - 1.0))
    counts = {}
    for node in nodes.values():
        counts[node.depth] = counts.get(node.depth, 0) + 1
    angles = ring_angles(counts, max_depth, radius_px, card_w)
    groups = {g: [] for g in _GROUP_ORDER}
    for child in root.children:
        groups.get(nodes[child].kind, groups["link"]).append(child)
    ordered = [h for g in _GROUP_ORDER for h in groups[g]]
    total = sum(nodes[h].weight for h in ordered) or 1.0
    # Eltern sollen oben in der Mitte stehen: Start so wählen
    parents_w = sum(nodes[h].weight for h in groups["parent"])
    span = 2 * math.pi
    start = math.pi / 2 + (parents_w / total) * span / 2 if parents_w else math.pi / 2 + span * 0.25
    if not parents_w and not groups["spouse"] and groups["child"]:
        start = -math.pi / 2 + (sum(nodes[h].weight for h in groups["child"]) / total) * span / 2

    def assign(handle, a1, a0):
        # Keil von a1 (links) nach a0 (rechts), im Uhrzeigersinn
        node = nodes[handle]
        node.phi = (a0 + a1) / 2.0
        node.theta = angles.get(node.depth, angles[max(angles)])
        st, ct = math.sin(node.theta), math.cos(node.theta)
        node.base = (st * math.cos(node.phi), st * math.sin(node.phi), ct)
        kids = node.children
        if not kids:
            return
        sub_total = sum(nodes[c].weight for c in kids) or 1.0
        # Kinder bekommen etwas mehr Platz als der eigene Keil, damit
        # kleine Familien nicht zusammengedrängt stehen
        width = (a1 - a0)
        if node.depth > 0:
            # äußere Ringe sind länger: Nachfahren im Suchbaum dürfen sich
            # breiter auffächern als der eigene Keil (Überdeckungen löst spread)
            width = min(width * (1.8 if node.depth == 1 else 1.3), math.pi * 0.9)
        left = node.phi + width / 2.0
        for c in kids:
            w = width * nodes[c].weight / sub_total
            assign(c, left, left - w)
            left -= w

    root.phi, root.theta, root.base = 0.0, 0.0, (0.0, 0.0, 1.0)
    left = start
    for h in ordered:
        w = span * nodes[h].weight / total
        assign(h, left, left - w)
        left -= w
    return nodes


def spread(nodes, focus, radius_px, sizes, rounds=60):
    """Karten auf der Vorderseite auseinanderschieben, damit sie sich
    möglichst nicht überdecken (Kugel in Ruhestellung)."""
    front = [n for n in nodes.values() if n.handle != focus and n.base[2] > 0.12]
    if len(front) < 2:
        return
    target = {n.handle: n.base for n in front}
    pos = {n.handle: list(n.base) for n in front}
    pos[focus] = [0.0, 0.0, 1.0]
    handles = [n.handle for n in front]
    everyone = handles + [focus]
    for _ in range(rounds):
        moved = 0.0
        for i, a in enumerate(everyone):
            pa = pos[a]
            wa, ha = sizes(a, pa[2])
            ha *= 1.4  # Beschriftung über der Karte
            for b in everyone[i + 1:]:
                pb = pos[b]
                wb, hb = sizes(b, pb[2])
                hb *= 1.4
                dx = (pa[0] - pb[0]) * radius_px
                dy = (pa[1] - pb[1]) * radius_px
                ox = (wa + wb) / 2.0 + 6 - abs(dx)
                oy = (ha + hb) / 2.0 + 6 - abs(dy)
                if ox <= 0 or oy <= 0:
                    continue
                # entlang der kleineren Überdeckung trennen
                if ox / (wa + wb) < oy / (ha + hb):
                    push = (ox / 2.0 / radius_px, 0.0)
                    sign = 1.0 if dx >= 0 else -1.0
                    shift = (push[0] * sign, 0.0)
                else:
                    sign = 1.0 if dy >= 0 else -1.0
                    shift = (0.0, oy / 2.0 / radius_px * sign)
                if a != focus:
                    pa[0] += shift[0] * (1.0 if b != focus else 2.0)
                    pa[1] += shift[1] * (1.0 if b != focus else 2.0)
                if b != focus:
                    pb[0] -= shift[0] * (1.0 if a != focus else 2.0)
                    pb[1] -= shift[1] * (1.0 if a != focus else 2.0)
                moved += abs(shift[0]) + abs(shift[1])
        for h in handles:
            p = pos[h]
            t = target[h]
            # leicht zur ursprünglichen Stelle zurückziehen (Ordnung bleibt)
            p[0] += (t[0] - p[0]) * 0.04
            p[1] += (t[1] - p[1]) * 0.04
            r2 = p[0] * p[0] + p[1] * p[1]
            if r2 > 0.9:
                f = math.sqrt(0.9 / r2)
                p[0] *= f
                p[1] *= f
                r2 = 0.9
            p[2] = math.sqrt(max(0.0, 1.0 - r2))
        if moved < 1e-4:
            break
    for h in handles:
        nodes[h].base = tuple(pos[h])


# ------------------------------------------------------------------------
# Zeichenfläche
# ------------------------------------------------------------------------
class KugelNetz(Gtk.DrawingArea):
    def __init__(self, host, translate):
        Gtk.DrawingArea.__init__(self)
        self.host = host
        self._ = translate
        self.focus = None
        self.nodes = {}
        self.edges = {}
        self.skipped = 0
        self.info = {}
        self.depth = 6
        self.zoom = 1.0
        self.max_zoom = 2.6        # größte Zoomstufe (Großansicht: mehr)
        self.glow_full = False     # Großansicht: Glühen, wenn die Kugel den Bildschirm füllt
        self.rot = _identity()
        self.anim = None
        self.hover = None
        self.thread = []           # Faden zur Ausgangsperson: Personen auf dem Weg (setzt die Ansicht)
        self._thread_lines = (None, None, set())
        self.thread_rgb = (0.898, 0.282, 0.302)
        self.drag = None
        self._click_timer = None
        self._tick = None
        self._built_at = 0.0
        self._zoom_timer = None
        self.history = []          # frühere Hauptpersonen (Knopf "Zurück")
        self.draw_count = 0        # wie oft gezeichnet (Selbstprüfung der Ansicht)
        self._going_back = False
        self.simple = False        # einfache Darstellung für schwächere PCs
        self._slow = False         # automatisch: letzter Bildaufbau war langsam
        self._fast = False
        self.set_can_focus(True)
        self.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.SCROLL_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
        )
        self.connect("draw", self._on_draw)
        self.connect("button-press-event", self._on_press)
        self.connect("button-release-event", self._on_release)
        self.connect("motion-notify-event", self._on_motion)
        self.connect("scroll-event", self._on_scroll)
        self.connect("leave-notify-event", self._on_leave)
        self.connect("size-allocate", self._on_allocate)
        # Schrift oder Thema geändert: gespeicherte Textlayouts verwerfen
        self.connect("style-updated", lambda *_a: self.__dict__.pop("_layouts", None))
        self._laid_out_for = None

    def set_thread_color(self, spec):
        self.thread_rgb = _rgba(spec)[:3]

    def _marked_lines(self):
        """Linien auf dem Faden; nur neu suchen, wenn sich Kugel oder Faden ändern."""
        edges, people, lines = self._thread_lines
        if edges is not self.edges or people != self.thread:
            lines = verbinder(self.thread, [(a, b, kind) for (a, b), kind in self.edges.items()])
            self._thread_lines = (self.edges, list(self.thread), lines)
        return lines

    # ------------------------------------------------------------ Zustand
    _STATE = ("focus", "nodes", "edges", "skipped", "info", "depth", "zoom", "rot",
              "anim", "history", "simple", "_built_at", "_slow")

    def adopt(self, old):
        """Zustand einer früheren Kugel übernehmen (Drehung, Personen,
        laufende Animation). Die Ansicht baut bei jedem Neuzeichnen eine
        frische Zeichenfläche, statt eine alte umzuhängen – das ist in GTK
        zuverlässiger."""
        if old is None or old is self:
            return
        for name in self._STATE:
            setattr(self, name, getattr(old, name))
        old.anim = None          # alte Animation beenden
        old.nodes = {}
        if self.anim and self._tick is None:
            self._tick = GLib.timeout_add(16, self._animate)

    # ------------------------------------------------------------ Daten
    def show_person(self, handle, depth=None, animate=True):
        """Kugel auf eine Person ausrichten (oder Daten auffrischen)."""
        if depth is not None:
            self.depth = depth
        if not self.nodes:
            self.focus = None  # nichts aufgebaut: sicher neu aufbauen
        if handle == self.focus and self.nodes:
            if time.monotonic() - self._built_at < 2.0:
                return  # gerade erst aufgebaut (Kugel hat selbst umgestellt)
            # gleiche Person (z. B. nach dem Bearbeiten): Daten neu, Drehung bleibt
            self._rebuild(handle, keep_rotation=True)
            return
        self._refocus(handle, animate=animate and bool(self.nodes))

    def _rebuild(self, handle, keep_rotation=False):
        self.info = {}
        nodes, edges, skipped = build_graph(handle, self.host.kugel_nachbarn, self.depth)
        self.nodes = nodes  # für _card_size
        layout(nodes, handle, self.depth, self._radius(), self._card_w_for_depth)
        spread(nodes, handle, self._radius(), self._card_size)
        self.focus, self.nodes, self.edges, self.skipped = handle, nodes, edges, skipped
        self._built_at = time.monotonic()
        if not keep_rotation:
            self.rot = _identity()
        if self.anim:
            self.anim["to"] = {h: n.base for h, n in nodes.items()}
        self.queue_draw()

    def _relayout(self):
        """Nur neu anordnen (z. B. nach Größenänderung), ohne Datenbank."""
        if not self.nodes:
            return
        layout(self.nodes, self.focus, self.depth, self._radius(), self._card_w_for_depth)
        spread(self.nodes, self.focus, self._radius(), self._card_size)
        self.queue_draw()

    def _settle(self):
        """Ohne neue Hauptperson in die Ruhestellung zurückdrehen."""
        old = {h: _mat_vec(self.rot, n.base) for h, n in self.nodes.items()}
        self.rot = _identity()
        self.anim = {"start": time.monotonic(), "from": old,
                     "to": {h: n.base for h, n in self.nodes.items()},
                     "gone": {}, "gone_info": {}}
        if self._tick is None:
            self._tick = GLib.timeout_add(33 if (self._slow or self.simple) else 16, self._animate)

    def _refocus(self, handle, animate=True):
        if self.focus and handle != self.focus and not self._going_back:
            self.history.append(self.focus)
            del self.history[:-50]
        self._going_back = False
        old = {h: _mat_vec(self.rot, n.base) for h, n in self.nodes.items()}
        old_info = dict(self.info)
        self._rebuild(handle)
        self.info.update({h: v for h, v in old_info.items() if h in self.nodes})
        if not animate:
            self.anim = None
            self.queue_draw()
            return
        new = {h: n.base for h, n in self.nodes.items()}
        gone = {h: p for h, p in old.items() if h not in new}
        self.anim = {
            "start": time.monotonic(),
            "from": old,
            "to": new,
            "gone": gone,
            "gone_info": {h: old_info.get(h) for h in gone},
        }
        if self._tick is None:
            self._tick = GLib.timeout_add(33 if (self._slow or self.simple) else 16, self._animate)

    def _animate(self):
        if not self.anim:
            self._tick = None
            return False
        if time.monotonic() - self.anim["start"] >= _ANIM_SECONDS:
            self.anim = None
            self._tick = None
            self.queue_draw()
            return False
        self.queue_draw()
        return True

    def _node_info(self, handle):
        info = self.info.get(handle)
        if info is None:
            info = self.host.kugel_info(handle) or {}
            self.info[handle] = info
        return info

    # ------------------------------------------------------------ Geometrie
    def _size(self):
        """Breite und Höhe – vor dem ersten Anzeigen die gewünschte Größe."""
        w, h = self.get_allocated_width(), self.get_allocated_height()
        if w < 50 or h < 50:
            w, h = self.get_size_request()
        return max(200, w), max(200, h)

    def _radius(self):
        w, h = self._size()
        return min(w, h) * 0.47 * self.zoom

    def _center(self):
        return self.get_allocated_width() / 2.0, self.get_allocated_height() / 2.0

    def _card_size(self, handle, z):
        """Größe einer Karte: vorn groß, hinten klein, äußere Stufen kleiner."""
        f = (z + 1.0) / 2.0
        node = self.nodes.get(handle)
        depth = node.depth if node is not None else 4
        scale = _DEPTH_SCALE.get(depth, 0.66) * (0.5 + 0.5 * f ** 1.5)
        scale *= min(1.3, max(0.75, self.zoom))
        w, h = _CARD_W * scale, _CARD_H * scale
        return max(w, 92.0 if f > 0.5 else w), max(h, 38.0 if f > 0.5 else h)

    def _card_w_for_depth(self, depth):
        """Ungefähre Kartenbreite einer Stufe in Ruhestellung (für die Ringe)."""
        z = math.cos(math.radians(min(84.0, 28.0 * depth)))
        f = (z + 1.0) / 2.0
        return max(92.0, _CARD_W * _DEPTH_SCALE.get(depth, 0.66) * (0.5 + 0.5 * f ** 1.5)
                   * min(1.3, max(0.75, self.zoom)))

    def _positions(self):
        """Aktuelle Lage aller Knoten: {Handle: (x, y, z)} nach Drehung
        bzw. während der Animation."""
        if self.anim:
            t = _ease(min(1.0, (time.monotonic() - self.anim["start"]) / _ANIM_SECONDS))
            pos = {}
            for h, target in self.anim["to"].items():
                start = self.anim["from"].get(h)
                if start is None:
                    pos[h] = target
                else:
                    pos[h] = _slerp(start, target, t)
            return pos, t
        return {h: _mat_vec(self.rot, n.base) for h, n in self.nodes.items()}, 1.0

    def _screen(self, p, cx, cy, radius):
        return cx + p[0] * radius, cy - p[1] * radius

    # ------------------------------------------------------------ Zeichnen
    def _colours(self):
        ctx = self.get_style_context()
        fg = ctx.get_color(Gtk.StateFlags.NORMAL)
        found, base = ctx.lookup_color("theme_base_color")
        found2, accent = ctx.lookup_color("theme_selected_bg_color")
        found3, bg = ctx.lookup_color("theme_bg_color")
        base = (base.red, base.green, base.blue) if found else (1, 1, 1)
        accent = (accent.red, accent.green, accent.blue) if found2 else (0.2, 0.45, 0.85)
        bg = (bg.red, bg.green, bg.blue) if found3 else base
        return (fg.red, fg.green, fg.blue), base, accent, bg

    def _on_draw(self, _widget, cr):
        busy = bool(self.anim) or bool(self.drag and self.drag.get("moved"))
        # Sparmodus: von Hand eingeschaltet, oder automatisch, wenn beim
        # Drehen ein Bild länger als 45 ms dauert (schwächerer PC)
        self._fast = self.simple or (busy and self._slow)
        self.draw_count += 1
        start = time.perf_counter()
        try:
            self.draw_scene(cr, self.get_allocated_width(), self.get_allocated_height(), self._colours())
        except Exception as err:
            # nie eine leere Fläche zurücklassen: Fehler protokollieren,
            # sichtbar anzeigen, Zustand zurücksetzen und neu aufbauen
            _LOG.exception("Kugel: Fehler beim Zeichnen")
            self._error_text = "%s: %s" % (type(err).__name__, err)
            self._draw_message(cr, "Sphere – " + self._error_text)
            self.anim = None
            self.__dict__.pop("_layouts", None)
            if self.focus and not getattr(self, "_recovering", False):
                self._recovering = True
                GLib.idle_add(self._recover)
            return False
        took = time.perf_counter() - start
        if not self._fast:
            self._slow = took > 0.045
        return False

    def _draw_message(self, cr, text):
        """Hinweis mitten auf der Fläche (statt einer leeren Fläche)."""
        try:
            fg = self._colours()[0]
            cr.set_source_rgba(fg[0], fg[1], fg[2], 0.7)
            layout = PangoCairo.create_layout(cr)
            layout.set_text(text, -1)
            layout.set_width(int(max(200, self.get_allocated_width() - 40) * Pango.SCALE))
            layout.set_wrap(Pango.WrapMode.WORD_CHAR)
            cr.move_to(20, self.get_allocated_height() / 2.0)
            PangoCairo.show_layout(cr, layout)
        except Exception:
            pass

    def draw_scene(self, cr, width, height, colours):
        fg, base, accent, bg = colours
        cx, cy = width / 2.0, height / 2.0
        radius = self._radius()
        if not self.nodes:
            # noch nichts aufgebaut: aktive Person holen und aufbauen
            handle = self.focus
            if handle is None and hasattr(self.host, "get_active"):
                handle = self.host.get_active()
            if handle and not getattr(self, "_recovering", False):
                self._recovering = True
                self.focus = handle
                GLib.idle_add(self._recover)
            self._draw_message(cr, "Sphere …")
            return
        pos, t = self._positions()
        busy = bool(self.anim) or bool(self.drag and self.drag.get("moved"))
        pos = self._visible(pos, busy)

        # --- Großansicht: leichtes Glühen, wenn die Kugel den Bildschirm füllt
        if self.fills(width, height):
            self._draw_glow(cr, cx, cy, radius, accent)

        # --- Kugel: Schimmer, Rand, Längen- und Breitenkreise
        try:
            import cairo  # noqa: F401  (nur für RadialGradient im echten Betrieb)
            grad = cairo.RadialGradient(cx - radius * 0.35, cy - radius * 0.4, radius * 0.1, cx, cy, radius)
            grad.add_color_stop_rgba(0, accent[0], accent[1], accent[2], 0.10)
            grad.add_color_stop_rgba(1, accent[0], accent[1], accent[2], 0.02)
            cr.set_source(grad)
        except Exception:
            cr.set_source_rgba(accent[0], accent[1], accent[2], 0.05)
        cr.arc(cx, cy, radius, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgba(fg[0], fg[1], fg[2], 0.18)
        cr.set_line_width(1.2)
        cr.arc(cx, cy, radius, 0, 2 * math.pi)
        cr.stroke()
        rot = self.rot if not self.anim else _identity()
        if not self._fast and not busy:
            self._draw_grid(cr, cx, cy, radius, rot, fg)

        # --- Linien (Großkreisbögen), hinten zuerst
        lines = []
        for (a, b), kind in self.edges.items():
            if a not in pos or b not in pos:
                continue
            pa, pb = pos[a], pos[b]
            lines.append(((pa[2] + pb[2]) / 2.0, a, b, kind, pa, pb))
        lines.sort(key=lambda item: item[0])
        hover_set = set()
        if self.hover:
            hover_set.add(self.hover)
        on_thread = self._marked_lines()
        for z, a, b, kind, pa, pb in lines:
            f = (z + 1.0) / 2.0
            strong = self.hover in (a, b)
            alpha = (0.08 + 0.55 * f ** 2) * (1.6 if strong else 1.0)
            marked = frozenset((a, b)) in on_thread
            if marked:
                col, alpha = self.thread_rgb, 0.35 + 0.65 * f
            elif kind == "spouse":
                col = (0.78, 0.27, 0.48)
            elif kind == "link":
                col = (0.69, 0.54, 0.24)
            else:
                col = fg
            cr.set_source_rgba(col[0], col[1], col[2], min(1.0, alpha))
            cr.set_line_width((0.6 + 1.6 * f) * (1.6 if strong or marked else 1.0))
            if kind == "link" and not marked:
                cr.set_dash([4.0, 3.0])
            else:
                cr.set_dash([])
            # Bogen in so vielen Stücken, wie seine Länge braucht
            arc = math.acos(max(-1.0, min(1.0, _dot(pa, pb))))
            steps = max(1, min(4 if self._fast else 14, int(arc * (4 if self._fast else 9)) + 1))
            for i in range(steps + 1):
                p = _slerp(pa, pb, i / float(steps))
                x, y = self._screen(p, cx, cy, radius)
                if i == 0:
                    cr.move_to(x, y)
                else:
                    cr.line_to(x, y)
            cr.stroke()
        cr.set_dash([])

        # --- Personen, hinten zuerst
        items = []
        for h, p in pos.items():
            items.append((p[2], h, p, 1.0))
        if self.anim:
            fade = 1.0 - t
            for h, p in self.anim["gone"].items():
                items.append((p[2], h, p, fade))
        items.sort(key=lambda item: item[0])
        self._hit = []
        new_fade = t if self.anim else 1.0
        for z, h, p, alpha_mul in items:
            if self.anim and h not in self.anim["from"] and h in self.nodes:
                alpha_mul *= new_fade
            info = self._node_info(h) if h in self.nodes else (self.anim["gone_info"].get(h) or {})
            node = self.nodes.get(h)
            self._draw_card(cr, h, node, info, p, cx, cy, radius, fg, base, accent, alpha_mul)

        # --- Hinweis auf ausgelassene Personen
        hidden = self.skipped + getattr(self, "hidden", 0)
        if hidden:
            self._text(cr, self._("%d more not shown") % hidden, 8, height - 22,
                       8.5, False, fg, 0.55, width - 16)

    def fills(self, width, height):
        """Füllt die Kugel (in der Großansicht) den Bildschirm? Ihr
        Durchmesser reicht dann fast an den engeren Rand."""
        if not self.glow_full or width <= 0 or height <= 0:
            return False
        return 2.0 * self._radius() >= 0.93 * min(width, height)

    def _draw_glow(self, cr, cx, cy, radius, accent):
        """Weicher Lichtkranz um die Kugel in der Akzentfarbe."""
        outer = radius * 1.16
        try:
            import cairo
            grad = cairo.RadialGradient(cx, cy, radius * 0.9, cx, cy, outer)
            grad.add_color_stop_rgba(0, accent[0], accent[1], accent[2], 0.0)
            grad.add_color_stop_rgba(0.3, accent[0], accent[1], accent[2], 0.30)
            grad.add_color_stop_rgba(1, accent[0], accent[1], accent[2], 0.0)
            cr.set_source(grad)
            cr.arc(cx, cy, outer, 0, 2 * math.pi)
            cr.fill()
            return
        except Exception:
            pass
        # ohne Verlauf: einige blasse Ringe
        for factor, alpha in ((1.12, 0.05), (1.08, 0.08), (1.04, 0.12)):
            cr.set_source_rgba(accent[0], accent[1], accent[2], alpha)
            cr.set_line_width(radius * 0.05)
            cr.arc(cx, cy, radius * factor, 0, 2 * math.pi)
            cr.stroke()

    def _visible(self, pos, busy):
        """Bei vielen Personen den Hintergrund ausdünnen: auf der Rückseite
        nur die vordersten zeigen (beim Drehen noch weniger). Hauptperson
        und Vorderseite bleiben immer sichtbar."""
        limit = _BACK_LIMIT_BUSY if busy else _BACK_LIMIT_REST
        if self.simple:
            limit = min(limit, 20)
        back = [(p[2], h) for h, p in pos.items() if p[2] < 0.05 and h != self.focus]
        drop = set()
        if len(back) > limit:
            back.sort(reverse=True)
            drop = {h for _z, h in back[limit:]}
        total = _TOTAL_LIMIT_BUSY if busy else _TOTAL_LIMIT_REST
        rest = [(p[2], h) for h, p in pos.items() if h not in drop and h != self.focus]
        if len(rest) + 1 > total:
            rest.sort(reverse=True)
            drop |= {h for _z, h in rest[total - 1:]}
        self.hidden = len(drop)
        if not drop:
            return pos
        return {h: p for h, p in pos.items() if h not in drop}

    def _draw_grid(self, cr, cx, cy, radius, rot, fg):
        """Längen- und Breitenkreise, die sich mitdrehen (vorn deutlicher)."""
        cr.set_line_width(0.8)
        circles = []
        for k in range(6):  # Längenkreise
            phi = k * math.pi / 6
            circles.append([(math.sin(a) * math.cos(phi), math.sin(a) * math.sin(phi), math.cos(a))
                            for a in [i * math.pi / 24 for i in range(49)]])
        for lat in (-60, -30, 0, 30, 60):  # Breitenkreise um die Blickachse
            r = math.cos(math.radians(lat))
            zz = math.sin(math.radians(lat))
            circles.append([(r * math.cos(a), zz, r * math.sin(a))
                            for a in [i * math.pi / 24 for i in range(49)]])
        # Teilstücke nach Helligkeit in 4 Gruppen sammeln: 4 Striche statt 500
        buckets = [[] for _ in range(4)]
        for circle in circles:
            prev = None
            for v in circle:
                p = _mat_vec(rot, v)
                x, y = self._screen(p, cx, cy, radius)
                if prev is not None:
                    z = max(0.0, (p[2] + prev[2]) / 2.0)
                    buckets[min(3, int(z * 4))].append((prev[0], prev[1], x, y))
                prev = (x, y, p[2])
        for index, segments in enumerate(buckets):
            if not segments:
                continue
            cr.set_source_rgba(fg[0], fg[1], fg[2], 0.03 + 0.07 * (index + 0.5) / 4.0)
            for x0, y0, x1, y1 in segments:
                cr.move_to(x0, y0)
                cr.line_to(x1, y1)
            cr.stroke()

    def _draw_card(self, cr, handle, node, info, p, cx, cy, radius, fg, base, accent, alpha_mul):
        z = p[2]
        f = (z + 1.0) / 2.0
        w, h = self._card_size(handle, z)
        x, y = self._screen(p, cx, cy, radius)
        alpha = (0.12 + 0.88 * f ** 2.2) * alpha_mul
        blur = max(0.0, (0.55 - f) * 6.0)          # hinten unscharf
        sex = info.get("color", "#8A8F98")
        sc = _rgba(sex)
        focus = handle == self.focus
        hover = handle == self.hover
        x0, y0 = x - w / 2.0, y - h / 2.0
        if f < 0.32:
            # hinten nur Punkt mit Namen: Trefferfläche um Punkt und Namen
            self._hit.append((z, handle, x - 60, y - 9, 120, 30))
        else:
            self._hit.append((z, handle, x0, y0, w, h))
        # vorn: kräftige Schrift (schwarz im hellen, weiß im dunklen Thema)
        # auf deckendem Kartengrund; nach hinten gleitend zur Themenfarbe
        front = max(0.0, min(1.0, (f - 0.42) / 0.25))
        alpha = max(alpha, front * alpha_mul)   # vordere Hälfte voll deckend
        light = 0.2126 * base[0] + 0.7152 * base[1] + 0.0722 * base[2] > 0.5
        strong = (0.04, 0.04, 0.06) if light else (0.98, 0.98, 0.99)
        ink = tuple(fg[i] + (strong[i] - fg[i]) * front for i in range(3))
        # Etikett: Name in dessen Farbe
        name_ink = _rgba(info["ink"])[:3] if info.get("ink") else None

        if f < 0.32:
            # ganz hinten: nur ein unscharfer Punkt mit blassem Namen
            r = max(2.0, 5.0 * (f + 0.3))
            for dx, dy, a in self._blur_offsets(blur):
                cr.set_source_rgba(sc[0], sc[1], sc[2], alpha * a)
                cr.arc(x + dx, y + dy, r, 0, 2 * math.pi)
                cr.fill()
            if f > 0.18 and not self._fast:
                self._text(cr, info.get("name", ""), x - 60, y + r + 1, 7.0, False, name_ink or fg,
                           alpha * 0.8, 120, center=True, blur=blur)
            return

        radius_c = min(9.0, h * 0.22)
        # Schatten/Unschärfe
        for dx, dy, a in self._blur_offsets(blur):
            self._round_rect(cr, x0 + dx, y0 + dy, w, h, radius_c)
            cr.set_source_rgba(base[0], base[1], base[2],
                               min(1.0, (0.92 + 0.08 * front if f > 0.5 else 0.75) * alpha * a))
            cr.fill()
        # Rand: Hauptperson und Maus in Akzentfarbe, sonst blass
        self._round_rect(cr, x0, y0, w, h, radius_c)
        if focus or hover:
            cr.set_source_rgba(accent[0], accent[1], accent[2], min(1.0, alpha * 1.1))
            cr.set_line_width(2.4 if focus else 1.8)
        elif handle in self.thread:
            cr.set_source_rgba(*self.thread_rgb, alpha)
            cr.set_line_width(2.0)
        else:
            cr.set_source_rgba(fg[0], fg[1], fg[2], 0.22 * alpha)
            cr.set_line_width(1.0)
        cr.stroke()
        # Farbstreifen links (männlich blau, weiblich rot)
        cr.set_source_rgba(sc[0], sc[1], sc[2], alpha)
        self._round_rect(cr, x0, y0, max(3.0, w * 0.035), h, radius_c * 0.6)
        cr.fill()

        if self._fast and f < 0.5:
            return  # Sparmodus: hintere Karten ohne Schrift
        pad = max(4.0, w * 0.05)
        text_x = x0 + pad + max(3.0, w * 0.035)
        photo = info.get("photo") if f > 0.62 and not self._fast else None
        if photo is not None:
            ph = h - 2 * pad * 0.6
            try:
                pw = photo.get_width() * ph / float(photo.get_height())
                pw = min(pw, w * 0.28)
                cr.save()
                self._round_rect(cr, text_x, y0 + pad * 0.6, pw, ph, 4)
                cr.clip()
                cr.translate(text_x, y0 + pad * 0.6)
                cr.scale(pw / photo.get_width(), ph / photo.get_height())
                Gdk.cairo_set_source_pixbuf(cr, photo, 0, 0)
                cr.paint_with_alpha(alpha)
                cr.restore()
                text_x += pw + pad * 0.7
            except Exception:
                pass
        text_w = x0 + w - pad - text_x
        size = max(6.0, 9.6 * h / _CARD_H)
        caption = ""
        if node is not None and node.depth > 0 and f > (0.75 if self._fast else 0.55):
            if node.caption is None:
                node.caption = self.host.kugel_beschriftung(node.path) or ""
            caption = node.caption
        if caption:
            self._text(cr, caption, x0, y0 - size * 1.55, size * 0.82, front > 0.5, ink,
                       alpha * (0.75 + 0.2 * front), w, center=True, blur=blur,
                       halo=base if front > 0 else None)
        # Name etwas kleiner und zweizeilig: Familienname, darunter Vornamen
        name = info.get("name", "")
        if ", " in name:
            name = name.replace(", ", ",\n", 1)
        name_size = size * 0.86
        name_h = self._text(cr, name, text_x, y0 + h * 0.08, name_size, True, name_ink or ink,
                            min(1.0, alpha * (1.0 + 0.1 * front)), text_w, blur=blur, lines=2)
        if f > 0.45:
            self._text(cr, info.get("dates", ""), text_x, y0 + h * 0.08 + (name_h or name_size * 2.6),
                       size * 0.76, False, ink, alpha * (0.72 + 0.2 * front), text_w, blur=blur)

    def _blur_offsets(self, blur):
        if blur < 0.6 or self._fast:
            return [(0.0, 0.0, 1.0)]
        b = blur
        return [(0.0, 0.0, 0.45), (-b, 0.0, 0.3), (b, 0.0, 0.3), (0.0, -b, 0.3), (0.0, b, 0.3)]

    @staticmethod
    def _round_rect(cr, x, y, w, h, r):
        r = max(0.0, min(r, w / 2.0, h / 2.0))
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        cr.close_path()

    def _text(self, cr, text, x, y, size, bold, fg, alpha, width, center=False, blur=0.0, halo=None,
              lines=1):
        """Schreibt Text; gibt die Höhe in Pixeln zurück."""
        if not text or alpha <= 0.02:
            return 0
        # Textlayouts werden wiederverwendet (spart beim Drehen viel Zeit)
        key = (text, int(size * 4), bold, int(width / 3), center, lines)
        cache = self.__dict__.setdefault("_layouts", {})
        layout = cache.get(key)
        if layout is None:
            layout = PangoCairo.create_layout(cr)
            desc = self.get_pango_context().get_font_description().copy()
            desc.set_size(int(int(size * 4) / 4.0 * Pango.SCALE))
            desc.set_weight(Pango.Weight.BOLD if bold else Pango.Weight.NORMAL)
            layout.set_font_description(desc)
            layout.set_text(text, -1)
            layout.set_width(int(max(10, int(width / 3) * 3) * Pango.SCALE))
            layout.set_ellipsize(Pango.EllipsizeMode.END)
            if lines > 1:
                # Zeilenumbruch, höchstens "lines" Zeilen, Rest mit "…"
                layout.set_wrap(Pango.WrapMode.WORD_CHAR)
                layout.set_height(-lines)
            if center:
                layout.set_alignment(Pango.Alignment.CENTER)
            if len(cache) > 3000:
                cache.clear()
            cache[key] = layout
        else:
            PangoCairo.update_layout(cr, layout)
        if halo is not None:
            # schmaler Rand in Hintergrundfarbe: Schrift bleibt über Linien lesbar
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                cr.move_to(x + dx, y + dy)
                cr.set_source_rgba(halo[0], halo[1], halo[2], 0.85 * alpha)
                PangoCairo.show_layout(cr, layout)
        for dx, dy, a in self._blur_offsets(blur):
            cr.move_to(x + dx, y + dy)
            cr.set_source_rgba(fg[0], fg[1], fg[2], alpha * a)
            PangoCairo.show_layout(cr, layout)
        return layout.get_pixel_size()[1]

    # ------------------------------------------------------------ Maus
    def _hit_test(self, x, y):
        # vordere Karten zuerst – sie liegen über den hinteren;
        # alle sichtbaren Personen (auch ganz hinten) lassen sich greifen
        for z, handle, x0, y0, w, h in sorted(getattr(self, "_hit", []), key=lambda i: -i[0]):
            if x0 <= x <= x0 + w and y0 <= y <= y0 + h:
                return handle
        return None

    def _on_press(self, _widget, event):
        self.grab_focus()
        handle = self._hit_test(event.x, event.y)
        if event.button == 3:
            if handle:
                self.host.kugel_menue(event, handle)
            return True
        if event.button != 1:
            return False
        double = getattr(Gdk.EventType, "_2BUTTON_PRESS", None) or getattr(
            Gdk.EventType, "DOUBLE_BUTTON_PRESS", None)
        if event.type == double:
            self._cancel_click()
            if handle:
                self.host.kugel_bearbeiten(handle)
            return True
        if self.anim:  # laufende Drehung abschließen
            self.anim = None
        self.drag = {"x": event.x, "y": event.y, "rot": [row[:] for row in self.rot],
                     "moved": False, "handle": handle, "pull": None}
        if handle and handle in self.nodes:
            p0 = _mat_vec(self.rot, self.nodes[handle].base)
            if p0[2] < 0.75:
                # Person liegt nicht vorn: beim Ziehen wird sie nach vorn geholt.
                # Achse und Winkel der Drehung, die sie ganz nach vorn bringt:
                axis = _cross(p0, (0.0, 0.0, 1.0))
                angle = math.acos(max(-1.0, min(1.0, p0[2])))
                if math.sqrt(_dot(axis, axis)) < 1e-6:
                    axis = (1.0, 0.0, 0.0)  # genau hinten: über oben holen
                cx, cy = self.get_allocated_width() / 2.0, self.get_allocated_height() / 2.0
                sx, sy = self._screen(p0, cx, cy, self._radius())
                dist = math.hypot(sx - cx, sy - cy)
                self.drag["pull"] = {"axis": axis, "angle": angle,
                                     "length": max(120.0, min(dist, self._radius() * 0.55) if p0[2] > 0 else self._radius() * 0.55)}
        return True

    def _on_motion(self, _widget, event):
        if self.drag is not None:
            dx = event.x - self.drag["x"]
            dy = event.y - self.drag["y"]
            if not self.drag["moved"] and abs(dx) + abs(dy) < 4:
                return True
            self.drag["moved"] = True
            pull = self.drag["pull"]
            if pull is not None:
                # je weiter gezogen, desto weiter kommt die Person nach vorn
                progress = min(1.0, math.hypot(dx, dy) / pull["length"])
                self.rot = _mat_mul(_rot_axis(pull["axis"], pull["angle"] * progress), self.drag["rot"])
            else:
                radius = self._radius() or 1.0
                rot = _mat_mul(_rot_x(dy / radius), self.drag["rot"])
                self.rot = _mat_mul(_rot_y(dx / radius), rot)
            self.queue_draw()
            return True
        handle = self._hit_test(event.x, event.y)
        if handle != self.hover:
            self.hover = handle
            self.set_tooltip_markup(self._tooltip(handle) if handle else None)
            self.queue_draw()
        return False

    def _tooltip(self, handle):
        info = self._node_info(handle)
        node = self.nodes.get(handle)
        lines = ["<b>%s</b>" % GLib.markup_escape_text(info.get("name", ""))]
        if info.get("dates"):
            lines.append(GLib.markup_escape_text(info["dates"]))
        if node is not None and node.path:
            chain = " → ".join(s for _k, _h, s in node.path if s)
            if chain:
                lines.append(GLib.markup_escape_text(chain))
        return "\n".join(lines)

    def _on_release(self, _widget, event):
        if event.button != 1 or self.drag is None:
            return False
        drag, self.drag = self.drag, None
        if drag["moved"]:
            # gegriffene Person nach vorn gezogen: sie rastet ein;
            # sonst die Person, die jetzt am weitesten vorn liegt
            best, best_z = None, -2.0
            for h, n in self.nodes.items():
                z = _mat_vec(self.rot, n.base)[2]
                if z > best_z:
                    best, best_z = h, z
            grabbed = drag["handle"]
            if grabbed in self.nodes and grabbed != self.focus:
                gz = _mat_vec(self.rot, self.nodes[grabbed].base)[2]
                if gz > 0.5 or (drag["pull"] is not None and gz > 0.0):
                    best = grabbed
            if best is not None and best != self.focus:
                self._choose(best)
            else:
                self._settle()  # zurück in Ruhestellung
            return True
        if drag["handle"]:
            handle = drag["handle"]
            delay = Gtk.Settings.get_default().props.gtk_double_click_time
            self._cancel_click()
            self._click_timer = GLib.timeout_add(delay + 20, self._single_click, handle)
        return True

    def _single_click(self, handle):
        self._click_timer = None
        if handle != self.focus:
            self._choose(handle)
        return False

    def _cancel_click(self):
        if self._click_timer is not None:
            GLib.source_remove(self._click_timer)
            self._click_timer = None

    def _choose(self, handle):
        """Neue Hauptperson: Kugel dreht sie nach vorn, Gramps wird
        auf sie umgestellt (rechte Spalte, andere Ansichten)."""
        self._refocus(handle, animate=True)
        self.host.kugel_aktivieren(handle)

    def back(self):
        """Zur vorherigen Hauptperson der Kugel zurück."""
        while self.history:
            handle = self.history.pop()
            if handle != self.focus:
                self._going_back = True
                self._choose(handle)
                return True
        return False

    def realign(self):
        """Kugel wieder auf die Hauptperson ausrichten."""
        if self.focus:
            self._settle()

    def _on_scroll(self, _widget, event):
        step = 0.0
        if event.direction == Gdk.ScrollDirection.UP:
            step = 0.1
        elif event.direction == Gdk.ScrollDirection.DOWN:
            step = -0.1
        elif event.direction == Gdk.ScrollDirection.SMOOTH:
            step = -event.delta_y * 0.08
        if step:
            self.zoom_step(step)
        return True

    def zoom_step(self, step):
        """Kugel größer (step > 0) oder kleiner; auch für die Tasten + und −."""
        self.zoom_to(self.zoom * (1.0 + step))

    def zoom_to(self, value):
        self.zoom = max(0.5, min(getattr(self, "max_zoom", 2.6), value))
        if self._zoom_timer is not None:
            GLib.source_remove(self._zoom_timer)
        # Abstände für die neue Größe kurz danach neu berechnen
        self._zoom_timer = GLib.timeout_add(150, self._zoom_done)
        self.queue_draw()
        if hasattr(self.host, "kugel_zoom_geaendert"):
            self.host.kugel_zoom_geaendert(self.zoom)

    def _on_allocate(self, _widget, allocation):
        size = (allocation.width, allocation.height)
        old = self._laid_out_for
        if old is None or abs(old[0] - size[0]) > 40 or abs(old[1] - size[1]) > 40:
            self._laid_out_for = size
            if self.nodes and not self.anim:
                GLib.idle_add(lambda: self._relayout() and False)

    def _recover(self):
        try:
            self._rebuild(self.focus)
        finally:
            self._recovering = False
        return False

    def refresh(self):
        """Beim Wechsel zurück in die Ansicht: Größe prüfen, neu zeichnen."""
        self._laid_out_for = None
        if self.nodes:
            self._relayout()
        self.queue_draw()
        return False

    def _zoom_done(self):
        self._zoom_timer = None
        if not self.anim:
            self._relayout()
        return False

    def _on_leave(self, _widget, _event):
        if self.hover is not None:
            self.hover = None
            self.queue_draw()
        return False
