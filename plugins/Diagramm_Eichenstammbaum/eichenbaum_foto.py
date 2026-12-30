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
# Stammbaum – echte Fotos als Hintergrund (cairo)
#

"""Stammbaum: Bilder hinter den Bäumen und ihr Bildnachweis.

Alle Bilder sind mit Stable Diffusion XL gemalt, siehe URHEBER und LIESMICH.txt."""

import hashlib
import json
import os
import shutil

import cairo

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

_ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "texturen")
_BILDER = {}

# Fotos des Plugins: Urheber und Fundort
KI = _("Stable Diffusion XL (AI)")
URHEBER = {
    "foto_herbstwald.jpg": KI,
    "foto_see.jpg": KI,
    "foto_burg.jpg": KI,
    "foto_bambus.jpg": KI,
    "foto_alpen.jpg": KI,
    "foto_dorf.jpg": KI,
    "foto_buchenwald.jpg": KI,
    "foto_winter.jpg": KI,
    "foto_kueste.jpg": KI,
    "foto_rhein.jpg": KI,
    "foto_sterne.jpg": KI,
    "foto_herbst.jpg": KI,
}
# Foto → wie es das Bild füllt: (Himmel am Fotorand, Himmel ganz oben), Übergang
LANDSCHAFTEN = {
    "foto_herbstwald.jpg": (None, 0.25),
    "foto_see.jpg": (None, 0.25),
    "foto_burg.jpg": (None, 0.25),
    "foto_bambus.jpg": (None, 0.25),
    "foto_alpen.jpg": (None, 0.25),
    "foto_dorf.jpg": (None, 0.25),
    "foto_buchenwald.jpg": (None, 0.25),
    "foto_winter.jpg": (None, 0.25),
    "foto_kueste.jpg": (None, 0.25),
    "foto_rhein.jpg": (None, 0.25),
    "foto_sterne.jpg": (None, 0.25),
    "foto_herbst.jpg": (None, 0.25),
}


