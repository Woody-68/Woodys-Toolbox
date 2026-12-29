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
"""Reiter „Landkarte und Globus“: der gewählte Ort und seine Oberorte in einem Jahr.

`Bild` zeichnet. Tempo: Reiche und Land liegen als fertiges Bild bereit (`_grundbild`), beim
Ziehen wird es nur verschoben. Der Globus dreht sich in halber Feinheit und wird scharf, sobald
die Maus ruht. Messen: werkzeuge/gtk_karte_tempo.py.
Zu den Klassen: `Bild` zeichnet, `Kartenreiter` gehört zum Hauptfenster. Gerechnet wird in oh_landkarte.
Der Reiter zeigt nur an und ändert nichts an der Datenbank.
"""

import colorsys
import html
import math

import cairo
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo

from gramps.gui.dialog import ErrorDialog

import oh_frueh as frueh
import oh_kern as kern
import oh_landkarte as rechnen
from oh_diagramm import _rund
from oh_jahr import Jahresfenster

BLAU, ROT, ORANGE = (0.10, 0.36, 0.72), (0.76, 0.13, 0.13), (0.80, 0.42, 0.02)
GEBIET, REICH = 0, 1
PUNKT = 6
RAND = 0.25  # so viel Karte liegt je Seite zusätzlich bereit, als Anteil der Bildgröße
RUHE = 160  # Millisekunden ohne Bewegung, dann wird wieder fein gezeichnet
JAHR, MAUS = "jahr", "maus"


