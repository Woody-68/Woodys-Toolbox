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
# Themen-Werkstatt – Symbolsätze
#
# Datei:  themen_werkstatt_symbole.py   (Ordner Themen_Werkstatt)
#
# Jedes Symbol ist hier EINMAL als kleine Zeichnung beschrieben (ZEICHNUNG,
# Raster 24 x 24). Ein Symbolsatz (SAETZE) legt fest, wie gezeichnet wird:
# Strichstärke, Flächen, Farben, Leuchten … Daraus entstehen SVG-Dateien in
# einem Symbolordner, wie GTK ihn versteht (index.theme + Dateien).
#
# Alle Zeichnungen sind eigene Arbeit, nichts ist aus anderen Symbolsammlungen
# übernommen. Das Modul braucht weder GTK noch Gramps.
#
# Arten von Teilen einer Zeichnung:  (Art, Farbton, Pfad)
#   f  Fläche mit Umriss
#   F  Fläche mit Umriss, die vor dem bisher Gezeichneten liegt (mit Abstand)
#   s  Strich, der für sich steht
#   d  Strich auf einer Fläche (Verzierung)
#   p  ausgefüllter Punkt, für sich
#   q  ausgefüllter Punkt auf einer Fläche
#   x  Aussparung: löscht dort das bisher Gezeichnete
# Farbtöne: a b c = Farben des Satzes, n = Papier, r g y = Rot Grün Gelb
#
import base64
import colorsys
import hashlib
import os
import shutil

# Bei jeder Änderung an Zeichnungen oder Stilen erhöhen: dann entstehen die
# Symbole beim nächsten Start neu.
STAND = "1"
VORSATZ = "WoodysSymbole-"


# ------------------------------------------------------------------------
# Kleine Helfer für Pfade
# ------------------------------------------------------------------------
def _z(value):
    return ("%.2f" % value).rstrip("0").rstrip(".")


def _kreis(x, y, r):
    return "M%s %sa%s %s 0 1 0 %s 0a%s %s 0 1 0 -%s 0z" % tuple(
        _z(v) for v in (x - r, y, r, r, 2 * r, r, r, 2 * r))


def _eck(x, y, w, h, r=0):
    if not r:
        return "M%s %sh%sv%sh-%sz" % tuple(_z(v) for v in (x, y, w, h, w))
    return "M{0} {1}h{2}a{4} {4} 0 0 1 {4} {4}v{3}a{4} {4} 0 0 1 -{4} {4}h-{2}a{4} {4} 0 0 1 -{4} -{4}v-{3}a{4} {4} 0 0 1 {4} -{4}z".format(
        *(_z(v) for v in (x + r, y, w - 2 * r, h - 2 * r, r)))


def _in(teile, skala, dx, dy):
    """Teile verkleinert an eine andere Stelle setzen."""
    neu = []
    for art, ton, pfad, *lage in teile:
        s0, x0, y0 = lage[0] if lage else (1.0, 0.0, 0.0)
        neu.append((art, ton, pfad, (s0 * skala, x0 * skala + dx, y0 * skala + dy)))
    return neu


def _ton(teile, **tausch):
    return [(t[0], tausch.get(t[1], t[1])) + tuple(t[2:]) for t in teile]


# ------------------------------------------------------------------------
# Bausteine
# ------------------------------------------------------------------------
_RUMPF = "M4 21v-1.5c0-4 3.4-6.5 8-6.5s8 2.5 8 6.5V21z"
PERSON = [("f", "a", _RUMPF), ("F", "n", _kreis(12, 7.2, 4.2))]
_BLATT = [("f", "n", "M5 2.8h9l5 5v13.4H5z"), ("d", None, "M14 2.8v5h5")]
# Verzierungen beziehen sich auf die zuletzt gezeichnete Fläche: deshalb erst den Kopf, dann das Papier.
_KALENDER = [("f", "a", "M3 9.5v-3a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v3z"), ("s", None, "M8 2.5v4M16 2.5v4"),
             ("f", "n", "M3 9.5h18V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z")]
_LUPE = [("s", None, "M15.6 15.6L21 21"), ("f", "n", _kreis(10, 10, 7))]
_BILD = [("f", "n", _eck(2.8, 4, 18.4, 16, 1.5)), ("q", "y", _kreis(15.8, 8.6, 1.7)),
         ("f", "b", "M2.8 18l5.4-6.2 4 4.4 3-3 6 5v.3a1.5 1.5 0 0 1-1.5 1.5H4.3a1.5 1.5 0 0 1-1.5-1.5z")]
_BUCH = [("f", "a", "M5 5a2.5 2.5 0 0 1 2.5-2.5H19.5v19H7.5A2.5 2.5 0 0 1 5 19z"),
         ("d", None, "M9.5 7h6M9.5 10.5h4"), ("F", "n", "M5 19a2.5 2.5 0 0 1 2.5-2.5H19.5v5H7.5A2.5 2.5 0 0 1 5 19z")]
_OFFEN = [("f", "n", "M12 6.5C10 4.8 6.5 4 2.5 4.3v14C6.5 18 10 18.8 12 20.5c2-1.7 5.5-2.5 9.5-2.2v-14C17.5 4 14 4.8 12 6.5z"), ("d", None, "M12 6.5v14")]
_GLOBUS = [("f", "a", _kreis(12, 12, 9)), ("d", None, "M3 12h18M12 3c-5 5-5 13 0 18M12 3c5 5 5 13 0 18")]
_KARTE = [("f", "g", "M2.8 6l6-2.5v14.5l-6 2.5z"), ("f", "n", "M8.8 3.5l6.4 2.5v14.5l-6.4-2.5z"), ("f", "g", "M15.2 6l6-2.5V18l-6 2.5z")]
_NADEL = "M12 21.8C7.5 16.5 5 12.8 5 9.5a7 7 0 0 1 14 0c0 3.3-2.5 7-7 12.3z"
_ETIKETT = [("f", "b", "M3 3.5h8.5l9.7 9.7-8 8L3 11z"), ("q", "n", _kreis(7.5, 8, 1.5))]
_BAND = [("f", "a", "M6 2.8h12v18.4l-6-4.6-6 4.6z")]
_LISTE = [("s", None, "M9 6h12M9 12h12M9 18h12"), ("p", "a", _kreis(4.5, 6, 1.5)), ("p", "a", _kreis(4.5, 12, 1.5)), ("p", "a", _kreis(4.5, 18, 1.5))]
_FENSTER = [("f", "a", "M2.8 8.5V5.6a1.8 1.8 0 0 1 1.8-1.8h14.8a1.8 1.8 0 0 1 1.8 1.8v2.9z"), ("f", "n", "M2.8 8.5h18.4v9.9a1.8 1.8 0 0 1-1.8 1.8H4.6a1.8 1.8 0 0 1-1.8-1.8z")]
_ZAHNRAD = [("f", "c", "M10.3 2.5h3.4l.5 2.7 1.9.8 2.3-1.6 2.4 2.4-1.6 2.3.8 1.9 2.7.5v3.4l-2.7.5-.8 1.9 1.6 2.3-2.4 2.4-2.3-1.6-1.9.8-.5 2.7h-3.4l-.5-2.7-1.9-.8-2.3 1.6-2.4-2.4 1.6-2.3-.8-1.9-2.7-.5v-3.4l2.7-.5.8-1.9-1.6-2.3 2.4-2.4 2.3 1.6 1.9-.8z"),
            ("F", "n", _kreis(12, 13.2, 3))]