# Hintergrundbilder zum Bearbeiten: Kennung → (Dateiname im Bilderordner,
# Original im Plugin). Kennung ist die Baumart oder der Name des Fotos.
VORLAGEN = {
    "eiche": ("Pergament.jpg", "hintergruende/eiche.jpg"),
    "kirsche": ("Kirsche - Fuji im Frühling mit Hügeln.jpg", "hintergruende/kirsche.jpg"),
    "bambus": ("Bambus - Wald mit Lichtung und Hügeln.jpg", "hintergruende/bambus.jpg"),
    "kiefer": ("Kiefer - Weites Land.jpg", "hintergruende/kiefer.jpg"),
    "tusche": ("Tusche - Fuji am See mit Hügeln.jpg", "hintergruende/tusche.jpg"),
    "kupferstich": ("Kupferstich - Weites Tal mit Hügeln.jpg", "hintergruende/kupferstich.jpg"),
    "aquarell": ("Aquarell - Burg am Fluss mit Hügeln.jpg", "hintergruende/aquarell.jpg"),
    "scherenschnitt": ("Scherenschnitt - Altes Gemälde mit Hügeln.jpg", "hintergruende/scherenschnitt.jpg"),
    "sepia": ("Alte Fotografie - Alte Stadt mit Hügeln.jpg", "hintergruende/sepia.jpg"),
    "foto_herbstwald.jpg": ("Herbstwald mit Hügeln.jpg", "texturen/foto_herbstwald.jpg"),
    "foto_see.jpg": ("See im Morgennebel mit Hügeln.jpg", "texturen/foto_see.jpg"),
    "foto_burg.jpg": ("Tal mit Burgruine und Hügeln.jpg", "texturen/foto_burg.jpg"),
    "foto_bambus.jpg": ("Bambuswald mit Lichtung und Hügeln.jpg", "texturen/foto_bambus.jpg"),
    "foto_alpen.jpg": ("Alpensee mit Hügeln.jpg", "texturen/foto_alpen.jpg"),
    "foto_dorf.jpg": ("Altes Dorf mit Hügeln.jpg", "texturen/foto_dorf.jpg"),
    "foto_buchenwald.jpg": ("Buchenwald im Frühling mit Hügeln.jpg", "texturen/foto_buchenwald.jpg"),
    "foto_winter.jpg": ("Winterlandschaft mit Hügeln.jpg", "texturen/foto_winter.jpg"),
    "foto_kueste.jpg": ("Ostseeküste mit Hügeln.jpg", "texturen/foto_kueste.jpg"),
    "foto_rhein.jpg": ("Burg am Rhein mit Hügeln.jpg", "texturen/foto_rhein.jpg"),
    "foto_sterne.jpg": ("Sternennacht mit Hügeln.jpg", "texturen/foto_sterne.jpg"),
    "foto_herbst.jpg": ("Herbsttal mit Hügeln.jpg", "texturen/foto_herbst.jpg"),
}
# Bilder bis 0.3.2, bis 0.2.8 und bis 0.2.5 (Dateiname, Prüfsumme des Originals): Sie bleiben im Ordner
# liegen; gelten nur, wenn der Nutzer sie geändert hat.
FRUEHER = {
    "eiche": (("Eiche, naturgetreu - Pergament.jpg", "53434fc18161692e67fba43c482069a311d06cf9"),),
    "kirsche": (("Kirsche - Fuji im Frühling.jpg", "7c1bd5a447aa40235761cdbf17f4f7e5f6b31a84"),
               ("Japanische Kirsche - Fuji.jpg", "a8f23b91176e7945a611d02dfa49041a92f972af"),),
    "bambus": (("Bambus - Wald mit Lichtung.jpg", "1786ad9523dbf02c2124f86e3b2aa50a834105cb"),
               ("Bambus - Hain im Nebel.jpg", "5eedd43962718a98be705ddd06a22f0eebb6dcf1"),
               ("Bambus - Hain.jpg", "68cae682116d594c3c7ddbcfeb012850bf63b8ac")),
    "tusche": (("Tusche - Fuji am See.jpg", "4cc9aa4b24f418124a204524dd20e1cff94263b7"),
               ("Tusche - Berge im Nebel.jpg", "7c0d9a1f5797cc9afdd868e4bd83eea2d1ab81a0"),
               ("Japanische Tusche - Papier.jpg", "f75332bdb88e176c46cc9872353b58302d9186db")),
    "kupferstich": (("Kupferstich - Weites Tal.jpg", "c160f6739a324d6af637c247e4d6c2e55f5743bd"),
               ("Kupferstich - Flusstal.jpg", "72a15c7eaa611de79ff1f5c4c77b71ae98389851"),
               ("Kupferstich - Papier.jpg", "a6dd2d98afdd76962fb3443a9057db62b2cc586e")),
    "aquarell": (("Aquarell - Burg am Fluss.jpg", "811692be4ddb4b083e88e6bbe6a6639431aa0dc7"),
               ("Aquarell - Wiesenlandschaft.jpg", "a850ec0dd6a050e664dd398ad8a2a40d5165dfe6"),
               ("Aquarell - Papier.jpg", "feb346c212faaf7663eb18b5695c7b4abf066f2b")),
    "scherenschnitt": (("Scherenschnitt - Altes Gemälde.jpg", "4222d817e7fe8732398ca3f769fc37f4865bd08f"),
               ("Scherenschnitt - Hügel.jpg", "2c3a179ee69944397c466f14001045426b791cd6"),
               ("Scherenschnitt - Papier.jpg", "0cc043dc6abb7dfe51476fb6b8b2b32d0f5a3110")),
    "sepia": (("Alte Fotografie - Alte Stadt.jpg", "dd4ca216bdcd54dec68944b0a6e25d1b3f53e126"),
               ("Alte Fotografie - Tal.jpg", "95d93067f0a1ed9b61d45cc1fa439dd77f004178"),
               ("Alte Fotografie - Papier.jpg", "9873b24ab9622ddec795e2456d02cc0eb3f6692b")),
    "foto_herbstwald.jpg": (("Herbstwald.jpg", "04be9ade0547c8af9f5845b4e8a549e1fb15f279"),
               ("Eiche im Herbstwald - Wald.jpg", "305fb226f1f9dd3bca3f37097cfefe4026604193"),),
    "foto_see.jpg": (("See im Morgennebel.jpg", "6197ff72bc528b731926a76fd74c7e559bdc07ac"),
               ("Moos-Eiche - See im Morgennebel.jpg", "c3cf8a7e475aeaa939a791c558e0f893bd97f253"),),
    "foto_burg.jpg": (("Tal mit Burgruine.jpg", "8791db4c06388b93fee23d21fc3176010acac1f7"),
               ("Kiefer - Tal mit Burgruine.jpg", "a345acfd5d25ec038545ecdcf820b6efd3ed5813"),),
    "foto_bambus.jpg": (("Bambuswald mit Lichtung.jpg", "0824b9b2057e4ba2d58d5f3091d428aa86a36c81"),),
    "foto_alpen.jpg": (("Alpensee.jpg", "1f4367b1a2cbab28def25e4cc15fde709b781e4a"),),
    "foto_dorf.jpg": (("Altes Dorf.jpg", "811867ec815c34b62e0d6e984716464ab97f7896"),),
    "foto_buchenwald.jpg": (("Buchenwald im Frühling.jpg", "12346d8a586f524b8a593c30137f779db8709637"),),
    "foto_winter.jpg": (("Winterlandschaft.jpg", "05c9a302d5694e764dfb4fd70aab5c7b23909a86"),),
    "foto_kueste.jpg": (("Ostseeküste.jpg", "7bc7720560adf154d5f98c2216efda3b99d40ae6"),),
    "foto_rhein.jpg": (("Burg am Rhein.jpg", "c6dfa27a6e774b2874b771e2ec9907fdff112825"),),
    "foto_sterne.jpg": (("Sternennacht.jpg", "253530910fc7f0c462effd9e26f122e845a6ab6f"),),
    "foto_herbst.jpg": (("Herbsttal.jpg", "52e27b96ea54f525be6279028623a7a8af92f4d3"),),
}
_HIER = os.path.dirname(os.path.abspath(__file__))
_MERKZETTEL = ".originale.json"       # Prüfsummen der unveränderten Bilder
_PRUEFSUMMEN = {}
_ORDNER_BILDER = None
ORDNERNAME = "Stammbaum Hintergrundbilder"
ORDNERNAME_ALT = "Eichen-Stammbaum Hintergrundbilder"      # bis 0.2.3