class Bild:
    """Zeichenfläche für Landkarte und Globus. bei_ort(handle) meldet einen Doppelklick."""

    def __init__(self, karte, bei_ort):
        self.karte, self.bei_ort = karte, bei_ort
        self.ansichten = {a.name: a for a in (rechnen.Flach(), rechnen.Kugel())}
        self.ansicht = self.ansichten["karte"]
        self.jahr, self.stationen = 1850, []
        self.gebiete = (None, None)
        self.leertext = ""
        self._zug = None
        self._eile, self._wecker = None, 0  # was sich gerade bewegt
        self._bilder, self._pfade, self._schriften = {}, {}, {}
        self._einpassen = set(self.ansichten)  # noch nie passend gestellt
        self.flaeche = Gtk.DrawingArea()
        self.flaeche.set_size_request(300, 220)
        self.flaeche.set_has_tooltip(True)
        self.flaeche.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.SCROLL_MASK
        )
        self.flaeche.connect("draw", self._zeichne)
        self.flaeche.connect("button-press-event", self._gedrueckt)
        self.flaeche.connect("button-release-event", self._losgelassen)
        self.flaeche.connect("motion-notify-event", self._bewegt)
        self.flaeche.connect("scroll-event", self._rad)
        self.flaeche.connect("query-tooltip", self._hinweis)
        self.flaeche.connect("style-updated", lambda _f: self._schriften.clear())
        self.flaeche.connect("destroy", self._zu)
        self.widget = Gtk.Frame()
        self.widget.add(self.flaeche)

    # --- Inhalt
    def _beeile(self, wobei):
        """Bis die Bewegung ruht, geht Tempo vor Feinheit"""
        self._eile = wobei
        if self._wecker:
            GLib.source_remove(self._wecker)
        self._wecker = GLib.timeout_add(RUHE, self._ruht)

    def _ruht(self):
        self._eile, self._wecker = None, 0
        self.flaeche.queue_draw()
        return False

    def _zu(self, _flaeche):
        if self._wecker:
            GLib.source_remove(self._wecker)
            self._wecker = 0

    def setze(self, jahr, stationen, gebiete, leertext=""):
        if jahr != self.jahr:
            self._beeile(JAHR)
        self.jahr, self.stationen, self.gebiete = jahr, stationen, gebiete
        self.leertext = leertext
        self.flaeche.queue_draw()

    def waehle(self, name):
        self.ansicht = self.ansichten[name]
        self.flaeche.queue_draw()

    def zum_ort(self):
        """Beim nächsten Zeichnen alle Orte ins Bild holen"""
        self._einpassen = set(self.ansichten)
        self.flaeche.queue_draw()

    def zoome(self, faktor, x=None, y=None):
        self.ansicht.zoome(faktor, x, y)
        self._beeile(MAUS)
        self.flaeche.queue_draw()

    # --- Maus
    def _gedrueckt(self, _flaeche, ereignis):
        if ereignis.button != 1:
            return False
        if ereignis.type == Gdk.EventType.DOUBLE_BUTTON_PRESS:
            self._zug = None
            station = self.finde(ereignis.x, ereignis.y)
            if station:
                self.bei_ort(station.handle)
        elif ereignis.type == Gdk.EventType.BUTTON_PRESS:
            self._zug = ereignis.x, ereignis.y
        return True

    def _losgelassen(self, _flaeche, _ereignis):
        self._zug = None
        return True

    def _bewegt(self, _flaeche, ereignis):
        if self._zug and ereignis.state & Gdk.ModifierType.BUTTON1_MASK:
            self.ansicht.schiebe(ereignis.x - self._zug[0], ereignis.y - self._zug[1])
            self._zug = ereignis.x, ereignis.y
            self._beeile(MAUS)
            self.flaeche.queue_draw()
            return True
        self._zug = None
        return False

    def _rad(self, _flaeche, ereignis):
        hoch = ereignis.direction == Gdk.ScrollDirection.UP
        if ereignis.direction == Gdk.ScrollDirection.SMOOTH:
            if not ereignis.delta_y:
                return False
            hoch = ereignis.delta_y < 0
        self.zoome(1.2 if hoch else 1 / 1.2, ereignis.x, ereignis.y)
        return True

    def finde(self, x, y):
        """Station unter der Maus"""
        for station in self.stationen:
            if station.lage:
                px, py, da = self.ansicht.punkt(station.lage[1], station.lage[0])
                if da and math.hypot(px - x, py - y) <= PUNKT + 5:
                    return station
        return None

    def _hinweis(self, _flaeche, x, y, _tastatur, fenster):
        if self._zug or self.leertext:
            return False
        station = self.finde(x, y)
        if station:
            text = "%s\n%s\nLage: %s\nDoppelklick: in Gramps bearbeiten" % (
                station.name, station.typ, station.woher
            )  # fmt: skip
        else:
            stelle = self.ansicht.erde(x, y)
            if stelle is None:
                return False
            unten, oben = rechnen.gebiete_bei(self.karte, stelle, self.jahr)
            if unten is None:
                return False
            text = "%d laut Geschichtskarte:\n%s" % (self.jahr, unten)
            if oben:
                text += "\ngehört zu: " + oben
        fenster.set_text(text)
        return True

    # --- Zeichnen
    def _schrift(self, text, groesse, fett=False):
        if (text, groesse, fett) in self._schriften:
            return self._schriften[text, groesse, fett]
        layout = self.flaeche.create_pango_layout("")
        self._schriften[text, groesse, fett] = layout
        text = html.escape(text)
        layout.set_markup(
            '<span size="%d"%s>%s</span>'
            % (groesse * Pango.SCALE, ' weight="bold"' if fett else "", text), -1
        )  # fmt: skip
        return layout

    @staticmethod
    def _pfad(cr, zuege):
        cr.new_path()
        for zug in zuege:
            cr.move_to(*zug[0])
            for punkt in zug[1:]:
                cr.line_to(*punkt)
            cr.close_path()

    def _zeichne(self, _flaeche, cr):
        ansicht = self.ansicht
        ansicht.b = self.flaeche.get_allocated_width()
        ansicht.h = self.flaeche.get_allocated_height()
        stil = self.flaeche.get_style_context()
        schrift = stil.get_color(Gtk.StateFlags.NORMAL)
        dunkel = 0.3 * schrift.red + 0.6 * schrift.green + 0.1 * schrift.blue > 0.5
        text = (schrift.red, schrift.green, schrift.blue)
        grund = (0.13, 0.14, 0.15) if dunkel else (1, 1, 1)
        meer = (0.13, 0.20, 0.27) if dunkel else (0.86, 0.92, 0.96)
        land = (0.24, 0.25, 0.26) if dunkel else (0.94, 0.93, 0.90)
        rand = (0.45, 0.46, 0.48) if dunkel else (0.62, 0.60, 0.56)
        if self.leertext:
            cr.set_source_rgb(*grund)
            cr.paint()
            cr.set_source_rgb(*text)
            cr.move_to(16, 16)
            layout = self._schrift(self.leertext, 11)
            self._schriften.clear()  # dieses Layout bekommt eine eigene Breite
            layout.set_width(max(200, ansicht.b - 32) * Pango.SCALE)
            PangoCairo.show_layout(cr, layout)
            return True
        if ansicht.name in self._einpassen:
            self._einpassen.discard(ansicht.name)
            ansicht.zeige([s.lage for s in self.stationen if s.lage])
        farben = grund, meer, land, rand, dunkel
        bild, x, y, mal = self._grundbild(farben)
        cr.set_source_rgb(*(grund if ansicht.name == "globus" else meer))
        cr.paint()
        cr.save()
        cr.translate(x, y)
        cr.scale(mal, mal)
        cr.set_source_surface(bild, 0, 0)
        if mal == 1:
            cr.get_source().set_filter(cairo.FILTER_NEAREST)
        cr.paint()
        cr.restore()
        da = rechnen.flaechen(self.karte, self.jahr)
        namen = [(f.name not in self.gebiete, f) for f in da if not f.klammer or f.name in self.gebiete]
        belegt = []
        self._orte(cr, text, grund, belegt)
        self._namen(cr, namen, text, grund, belegt)
        return True

    def _grundbild(self, farben):
        """(Bild, x, y, Vergrößerung): Meer, Land und Reiche, wenn möglich schon fertig"""
        a, fein = self.ansicht, self.flaeche.get_scale_factor()
        inhalt = (self.jahr, self.gebiete, farben, fein, a.b, a.h)
        fertig = self._bilder.get(a.name)
        if a.name == "globus":
            stand = inhalt + (a.laenge, a.breite, a.mal)
            if not (fertig and fertig[0] == stand and (self._eile or fertig[1] == 1)):
                mal = 2 if self._eile else 1
                bild = self._leeres(a.b / mal, a.h / mal, fein)
                cr = cairo.Context(bild)
                cr.scale(1 / mal, 1 / mal)
                self._male(cr, farben, bool(self._eile))
                fertig = self._bilder[a.name] = stand, mal, bild
            return fertig[2], 0, 0, fertig[1]
        if fertig and fertig[0] == inhalt:
            _inhalt, laenge, breite, mass, rx, ry, bild = fertig
            mal = a.mass / mass
            mx, my, _da = a.punkt(laenge, breite)
            x, y = mx - mal * (a.b / 2 + rx), my - mal * (a.h / 2 + ry)
            if (
                x <= 0 and y <= 0
                and x + mal * (a.b + 2 * rx) >= a.b and y + mal * (a.h + 2 * ry) >= a.h
                and (mal == 1 or self._eile and 0.5 < mal < 2)
            ):  # fmt: skip
                return (bild, round(x), round(y), 1) if mal == 1 else (bild, x, y, mal)
        rx, ry = (0, 0) if self._eile == JAHR else (round(a.b * RAND), round(a.h * RAND))
        b, h = a.b, a.h
        a.b, a.h = b + 2 * rx, h + 2 * ry
        try:
            bild = self._leeres(a.b, a.h, fein)
            self._male(cairo.Context(bild), farben, False)
        finally:
            a.b, a.h = b, h
        self._bilder[a.name] = inhalt, a.laenge, a.breite, a.mass, rx, ry, bild
        return bild, -rx, -ry, 1

    @staticmethod
    def _leeres(b, h, fein):
        bild = cairo.ImageSurface(
            cairo.FORMAT_ARGB32, max(1, math.ceil(b * fein)), max(1, math.ceil(h * fein))
        )
        bild.set_device_scale(fein, fein)
        return bild

    def _umriss(self, cr, f, stufe):
        """Umriss als Pfad vorbereiten; False, wenn nichts davon zu sehen ist"""
        a = self.ansicht
        if a.name == "globus":
            zuege = a.zuege(f, stufe)
            self._pfad(cr, zuege)
            return bool(zuege)
        if not a.sichtbar(f):
            return False
        dx, dy, mass = a.rahmen()
        cr.new_path()
        cr.save()
        if (f, stufe) not in self._pfade:
            cr.identity_matrix()
            cr.scale(5000, 5000)  # cairo rundet auf 1/256 Bildpunkt
            self._pfad(cr, f.eben(stufe))
            if len(self._pfade) > 6000:
                self._pfade.clear()
            self._pfade[f, stufe] = cr.copy_path()
            cr.new_path()
            cr.restore()
            cr.save()
        cr.translate(dx, dy)
        cr.scale(mass, mass)
        cr.append_path(self._pfade[f, stufe])
        cr.restore()
        return True

    def _male(self, cr, farben, grob):
        """Meer, Land und Reiche dieses Jahres"""
        ansicht, (_grund, meer, land, rand, dunkel) = self.ansicht, farben
        stufe = ansicht.stufe()
        cr.set_source_rgb(*meer)
        if ansicht.name == "globus":
            cr.arc(ansicht.b / 2, ansicht.h / 2, ansicht.radius, 0, 2 * math.pi)
            cr.fill()
        else:
            cr.paint()
        if grob:
            stufe = min(stufe + 1, len(rechnen.STUFEN) - 1)
            cr.set_antialias(cairo.ANTIALIAS_FAST)
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)  # Löcher frei lassen
        cr.set_source_rgb(*land)
        for f in rechnen.festland(self.karte):
            if self._umriss(cr, f, stufe):
                cr.fill()
        da = rechnen.flaechen(self.karte, self.jahr)
        einzeln, betont = {f.name for f in da if not f.klammer}, []
        cr.set_line_width(0.7)
        for f in da:
            if f.klammer and f.name in einzeln:
                continue  # dasselbe Reich, noch einmal als Zusammenfassung
            if f.name in self.gebiete:
                betont.append((self.gebiete.index(f.name), f))
            elif not f.klammer and self._umriss(cr, f, stufe):  # sonst steckt es in seinen Teilen
                cr.set_source_rgb(
                    *colorsys.hls_to_rgb(
                        rechnen.farbton(f.name), 0.30 if dunkel else 0.86, 0.22 if dunkel else 0.36
                    )
                )
                cr.fill_preserve()
                cr.set_source_rgb(*rand)
                cr.stroke()
        # das Reich darüber zuerst, sein Teil obenauf
        cr.set_line_width(2.2)
        for rolle, f in sorted(betont, key=lambda e: -e[0]):
            if self._umriss(cr, f, stufe):
                farbe = BLAU if rolle == GEBIET else ORANGE
                cr.set_source_rgba(*farbe, 0.42 if rolle == GEBIET else 0.16)
                cr.fill_preserve()
                cr.set_source_rgb(*(self._heller(farbe) if dunkel else farbe))
                cr.stroke()
        if ansicht.name == "globus":
            cr.new_path()
            cr.arc(ansicht.b / 2, ansicht.h / 2, ansicht.radius, 0, 2 * math.pi)
            cr.set_source_rgb(*rand)
            cr.set_line_width(1)
            cr.stroke()

    @staticmethod
    def _heller(farbe):
        return tuple(0.45 + 0.55 * w for w in farbe)

    def _orte(self, cr, text, grund, belegt):
        mit = [s for s in self.stationen if s.lage]
        for unten, oben in zip(mit, mit[1:]):
            zug = self.ansicht.linie(unten.lage, oben.lage)
            if len(zug) < 2:
                continue
            for farbe, dicke in ((grund, 5), (ROT, 2)):
                cr.new_path()
                for punkt in zug:
                    cr.line_to(*punkt)
                cr.set_source_rgb(*farbe)
                cr.set_line_width(dicke)
                cr.stroke()
        punkte = []
        for nummer, station in enumerate(mit):
            x, y, da = self.ansicht.punkt(station.lage[1], station.lage[0])
            if da and -50 < x < self.ansicht.b + 50 and -50 < y < self.ansicht.h + 50:
                punkte.append((x, y, nummer, station))
                belegt.append((x - PUNKT, y - PUNKT, 2 * PUNKT, 2 * PUNKT))
        for x, y, nummer, station in reversed(punkte):
            cr.arc(x, y, PUNKT + (1.5 if nummer == 0 else 0), 0, 2 * math.pi)
            cr.set_source_rgb(*(ROT if nummer == 0 else grund))
            cr.fill_preserve()
            cr.set_source_rgb(*(grund if nummer == 0 else ROT))
            cr.set_line_width(2)
            cr.stroke()
        beschriftet = []
        for x, y, nummer, station in punkte:
            if any(math.hypot(x - p, y - q) < 18 for p, q in beschriftet):
                continue  # zu eng, das würde das Reich verdecken; näher heran erscheint der Name
            beschriftet.append((x, y))
            layout = self._schrift(station.name, 11, nummer == 0)
            b, h = layout.get_pixel_size()
            weit = PUNKT + 6
            for lx, ly in (
                (x + weit, y - h / 2), (x - weit - b, y - h / 2), (x - b / 2, y - weit - h),
                (x - b / 2, y + weit), (x + weit, y - h - 4), (x + weit, y + 4),
            ):  # fmt: skip
                if self._frei(lx, ly, b, h, belegt):
                    break
            else:
                continue  # steht dann im Hinweis, wenn man auf den Punkt zeigt
            belegt.append((lx - 4, ly - 1, b + 8, h + 2))
            _rund(cr, lx - 4, ly - 1, b + 8, h + 2, 4)
            cr.set_source_rgba(*grund, 0.88)
            cr.fill()
            cr.set_source_rgb(*text)
            cr.move_to(lx, ly)
            PangoCairo.show_layout(cr, layout)

    def _frei(self, x, y, b, h, belegt):
        if x < 2 or y < 2 or x + b > self.ansicht.b - 2 or y + h > self.ansicht.h - 2:
            return False
        return not any(x < p + q and p < x + b and y < r + s and r < y + h for p, r, q, s in belegt)

    def _namen(self, cr, namen, text, grund, belegt):
        """Namen der Reiche, wo Platz ist; die eigenen zuerst"""
        fertig = set()
        for fremd, f in sorted(namen, key=lambda e: (e[0], -e[1].groesse)):
            if not f.mitte or f.name in fertig:
                continue
            laenge, breite, weite = f.mitte
            x, y, da = self.ansicht.punkt(laenge, breite)
            if not da:
                continue
            links = self.ansicht.punkt(laenge - weite / 2, breite)[0]
            layout = self._schrift(f.name, 9 if fremd else 12, not fremd)
            b, h = layout.get_pixel_size()
            if fremd and b > 2.2 * abs(x - links):
                continue
            for ly in (y - h / 2,) if fremd else (y - h / 2, y + h, y - 2 * h, y + 2.4 * h):
                if self._frei(x - b / 2, ly, b, h, belegt):
                    break
            else:
                continue
            fertig.add(f.name)
            belegt.append((x - b / 2, ly, b, h))
            cr.move_to(x - b / 2, ly)
            PangoCairo.layout_path(cr, layout)
            cr.set_source_rgba(*grund, 0.75)
            cr.set_line_width(3)
            cr.stroke()
            cr.set_source_rgba(*text, 0.75 if fremd else 1)
            cr.move_to(x - b / 2, ly)
            PangoCairo.show_layout(cr, layout)