_ORDNER = [("f", "y", "M2.8 19V5.5a1.5 1.5 0 0 1 1.5-1.5h5l2.2 2.8h8.2a1.5 1.5 0 0 1 1.5 1.5V19a1.5 1.5 0 0 1-1.5 1.5H4.3A1.5 1.5 0 0 1 2.8 19z")]
_STIFT = [("f", "y", "M3.5 20.5l1.2-5L16 4.2a2 2 0 0 1 2.8 0l1 1a2 2 0 0 1 0 2.8L8.5 19.3z"), ("d", None, "M14 6.2l3.8 3.8")]
_SCHERE = [("s", None, "M8.3 15.8L18 3M15.7 15.8L6 3"), ("f", "a", _kreis(6.5, 18, 3)), ("f", "a", _kreis(17.5, 18, 3))]
_DISKETTE = [("f", "a", "M3.2 4.7a1.5 1.5 0 0 1 1.5-1.5h12.1l4 4v12.1a1.5 1.5 0 0 1-1.5 1.5H4.7a1.5 1.5 0 0 1-1.5-1.5z"), ("f", "n", "M7 13.5h10v7.3H7z"), ("f", "n", "M7.5 3.2h7.5v5H7.5z")]
_SCHLOSS = ("f", "y", _eck(4.5, 10.5, 15, 10.8, 1.8))
_LOCH = ("d", None, "M12 14.5v3")

# Zeichen unten rechts (mit Abstand zum Bild dahinter)
_FREI = ("x", None, _kreis(18.2, 18.2, 5.6))
_PLUS = [_FREI, ("s", "g", "M18.2 14.4v7.6M14.4 18.2h7.6")]
_WEG = [_FREI, ("s", "r", "M15.3 15.3l5.8 5.8M21.1 15.3l-5.8 5.8")]
_NEUPUNKT = [_FREI, ("f", "y", "M18.2 13.2l1.4 3.2 3.4.3-2.6 2.3.8 3.4-3-1.8-3 1.8.8-3.4-2.6-2.3 3.4-.3z")]
_KLEINSTIFT = [("x", None, "M11 23.5l1.5-6 8-8L24 13v11z"), ("f", "y", "M13 22l.9-3.6 6-6 2.7 2.7-6 6z")]
_KLEINLUPE = [("x", None, _kreis(17, 17, 6)), ("s", None, "M19.6 19.6L22.4 22.4"), ("f", "n", _kreis(17, 17, 3.6))]
_KLEINNADEL = [("x", None, _kreis(18, 17, 6.2)), ("f", "r", "M18 23c-2.8-3.2-4.3-5.3-4.3-7.2a4.3 4.3 0 0 1 8.6 0c0 1.9-1.5 4-4.3 7.2z"), ("q", "n", _kreis(18, 15.8, 1.2))]
_PFEILREIN = [_FREI, ("s", "b", "M22 18.2h-7.2M17.8 14.9l-3.3 3.3 3.3 3.3")]
_HAKEN = [_FREI, ("s", "g", "M14 18.5l3 3 5.5-6.5")]


def _leute(*wer):
    """Mehrere Personen: (Farbton, Größe, x, y)"""
    teile = []
    for i, (ton, skala, x, y) in enumerate(wer):
        if i:
            teile += _in([("x", None, _RUMPF), ("x", None, _kreis(12, 7.2, 4.2))], skala, x, y)
        teile += _in(_ton(PERSON, a=ton), skala, x, y)
    return teile


FAMILIE = _leute(("b", 0.78, -1.6, 2.2), ("a", 0.78, 6.9, 5.2))
ELTERN = _leute(("b", 0.72, -2, 0), ("a", 0.72, 8.7, 0), ("c", 0.6, 4.8, 9.7))
_LUPEMIT = {"plus": "M10 7v6M7 10h6", "minus": "M7 10h6", "mal": "M7.9 7.9l4.2 4.2M12.1 7.9l-4.2 4.2"}


def _lupe(zeichen):
    return _LUPE + [("d", "a", _LUPEMIT.get(zeichen, zeichen))]


def _nadel(ton, zeichen=None):
    return [("f", ton, _NADEL)] + (zeichen or [("q", "n", _kreis(12, 9.5, 2.6))])


def _kartennadel(ton, zeichen=None):
    """Nadel für die Landkarte. Die Spitze muss dort sitzen, wo Gramps den Ort erwartet (markerlayer.py:
    bei Bildpunkt 15, 39 von 48), sonst zeigte sie auf der Karte daneben."""
    return _in(_nadel(ton, zeichen), 0.85, -2.7, 0.97)


def _kasten(x, y, ton):
    return ("f", ton, _eck(x, y, 6, 4.4, .8))


def _faecher(oben, unten):
    teile = []
    for an, vor, sweep in ((oben, -1, 1), (unten, 1, 0)):
        if not an:
            continue
        y = 12 if oben and unten else (17 if oben else 7)
        for r, ton, stuecke in ((9.2, "a", 4), (5.8, "b", 2)):
            teile.append(("f" if r > 6 else "F", ton, "M%s %sa%s %s 0 0 %d %s 0z" % (_z(12 - r), _z(y), _z(r), _z(r), sweep, _z(2 * r))))
        teile.append(("d", None, "M12 %sv%s" % (_z(y + vor * 2.5), _z(vor * 6.5))))
        teile.append(("d", None, "M%s %sl%s %s" % (_z(12 - 4.3), _z(y + vor * 4.1), "-2.3", _z(vor * 2.3))))
        teile.append(("d", None, "M%s %sl%s %s" % (_z(12 + 4.3), _z(y + vor * 4.1), "2.3", _z(vor * 2.3))))
    y = 12 if oben and unten else (17 if oben else 7)
    return teile + [("F", "c", _kreis(12, y, 2.4))]


def _pfeil(dx, dy, extra=()):
    """Pfeil mit Schaft in eine der vier Richtungen."""
    if dx:
        return [("s", "a", "M%s 12h%s" % (_z(12 - dx * 8.5), _z(dx * 17))),
                ("s", "a", "M%s 5l%s 7l%s 7" % (_z(12 + dx * 1.8), _z(dx * 7), _z(-dx * 7)))] + list(extra)
    return [("s", "a", "M12 %sv%s" % (_z(12 - dy * 8.5), _z(dy * 17))),
            ("s", "a", "M5 %sl7 %sl7 %s" % (_z(12 + dy * 1.8), _z(dy * 7), _z(-dy * 7)))] + list(extra)


_ZEILEN = [("d", None, "M8 12h8M8 15.5h8M8 8.5h3")]
_BUCHSTABE = ("s", None, "M4.5 18.5L10.5 4h1l6 14.5M7 13h8")