ANLEITUNG = _("""Background pictures of the family tree

Each picture belongs to the tree style given in its (German) file name.

- Edit: open the picture in a painting program, change it and save it
  under the same name.
- Replace: put your own picture here under the same name.
  The file extension may be .jpg or .png.
- Back to the original: delete the picture. The next time you click
  "Open picture folder" the original is here again.

The family tree shows the changed picture as soon as you move the mouse
over the tree in Gramps again. For this, "parchment", "matching the tree
style" or the photo in question must be selected in the background window.

"Black and white" and "Lines and text only" have a plain white background,
so there is no picture for them.
""")


def bilderordner():
    """Ordner mit den Hintergrundbildern des Nutzers, für alle
    Gramps-Versionen derselbe (unter „Bilder“)."""
    global _ORDNER_BILDER
    if _ORDNER_BILDER is None:
        bilder = None
        try:
            from gi.repository import GLib
            bilder = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES)
        except Exception:
            bilder = None
        bilder = bilder or os.path.expanduser("~")
        _ORDNER_BILDER = _umbenannt(os.path.join(bilder, ORDNERNAME_ALT), os.path.join(bilder, ORDNERNAME))
    return _ORDNER_BILDER


def _umbenannt(alt, neu):
    """Ordner aus einer früheren Fassung umbenennen. Gibt es den neuen schon oder
    geht es nicht (Datei offen), bleibt der alte unangetastet."""
    if os.path.isdir(alt) and not os.path.exists(neu):
        try:
            os.rename(alt, neu)
        except OSError:
            return alt
    return neu


def neuer_ort(pfad):
    """Gespeicherter Pfad eines Bildes, das mit dem Bilderordner umgezogen ist"""
    if not isinstance(pfad, str) or ORDNERNAME_ALT not in pfad or os.path.exists(pfad):
        return pfad
    ziel = os.path.join(bilderordner(), os.path.basename(pfad))
    return ziel if os.path.exists(ziel) else pfad


def original(kennung):
    """Das mitgelieferte Bild; None, wenn es keines gibt."""
    if kennung not in VORLAGEN:
        return None
    pfad = os.path.join(_HIER, *VORLAGEN[kennung][1].split("/"))
    return pfad if os.path.exists(pfad) else None


def _pruefsumme(pfad):
    """Prüfsumme der Datei, None wenn sie fehlt; nur bei Änderungen neu."""
    try:
        st = os.stat(pfad)
        marke = (st.st_mtime_ns, st.st_size)
        alt = _PRUEFSUMMEN.get(pfad)
        if alt and alt[0] == marke:
            return alt[1]
        with open(pfad, "rb") as f:
            summe = hashlib.sha1(f.read()).hexdigest()
    except (OSError, TypeError):
        return None
    _PRUEFSUMMEN[pfad] = (marke, summe)
    return summe


def _merkzettel():
    try:
        with open(os.path.join(bilderordner(), _MERKZETTEL), encoding="utf-8") as f:
            zettel = json.load(f)
        return zettel if isinstance(zettel, dict) else {}
    except (OSError, ValueError):
        return {}