class Kartenreiter:
    """Bedienung um das Bild herum. fen ist das Hauptfenster."""

    def __init__(self, fen, jahr):
        self.fen = fen
        self.veraltet, self._ort = True, None
        self._lagen = {}  # Handle -> Lage, damit der Regler nicht jedes Mal Dateien liest
        self._wechsel = None
        self.karte = None
        regler = Gtk.Adjustment(
            value=max(rechnen.ERSTES, min(rechnen.LETZTES, jahr)),
            lower=rechnen.ERSTES, upper=rechnen.LETZTES, step_increment=1, page_increment=50,
        )  # fmt: skip
        self.jahr = Gtk.SpinButton(adjustment=regler, climb_rate=1, digits=0)
        self.schieber = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=regler)
        self.schieber.set_digits(0)
        self.schieber.set_draw_value(False)
        for marke in (1, 500, 1000, 1500, 1806, 1918):
            self.schieber.add_mark(marke, Gtk.PositionType.BOTTOM, str(marke))
        self.jahr.connect("value-changed", lambda _f: self._neu())
        Jahresfenster(self.jahr, self.zeige_jahr)
        self.zurueck = fen._knopf(
            "◀ Wechsel", lambda _k: self._springe(-1),
            "Zum vorigen Jahr, in dem sich die Zugehörigkeit ändert",
        )  # fmt: skip
        self.vor = fen._knopf(
            "Wechsel ▶", lambda _k: self._springe(1),
            "Zum nächsten Jahr, in dem sich die Zugehörigkeit ändert",
        )  # fmt: skip
        self.als_karte = Gtk.RadioButton(label="Landkarte")
        self.als_globus = Gtk.RadioButton.new_with_label_from_widget(self.als_karte, "Globus")
        umschalter = Gtk.Box()
        umschalter.get_style_context().add_class("linked")
        for knopf in (self.als_karte, self.als_globus):
            knopf.set_mode(False)  # sieht aus wie ein Knopf
            umschalter.pack_start(knopf, False, False, 0)
        self.als_globus.connect("toggled", self._umgeschaltet)

        seite = self.seite = fen._seite()
        zeile = fen._zeile(umschalter, Gtk.Label(label="Jahr"), self.jahr)
        zeile.pack_start(self.schieber, True, True, 6)
        zeile.pack_start(self.zurueck, False, False, 0)
        zeile.pack_start(self.vor, False, False, 0)
        seite.pack_start(zeile, False, False, 0)
        self.weg, self.reich, self.ohne = fen._text(), fen._text(), fen._text()
        for text in (self.weg, self.reich, self.ohne):
            text.set_selectable(True)
            text.set_can_focus(False)
            seite.pack_start(text, False, False, 0)
        self.platz = Gtk.Box()
        seite.pack_start(self.platz, True, True, 0)
        unten = Gtk.Box(spacing=6)
        nennung = fen._text()
        nennung.set_markup("<small>%s</small>" % html.escape(frueh.NENNUNG))
        nennung.set_hexpand(True)
        unten.pack_start(nennung, True, True, 0)
        for text, tun, hinweis in (
            ("−", lambda _k: self.bild.zoome(1 / 1.4), "Verkleinern, geht auch mit dem Mausrad"),
            ("+", lambda _k: self.bild.zoome(1.4), "Vergrößern, geht auch mit dem Mausrad"),
            ("Zum Ort", lambda _k: self.bild.zum_ort(), "Den Ort und seine Oberorte wieder ins Bild holen"),
        ):  # fmt: skip
            unten.pack_start(fen._knopf(text, tun, hinweis), False, False, 0)
        seite.pack_start(unten, False, False, 0)
        self.bild = None

    def _bereit(self):
        """Die Karte erst laden, wenn der Reiter zum ersten Mal gebraucht wird"""
        if self.bild is None:
            try:
                self.karte = frueh.karte()
            except (OSError, ValueError, KeyError, EOFError) as err:
                ErrorDialog("Geschichtskarte nicht lesbar", str(err), parent=self.fen.window)
                return False
            self.bild = Bild(self.karte, self.fen._bearbeite)
            self.platz.pack_start(self.bild.widget, True, True, 0)
            self.platz.show_all()
        return True

    # --- vom Hauptfenster gerufen
    def auffrischen(self, sichtbar):
        """Ort oder Datenbank haben sich geändert"""
        self._lagen = {}
        self.veraltet = True
        if sichtbar:
            self.zeige()

    def zeige(self):
        if self.veraltet and self._bereit():
            self.veraltet = False
            self._wechsel = None
            if self._ort != self.fen.place:
                self._ort = self.fen.place
                self.bild.zum_ort()
            self._neu()

    # --- Bedienung
    def _umgeschaltet(self, knopf):
        if self.bild:
            self.bild.waehle("globus" if knopf.get_active() else "karte")

    def _springe(self, richtung):
        place = kern.ort(self.fen.dbstate.db, self.fen.place)
        if place is None or self.bild is None:
            return
        if self._wechsel is None:
            self._wechsel = rechnen.wechseljahre(
                self.fen.dbstate.db, place, self.karte, self._lage(self._folge(place))
            )
        jetzt = self.jahr.get_value_as_int()
        ziele = [j for j in self._wechsel if (j - jetzt) * richtung > 0]
        if ziele:
            self.jahr.set_value(min(ziele) if richtung > 0 else max(ziele))
        else:
            self.ohne.set_text("Kein weiterer Wechsel in dieser Richtung.")

    def _folge(self, place, jahr=None):
        return rechnen.folge(
            self.fen.dbstate.db, place, jahr or self.jahr.get_value_as_int(), self._lage_von
        )

    def _lage_von(self, place):
        if place.handle not in self._lagen:
            self._lagen[place.handle] = self.fen.lage_von(place)
        return self._lagen[place.handle]

    @staticmethod
    def _lage(stationen):
        """Die Lage, für die die Geschichtskarte befragt wird: vom kleinsten Ort, der eine hat"""
        return next((s.lage for s in stationen if s.lage), None)

    def _neu(self):
        self.zeige_jahr(self.jahr.get_value_as_int())

    def zeige_jahr(self, jahr):
        if self.bild is None:
            return
        place = kern.ort(self.fen.dbstate.db, self.fen.place)
        if place is None:
            for text in (self.weg, self.reich, self.ohne):
                text.set_text("")
            self.bild.setze(jahr, [], (None, None), "Dafür muss oben ein Ort gewählt sein.")
            return
        stationen = self._folge(place, jahr)
        lage = self._lage(stationen)
        unten, oben = rechnen.gebiete_bei(self.karte, lage, jahr) if lage else (None, None)
        self._zeile(self.weg, "In Gramps %d:" % jahr, " → ".join(s.name for s in stationen))
        if lage is None:
            befund = "nicht feststellbar, weil keine Lage bekannt ist"
        elif unten is None:
            befund = "nennt hier kein Reich"
        else:
            befund = unten + (", gehört zu: " + oben if oben else "")
            woher = next(s for s in stationen if s.lage)
            if woher.handle != place.handle:
                befund += " (an der Stelle von %s)" % woher.name
        self._zeile(self.reich, "Laut Geschichtskarte:", befund)
        ohne = [s.name for s in stationen if not s.lage]
        text = "Ohne Lage, darum nicht als Punkt zu sehen: " + ", ".join(ohne) if ohne else ""
        if len(stationen) == 1:
            text = ("In Gramps ist für dieses Jahr kein Oberort eingetragen. " + text).strip()
        self.ohne.set_text(text)
        self.bild.setze(jahr, stationen, (unten, oben))

    @staticmethod
    def _zeile(feld, kopf, text):
        feld.set_markup("<b>%s</b> %s" % (html.escape(kopf), html.escape(text)))