# ------------------------------------------------------------------------
# Alle Zeichnungen
# ------------------------------------------------------------------------
ZEICHNUNG = {
    # ---- Gramps: Personen und Familien
    "gramps-person": PERSON,
    "gramps-family": FAMILIE,
    "gramps-parents": ELTERN,
    "gramps-parents-add": ELTERN[:-3] + _PLUS,
    "gramps-parents-open": ELTERN[:-3] + _PFEILREIN,
    "gramps-spouse": _leute(("b", 0.78, -1.6, 1), ("a", 0.78, 6.9, 1)) + [
        ("x", None, _kreis(12, 18.5, 5)), ("f", "r", "M12 22.5c-3-2.3-4.5-3.8-4.5-5.4a2.3 2.3 0 0 1 4.5-.8 2.3 2.3 0 0 1 4.5.8c0 1.6-1.5 3.1-4.5 5.4z")],
    "gramps-relation": _leute(("b", 0.66, -2.2, -1), ("a", 0.66, 10.4, -1)) + [
        ("s", "c", "M5 19h14M7.8 16.2L5 19l2.8 2.8M16.2 16.2L19 19l-2.8 2.8")],
    # ---- Gramps: die anderen Datenarten
    "gramps-event": _KALENDER + [("q", "c", "M12 10.8l1.3 2.7 2.9.4-2.1 2 .5 2.9-2.6-1.4-2.6 1.4.5-2.9-2.1-2 2.9-.4z")],
    "gramps-date": _KALENDER + [("d", None, "M7 13.2h.01M12 13.2h.01M17 13.2h.01M7 17h.01M12 17h.01M17 17h.01")],
    "gramps-place": _nadel("a"),
    "gramps-source": _BUCH,
    "gramps-citation": _OFFEN + [("d", "a", "M5.5 9c1.5 0 2.8.2 4 .7M5.5 12.5c1.5 0 2.8.2 4 .7M18.5 9c-1.5 0-2.8.2-4 .7M18.5 12.5c-1.5 0-2.8.2-4 .7")],
    "gramps-repository": [("f", "b", _eck(3.5, 2.8, 17, 18.4, 1.5)), ("d", None, "M3.5 9h17M3.5 15h17"),
                          ("d", None, "M10 6h4M10 12h4M10 18h4")],
    "gramps-media": _BILD,
    "gramps-viewmedia": _BILD + _KLEINLUPE,
    "gramps-notes": [("f", "y", "M4 3.5h16v11.5l-5.5 5.5H4z"), ("d", None, "M20 15h-5.5v5.5M7.5 8h9M7.5 12h6")],
    "gramps-address": [("f", "n", _eck(2.5, 5, 19, 14, 1.5)), ("d", "a", "M3 6.5l9 7 9-7")],
    "gramps-attribute": [("f", "n", _eck(2.5, 4.5, 19, 15, 1.8)), ("q", "a", _kreis(8, 10, 2.2)), ("q", "a", "M4.8 16c0-2.2 1.4-3.2 3.2-3.2s3.2 1 3.2 3.2z"),
                         ("d", None, "M14 9.5h4.5M14 13.5h4.5")],
    "gramps-tag": _ETIKETT,
    "gramps-tag-new": _ETIKETT + _NEUPUNKT,
    "gramps-bookmark": _BAND,
    "gramps-bookmark-new": _BAND + _NEUPUNKT,
    "gramps-bookmark-edit": _BAND + _KLEINSTIFT,
    "gramps-bookmark-delete": _BAND + _WEG,
    "gramps-date-edit": _KALENDER + _KLEINSTIFT,
    # ---- Gramps: Ansichten
    "gramps": [("s", None, "M8 12h3.5M15.5 5.5h-4v13h4"), _kasten(2, 9.8, "a"), _kasten(15.5, 3.3, "b"), _kasten(15.5, 16.3, "c")],
    "gramps-pedigree": [("s", None, "M8 12h3.5M15.5 4.8h-4v14.4h4M11.5 12h4"), _kasten(2, 9.8, "a"),
                        _kasten(15.5, 2.6, "b"), _kasten(15.5, 9.8, "b"), _kasten(15.5, 17, "b")],
    "gramps-fanchart": _faecher(True, False),
    "gramps-fanchartdesc": _faecher(False, True),
    "gramps-fanchart2way": _faecher(True, True),
    "gramps-geo": _KARTE,
    "gramps-gramplet": [("f", "a", _eck(3, 3, 8, 10, 1.5)), ("f", "b", _eck(13, 3, 8, 6, 1.5)), ("f", "c", _eck(13, 11, 8, 10, 1.5)), ("f", "n", _eck(3, 15, 8, 6, 1.5))],
    "gramps-view": _FENSTER + [("d", None, "M9 8.5v11.7")],
    "gramps-tree-group": [("s", None, "M8 5h13M12 10.5h9M12 15h9M8 20h13"), ("p", "a", _kreis(4, 5, 1.7)), ("p", "a", _kreis(4, 20, 1.7)),
                          ("p", "b", _kreis(8, 10.5, 1.3)), ("p", "b", _kreis(8, 15, 1.3))],
    "gramps-tree-list": _LISTE,
    "gramps-tree-select": _LISTE + _HAKEN,
    # ---- Gramps: Werkzeuge
    "gramps-addon": [("f", "g", "M3 8h5.2a2.6 2.6 0 1 1 4.6 0H18v4.8a2.6 2.6 0 1 1 0 4.6V21.5h-5.2a2.3 2.3 0 1 0-4.6 0H3z")],
    "gramps-config": [("s", None, "M3 6h18M3 12h18M3 18h18"), ("F", "a", _kreis(16, 6, 2.4)), ("F", "b", _kreis(8, 12, 2.4)), ("F", "c", _kreis(14, 18, 2.4))],
    "gramps-preferences": _in(_ZAHNRAD, 1, 0, -1.2),
    "gramps-reports": _BLATT + [("d", "a", "M8.5 17.5v-3M12 17.5v-6M15.5 17.5v-4.3")],
    "gramps-tools": [("f", "c", "M20.5 6.8a5.2 5.2 0 0 1-7 6.2L7 19.7a2 2 0 0 1-2.9-2.9l6.7-6.5a5.2 5.2 0 0 1 6.3-7l-3.1 3.1.6 3 3 .6z")],
    "gramps-merge": [("s", "a", "M5 21c0-6 7-6 7-12M19 21c0-6-7-6-7-12"), ("s", "a", "M12 14V3M7 8l5-5 5 5")],
    "gramps-lock": [("s", None, "M7.5 10.5V7.5a4.5 4.5 0 0 1 9 0v3"), _SCHLOSS, _LOCH],
    "gramps-unlock": [("s", None, "M7.5 10.5V6.5a4.5 4.5 0 0 1 8.7-1.6"), _SCHLOSS, _LOCH],
    "gramps-font": [_BUCHSTABE],
    "gramps-font-color": [("s", None, "M6.5 14.5L11.5 3h1l5 11.5M8.5 10.5h7"), ("p", "r", _eck(3, 18, 18, 3.5))],
    "gramps-font-bgcolor": [("f", "y", _eck(2.8, 2.8, 18.4, 18.4, 1.5)), ("d", None, "M7 18L11.5 6h1L17 18M8.8 14h6.4")],
    "gramps-export": [("s", "a", "M12 15V3M7.5 7.5L12 3l4.5 4.5"), ("s", None, "M4 13v6.5a1.5 1.5 0 0 0 1.5 1.5h13a1.5 1.5 0 0 0 1.5-1.5V13")],
    "gramps-import": [("s", "a", "M12 3v12M7.5 10.5L12 15l4.5-4.5"), ("s", None, "M4 13v6.5a1.5 1.5 0 0 0 1.5 1.5h13a1.5 1.5 0 0 0 1.5-1.5V13")],
    "gramps-undo-history": [("f", "n", _kreis(13, 13, 8)), ("d", "a", "M13 8.5V13l3.3 2"), ("s", None, "M2 6l3.3 3.3L9 6")],
    "gramps-url": _GLOBUS,
    "gramps-zoom-in": _lupe("plus"),
    "gramps-zoom-out": _lupe("minus"),
    "gramps-zoom-best-fit": _lupe("M7 9V7h2M11 7h2v2M13 11v2h-2M9 13H7v-2"),
    "gramps-zoom-fit-width": _lupe("M6.2 10h7.6M8 8.2L6.2 10 8 11.8M12 8.2l1.8 1.8-1.8 1.8"),
    # ---- Gramps: Karten
    "gramps-geo-mainmap": _kartennadel("g"),
    "gramps-geo-altmap": _kartennadel("r"),
    "gramps-geo-birth": _kartennadel("g", [("d", None, "M12 6.5v6M9 9.5h6")]),
    "gramps-geo-death": _kartennadel("c", [("d", None, "M12 5.8v7.4M9.5 8.2h5")]),
    "gramps-geo-marriage": _kartennadel("y", [("d", None, _kreis(10.5, 9.5, 2)), ("d", None, _kreis(13.5, 9.5, 2))]),
    "geo-place-add": _nadel("a") + _PLUS,
    "geo-place-link": _GLOBUS + _KLEINNADEL,
    "geo-show-place": _KARTE + _KLEINNADEL,
    "geo-show-person": PERSON + _KLEINNADEL,
    "geo-show-family": FAMILIE + _KLEINNADEL,
    "geo-show-family-down": _in(FAMILIE, 0.8, 2.4, -2) + [("s", "r", "M12 16v6M9 19.3l3 3 3-3")],
    "geo-show-family-up": _in(FAMILIE, 0.8, 2.4, 5) + [("x", None, _kreis(12, 4, 3.5)), ("s", "r", "M12 8V2M9 4.7l3-3 3 3")],
    "geo-show-event": _KALENDER + _KLEINNADEL,
    "geo-free-zoom": _lupe("M7 9V7h2M11 7h2v2M13 11v2h-2M9 13H7v-2"),
    "geo-fixed-zoom": _LUPE + [("d", "a", "M8 9.5V8.3a2 2 0 0 1 4 0v1.2"), ("q", "a", _eck(7, 9.5, 6, 4))],
    # ---- Allgemein: Meldungen
    "dialog-error": [("f", "r", _kreis(12, 12, 9.2)), ("d", None, "M8.5 8.5l7 7M15.5 8.5l-7 7")],
    "dialog-warning": [("f", "y", "M12 3l9.8 17.5H2.2z"), ("d", None, "M12 9.5v5M12 17.5h.01")],
    "dialog-information": [("f", "a", _kreis(12, 12, 9.2)), ("d", None, "M12 11v5.8M12 7.3h.01")],
    "dialog-question": [("f", "a", _kreis(12, 12, 9.2)), ("d", None, "M9 9.5a3 3 0 1 1 4.5 2.6c-1 .6-1.5 1-1.5 2M12 17.2h.01")],
    "dialog-password": [("s", None, "M11.5 12.5L20.5 3.5M16.5 7.5l3 3M19 5l2 2"), ("f", "y", _kreis(8, 16, 5)), ("q", "n", _kreis(8, 16, 1.5))],
    # ---- Allgemein: Dokumente
    "document-new": _BLATT + _PLUS,
    "document-open": _ORDNER + _in([("x", None, _kreis(12, 14, 5.5)), ("s", "a", "M12 18.5v-8M8.5 13.5L12 10l3.5 3.5")], 1, 0, 0),
    "document-save": _DISKETTE,
    "document-save-as": _DISKETTE + _KLEINSTIFT,
    "document-print": [("f", "n", "M6.5 9V2.8h11V9"), ("f", "c", _eck(2.5, 8.5, 19, 9, 1.5)), ("F", "n", "M6.5 14h11v7.2h-11z")],
    "document-print-preview": _BLATT + _KLEINLUPE,
    "document-page-setup": _BLATT + _KLEINSTIFT,
    "document-properties": _BLATT + [("x", None, _kreis(17, 17, 6.8))] + _in(_ZAHNRAD, 0.48, 11.3, 10.7),
    "document-revert": _BLATT + [("d", "a", "M8.5 12.5h5a2.8 2.8 0 0 1 0 5.6H9M10.8 10l-2.5 2.5 2.5 2.5")],
    "text-x-generic": _BLATT + _ZEILEN,
    "text-editor": _BLATT + [("d", None, "M8 8.5h3M8 12h5")] + _KLEINSTIFT,
    "text-html": _BLATT + [("d", "a", "M10 11.5l-2.5 2.5 2.5 2.5M14 11.5l2.5 2.5-2.5 2.5")],
    "image-x-generic": _BILD,
    "image-missing": [("f", "n", _eck(2.8, 4, 18.4, 16, 1.5)), ("d", "r", "M9 9l6 6M15 9l-6 6")],
    "audio-x-generic": [("s", None, "M9 17.5V5l10-2v12.5"), ("f", "a", _kreis(6.3, 17.8, 2.8)), ("f", "a", _kreis(16.3, 15.8, 2.8))],
    "video-x-generic": [("f", "n", _eck(2.8, 4, 18.4, 16, 1.5)), ("d", None, "M7 4v16M17 4v16M2.8 9.3H7M2.8 14.7H7M17 9.3h4.2M17 14.7h4.2")],
    "x-office-document": _BLATT + _ZEILEN,
    "application-pdf": _BLATT + [("q", "r", _eck(7.5, 12, 9, 5.5))],
    "folder": _ORDNER,
    "folder-new": _ORDNER + _PLUS,
    "user-trash": [("f", "c", "M5.5 7h13l-1 13a1.5 1.5 0 0 1-1.5 1.3H8A1.5 1.5 0 0 1 6.5 20z"), ("s", None, "M3.5 6.5h17M9 6.5V3.5h6v3"), ("d", None, "M10 11v6.5M14 11v6.5")],
    # ---- Allgemein: Bearbeiten
    "gtk-edit": _STIFT,
    "gtk-index": _BUCH + [("x", None, "M14 9l9 6-5 8-6-5z"), ("f", "n", "M14 10.5l7 5.3-3.2.8 1.7 3.6-1.8.8-1.7-3.6-2.2 2.3z")],
    "gtk-ok": [("s", "g", "M4 12.5l5.5 5.5L20.5 6")],
    "list-add": [("s", "g", "M12 4v16M4 12h16")],
    "list-remove": [("s", "r", "M4 12h16")],
    "edit-clear": [("f", "n", "M8 5h11.7a1.5 1.5 0 0 1 1.5 1.5v11a1.5 1.5 0 0 1-1.5 1.5H8l-6-7z"), ("d", "r", "M11 9l6 6M17 9l-6 6")],
    "edit-copy": [("f", "n", _eck(3, 3, 12, 14, 1.5)), ("x", None, _eck(7.5, 6, 14.5, 17)), ("f", "n", _eck(9, 7.5, 12, 14, 1.5)), ("d", None, "M12.5 12h5M12.5 16h5")],
    "edit-cut": _SCHERE,
    "edit-paste": [("f", "b", _eck(4, 4, 16, 17.5, 1.8)), ("d", None, "M8 11h8M8 15h8"), ("F", "n", _eck(8.5, 2.3, 7, 4.2, 1))],
    "edit-delete": [("f", "r", _kreis(12, 12, 9.2)), ("d", None, "M8.5 8.5l7 7M15.5 8.5l-7 7")],
    "edit-find": _LUPE,
    "edit-find-replace": _LUPE + [("d", "a", "M7 8.8h6M11.5 7l1.8 1.8M13 11.5H7M8.5 13.3l-1.8-1.8")],
    "edit-select-all": [("s", None, "M3 7V3h4M17 3h4v4M21 17v4h-4M7 21H3v-4"), ("f", "a", _eck(7, 7, 10, 10, 1))],
    "edit-undo": [("s", "a", "M4 9.5h10a5.5 5.5 0 0 1 0 11H9M8.5 4.5l-5 5 5 5")],
    "edit-redo": [("s", "a", "M20 9.5H10a5.5 5.5 0 0 0 0 11h5M15.5 4.5l5 5-5 5")],
    "document-edit": _BLATT + _KLEINSTIFT,
    "object-select": [("s", "g", "M4 12.5l5.5 5.5L20.5 6")],
    "window-close": [("s", None, "M5.5 5.5l13 13M18.5 5.5l-13 13")],
    "process-stop": [("f", "r", "M8 2.8h8L21.2 8v8L16 21.2H8L2.8 16V8z"), ("d", None, "M8.5 8.5l7 7M15.5 8.5l-7 7")],
    "stock_link": [("s", None, "M10 7l2.5-2.5a4.6 4.6 0 0 1 6.5 6.5L16.5 13.5M14 17l-2.5 2.5A4.6 4.6 0 0 1 5 13L7.5 10.5"), ("s", "a", "M9 15l6-6")],
    # ---- Allgemein: Gehe zu
    "go-next": _pfeil(1, 0),
    "go-previous": _pfeil(-1, 0),
    "go-up": _pfeil(0, -1),
    "go-down": _pfeil(0, 1),
    "go-first": [("s", None, "M4 5v14"), ("s", "a", "M20.5 12H8M13.5 6L7.5 12l6 6")],
    "go-last": [("s", None, "M20 5v14"), ("s", "a", "M3.5 12H16M10.5 6l6 6-6 6")],
    "go-top": [("s", None, "M5 4h14"), ("s", "a", "M12 20.5V8M6 13.5l6-6 6 6")],
    "go-bottom": [("s", None, "M5 20h14"), ("s", "a", "M12 3.5V16M6 10.5l6 6 6-6")],
    "go-jump": [("s", "a", "M4 5v5.5a3 3 0 0 0 3 3h12M14 8l5.5 5.5L14 19")],
    "go-home": [("f", "n", "M5 10.5V21h14V10.5L12 4.5z"), ("s", "a", "M2.5 12L12 3.5l9.5 8.5"), ("f", "b", "M10 21v-6h4v6z")],
    "pan-down": [("s", None, "M6 9.5l6 6 6-6")],
    "pan-up": [("s", None, "M6 14.5l6-6 6 6")],
    "pan-end": [("s", None, "M9.5 6l6 6-6 6")],
    "pan-start": [("s", None, "M14.5 6l-6 6 6 6")],
    # ---- Allgemein: Ansicht und System
    "zoom-in": _lupe("plus"),
    "zoom-out": _lupe("minus"),
    "zoom-original": _lupe("M8.5 8.3L10.3 7v6"),
    "zoom-fit-best": _lupe("M7 9V7h2M11 7h2v2M13 11v2h-2M9 13H7v-2"),
    "view-refresh": [("s", "a", "M20 12a8 8 0 1 1-2.5-5.8M20.5 2.8v4.7h-4.7")],
    "view-fullscreen": [("s", "a", "M9 3H3v6M15 3h6v6M21 15v6h-6M9 21H3v-6")],
    "view-restore": [("s", "a", "M3 9h6V3M21 9h-6V3M15 21v-6h6M3 15h6v6")],
    "view-sort-ascending": [("s", "a", "M6 4v16M2.5 16.5L6 20l3.5-3.5"), ("s", None, "M13 6h3.5M13 12h6M13 18h8.5")],
    "view-sort-descending": [("s", "a", "M6 20V4M2.5 7.5L6 4l3.5 3.5"), ("s", None, "M13 6h8.5M13 12h6M13 18h3.5")],
    "view-list": _LISTE,
    "view-grid": [("f", "a", _eck(3, 3, 7.5, 7.5, 1)), ("f", "b", _eck(13.5, 3, 7.5, 7.5, 1)), ("f", "b", _eck(3, 13.5, 7.5, 7.5, 1)), ("f", "a", _eck(13.5, 13.5, 7.5, 7.5, 1))],
    "system-run": _in(_ZAHNRAD, 1, 0, -1.2),
    "help-contents": [("f", "a", _kreis(12, 12, 9.2)), ("d", None, "M9 9.5a3 3 0 1 1 4.5 2.6c-1 .6-1.5 1-1.5 2M12 17.2h.01")],
    "open-menu": [("s", None, "M4 6h16M4 12h16M4 18h16")],
    "media-playback-start": [("f", "g", "M6 3.5l14 8.5-14 8.5z")],
    "media-playback-stop": [("f", "r", _eck(5, 5, 14, 14, 1.5))],
    "media-playback-pause": [("f", "a", _eck(5, 4, 5, 16, 1)), ("f", "a", _eck(14, 4, 5, 16, 1))],
    "accessories-calculator": [("f", "c", _eck(4, 2.5, 16, 19, 1.8)), ("f", "n", _eck(7, 5.5, 10, 4)), ("d", None, "M8 13.5h.01M12 13.5h.01M16 13.5h.01M8 17.5h.01M12 17.5h.01M16 17.5h.01")],
    # ---- Allgemein: Text
    "format-text-bold": [("s", None, "M7.5 4.5h5.5a3.7 3.7 0 0 1 0 7.4H7.5zM7.5 11.9H14a3.8 3.8 0 0 1 0 7.6H7.5zM8.7 5v14")],
    "format-text-italic": [("s", None, "M10 4.5h8M6 19.5h8M14 4.5l-4 15")],
    "format-text-underline": [("s", None, "M7 3.5v7a5 5 0 0 0 10 0v-7"), ("s", "a", "M5 20.5h14")],
    "format-text-strikethrough": [("s", None, "M17 7c-.5-2-2.3-3-5-3s-4.8 1.2-4.8 3.7c0 1.3.7 2.3 2 3M7 16.5c.4 2.3 2.4 3.5 5.2 3.5 3 0 4.9-1.5 4.9-3.8"), ("s", "a", "M3.5 12.5h17")],
    "format-text-superscript": [("s", None, "M3.5 8l9 11.5M12.5 8l-9 11.5"), ("s", "a", "M16 5.2a2.2 2.2 0 1 1 4 1.3L16 11h4.7")],
    "format-text-subscript": [("s", None, "M3.5 4.5L12.5 16M12.5 4.5L3.5 16"), ("s", "a", "M16 15.2a2.2 2.2 0 1 1 4 1.3L16 21h4.7")],
    "format-justify-fill": [("s", None, "M3.5 5h17M3.5 9.7h17M3.5 14.3h17M3.5 19h17")],
    "format-indent-more": [("s", None, "M3.5 5h17M11 9.7h9.5M11 14.3h9.5M3.5 19h17"), ("s", "a", "M3.5 9.2l3 2.8-3 2.8")],
    "format-indent-less": [("s", None, "M3.5 5h17M11 9.7h9.5M11 14.3h9.5M3.5 19h17"), ("s", "a", "M6.5 9.2l-3 2.8 3 2.8")],
    "format-justify-left": [("s", None, "M3.5 5h17M3.5 9.7h11M3.5 14.3h17M3.5 19h11")],
    "format-justify-center": [("s", None, "M3.5 5h17M6.5 9.7h11M3.5 14.3h17M6.5 19h11")],
    "format-justify-right": [("s", None, "M3.5 5h17M9.5 9.7h11M3.5 14.3h17M9.5 19h11")],
}