def _im_ordner(kennung, name=None):
    """Vorhandene Dateien zu diesem Bild, .png vor .jpg."""
    stamm = os.path.join(bilderordner(), os.path.splitext(name or VORLAGEN[kennung][0])[0])
    return [stamm + e for e in (".png", ".jpg", ".jpeg") if os.path.isfile(stamm + e)]


def ersatz(kennung):
    """Pfad des vom Nutzer geänderten Bildes; None = das Original gilt."""
    if kennung not in VORLAGEN:
        return None
    for pfad in _im_ordner(kennung):
        summe = _pruefsumme(pfad)
        if summe and summe != _pruefsumme(original(kennung)) and summe != _merkzettel().get(kennung):
            return pfad
    # vom Nutzer geänderte Fassung eines früheren Bildes
    for name, alt in FRUEHER.get(kennung, ()):
        for pfad in _im_ordner(kennung, name):
            summe = _pruefsumme(pfad)
            if summe and summe != alt and summe not in (_merkzettel().get("frueher:" + kennung), _merkzettel().get(kennung)):
                return pfad
    return None


def stand():
    """Ändert sich, sobald im Bilderordner ein Bild geändert wurde."""
    return tuple((k, p, _pruefsumme(p)) for k in VORLAGEN for p in [ersatz(k)] if p)


def bilder_anlegen():
    """Legt den Bilderordner an und ergänzt fehlende Bilder. Vorhandene
    Dateien werden nie überschrieben. Liefert den Ordner."""
    ordner = bilderordner()
    os.makedirs(ordner, exist_ok=True)
    zettel = _merkzettel()
    for kennung, (name, _quelle) in VORLAGEN.items():
        quelle = original(kennung)
        if quelle and not _im_ordner(kennung):
            shutil.copyfile(quelle, os.path.join(ordner, name))
            if kennung in FRUEHER and kennung in zettel:    # gehört zum früheren Bild
                zettel.setdefault("frueher:" + kennung, zettel[kennung])
            zettel[kennung] = _pruefsumme(quelle)
    with open(os.path.join(ordner, _MERKZETTEL), "w", encoding="utf-8") as f:
        json.dump(zettel, f, indent=1)
    lies = os.path.join(ordner, _("Please read.txt"))
    if not os.path.exists(lies):
        with open(lies, "w", encoding="utf-8-sig", newline="\r\n") as f:
            f.write(ANLEITUNG)
    return ordner


def nachweis(art, hintergrund):
    """Urheber des Fotos, das bei diesem Hintergrund im Bild zu sehen ist."""
    # ein vom Nutzer ausgetauschtes Foto ist nicht mehr das des Urhebers
    return [URHEBER[hintergrund]] if hintergrund in LANDSCHAFTEN and not ersatz(hintergrund) else []


_EIGENE = {}


def _lies(pfad):
    """Bilddatei als cairo-Fläche; None, wenn sie nicht lesbar ist."""
    flaeche = None
    try:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        gi.require_version("Gdk", "3.0")
        from gi.repository import Gdk, GdkPixbuf
        _f, b, h = GdkPixbuf.Pixbuf.get_file_info(pfad)
        if max(b, h) > 3000:                 # riesige Kamerabilder verkleinern
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(pfad, 3000, 3000, True)
        else:
            pb = GdkPixbuf.Pixbuf.new_from_file(pfad)
        pb = pb.apply_embedded_orientation() or pb
        flaeche = cairo.ImageSurface(cairo.FORMAT_RGB24, pb.get_width(), pb.get_height())
        c = cairo.Context(flaeche)
        c.set_source_rgb(1, 1, 1)
        c.paint()
        Gdk.cairo_set_source_pixbuf(c, pb, 0, 0)
        c.paint()
        flaeche.flush()
        if not pb.get_has_alpha():           # hält PDF- und SVG-Dateien klein
            ok, daten = pb.save_to_bufferv("jpeg", ["quality"], ["88"])
            if ok:
                flaeche.set_mime_data("image/jpeg", bytes(daten))
    except Exception:
        flaeche = None
    return flaeche


def lade_eigenes(pfad):
    """Eigenes Hintergrundbild des Nutzers als cairo-Fläche; None, wenn es
    fehlt oder nicht lesbar ist. Nur das zuletzt benutzte Bild bleibt im
    Speicher."""
    try:
        key = (pfad, os.path.getmtime(pfad))
    except (OSError, TypeError, ValueError):
        return None
    if key in _EIGENE:
        return _EIGENE[key]
    flaeche = _lies(pfad)
    _EIGENE.clear()
    _EIGENE[key] = flaeche
    return flaeche


