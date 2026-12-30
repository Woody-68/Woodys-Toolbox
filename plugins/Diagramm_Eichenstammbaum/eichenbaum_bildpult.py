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
# Co-authored-by: Claude Opus 5.6 <noreply@anthropic.com>
#
# Stammbaum – Hintergrundbild mit der Maus anpassen (GTK)
#
"""Stammbaum: Hintergrundbild anpacken und ziehen.

Solange das Pult offen ist, gehören Mausklicks im Bild dem Hintergrund: an
den Ecken größer oder kleiner ziehen, in der Fläche verschieben. Gespeichert
wird unter hintergrund_groesse, hintergrund_lage und hintergrund_hoch."""

import math

import cairo
from gi.repository import GLib, Gtk, Pango

import eichenbaum_foto as foto
from gramps.gen.const import GRAMPS_LOCALE as glocale

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:  # Sprache ohne Übersetzung: Englisch
    _trans = glocale.translation
_ = _trans.gettext

KLEIN, GROSS = 0.2, 3.0                  # wie der Regler „Bildgröße“


class BildPult:
    def __init__(self, ansicht):
        self.v = ansicht
        self.aktiv = False
        self.zug = None
        self.offen = False               # Bild noch nicht auf dem neuen Stand
        self.stand = None                # (Größe, seitlich, Höhe)
        self.name = None                 # Hintergrund, der dabei eingestellt wird
        self.bild = None
        self.grund = 1.0                 # Maßstab, in dem das Bild das Blatt füllt
        self.rueck = []
        self._klein = None
        self.leiste = self._bauen()

    # --- Bedienleiste --------------------------------------------------

    def _bauen(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_border_width(6)
        reihe = Gtk.Box(spacing=4)
        titel = Gtk.Label()
        titel.set_markup("<b>%s</b>" % GLib.markup_escape_text(_("Adjust background picture")))
        reihe.pack_start(titel, False, False, 6)
        for text, fn in ((_("Larger"), lambda: self.mal(1.1)), (_("Smaller"), lambda: self.mal(1 / 1.1)),
                         (_("Fill the sheet"), self.fuellen)):
            b = Gtk.Button(label=text)
            b.connect("clicked", lambda _b, f=fn: f())
            reihe.pack_start(b, False, False, 0)
        self.knopf_zurueck = Gtk.Button(label=_("Undo", "button"))
        self.knopf_zurueck.connect("clicked", lambda _b: self.zurueck())
        reihe.pack_start(self.knopf_zurueck, False, False, 0)
        fertig = Gtk.Button(label=_("Done"))
        fertig.get_style_context().add_class("suggested-action")
        fertig.connect("clicked", lambda _b: self.schliessen())
        reihe.pack_end(fertig, False, False, 0)
        box.pack_start(reihe, False, False, 0)
        hilfe = Gtk.Label(xalign=0, label=_(
            "Drag a blue corner dot: picture larger or smaller. Drag inside the picture: move it. The family tree "
            "stays as it is."))
        hilfe.set_ellipsize(Pango.EllipsizeMode.END)
        hilfe.set_tooltip_text(hilfe.get_text())
        hilfe.set_margin_start(6)
        box.pack_start(hilfe, False, False, 0)
        box.show_all()
        box.set_no_show_all(True)
        box.hide()
        return box

    # --- Öffnen und Schließen ------------------------------------------

    def _lesen(self):
        """Holt Bild, Größe und Lage, wie sie jetzt gezeichnet sind."""
        if self.v.plan is None or self.v.stil is None:
            return False
        ist = foto.bild_stand(self.v.plan, self.v.stil)
        if ist is None:
            return False
        self.name, bild, self.grund, *stand = ist
        self.stand = tuple(stand)
        if bild is not self.bild:
            self.bild, self._klein = bild, None
        return True

    def moeglich(self):
        """Steht hinter dem Baum ein Foto oder ein eigenes Bild?"""
        return self.v.plan is not None and self.v.stil is not None \
            and foto.bild_stand(self.v.plan, self.v.stil) is not None

    def oeffnen(self):
        if not self._lesen():
            return False
        self.v.knopf_gestaltung.set_active(False)
        if self.v.pult is not None and self.v.pult.aktiv:
            self.v.pult.schliessen()
        self.aktiv, self.zug, self.offen, self.rueck = True, None, False, []
        self.leiste.show()
        self._knoepfe()
        # erst wenn die Leiste ihren Platz hat: das ganze Blatt zeigen
        GLib.timeout_add(60, lambda: self.aktiv and self.v._einpassen() and False)
        self.v.flaeche.queue_draw()
        return True

    def schliessen(self):
        self.aktiv, self.zug = False, None
        self.leiste.hide()
        self.v.flaeche.queue_draw()

    def _knoepfe(self):
        self.knopf_zurueck.set_sensitive(bool(self.rueck))

    # --- Ändern --------------------------------------------------------

    SCHLUESSEL = ("hintergrund", "hintergrund_groesse", "hintergrund_lage", "hintergrund_hoch")

    def _merken(self):
        self.rueck.append({k: self.v.werte.get(k) for k in self.SCHLUESSEL})
        del self.rueck[:-60]

    def _setzen(self):
        """Übernimmt self.stand in die Einstellungen."""
        self._merken()
        self.offen = True
        self.v._werte_uebernehmen(dict(zip(self.SCHLUESSEL, (self.name,) + tuple(round(w, 3) for w in self.stand))))
        self._knoepfe()
        self.v.flaeche.queue_draw()

    def mal(self, f):
        g, lage, hoch = self.stand
        self.stand = (max(KLEIN, min(GROSS, g * f)), lage, hoch)
        self._setzen()

    def fuellen(self):
        self.stand = (1.0,) + self.stand[1:]
        self._setzen()

    def zurueck(self):
        if self.rueck:
            alt = self.rueck.pop()
            if alt["hintergrund_groesse"] is not None and alt["hintergrund_hoch"] is not None:
                self.stand = (alt["hintergrund_groesse"], alt["hintergrund_lage"], alt["hintergrund_hoch"])
                self.offen = True
            self.v._werte_uebernehmen(alt)
            self._knoepfe()
            self.v.flaeche.queue_draw()

    # --- Maus ----------------------------------------------------------

    def _rechteck(self):
        """Lage des ganzen Bildes: x, y, Breite, Höhe."""
        x0, y0, x1, y1 = self.v.plan.bbox
        g, lage, hoch = self.stand
        b, h = self.bild.get_width() * self.grund * g, self.bild.get_height() * self.grund * g
        return x0 + (x1 - x0 - b) * lage, y0 + (y1 - y0 - h) * hoch, b, h

    def _fest(self):
        """Dieser Punkt bleibt beim Vergrößern stehen."""
        x0, y0, x1, y1 = self.v.plan.bbox
        return x0 + (x1 - x0) * self.stand[1], y0 + (y1 - y0) * self.stand[2]

    def _sichtbar(self):
        x, y, b, h = self._rechteck()
        x0, y0, x1, y1 = self.v.plan.bbox
        return max(x, x0), max(y, y0), min(x + b, x1), min(y + h, y1)

    def _ecken(self):
        """Eckpunkte zum Anpacken; ragt das Bild über das Blatt hinaus,
        liegen sie in den Ecken des Blattes."""
        l, o, r, u = self._sichtbar()
        rand = 13 / (self.v.zoom or 1.0)
        fx, fy = self._fest()
        ecken = [(l + rand, o + rand), (r - rand, o + rand), (l + rand, u - rand), (r - rand, u - rand)]
        weit = max(math.dist(e, (fx, fy)) for e in ecken)
        return [e for e in ecken if math.dist(e, (fx, fy)) > 0.25 * weit]

    def _ecke_bei(self, px, py):
        nah = 18 / (self.v.zoom or 1.0)
        ecken = [e for e in self._ecken() if math.dist(e, (px, py)) < nah]
        return min(ecken, key=lambda e: math.dist(e, (px, py))) if ecken else None

    def _im_bild(self, px, py):
        l, o, r, u = self._sichtbar()
        return l <= px <= r and o <= py <= u

    def druck(self, ev, px, py):
        """Mausklick im Bild. Liefert, ob er dem Hintergrund galt."""
        if ev.button != 1:
            return True
        ecke = self._ecke_bei(px, py)
        if ecke is None and not self._im_bild(px, py):
            return False
        self.zug = {"ecke": ecke, "maus": (ev.x_root, ev.y_root), "p": (px, py), "los": False,
                    "stand": self.stand, "fest": self._fest(), "rechteck": self._rechteck()}
        return True

    def bewegung(self, ev, px, py):
        zug = self.zug
        if zug is None:
            self.v._zeiger_setzen("nwse-resize" if self._ecke_bei(px, py) else
                                  "move" if self._im_bild(px, py) else "default")
            return
        if not zug["los"] and math.hypot(ev.x_root - zug["maus"][0], ev.y_root - zug["maus"][1]) < 4:
            return
        zug["los"] = True
        g, lage, hoch = zug["stand"]
        if zug["ecke"] is not None:
            fx, fy = zug["fest"]
            ax, ay = zug["p"][0] - fx, zug["p"][1] - fy
            f = ((px - fx) * ax + (py - fy) * ay) / max(1.0, ax * ax + ay * ay)
            self.stand = (max(KLEIN, min(GROSS, g * max(0.0, f))), lage, hoch)
        else:
            x0, y0, x1, y1 = self.v.plan.bbox
            _x, _y, b, h = zug["rechteck"]
            # was übersteht oder frei ist, ist der Weg zum Verschieben
            wege = []
            for wert, weg, zieh in ((lage, x1 - x0 - b, px - zug["p"][0]), (hoch, y1 - y0 - h, py - zug["p"][1])):
                wege.append(max(0.0, min(1.0, wert + zieh / weg)) if abs(weg) > 0.004 * (x1 - x0) else wert)
            self.stand = (g, wege[0], wege[1])
        self.v.flaeche.queue_draw()

    def los(self):
        zug, self.zug = self.zug, None
        if zug is not None and zug["los"] and self.stand != zug["stand"]:
            self._setzen()

    # --- Zeichnen ------------------------------------------------------

    def bild_fertig(self):
        """Das Bild zeigt jetzt den neuesten Stand."""
        if self.zug is not None or getattr(self.v, "_setze_id", None):
            return
        self.offen = False
        if not self._lesen():                # inzwischen ein Hintergrund ohne Bild
            self.schliessen()

    def _vorschau(self):
        """Verkleinerte Fassung: folgt der Maus ohne Verzögerung."""
        if self._klein is None:
            b, h = self.bild.get_width(), self.bild.get_height()
            f = min(1.0, 700.0 / max(b, h))
            self._klein = cairo.ImageSurface(cairo.FORMAT_RGB24, max(1, int(b * f)), max(1, int(h * f)))
            c = cairo.Context(self._klein)
            c.scale(self._klein.get_width() / b, self._klein.get_height() / h)
            c.set_source_surface(self.bild)
            c.paint()
        return self._klein

    def malen(self, cr):
        """Vorschau, Rahmen und Eckpunkte über dem fertigen Bild."""
        if self.stand is None or self.v.plan is None:
            return
        z = self.v.zoom or 1.0
        x0, y0, x1, y1 = self.v.plan.bbox
        x, y, b, h = self._rechteck()
        cr.save()
        cr.scale(z, z)
        cr.translate(-x0, -y0)
        cr.rectangle(x0, y0, x1 - x0, y1 - y0)
        cr.clip()
        if self.offen or (self.zug is not None and self.zug["los"]):
            klein = self._vorschau()
            cr.save()
            cr.translate(x, y)
            cr.scale(b / klein.get_width(), h / klein.get_height())
            cr.set_source_surface(klein)
            cr.paint_with_alpha(0.62)
            cr.restore()
        l, o, r, u = self._sichtbar()
        m = 2.5 / z
        for breite, farbe in ((4, (1, 1, 1, 0.8)), (2, (0.10, 0.45, 0.95, 1))):
            cr.rectangle(l + m, o + m, r - l - 2 * m, u - o - 2 * m)
            cr.set_source_rgba(*farbe)
            cr.set_line_width(breite / z)
            cr.stroke()
        for ex, ey in self._ecken():
            cr.new_path()
            cr.arc(ex, ey, 9 / z, 0, 2 * math.pi)
            cr.set_source_rgb(0.10, 0.45, 0.95)
            cr.fill_preserve()
            cr.set_source_rgb(1, 1, 1)
            cr.set_line_width(2 / z)
            cr.stroke()
        cr.restore()