# Weitere Namen für dieselbe Zeichnung
GLEICH = {
    "add-parent-existing-family": "gramps-parents-open",
    "gtk-remove": "list-remove", "gtk-add": "list-add", "gtk-find": "edit-find", "gtk-apply": "gtk-ok",
    "gtk-dialog-error": "dialog-error", "gtk-dialog-info": "dialog-information", "gtk-dialog-warning": "dialog-warning",
    "dialog-ok": "gtk-ok", "dialog-ok-apply": "gtk-ok", "emblem-ok": "gtk-ok", "dialog-cancel": "process-stop",
    "system-search": "edit-find", "preferences-desktop": "gramps-preferences", "preferences-system": "gramps-preferences",
    "preferences-other": "gramps-config", "emblem-system": "gramps-preferences",
    "stock_index_24": "gtk-index", "stock_notes": "gramps-notes", "stock_new-html": "gramps-url",
    "avatar-default": "gramps-person", "text-x-preview": "text-x-generic", "folder-open": "document-open",
    "document-import": "gramps-import", "document-export": "gramps-export", "document-open-recent": "gramps-undo-history",
    "help-browser": "help-contents", "help-faq": "help-contents", "help-about": "dialog-information",
    "changes-prevent": "gramps-lock", "changes-allow": "gramps-unlock", "starred": "gramps-tag-new",
    "user-bookmarks": "gramps-bookmark", "bookmark-new": "gramps-bookmark-new", "x-office-calendar": "gramps-date",
    "gnome-mime-image": "image-x-generic", "gnome-mime-text": "text-x-generic", "gnome-mime-text-html": "text-html",
    "gnome-mime-audio": "audio-x-generic", "gnome-mime-video": "video-x-generic",
    "gnome-mime-application": "x-office-document", "gnome-mime-application-pdf": "application-pdf",
}
# Diese Namen gab es nur als gemaltes Zeichen; ein einfarbiges Zweitbild würde
# Häkchen und Pfeile in Knöpfen und Listen verändern.
NUR_EINFARBIG = ("pan-down", "pan-up", "pan-end", "pan-start", "object-select", "open-menu")