def vorlage(stil):
    """Das Bild dieser Baumart (vom Nutzer geändert oder mitgeliefert), wenn
    ihr üblicher Hintergrund eingestellt ist; sonst None."""
    art = getattr(stil, "art", "eiche") or "eiche"
    if art == "eiche_gemalt":                 # dasselbe Pergament wie die Eiche
        art = "eiche"
    if getattr(stil, "hintergrund", "") != "pergament" or art not in VORLAGEN:
        return None
    pfad = ersatz(art) or original(art)
    return pfad if pfad and lade_eigenes(pfad) is not None else None


def gewechselt(stil):
    """Hat der Nutzer ein anderes Hintergrundbild gewählt (und ist es lesbar)?"""
    h = getattr(stil, "hintergrund", "")
    if h in LANDSCHAFTEN:
        return laden(h) is not None
    if h == "pergament":
        return vorlage(stil) is not None
    return h == "bild" and lade_eigenes(getattr(stil, "hintergrund_bild", "")) is not None


# In allen Landschaften liegt vorn eine gemalte Kuppe, in der Mitte des Bildes.
# Dort steht der Baum: so weit (in Bildbreiten) über dem unteren Bildrand.
FUSS = 275.0 / 1216.0
OHNE_KUPPE = ("eiche", "kiefer")


def _kuppenbild(stil):
    """Kennung des Bildes, wenn der Baum auf dessen gemalter Kuppe steht."""
    art = getattr(stil, "art", "eiche") or "eiche"
    if art in ("kiefer", "linien"):          # die Kiefer steht auf ihrem Fels
        return None
    if stil.hintergrund in LANDSCHAFTEN:
        kennung = stil.hintergrund
    elif stil.hintergrund == "pergament" and art in VORLAGEN and art not in OHNE_KUPPE:
        kennung = art
    else:
        return None
    eigenes = ersatz(kennung)
    if eigenes:                              # vom Nutzer geändert: nur, wenn es noch dieselbe Form hat
        a, b = lade_eigenes(eigenes), _lies(original(kennung))
        if a is None or b is None or abs(a.get_width() * b.get_height() / float(a.get_height() * b.get_width()) - 1) > 0.005:
            return None
    return kennung


def auf_kuppe(stil):
    """Steht der Baum auf dem gemalten Boden des Hintergrundbildes?"""
    return (getattr(stil, "art", "eiche") or "eiche") != "eiche_gemalt" and gewechselt(stil) and _kuppenbild(stil) is not None


def _kuppenlage(plan, stil, bild):
    """(Maßstab, links, oben): Das Bild liegt so, dass die Kuppe unter dem
    üblichen Platz des Stammes ist, und bedeckt das ganze Blatt. Rückt der
    Nutzer den Baum, bleibt das Bild stehen: Baum und Landschaft sind
    getrennt. None = übliche Lage."""
    if float(getattr(stil, "hintergrund_groesse", 1.0) or 1.0) != 1.0 or getattr(stil, "hintergrund_hoch", None) is not None \
            or float(getattr(stil, "hintergrund_lage", 0.5)) != 0.5 or _kuppenbild(stil) is None:
        return None                          # der Nutzer hat das Bild selbst hingeschoben
    x0, y0, x1, y1 = plan.bbox
    bw, bh = float(bild.get_width()), float(bild.get_height())
    qx, qy = getattr(plan, "blatt_q", (0.0, 0.0))        # so weit hat der Nutzer den Baum gerückt
    x, y, fuss = plan.stamm_mitte(plan.y_boden) - qx, plan.y_boden - qy, bh - FUSS * bw
    grund = max((x1 - x0) / bw, (y1 - y0) / bh)
    f = max(grund, 2 * (x - x0) / bw, 2 * (x1 - x) / bw, (y - y0) / fuss, (y1 - y) / (bh - fuss))
    f = min(f, grund * 2.2) * 1.001
    links = min(x0, max(x1 - bw * f, x - bw * f / 2))
    return f, links, min(y0, max(y1 - bh * f, y - fuss * f))


def schatten(ctx, plan):
    """Schatten des Stammes auf dem gemalten Boden."""
    x0, _y0, x1, _y1 = plan.bbox
    w = max(plan.w_unten, (x1 - x0) * 0.08)
    ctx.save()
    ctx.translate(plan.stamm_mitte(plan.y_boden) + w * 0.12, plan.y_boden + 10)
    ctx.scale(w * 1.25, min(46.0, w * 0.17))
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    for t, a in ((0, 0.42), (0.55, 0.24), (1, 0)):
        g.add_color_stop_rgba(t, 0.06, 0.05, 0.03, a)
    ctx.set_source(g)
    ctx.rectangle(-1, -1, 2, 2)
    ctx.fill()
    ctx.restore()