def namen():
    """Alle Symbolnamen, die ein Satz liefert (ohne die einfarbigen Zweitbilder)."""
    return sorted(set(ZEICHNUNG) | set(GLEICH))


# ------------------------------------------------------------------------
# Symbolsätze
# ------------------------------------------------------------------------
# strich   Strichstärke            spitz   eckige Ecken und Enden
# flaeche  hauch | voll | flach | leer | schraffur | verlauf
# linie    text (Schriftfarbe) | ton (Farbe der Fläche) | verlauf | Farbe (hell, dunkel)
# versatz  Farbe sitzt neben dem Umriss, wie von Hand ausgemalt
# schein   Leuchten (hell, dunkel)     tupfen  weicher Farbklecks dahinter
# schatten weicher Schatten
# hell / dunkel: Farben b und c (a ist die Akzentfarbe) oder a, b, c
_GRUND = dict(strich=1.6, spitz=False, flaeche="hauch", linie="text", versatz=0, schein=(False, False), tupfen=False,
              schatten=False, hell=(), dunkel=())
SAETZE = {
    "Modern": dict(hell=("#3584E4", "#E8912D", "#7A8794"), dunkel=("#78AEF0", "#F2B05E", "#A9B4BF")),
    "Modern-Pergament": dict(strich=1.4, versatz=.9, hell=("#4F6F52", "#A67C2E"), dunkel=("#8FB08F", "#D9B15F")),
    "Modern-Archiv": dict(strich=1.4, flaeche="voll", hell=("#7B5E3B", "#5F7470"), dunkel=("#B08B5E", "#8FA8A2")),
    "Modern-Nordisch": dict(strich=1.8, flaeche="leer", linie="ton", hell=("#0E8FB3", "#5B6B7F"), dunkel=("#6CC7E0", "#B4C0CE")),
    "Modern-Nacht": dict(linie="ton", hell=("#3B5BA5", "#7A5AA8"), dunkel=("#8FB2F5", "#C3A6EE")),
    "Modern-Wald": dict(flaeche="flach", hell=("#8A5A33", "#A98A2B"), dunkel=("#C99B6B", "#D8C067")),
    "Modern-Schiefer": dict(flaeche="flach", spitz=True, hell=("#4A535E", "#7E8894"), dunkel=("#B6BEC8", "#8D97A3")),
    "Modern-Kirchenbuch": dict(strich=1.3, flaeche="schraffur", hell=("#7A5C2E", "#35506B"), dunkel=("#D9B877", "#9DB7D2")),
    "Modern-Kontrast": dict(strich=2.3, flaeche="voll", hell=("#FFFFFF", "#4DA3FF"), dunkel=("#FFFFFF", "#4DA3FF")),
    "Modern-Lavendel": dict(flaeche="leer", tupfen=True, hell=("#D0679D", "#4F83C4"), dunkel=("#F09CC6", "#93BBF0")),
    "Modern-Kompakt": dict(strich=1.5, spitz=True, flaeche="leer", hell=("#3B6FB6", "#777777"), dunkel=("#7FACE8", "#AAAAAA")),
    "Modern-Terminal": dict(strich=1.7, spitz=True, flaeche="leer", linie="ton", schein=(False, True),
                            hell=("#2E7D32", "#1F5A23", "#4C8F3A"), dunkel=("#33FF66", "#8CFFAA", "#2BD957")),
    "Modern-Abendrot": dict(flaeche="verlauf", hell=("#C2347A", "#7B3FA0"), dunkel=("#FF5E9A", "#B682E8")),
    "Modern-Synthwave": dict(strich=1.7, flaeche="leer", linie="ton", schein=(True, True), hell=("#0793AC", "#7A3FF2"), dunkel=("#22E6FF", "#B48CFF")),
    "Modern-Bauhaus": dict(strich=2, spitz=True, flaeche="voll", hell=("#D62828", "#F7C531", "#1D5FBF"), dunkel=("#E5484D", "#F7C531", "#4C8DF0")),
    "Modern-Relief": dict(flaeche="relief", schatten=True, hell=("#F0935B", "#46A6A0"), dunkel=("#F5B07F", "#74CFC8")),
    "Modern-Blaupause": dict(strich=1.2, spitz=True, flaeche="schraffur", hell=("#2C5D94", "#D9480F", "#2C5D94"), dunkel=("#CFE3FF", "#FFC078", "#CFE3FF")),
    "Modern-Polarlicht": dict(strich=1.8, flaeche="leer", linie="verlauf", hell=("#6B4FB8", "#2D9A62"), dunkel=("#B794F6", "#5AC8E8")),
    "Modern-Kupferstich": dict(strich=1.1, flaeche="schraffur", versatz=.5, hell=("#6B4226", "#8A7A3A"), dunkel=("#E8C39E", "#CDBB74")),
    "Modern-Sakura": dict(strich=1.3, flaeche="leer", tupfen=True, hell=("#7FA36B", "#B58BA0"), dunkel=("#A9CC95", "#E0B8C9")),
    "Modern-Ozean": dict(flaeche="verlauf", hell=("#2563A8", "#17A08A"), dunkel=("#5FA8F0", "#8CF0DC")),
    "Modern-Raumschiff": dict(flaeche="flach", hell=("#E8860C", "#8A6FC9", "#3F73BE"), dunkel=("#FF9F1C", "#C7A8F0", "#8DB4F2")),
    "Modern-Sternensaga": dict(strich=1.6, spitz=True, hell=("#B5542C", "#C9982B", "#5F7A85"), dunkel=("#FFE81F", "#FF5A4A", "#7FC4F5")),
    "Modern-Sagenwelt": dict(strich=1.5, flaeche="voll", linie=("#6B4E14", "#E3C778"), hell=("#4F8A57", "#A3402F", "#C79A2E"),
                             dunkel=("#3E7A52", "#8F3B32", "#5B7FA6")),
}
STANDARD = "Modern"


def stil_von(satz):
    stil = dict(_GRUND)
    stil.update(SAETZE.get(satz, SAETZE[STANDARD]))
    return stil


# ------------------------------------------------------------------------
# Farben
# ------------------------------------------------------------------------
def _rgb(farbe):
    farbe = farbe.lstrip("#")
    return tuple(int(farbe[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _hex(rgb):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(c * 255))) for c in rgb)


def _misch(a, b, t):
    return _hex(tuple(x + (y - x) * t for x, y in zip(_rgb(a), _rgb(b))))


def _leucht(farbe):
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in _rgb(farbe))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def kontrast(a, b):
    x, y = sorted((_leucht(a), _leucht(b)))
    return (y + 0.05) / (x + 0.05)


def lesbar(farbe, grund, mindestens):
    """Farbton behalten, aber so weit abdunkeln oder aufhellen, dass sie sich vom Hintergrund abhebt."""
    h, l, s = colorsys.rgb_to_hls(*_rgb(farbe))
    schritt = 0.02 if _leucht(grund) < 0.2 else -0.02
    while kontrast(farbe, grund) < mindestens and 0.0 < l < 1.0:
        l = max(0.0, min(1.0, l + schritt))
        farbe = _hex(colorsys.hls_to_rgb(h, l, s))
    return farbe


def _dreh(farbe, grad, saettigung=1.0):
    h, l, s = colorsys.rgb_to_hls(*_rgb(farbe))
    return _hex(colorsys.hls_to_rgb((h + grad / 360.0) % 1.0, min(max(l, .4), .7), s * saettigung))