_WOLKIG = {}                      # letztes Bild -> stark verschwommene Fassung


def _verschwommen(bild):
    """Das Bild ganz weich: füllt den Rand, wenn es kleiner als das Blatt ist."""
    if bild not in _WOLKIG:
        quelle = bild
        for breite in (400, 80, 16, 32, 64, 128, 256):    # klein machen, dann weich vergrößern
            b, h = quelle.get_width(), quelle.get_height()
            ziel = cairo.ImageSurface(cairo.FORMAT_RGB24, breite, max(2, int(round(breite * h / b))))
            c = cairo.Context(ziel)
            c.scale(ziel.get_width() / b, ziel.get_height() / h)
            m = cairo.SurfacePattern(quelle)
            m.set_filter(cairo.FILTER_BEST if breite < b else cairo.FILTER_BILINEAR)
            m.set_extend(cairo.EXTEND_PAD)
            c.set_source(m)
            c.paint()
            quelle = ziel
        _WOLKIG.clear()
        _WOLKIG[bild] = quelle
    return _WOLKIG[bild]


def _male_bild(ctx, blatt, bild, f, lage, hoch):
    """Bild im Maßstab f auf das Blatt. Reicht es nicht bis zum Rand, läuft es
    dort weich in eine verschwommene Fassung aus."""
    x0, y0, x1, y1 = blatt
    b, h = x1 - x0, y1 - y0
    bw, bh = bild.get_width(), bild.get_height()

    def malen(was, mass, x, y):
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(mass, mass)
        muster = cairo.SurfacePattern(was)
        muster.set_filter(cairo.FILTER_BILINEAR if mass > 1 else cairo.FILTER_GOOD)
        muster.set_extend(cairo.EXTEND_PAD)
        ctx.set_source(muster)
        ctx.paint()
        ctx.restore()

    bx, by = bw * f, bh * f
    x, y = x0 + (b - bx) * lage, y0 + (h - by) * hoch
    quer, senk = bx < b - 0.5, by < h - 0.5
    if not quer and not senk:
        malen(bild, f, x, y)
        return
    wolke = _verschwommen(bild)
    # an derselben Stelle: Himmel und Boden laufen über den Bildrand hinaus weiter
    malen(wolke, bx / wolke.get_width(), x, y)
    ctx.save()
    ctx.rectangle(x, y, bx, by)
    ctx.clip()
    masken = []
    weich = 0.10 * min(bx, by)
    for an, lang, blatt_a, blatt_e, waagrecht in ((x, bx, x0, x1, True), (y, by, y0, y1, False)):
        if lang >= blatt_e - blatt_a - 0.5:
            continue
        m = cairo.LinearGradient(an, 0, an + lang, 0) if waagrecht else cairo.LinearGradient(0, an, 0, an + lang)
        q = weich / lang
        # an der Blattkante selbst bleibt das Bild voll
        for stelle, innen, frei in ((0.0, q, an > blatt_a + 1), (1.0, 1 - q, an + lang < blatt_e - 1)):
            m.add_color_stop_rgba(stelle, 0, 0, 0, 0 if frei else 1)
            m.add_color_stop_rgba(stelle + (innen - stelle) * 0.5, 0, 0, 0, 0.5 if frei else 1)
            m.add_color_stop_rgba(innen, 0, 0, 0, 1)
        masken.append(m)
    for _m in masken:
        ctx.push_group()
    malen(bild, f, x, y)
    for m in masken:
        ctx.pop_group_to_source()
        ctx.mask(m)
    ctx.restore()