def farben_fuer(satz, pal, akzent=None, eigen=False):
    """Farben eines Satzes auf dem Hintergrund des eingestellten Themas.
    pal: Farben des Themas (bg, fg, accent), wie theme_colours() sie liefert.
    akzent: Akzentfarbe, falls sie nicht vom eingestellten Thema kommen soll.
    eigen: selbst erstelltes Thema – alle Farben aus seinem Akzent ableiten."""
    stil = stil_von(satz)
    dunkel = _leucht(pal["bg"]) < 0.2
    grund, text = pal["bg"], lesbar(pal["fg"], pal["bg"], 7)
    akzent = akzent or pal["accent"]
    toene = stil["dunkel" if dunkel else "hell"]
    if eigen:
        toene = (akzent, _dreh(akzent, 40), _dreh(akzent, 190, .45))
    elif len(toene) == 2:
        toene = (akzent,) + tuple(toene)
    toene = dict(zip("abc", toene))
    toene.update(r="#F0706A" if dunkel else "#CF3A36", g="#6CC98A" if dunkel else "#2F8F55", y="#F2C14E" if dunkel else "#E0A21A")
    mitumriss = stil["flaeche"] in ("voll", "hauch", "schraffur") and stil["linie"] != "ton"
    for name, farbe in toene.items():
        # Gelb bliebe sonst nicht gelb, sondern würde braun
        toene[name] = farbe if mitumriss else lesbar(farbe, grund, 1.9 if name == "y" else 3)
    toene["n"] = _misch(grund, "#FFFFFF", 0.12) if dunkel else "#FFFFFF"
    if stil["flaeche"] in ("flach", "verlauf", "relief"):
        toene["n"] = _misch(text, grund, 0.35 if dunkel else 0.5)
    linie = stil["linie"]
    if isinstance(linie, tuple):
        text = lesbar(linie[1 if dunkel else 0], grund, 4)
    return dict(toene, grund=grund, linie=text, dunkel=dunkel)


# ------------------------------------------------------------------------
# Zeichnen
# ------------------------------------------------------------------------
def _teil(teil):
    art, ton, pfad = teil[:3]
    return art, ton, pfad, (teil[3] if len(teil) > 3 else (1.0, 0.0, 0.0))


def _pfad(pfad, lage, fuell, strich, breite, wichtig="", deck=None):
    """Ein <path>; Strichstärken bleiben auch bei verkleinerten Teilen gleich."""
    skala, dx, dy = lage
    setzen = "" if lage == (1.0, 0.0, 0.0) else ' transform="matrix(%s 0 0 %s %s %s)"' % tuple(_z(v) for v in (skala, skala, dx, dy))
    css = "fill:%s%s" % (fuell, wichtig)
    if strich:
        css += ";stroke:%s%s;stroke-width:%s%s" % (strich, wichtig, _z(breite / skala), wichtig)
    if deck is not None:
        css += ";opacity:%s" % _z(deck)
    return '<path d="%s"%s style="%s"/>' % (pfad, setzen, css)


class _Bild:
    """Sammelt die Teile eines Symbols; Aussparungen werden zu Masken."""

    def __init__(self, wichtig=""):
        self.teile, self.vorrat, self.zahl, self.wichtig = [], [], 0, wichtig

    def dazu(self, text):
        self.teile.append(text)

    def aussparen(self, pfad, lage, rand):
        self.zahl += 1
        maske = "m%d" % self.zahl
        self.vorrat.append(
            '<mask id="%s" maskUnits="userSpaceOnUse" x="-4" y="-4" width="32" height="32">%s%s</mask>' % (
                maske, _pfad("M-4-4h32v32h-32z", (1.0, 0.0, 0.0), "#fff", None, 0, self.wichtig),
                _pfad(pfad, lage, "#000", "#000", rand, self.wichtig)))
        self.teile = ['<g mask="url(#%s)">%s</g>' % (maske, "".join(self.teile))]


_KOPF = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="24" height="24" viewBox="0 0 24 24">'


def _gruppe(stil):
    if stil["spitz"]:
        return '<g stroke-linecap="square" stroke-linejoin="miter">'
    return '<g stroke-linecap="round" stroke-linejoin="round">'


def zeichne(name, stil, farben):
    """Ein Symbol in den Farben des Satzes als SVG-Text."""
    teile = [_teil(t) for t in ZEICHNUNG[GLEICH.get(name, name)]]
    breite, art_f, linie = stil["strich"], stil["flaeche"], stil["linie"]
    dunkel = farben["dunkel"]
    schein = stil["schein"][1 if dunkel else 0]
    bild = _Bild()
    vorrat = []
    solide = art_f in ("flach", "verlauf", "relief")
    flaeche_jetzt = None                                   # Farbe der Fläche, auf der Verzierungen liegen
    ohne_ton = "a" if linie == "ton" else None

    def auf_flaeche(farbe, mindestens=2.6):
        """Verzierung auf einer gefüllten Fläche: notfalls Schwarz oder Weiß, damit man sie sieht."""
        if flaeche_jetzt is None or kontrast(farbe, flaeche_jetzt) >= mindestens:
            return farbe
        return max(("#1C1C1C", "#FFFFFF", farben["linie"]), key=lambda f: kontrast(f, flaeche_jetzt))

    def tonfarbe(ton):
        return farben[ton] if ton else farben["linie"]

    def verlauf(ton):
        """Farbverlauf eines Tons (einmal anlegen)."""
        kennung = "v" + ton
        if art_f == "relief":
            oben, unten = _misch(farben[ton], "#FFFFFF", 0.35), _misch(farben[ton], "#000000", 0.12)
        else:
            nach = {"a": "b", "b": "c", "c": "a"}.get(ton)
            oben, unten = farben[ton], farben[nach] if nach else _misch(farben[ton], farben["linie"], 0.25)
        text = ('<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="4" y1="2" x2="18" y2="22">'
                '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % (kennung, oben, unten))
        if text not in vorrat:
            vorrat.append(text)
        return "url(#%s)" % kennung

    def schraffur(ton):
        text = ('<pattern id="h%s" patternUnits="userSpaceOnUse" width="2.2" height="2.2" patternTransform="rotate(-45)">'
                '<path d="M0 1.1h2.2" stroke="%s" stroke-width=".8"/></pattern>' % (ton, farben[ton]))
        if text not in vorrat:
            vorrat.append(text)
        return "url(#h%s)" % ton

    def umriss(ton):
        if linie == "verlauf":
            return verlauf("a")
        if linie == "ton":
            return farben["linie"] if ton == "n" else farben[ton or "a"]
        return farben["linie"]

    def strich(pfad, lage, farbe, dicke):
        if schein:
            bild.dazu(_pfad(pfad, lage, "none", farbe, dicke + 3.2, deck=.16))
            bild.dazu(_pfad(pfad, lage, "none", farbe, dicke + 1.5, deck=.28))
        bild.dazu(_pfad(pfad, lage, "none", farbe, dicke))

    if stil["tupfen"]:
        erster = next((t[1] for t in teile if t[1] in ("a", "b", "c", "r", "g", "y")), "a")
        bild.dazu(_pfad(_kreis(13.5, 13.5, 8.5), (1.0, 0.0, 0.0), _misch(farben[erster], farben["grund"], .55 if dunkel else .62), None, 0))
    for art, ton, pfad, lage in teile:
        if art == "x":
            # Der Tupfen im Hintergrund bleibt stehen, nur die Zeichnung wird ausgespart
            hinten = bild.teile[:1] if stil["tupfen"] else []
            bild.teile = bild.teile[len(hinten):]
            bild.aussparen(pfad, lage, breite * .6)
            bild.teile = hinten + bild.teile
            continue
        if art in "fF":
            if art == "F" and (solide or art_f in ("leer", "schraffur")):
                hinten = bild.teile[:1] if stil["tupfen"] else []
                bild.teile = bild.teile[len(hinten):]
                bild.aussparen(pfad, lage, breite + (1.6 if solide else 0))
                bild.teile = hinten + bild.teile
            if solide:
                farbe = verlauf(ton) if art_f in ("verlauf", "relief") else farben[ton]
                if stil["schatten"]:
                    bild.dazu(_pfad(pfad, (lage[0], lage[1] + .7, lage[2] + .9), "#000", "#000", 1.2, deck=.16))
                bild.dazu(_pfad(pfad, lage, farbe, farbe, .9))
                flaeche_jetzt = farben[ton]
                continue
            v = stil["versatz"]
            versetzt = (lage[0], lage[1] + v, lage[2] + v)
            if art_f == "hauch":
                if ton != "n":
                    fuell = _misch(farben[ton], farben["grund"], .45 if not v else .3)
                    bild.dazu(_pfad(pfad, versetzt, fuell, None, 0))
                elif not v:
                    bild.dazu(_pfad(pfad, lage, farben["n"], None, 0))
            elif art_f == "voll":
                bild.dazu(_pfad(pfad, versetzt, farben[ton], None, 0))
                flaeche_jetzt = farben[ton]
            elif art_f == "schraffur" and ton != "n":
                bild.dazu(_pfad(pfad, versetzt, schraffur(ton), None, 0))
            strich(pfad, lage, umriss(ton), breite)
        elif art in "sd":
            if solide:
                if art == "d":
                    farbe = auf_flaeche(farben["grund"], 1.8)
                    dicke = 1.5
                else:
                    farbe = verlauf(ton) if ton and art_f != "flach" else tonfarbe(ton)
                    dicke = 2.4
                    if stil["schatten"]:
                        bild.dazu(_pfad(pfad, (lage[0], lage[1] + .5, lage[2] + .7), "none", "#000", dicke, deck=.16))
                bild.dazu(_pfad(pfad, lage, "none", farbe, dicke))
                continue
            if linie == "verlauf":
                farbe = verlauf("a")
            elif art == "d" and not ton:
                farbe = auf_flaeche(farben["linie"])
            else:
                farbe = tonfarbe(ton or (ohne_ton if art == "s" else None))
                if ton:
                    farbe = lesbar(farbe, farben["grund"], 3)
                if art == "d":
                    farbe = auf_flaeche(farbe)
            strich(pfad, lage, farbe, breite * (1.25 if art == "s" and ton else 1))
        else:                                              # p, q: ausgefüllte Punkte
            farbe = tonfarbe(ton)
            if solide and art == "q":
                farbe = auf_flaeche(farben["grund"], 1.8)
            elif art == "q" and ton == "n":
                farbe = farben["grund"] if art_f != "voll" else farben["n"]
                strich(pfad, lage, farben["linie"] if linie != "verlauf" else verlauf("a"), breite)
            elif not solide:
                farbe = lesbar(farbe, farben["grund"], 3)
                if art == "q":
                    farbe = auf_flaeche(farbe, 1.8)
            bild.dazu(_pfad(pfad, lage, farbe, None, 0))
    vorrat += bild.vorrat
    return "%s<defs>%s</defs>%s%s</g></svg>" % (_KOPF, "".join(vorrat), _gruppe(stil), "".join(bild.teile))


def zeichne_einfarbig(name, stil, farbe="#000000"):
    """Einfarbiges Zweitbild (…-symbolic): GTK färbt es in der Schriftfarbe des Bedienelements, z. B. weiß auf der
    Auswahl. GTK gibt dabei jeder Form Füllung und Strich vor; deshalb gelten die Angaben hier als wichtig, und es steckt die Zeichnung in einer Maske."""
    wichtig = " !important"
    breite = min(max(stil["strich"], 1.5), 2)
    bild = _Bild(wichtig)
    for art, ton, pfad, lage in (_teil(t) for t in ZEICHNUNG[GLEICH.get(name, name)]):
        if art == "x":
            bild.aussparen(pfad, lage, breite * .6)
        elif art in "fF":                                  # immer als Umriss: volle Flächen würden zu einem Block
            if art == "F":
                bild.aussparen(pfad, lage, breite)
            bild.dazu(_pfad(pfad, lage, "#555" if ton != "n" else "none", "#fff", breite, wichtig))
        elif art in "sd":
            bild.dazu(_pfad(pfad, lage, "none", "#fff", breite * (1.25 if ton else 1), wichtig))
        else:
            bild.dazu(_pfad(pfad, lage, "none" if ton == "n" else "#fff", "#fff" if ton == "n" else None, breite, wichtig))
    return ('%s<defs>%s<mask id="bild" maskUnits="userSpaceOnUse" x="0" y="0" width="24" height="24">%s%s</g></mask></defs>'
            '<rect width="24" height="24" fill="%s" mask="url(#bild)"/></svg>' % (_KOPF, "".join(bild.vorrat), _gruppe(stil), "".join(bild.teile), farbe))


# ------------------------------------------------------------------------
# Symbolordner anlegen
# ------------------------------------------------------------------------
def bild_als_svg(daten):
    """Eigenes Bild des Nutzers (PNG-Daten) als Symbol: eingepasst ins Raster, in seinen eigenen Farben."""
    return ('%s<image x="0" y="0" width="24" height="24" preserveAspectRatio="xMidYMid meet" '
            'xlink:href="data:image/png;base64,%s"/></svg>' % (_KOPF, base64.b64encode(daten).decode("ascii")))


def kennung(satz, farben, eigene=None):
    """Name des Symbolordners. Er ändert sich mit Farben und eigenen Bildern – so liest GTK geänderte Symbole
    sicher neu ein."""
    stoff = repr((STAND, satz, sorted(farben.items()), sorted(stil_von(satz).items(), key=str)) if satz else STAND)
    stoff += repr(sorted((name, hashlib.sha1(daten).hexdigest()) for name, daten in (eigene or {}).items()))
    kurz = "".join(z if z.isalnum() else "-" for z in satz or "Original")
    return "%s%s-%s-%s" % (VORSATZ, kurz, "dunkel" if farben.get("dunkel") else "hell", hashlib.sha1(stoff.encode("utf-8")).hexdigest()[:8])


def _index(name, satz, erbt):
    return ("[Icon Theme]\nName=%s\nComment=Woodys Toolbox, %s\nInherits=%s\nHidden=true\nDirectories=symbole\n\n"
            "[symbole]\nSize=24\nMinSize=8\nMaxSize=512\nType=Scalable\n" % (name, satz or "Original", ",".join(erbt)))


def anlegen(ordner, satz, farben, erbt=("Adwaita", "hicolor"), eigene=None):
    """Legt den Symbolsatz (farben: siehe farben_fuer) unter 'ordner' an, falls er noch fehlt, und gibt seinen Namen zurück.
    Was der Satz nicht kennt, erbt er von den bisherigen Symbolen: dort erscheint das Original.
    eigene: Bilder des Nutzers {Symbolname: PNG-Daten}; satz=None: nur diese, alles andere bleibt Original."""
    farben, eigene = farben or {}, eigene or {}
    name = kennung(satz, farben, eigene)
    ziel = os.path.join(ordner, name)
    index = os.path.join(ziel, "index.theme")
    text = _index(name, satz, erbt)
    try:
        with open(index, encoding="utf-8") as handle:
            if handle.read() == text:
                return name
    except (OSError, UnicodeDecodeError):
        pass
    stil = stil_von(satz)
    os.makedirs(os.path.join(ziel, "symbole"), exist_ok=True)
    for symbol in namen() if satz else ():
        if symbol not in NUR_EINFARBIG:
            _schreibe(os.path.join(ziel, "symbole", symbol + ".svg"), zeichne(symbol, stil, farben))
        _schreibe(os.path.join(ziel, "symbole", symbol + "-symbolic.svg"), zeichne_einfarbig(symbol, stil))
    for symbol, daten in eigene.items():       # zuletzt: eigene Bilder ersetzen die Zeichnung, auch auf der Auswahl
        for endung in (".svg", "-symbolic.svg"):
            _schreibe(os.path.join(ziel, "symbole", symbol + endung), bild_als_svg(daten))
    _schreibe(index, text)                    # zuletzt: nur ein vollständiger Satz gilt als fertig
    return name


def _schreibe(pfad, text):
    with open(pfad, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def aufraeumen(ordner, behalten, hoechstens=16):
    """Alte Symbolordner entfernen (entstehen, wenn man Farben eines eigenen Themas ändert)."""
    try:
        alle = [os.path.join(ordner, n) for n in os.listdir(ordner) if n.startswith(VORSATZ) and n != behalten]
        alle.sort(key=os.path.getmtime, reverse=True)
    except OSError:
        return
    for pfad in alle[hoechstens:]:
        shutil.rmtree(pfad, ignore_errors=True)