def bild_stand(plan, stil):
    """Welches Bild steht wie hinter dem Baum? (Hintergrund, Bild, Maßstab,
    in dem es das Blatt füllt, Größe, seitliche Lage, Höhe); None ohne Bild."""
    art = getattr(stil, "art", "eiche") or "eiche"
    name = stil.hintergrund
    lage = max(0.0, min(1.0, float(getattr(stil, "hintergrund_lage", 0.5))))
    if not gewechselt(stil):
        return None
    bild = laden(name) if name in LANDSCHAFTEN else lade_eigenes(vorlage(stil) or stil.hintergrund_bild)
    if bild is None:
        return None
    x0, y0, x1, y1 = plan.bbox
    b, h = x1 - x0, y1 - y0
    bw, bh = float(bild.get_width()), float(bild.get_height())
    grund = max(b / bw, h / bh) * 1.001
    kuppe = _kuppenlage(plan, stil, bild)
    if kuppe is not None:
        f, fx, fy = kuppe
        seite = (fx - x0) / (b - bw * f) if abs(b - bw * f) > 1 else 0.5
        hoch = (fy - y0) / (h - bh * f) if abs(h - bh * f) > 1 else 1.0
        return name, bild, grund, f / grund, max(0.0, min(1.0, seite)), max(0.0, min(1.0, hoch))
    groesse = max(0.1, min(5.0, float(getattr(stil, "hintergrund_groesse", 1.0) or 1.0)))
    hoch = getattr(stil, "hintergrund_hoch", None)
    if groesse != 1.0 or hoch is not None or name not in LANDSCHAFTEN:
        if hoch is None:
            hoch = lage if name == "bild" else 1.0
        return name, bild, grund, groesse, lage, max(0.0, min(1.0, float(hoch)))
    # Landschaft in ihrer üblichen Lage, siehe hintergrund()
    himmel = LANDSCHAFTEN[name][0]
    if himmel is not None and ersatz(name) and not 1.2 < bw / bh < 1.9:
        himmel = None
    f = b / bw * 1.02
    if himmel is None:
        f = max(f, h / bh * 1.01)
    fx = min(x0, max(x1 - bw * f, plan.stamm_mitte(plan.y_boden) - bw * f * lage))
    unten = min(y1, getattr(plan, "blatt_unten", y1)) if himmel is not None and art == "kiefer" else y1
    seite = (fx - x0) / (b - bw * f) if abs(b - bw * f) > 1 else 0.5
    hoch = (unten - bh * f - y0) / (h - bh * f) if abs(h - bh * f) > 1 else 1.0
    return name, bild, grund, f / grund, max(0.0, min(1.0, seite)), max(0.0, min(1.0, hoch))


def male_gewechselt(ctx, plan, stil):
    """Malt das gewählte Hintergrundbild über die ganze Fläche."""
    x0, y0, x1, y1 = plan.bbox
    b, h = x1 - x0, y1 - y0
    lage = max(0.0, min(1.0, float(getattr(stil, "hintergrund_lage", 0.5))))
    ctx.save()
    ctx.rectangle(x0, y0, b, h)
    ctx.clip()
    hoch = getattr(stil, "hintergrund_hoch", None)
    groesse = max(0.1, min(5.0, float(getattr(stil, "hintergrund_groesse", 1.0) or 1.0)))
    foto = stil.hintergrund in LANDSCHAFTEN
    bild = laden(stil.hintergrund) if foto else lade_eigenes(vorlage(stil) or stil.hintergrund_bild)
    kuppe = _kuppenlage(plan, stil, bild)
    if kuppe is not None:
        ctx.save()
        ctx.translate(kuppe[1], kuppe[2])
        ctx.scale(kuppe[0], kuppe[0])
        muster = cairo.SurfacePattern(bild)
        muster.set_filter(cairo.FILTER_GOOD)
        muster.set_extend(cairo.EXTEND_PAD)
        ctx.set_source(muster)
        ctx.paint()
        ctx.restore()
    elif groesse != 1.0 or hoch is not None:
        eigenes = None if foto else vorlage(stil)
        bild = laden(stil.hintergrund) if foto else lade_eigenes(eigenes or stil.hintergrund_bild)
        f = max(b / bild.get_width(), h / bild.get_height()) * 1.001
        if hoch is None:                     # Boden bleibt unten
            hoch = 1.0 if foto or eigenes else lage
        _male_bild(ctx, (x0, y0, x1, y1), bild, f * groesse, lage, max(0.0, min(1.0, float(hoch))))
    elif foto:
        himmel, blende = LANDSCHAFTEN[stil.hintergrund]
        hintergrund(ctx, plan, stil.hintergrund, lage, himmel, 1.0, blende,
                    getattr(stil, "art", "eiche") == "kiefer")
    else:
        eigenes = vorlage(stil)
        bild = lade_eigenes(eigenes or stil.hintergrund_bild)
        bw, bh = bild.get_width(), bild.get_height()
        f = max(b / bw, h / bh) * 1.001      # bedeckt alles, nichts verzerrt
        ctx.save()
        ctx.translate(x0 - (bw * f - b) * lage, y0 - (bh * f - h) * (1.0 if eigenes else lage))   # Boden bleibt unten
        ctx.scale(f, f)
        muster = cairo.SurfacePattern(bild)
        muster.set_filter(cairo.FILTER_GOOD)
        muster.set_extend(cairo.EXTEND_PAD)
        ctx.set_source(muster)
        ctx.paint()
        ctx.restore()
    hell = max(0.0, min(0.9, float(getattr(stil, "hintergrund_hell", 0.0))))
    if hell > 0:
        ctx.set_source_rgba(1, 1, 1, hell)
        ctx.paint()
    ctx.restore()


def laden(name):
    """Foto als cairo-Fläche, einmal geladen; None, wenn es fehlt. Hat der
    Nutzer es im Bilderordner geändert, gilt seine Fassung."""
    eigenes = ersatz(name)
    marke = (eigenes, _pruefsumme(eigenes)) if eigenes else None
    alt = _BILDER.get(name)
    if alt is None or alt[0] != marke:
        flaeche = _lies(eigenes) if eigenes else None
        if flaeche is None:
            flaeche = _lies(os.path.join(_ORDNER, name))
        _BILDER[name] = alt = (marke, flaeche)
    return alt[1]


def _himmel_aus(bild):
    """Farben für den verlängerten Himmel: Mittel der obersten Bildzeilen
    und etwas dunkler ganz oben."""
    b, zeilen, breit = bild.get_width(), max(1, bild.get_height() // 100), bild.get_stride()
    d = bild.get_data()
    summe, n = [0, 0, 0], 0
    for y in range(zeilen):
        for x in range(0, b, max(1, b // 200)):
            i = y * breit + x * 4
            for k in range(3):
                summe[k] += d[i + 2 - k]
            n += 1
    farbe = tuple(w / n / 255.0 for w in summe)
    return farbe, tuple(w * 0.72 for w in farbe)


def hintergrund(ctx, plan, name, mitte=0.5, himmel=None, boden=1.0, blende=0.25, vorn=False):
    """Füllt das ganze Bild mit dem Foto; der untere Fotorand liegt unten.

    mitte: diese Stelle des Fotos (0 … 1) soll möglichst am Stamm liegen.
    himmel: (Farbe am Fotorand, Farbe ganz oben) verlängert den Himmel hoher
    Bäume; ohne himmel wird das Foto so groß, dass es alles bedeckt.
    blende: so weit reicht der Übergang vom verlängerten Himmel ins Foto.
    boden: bis zu dieser Höhe (0 … 1) wird das Foto gezeigt.
    vorn: der Baum malt den Boden davor selbst; das Foto rückt dann mit dem
    Baum nach oben und verschwindet nicht hinter dem Boden."""
    bild = laden(name)
    if bild is None:
        return False
    x0, y0, x1, y1 = plan.bbox
    b, h = x1 - x0, y1 - y0
    bw, bh = float(bild.get_width()), bild.get_height() * boden
    if himmel is not None and ersatz(name):
        # geändertes Foto: der Himmel richtet sich nach ihm; hat es eine
        # andere Form als das Original, bedeckt es das ganze Blatt
        himmel = _himmel_aus(bild) if 1.2 < bw / bild.get_height() < 1.9 else None
    f = b / bw * 1.02
    if himmel is None:
        f = max(f, h / bh * 1.01)
    fx = min(x0, max(x1 - bw * f, plan.stamm_mitte(plan.y_boden) - bw * f * mitte))
    unten = min(y1, getattr(plan, "blatt_unten", y1)) if vorn and himmel is not None else y1
    fy = unten - bh * f
    ctx.save()
    ctx.rectangle(x0, y0, b, h)
    ctx.clip()
    if himmel is not None:
        g = cairo.LinearGradient(0, min(y0, fy - 1), 0, fy + bh * f * blende)
        g.add_color_stop_rgb(0, *himmel[1])
        g.add_color_stop_rgb(1, *himmel[0])
        ctx.set_source(g)
        ctx.paint()
    ctx.translate(fx, fy)
    ctx.scale(f, f)
    muster = cairo.SurfacePattern(bild)
    muster.set_filter(cairo.FILTER_GOOD)
    muster.set_extend(cairo.EXTEND_PAD)
    ctx.set_source(muster)
    if himmel is not None and fy > y0:
        m = cairo.LinearGradient(0, 0, 0, bh * blende)
        m.add_color_stop_rgba(0, 0, 0, 0, 0)
        m.add_color_stop_rgba(1, 0, 0, 0, 1)
        ctx.rectangle(-5, 0, bw + 10, bh + 5)
        ctx.clip()
        ctx.mask(m)
    else:
        ctx.paint()
    ctx.restore()
    return True
