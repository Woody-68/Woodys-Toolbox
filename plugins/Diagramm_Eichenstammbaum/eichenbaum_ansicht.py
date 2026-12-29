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
# Eichen-Stammbaum – Ansicht unter "Diagramme"
#
# Ein klassischer Stammbaum als alte Eiche: unten der Stammvater mit
# seiner Frau, am Stamm hinauf die Mannesstammlinie bis zur Endperson,
# auf den Ästen die Geschwister mit Partnern und Nachkommen.
#

import copy
import json
import math
import logging
import os
import traceback

import cairo
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Pango

from gramps.gen.errors import WindowActiveError
from gramps.gen.lib import Person
from gramps.gui.views.bookmarks import PersonBookmarks
from gramps.gui.views.navigationview import NavigationView

from eichenbaum_sprache import _  # noqa: E402
import eichenbaum_daten as daten  # noqa: E402
import eichenbaum_zeichnen as zeichnen  # noqa: E402
# Alle Zeichendateien gleich hier laden: Gramps kennt den Plugin-Ordner nur
# beim Start; später (beim Zeichnen) wären sie nicht mehr zu finden.
import eichenbaum_kunst  # noqa: E402
import eichenbaum_banner  # noqa: E402,F401
import eichenbaum_kartusche  # noqa: E402
import eichenbaum_japan  # noqa: E402,F401
import eichenbaum_foto  # noqa: E402
import eichenbaum_wappen  # noqa: E402,F401
import eichenbaum_ordnen  # noqa: E402,F401
import eichenbaum_wurzel  # noqa: E402,F401
from eichenbaum_wurzelpult import WurzelPult  # noqa: E402
from eichenbaum_bildpult import BildPult  # noqa: E402
from eichenbaum_info import info_knopf  # noqa: E402

for _art in eichenbaum_kunst.ANDERE_BAEUME:
    eichenbaum_kunst.anderer_baum(_art)

LOG = logging.getLogger(".eichenbaum")
HIER = os.path.dirname(os.path.abspath(__file__))
EINSTELLUNGEN = os.path.join(HIER, "einstellungen.json")

STANDARD = {
    "stammvater": "",          # Gramps-ID
    "endperson": "",           # Gramps-ID
    "ast_generationen": 2,
    "krone_generationen": 1,
    "toechter": False,
    "toechter_kinder": False,
    "partner": True,
    "datum": "jahr",
    "vornamen": "alle",
    "form": "schild",
    "wappen_farbe": "rot",
    "wappen_muster": "balken",
    "wappen_umriss": "klassisch",
    "laub": 2,
    "jahreszeit": "sommer",
    "knorrig": 1.0,
    "hintergrund": "pergament",
    "hintergrund_bild": "",
    "hintergrund_hell": 0.0,
    "angleichen": 0.0,
    "hintergrund_lage": 0.5,
    "hintergrund_hoch": None,         # None = wie hintergrund_lage
    "hintergrund_groesse": 1.0,
    "bildfassung": 33,                # Hintergrundbilder seit 0.3.3
    "rahmen": True,
    "blatt_x": 0.0,            # Platz des Baums auf dem Blatt: -1 links … 1 rechts
    "blatt_y": 0.0,            # -1 unten … 1 oben
    "blatt_rand": 0.0,         # zusätzlicher freier Rand ringsum
    "geburtsort": True,
    "banner_pos": "unten",
    "banner_form": "haengend",
    "banner_groesse": 1.0,
    "banner_biegung": 0.0,
    "banner_x": 0.0,           # mit der Maus vom üblichen Platz weggerückt
    "banner_y": 0.0,
    "wurzel_form": "kraeftig",
    "stamm_dicke": [],         # selbst gezogene Dicke des unteren Stammes
    "schild_groesse": 1.0,     # Größe der Personenschilder
    "ast_start": 1.0,          # Höhe der ersten Äste
    "wurzeln": [],             # selbst bearbeitete Wurzeln (leer = wie gewachsen)
    "neigung": 0.0,
    "neigen": "baum",
    "spalt": 0.0,
    "gras": 1.0,
    "eicheln": 1.0,
    "blatt_groesse": 1.0,
    "eichel_groesse": 1.0,
    "band_groesse": 1.0,
    "krone_form": "rund",
    "krone_hoehe": 1.0,
    "fotos": [],               # Dateipfade: Foto 1, 2, 3 …
    "foto_rahmen": "gold",
    "foto_blende": 0.5,
    "foto_info": {},
    "banner_text": "",
    "zeitraum": True,
    "schrift": "Palatino Linotype",
    "schrift_banner": "Palatino Linotype",
    "schrift_banner_unter": "",          # leer = wie die Überschrift
    "banner_titel_groesse": 1.0,
    "banner_unter_groesse": 1.0,
    "ausgeglichen": True,
    "krone_breit": True,       # alt, nicht mehr benutzt
    "ordner": "",
    "baumart": "eiche",        # Zeichenart, siehe eichenbaum_kunst.ARTEN
    "je_art": {},              # Gestaltung der anderen Baumarten
}

# Diese Einstellungen gelten für alle Baumarten gemeinsam; alles andere
# (der ganze Reiter Gestaltung) merkt sich jede Baumart für sich.
GEMEINSAM = ("stammvater", "endperson", "ast_generationen", "krone_generationen",
             "ordner", "speicher_groesse", "baumart", "je_art", "bildfassung")
# Größe und Lage des Hintergrundbildes gehören zu einem bestimmten Bild
BILDLAGE = ("hintergrund_groesse", "hintergrund_lage", "hintergrund_hoch")


def wechsle_baumart(werte, neu):
    """Merkt die Gestaltung der bisherigen Baumart und holt die der neuen.
    Eine Baumart, die zum ersten Mal gewählt wird, übernimmt die aktuelle
    Gestaltung und geht von da an eigene Wege."""
    alt = werte.get("baumart") or "eiche"
    if neu == alt:
        return False
    je_art = werte.setdefault("je_art", {})
    je_art[alt] = copy.deepcopy({k: v for k, v in werte.items() if k not in GEMEINSAM})
    erstmals = neu not in je_art
    werte.update(copy.deepcopy(je_art.pop(neu, {})))
    if erstmals and werte.get("hintergrund") == "pergament":      # anderes Bild: Größe und Lage nicht erben
        werte.update({k: STANDARD[k] for k in BILDLAGE})
    if erstmals and neu == "kirsche":        # zum japanischen Baum ein japanisches Banner
        werte["banner_form"] = "jp_querrolle"
    werte["baumart"] = neu
    return True

ZOOM_MIN, ZOOM_MAX = 0.05, 3.0


def lade_einstellungen():
    werte = copy.deepcopy(STANDARD)
    try:
        with open(EINSTELLUNGEN, encoding="utf-8") as f:
            gelesen = json.load(f)
        werte.update(gelesen)
        if "schild_groesse" not in gelesen:      # von einer früheren Fassung
            del werte["schild_groesse"]
        _bildlage_umstellen(werte, gelesen.get("bildfassung") or 0)
    except (OSError, ValueError):
        pass
    _baumart_umstellen(werte)
    for satz in [werte] + list((werte.get("je_art") or {}).values()):
        _wappen_umstellen(satz)
        _fotos_umstellen(satz)
        _bilder_umstellen(satz)
    return werte


def _baumart_umstellen(werte):
    """Baumarten, die es nicht mehr gibt, werden zur naturgetreuen Eiche."""
    arten = zeichnen.eichenbaum_kunst.ARTEN
    if (werte.get("baumart") or "eiche") not in arten:
        wechsle_baumart(werte, "eiche")
    werte["je_art"] = {a: w for a, w in (werte.get("je_art") or {}).items() if a in arten}


# Fassung → Baumarten, die damit ein neues Hintergrundbild bekamen
NEUE_BILDER = {29: ("kiefer", "bambus", "tusche", "kupferstich"), 30: ("scherenschnitt", "sepia"),
               31: ("aquarell",),
               33: ("kirsche", "bambus", "tusche", "kupferstich", "aquarell", "scherenschnitt", "sepia")}


def _bildlage_umstellen(werte, bisher):
    """Größe und Lage waren auf das alte Bild oder das einer anderen Baumart
    eingestellt; beim neuen Bild gilt einmalig wieder „füllt das Blatt“."""
    saetze = dict(werte.get("je_art") or {})
    saetze[werte.get("baumart") or "eiche"] = werte
    for art in [a for f, arten in NEUE_BILDER.items() if f > bisher for a in arten]:
        if saetze.get(art, {}).get("hintergrund") == "pergament":
            saetze[art].update({k: STANDARD[k] for k in BILDLAGE})
    if bisher < 33:                          # auch die Landschaften zum Auswählen sind neu
        for satz in saetze.values():
            if satz.get("hintergrund") in eichenbaum_foto.LANDSCHAFTEN:
                satz.update({k: STANDARD[k] for k in BILDLAGE})
    werte["bildfassung"] = STANDARD["bildfassung"]


WAPPEN_WAHL = ("wappen_farbe", "wappen_muster", "wappen_umriss")
WAPPEN_GRUND = ("rot", "balken", "klassisch")


def _wappen_umstellen(werte):
    """Früher war "wappen_weinrot_balken" eine Schildform; jetzt sind
    Farbe, Muster und Umriss einzeln wählbar."""
    teile = str(werte.get("form") or "").split("_")
    if teile[0] == "wappen" and len(teile) > 1:
        werte["form"] = "wappen"
        werte["wappen_farbe"] = teile[1]
        werte["wappen_muster"] = teile[2] if len(teile) > 2 else "balken"
        werte["wappen_umriss"] = teile[3] if len(teile) > 3 else "klassisch"
    # Der rote Ritterschild mit Goldbalken war eine eigene Form; jetzt ist er
    # die Grundeinstellung des einen Ritterschilds
    wahl = tuple(werte.get(k) for k in WAPPEN_WAHL)
    frueher = "schild_groesse" not in werte
    if teile[0] == "ritter" or (frueher and werte.get("form") != "wappen" and wahl == ("weinrot", "balken", "klassisch")):
        werte.update(zip(WAPPEN_WAHL, WAPPEN_GRUND))
        if teile[0] == "ritter":
            werte["form"] = "wappen"
    werte.setdefault("schild_groesse", 1.0)


def _bilder_umstellen(werte):
    """Der Bilderordner heißt seit 0.2.4 anders: gespeicherte Pfade anpassen."""
    eichenbaum_foto.bilderordner()
    neu = eichenbaum_foto.neuer_ort
    if werte.get("hintergrund_bild"):
        werte["hintergrund_bild"] = neu(werte["hintergrund_bild"])
    if werte.get("fotos"):
        werte["fotos"] = [neu(p) for p in werte["fotos"]]
    if werte.get("foto_info"):
        werte["foto_info"] = {neu(p): info for p, info in werte["foto_info"].items()}


def _fotos_umstellen(werte):
    """Früher gab es zwei Listen, Fotos links und Fotos rechts; jetzt eine
    nummerierte. Jedes Foto behält seine Seite und damit seinen Platz."""
    for seite in ("links", "rechts"):
        for pfad in werte.pop("fotos_" + seite, None) or []:
            if pfad not in werte.setdefault("fotos", []):
                werte["fotos"].append(pfad)
                info = werte.setdefault("foto_info", {})
                info[pfad] = dict(info.get(pfad) or {}, seite=seite)


def speichere_einstellungen(werte):
    try:
        with open(EINSTELLUNGEN, "w", encoding="utf-8") as f:
            json.dump(werte, f, ensure_ascii=False, indent=1)
    except OSError:
        LOG.warning("Einstellungen nicht gespeichert", exc_info=True)


def stammvater_suchen(db, handle):
    """Der älteste bekannte Vorfahr in männlicher Linie."""
    quelle = daten.GrampsQuelle(db)
    gesehen = {handle}
    h = handle
    while True:
        v = quelle.vater(h)
        if v is None or v in gesehen:
            return h
        gesehen.add(v)
        h = v


def _sofort_grau(kasten):
    """Felder in diesem Kasten werden ohne Übergang grau. Sonst beginnt mitten
    im Einblenden das Rechnen am Baum, und die Anzeige bleibt so lange stehen."""
    kasten.set_name("eichenbaum_regler")
    schirm = Gdk.Screen.get_default()
    if schirm is None or getattr(_sofort_grau, "fertig", False):
        return
    stil = Gtk.CssProvider()
    stil.load_from_data(b"#eichenbaum_regler * { transition: none; }")
    Gtk.StyleContext.add_provider_for_screen(schirm, stil, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    _sofort_grau.fertig = True


class EichenbaumView(NavigationView):
    """Ansicht Eichen-Stammbaum (Kategorie Diagramme)."""

    pult = None                    # Bedienleiste „Wurzeln bearbeiten“
    bildpult = None                # Bedienleiste „Hintergrundbild anpassen“

    def __init__(self, pdata, dbstate, uistate, nav_group=0):
        titel = _("Eichen-Stammbaum")
        if titel == "Eichen-Stammbaum":      # deutsch: gleicher Name wie unter Diagramme
            titel = "Stammbaum"
        NavigationView.__init__(self, titel, pdata, dbstate,
                                uistate, PersonBookmarks, nav_group)
        self.dbstate = dbstate
        self.uistate = uistate
        self.werte = lade_einstellungen()
        self.plan = None
        self.stil = None
        self.meldung = ""
        self.zoom = None           # None = beim nächsten Zeichnen einpassen
        self.cache = None          # (zoom, x, y, w, h, surface)
        self._banner_zug = None
        self._banner_scharf = self._banner_ganz = None   # (zoom, x, y, Bild, Bannermitte)
        self._baum_zug = None      # der Baum wird gerade auf dem Blatt verschoben
        self._ablage = None        # Bilder für die Vorschau nach dem Verschieben
        self.uebersicht = None     # (zoom, surface): ganzer Baum, klein
        self._scharf_id = None     # Zeitgeber: nach dem Zoomen fein zeichnen
        self._schwebe = None       # Tafel unter dem Mauszeiger
        self._klick = None
        self._ziehen = None
        self._baut = False
        self.dbstate.connect("database-changed", self.change_db)
        self.additional_uis.append(self.additional_ui)

    # --- Pflichtteile einer Gramps-Ansicht -------------------------------

    def navigation_type(self):
        return "Person"

    def get_stock(self):
        return "gramps-pedigree"

    def get_viewtype_stock(self):
        return "gramps-pedigree"

    def can_configure(self):
        return False

    def get_handle_from_gramps_id(self, gid):
        obj = self.dbstate.db.get_person_from_gramps_id(gid)
        return obj.get_handle() if obj else None

    def change_db(self, db):
        self._change_db(db)
        if self.active:
            self.bookmarks.redraw()
        self.build_tree()

    def _connect_db_signals(self):
        for sig in ("person-add", "person-update", "person-delete",
                    "person-rebuild", "family-add", "family-update",
                    "family-delete", "family-rebuild", "event-update"):
            self._add_db_signal(sig, self._db_geaendert)

    def _db_geaendert(self, *args):
        self.dirty = True
        if self.active:
            self.neu_aufbauen()

    def build_tree(self):
        self.neu_aufbauen()

    def goto_handle(self, handle=None):
        # Ohne gewählte Endperson folgt der Baum der aktiven Person.
        if not self.werte.get("endperson"):
            self.neu_aufbauen()

    def define_actions(self):
        NavigationView.define_actions(self)

    additional_ui = [
        """
      <placeholder id="CommonGo">
      <section>
        <item>
          <attribute name="action">win.Back</attribute>
          <attribute name="label" translatable="yes">_Back</attribute>
        </item>
        <item>
          <attribute name="action">win.Forward</attribute>
          <attribute name="label" translatable="yes">_Forward</attribute>
        </item>
      </section>
      <section>
        <item>
          <attribute name="action">win.HomePerson</attribute>
          <attribute name="label" translatable="yes">_Home</attribute>
        </item>
      </section>
      </placeholder>
""",
        """
    <placeholder id='CommonNavigation'>
    <child groups='RO'>
      <object class="GtkToolButton">
        <property name="icon-name">go-previous</property>
        <property name="action-name">win.Back</property>
        <property name="label" translatable="yes">_Back</property>
        <property name="use-underline">True</property>
      </object>
      <packing>
        <property name="homogeneous">False</property>
      </packing>
    </child>
    <child groups='RO'>
      <object class="GtkToolButton">
        <property name="icon-name">go-next</property>
        <property name="action-name">win.Forward</property>
        <property name="label" translatable="yes">_Forward</property>
        <property name="use-underline">True</property>
      </object>
      <packing>
        <property name="homogeneous">False</property>
      </packing>
    </child>
    <child groups='RO'>
      <object class="GtkToolButton">
        <property name="icon-name">go-home</property>
        <property name="action-name">win.HomePerson</property>
        <property name="label" translatable="yes">_Home</property>
        <property name="use-underline">True</property>
      </object>
      <packing>
        <property name="homogeneous">False</property>
      </packing>
    </child>
    </placeholder>
    """,
    ]

    # --- Oberfläche ---------------------------------------------------------

    def build_widget(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        leiste = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        leiste.set_border_width(6)
        box.pack_start(leiste, False, False, 0)

        leiste.pack_start(Gtk.Label(label=_("Stammvater:")), False, False, 0)
        self.knopf_start = Gtk.Button(label="…")
        self.knopf_start.set_tooltip_text(
            _("Ältester Vorfahr unten am Stamm. Klicken, um eine andere Person zu wählen."))
        self.knopf_start.connect("clicked", self._stammvater_waehlen)
        leiste.pack_start(self.knopf_start, False, False, 0)

        leiste.pack_start(Gtk.Label(label=_("Endperson:")), False, False, 0)
        self.knopf_ende = Gtk.Button()
        self.name_ende = Gtk.Label(label="…")
        innen = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        innen.pack_start(self.name_ende, True, True, 0)
        innen.pack_start(Gtk.Image.new_from_icon_name("pan-down-symbolic", Gtk.IconSize.BUTTON), False, False, 0)
        self.knopf_ende.add(innen)
        self.knopf_ende.set_tooltip_text(
            _("Oben am Stamm. Klicken, um einen anderen Nachkommen im Mannesstamm zu wählen."))
        self.knopf_ende.connect("clicked", self._ende_menue)
        leiste.pack_start(self.knopf_ende, False, False, 0)
        aktiv = Gtk.Button.new_from_icon_name("go-jump", Gtk.IconSize.BUTTON)
        aktiv.set_tooltip_text(
            _("Die aktive Person als Endperson nehmen (Stammvater wird gesucht)"))
        aktiv.connect("clicked", self._aktive_person)
        leiste.pack_start(aktiv, False, False, 0)

        leiste.pack_start(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL),
                          False, False, 4)
        leiste.pack_start(Gtk.Label(label=_("Äste:")), False, False, 0)
        self.spin_ast = Gtk.SpinButton.new_with_range(1, 10, 1)
        self.spin_ast.set_value(self.werte["ast_generationen"])
        self.spin_ast.set_tooltip_text(
            _("Generationen auf den Ästen: 1 = nur Geschwister, 2 = mit ihren Kindern, 3 = mit Enkeln …"))
        self.spin_ast.connect("value-changed", self._spin, "ast_generationen")
        leiste.pack_start(self.spin_ast, False, False, 0)
        leiste.pack_start(Gtk.Label(label=_("Krone:")), False, False, 0)
        self.spin_krone = Gtk.SpinButton.new_with_range(0, 10, 1)
        self.spin_krone.set_value(self.werte["krone_generationen"])
        self.spin_krone.set_tooltip_text(
            _("Generationen der Nachkommen der Endperson oben in der Krone"))
        self.spin_krone.connect("value-changed", self._spin, "krone_generationen")
        leiste.pack_start(self.spin_krone, False, False, 0)

        leiste.pack_start(Gtk.Label(label=_("Baumart:")), False, False, 0)
        arten = Gtk.ComboBoxText()
        for key, name in (("eiche", _("Eiche, naturgetreu")),
                          ("eiche_gemalt", _("Gemalte Eiche")),
                          ("kirsche", _("Japanische Kirsche")),
                          ("kiefer", _("Kiefer auf dem Fels")),
                          ("bambus", _("Bambus")),
                          ("schwarzweiss", _("Schwarz-Weiß, Umrisse")),
                          ("linien", _("Nur Linien und Text")),
                          ("tusche", _("Japanische Tusche")),
                          ("kupferstich", _("Kupferstich")),
                          ("aquarell", _("Aquarell")),
                          ("scherenschnitt", _("Scherenschnitt")),
                          ("sepia", _("Alte Fotografie"))):
            arten.append(key, name)
        if not arten.set_active_id(self.werte.get("baumart") or "eiche"):
            self.werte["baumart"] = "eiche"
            arten.set_active_id("eiche")
        arten.set_tooltip_text(_("Wie der Baum gemalt ist. Jede Baumart merkt sich ihre "
                                 "eigenen Einstellungen aus dem Reiter Gestaltung."))
        arten.connect("changed", self._baumart)
        # das Mausrad soll die Baumart nicht aus Versehen wechseln
        arten.connect("scroll-event", lambda *_a: True)
        self.wahl_baumart = arten
        leiste.pack_start(arten, False, False, 0)
        # Bildnachweis: Urheber der Fotos, die diese Baumart verwendet
        self.nachweis = Gtk.Label(xalign=0)
        self.nachweis.set_ellipsize(Pango.EllipsizeMode.END)   # macht das Fenster nicht breiter
        self.nachweis.set_width_chars(16)
        self.nachweis.set_max_width_chars(40)
        self.nachweis.set_no_show_all(True)
        self.nachweis.get_style_context().add_class("dim-label")
        self._zeige_nachweis()
        leiste.pack_start(self.nachweis, False, False, 0)

        self.knopf_gestaltung = Gtk.MenuButton(label=_("Gestaltung"))
        self.knopf_gestaltung.set_popover(self._gestaltung())
        leiste.pack_start(self.knopf_gestaltung, False, False, 4)

        rechts = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        for icon, tip, fn in (("zoom-out", _("Verkleinern"), lambda b: self._zoom_um(1 / 1.25)),
                              ("zoom-in", _("Vergrößern"), lambda b: self._zoom_um(1.25)),
                              ("zoom-fit-best", _("Einpassen"), lambda b: self._einpassen())):
            b = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
            b.set_tooltip_text(tip)
            b.connect("clicked", fn)
            rechts.pack_start(b, False, False, 0)
        spei = Gtk.Button(label=_("Speichern …"))
        spei.set_tooltip_text(_("Als Bild (PNG), PDF oder SVG speichern – zum Drucken als Poster"))
        spei.connect("clicked", self._speichern)
        rechts.pack_start(spei, False, False, 6)
        rechts.pack_start(info_knopf(lambda: self.uistate.window, "eichenbaum_view"), False, False, 0)
        leiste.pack_end(rechts, False, False, 0)

        self.info = Gtk.Label(label="")
        self.info.set_xalign(0)
        self.info.set_margin_start(8)
        box.pack_start(self.info, False, False, 0)

        self.pult = WurzelPult(self)
        box.pack_start(self.pult.leiste, False, False, 0)
        self.bildpult = BildPult(self)
        box.pack_start(self.bildpult.leiste, False, False, 0)

        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.flaeche = Gtk.DrawingArea()
        self.flaeche.set_can_focus(True)
        self.flaeche.add_events(Gdk.EventMask.BUTTON_PRESS_MASK
                                | Gdk.EventMask.BUTTON_RELEASE_MASK
                                | Gdk.EventMask.POINTER_MOTION_MASK
                                | Gdk.EventMask.ENTER_NOTIFY_MASK
                                | Gdk.EventMask.LEAVE_NOTIFY_MASK
                                | Gdk.EventMask.SCROLL_MASK)
        self.flaeche.set_has_tooltip(True)
        self.flaeche.connect("query-tooltip", self._tipp)
        self.flaeche.connect("leave-notify-event", self._verlassen)
        self._bilder_stand = eichenbaum_foto.stand()
        self.flaeche.connect("enter-notify-event", self._betreten)
        self.flaeche.connect("draw", self._zeichne)
        self.flaeche.connect("button-press-event", self._druck)
        self.flaeche.connect("button-release-event", self._los)
        self.flaeche.connect("motion-notify-event", self._bewegung)
        self.flaeche.connect("scroll-event", self._rad)
        self.scroll.add(self.flaeche)
        # Ein Klick ins Bild holt den Tastaturfokus zurück (etwa aus der
        # Gestaltung). GTK rollt dabei sonst von selbst nach ganz oben links.
        sichtfenster = self.scroll.get_child()
        sichtfenster.set_focus_hadjustment(Gtk.Adjustment())
        sichtfenster.set_focus_vadjustment(Gtk.Adjustment())
        box.pack_start(self.scroll, True, True, 0)
        self.scroll.connect("size-allocate", self._groesse)
        return box

    def _gestaltung(self):
        pop = Gtk.Popover()
        grid = Gtk.Grid(column_spacing=10, row_spacing=6)
        _sofort_grau(grid)
        grid.set_border_width(10)
        # viele Einstellungen: bei kleinen Bildschirmen mit Bildlaufleiste
        rollen = Gtk.ScrolledWindow()
        rollen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        rollen.set_propagate_natural_height(True)
        rollen.set_propagate_natural_width(True)
        bildschirm = Gdk.Screen.get_default()
        hoehe = bildschirm.get_height() if bildschirm is not None else 900
        rollen.set_max_content_height(max(400, int(hoehe * 0.75)))
        rollen.add(grid)
        rollen.show_all()
        pop.add(rollen)
        zeile = [0]

        def neu(text, widget, tip=None):
            lab = Gtk.Label(label=text)
            lab.set_xalign(0)
            lab.set_margin_start(12)
            if tip:
                lab.set_tooltip_text(tip)
                widget.set_tooltip_text(tip)
            grid.attach(lab, 0, zeile[0], 1, 1)
            grid.attach(widget, 1, zeile[0], 1, 1)
            widget.beschriftung = lab
            zeile[0] += 1

        def nur_wenn(quelle, bedingung, felder):
            """Graut Felder samt Beschriftung aus, solange sie nichts bewirken."""
            def pruefen(*_a):
                an = bool(bedingung())
                for f in felder:
                    f.set_sensitive(an)
                    f.beschriftung.set_sensitive(an)
            quelle.connect("toggled" if isinstance(quelle, Gtk.CheckButton) else "changed", pruefen)
            pruefen()

        def ueberschrift(text):
            # fette Überschrift mit Trennlinie für jede Gruppe
            if zeile[0] > 0:
                trenn = Gtk.Separator()
                trenn.set_margin_top(8)
                grid.attach(trenn, 0, zeile[0], 2, 1)
                zeile[0] += 1
            lab = Gtk.Label()
            lab.set_markup("<b>%s</b>" % GLib.markup_escape_text(text))
            lab.set_xalign(0)
            grid.attach(lab, 0, zeile[0], 2, 1)
            zeile[0] += 1

        def haken(text, key, tip=None):
            cb = Gtk.CheckButton(label=text)
            cb.set_active(bool(self.werte[key]))
            cb.set_margin_start(12)
            if tip:
                cb.set_tooltip_text(tip)
            cb.connect("toggled", lambda w: self._setze(key, w.get_active()))
            grid.attach(cb, 0, zeile[0], 2, 1)
            zeile[0] += 1
            return cb

        def auswahl(text, key, paare, tip=None):
            combo = Gtk.ComboBoxText()
            for wert, name in paare:
                combo.append(str(wert), name)
            combo.set_active_id(str(self.werte[key]))
            typ = type(STANDARD[key])
            combo.connect("changed", lambda w: self._setze(key, typ(w.get_active_id())))
            neu(text, combo, tip)
            return combo

        def schieber(text, key, von, bis, schritt, marken, tipp, runden):
            sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, von, bis, schritt)
            sc.set_value(float(self.werte[key]))
            sc.set_draw_value(False)
            sc.set_size_request(180, -1)
            for wert, name in marken:
                sc.add_mark(wert, Gtk.PositionType.BOTTOM, name)
            sc.connect("button-release-event",
                       lambda w, e: self._setze(key, round(w.get_value(), runden)))
            sc.connect("key-release-event",
                       lambda w, e: self._setze(key, round(w.get_value(), runden)))
            neu(text, sc, tipp)
            return sc

        def schrift(text, key, tip):
            fb = self._schriftknopf(self.werte[key] or self.werte["schrift_banner"])
            fb.connect("font-set", self._schrift, key)
            neu(text, fb, tip)
            return fb

        # --- Wer steht im Baum -------------------------------------------
        ueberschrift(_("Personen im Baum"))
        haken(_("Töchter zeigen"), "toechter",
              _("Ohne Haken zeigt der Baum nur die männlichen Nachkommen"))
        haken(_("Kinder der Töchter zeigen"), "toechter_kinder",
              _("Zeigt auch die Kinder der Töchter. Die Generationen bekommen dann doppelten Abstand"))
        haken(_("Ehepartner zeigen"), "partner",
              _("Zeigt neben jeder Person auch ihren Ehepartner"))
        haken(_("Geschwister gleichmäßig links und rechts verteilen"), "ausgeglichen",
              _("Ohne Haken stehen ältere Geschwister links, jüngere rechts"))

        # Reihenfolge wie am Baum von oben nach unten (Wunsch des Nutzers),
        # danach alles, was um ihn herum liegt
        # --- Krone, Laub und Eicheln -------------------------------------
        ueberschrift(_("Krone, Laub und Eicheln"))
        auswahl(_("Spitze des Baums:"), "krone_form",
                (("rund", _("rund gewölbt")), ("hoch", _("hoch und schlank")),
                 ("breit", _("breit ausladend")), ("licht", _("licht, wenige Triebe"))),
                _("Form der Triebe an der Spitze des Baums"))
        schieber(_("Höhe der Spitze:"), "krone_hoehe", 0.5, 2.0, 0.05,
                 ((0.5, _("niedrig")), (1, ""), (2.0, _("hoch"))),
                 _("Wie weit die Triebe an der Spitze nach oben reichen"), 2)
        auswahl(_("Laub:"), "laub", ((0, _("kein Laub")), (1, _("wenig")),
                                      (2, _("mittel")), (3, _("dicht"))),
                _("Wie dicht die Eichenblätter wachsen"))
        auswahl(_("Jahreszeit:"), "jahreszeit", (("sommer", _("Sommer")),
                                                  ("herbst", _("Herbst"))),
                _("Sommer: grünes Laub, Herbst: buntes Laub"))
        schieber(_("Größe der Blätter:"), "blatt_groesse", 0.5, 1.8, 0.05,
                 ((0.5, _("klein")), (1, ""), (1.8, _("groß"))),
                 _("Wie groß die Eichenblätter gezeichnet werden"), 2)
        schieber(_("Eicheln:"), "eicheln", 0, 3, 0.1,
                 ((0, _("keine")), (3, _("sehr viele"))),
                 _("Wie viele Eicheln am Baum hängen, einzeln und in Gruppen"), 1)
        schieber(_("Größe der Eicheln:"), "eichel_groesse", 0.5, 2.5, 0.05,
                 ((0.5, _("klein")), (1, ""), (2.5, _("groß"))),
                 _("Wie groß die Eicheln gezeichnet werden"), 2)

        # --- Schilder mit den Namen --------------------------------------
        ueberschrift(_("Schilder"))
        form = auswahl(_("Schildform:"), "form", (("schild", _("Wappenschild")),
                                            ("wappen", _("Ritterschild")),
                                            ("pergament", _("Pergament (eingerollt)")),
                                            ("rolle", _("Alte Schriftrolle")),
                                            ("karte", _("Karte"))),
                _("Form und Farbe der Schilder mit den Namen"))
        nur = _("Gilt für die Schildform „Ritterschild“")
        wappen = [
            auswahl(_("Wappenfarbe:"), "wappen_farbe",
                    (("rot", _("rot")), ("weinrot", _("weinrot")), ("dunkelblau", _("dunkelblau")),
                     ("tannengruen", _("tannengrün")), ("schwarz", _("schwarz")),
                     ("purpur", _("purpur")), ("rostrot", _("rostrot")),
                     ("graublau", _("graublau")), ("silbergrau", _("silbergrau")),
                     ("ocker", _("ocker"))), nur),
            auswahl(_("Wappenmuster:"), "wappen_muster",
                    (("balken", _("mit Querbalken")), ("haupt", _("farbiges Oberteil")),
                     ("frei", _("ohne Muster")), ("schraeg", _("Schrägbalken")),
                     ("sparren", _("Sparren")), ("gespalten", _("senkrecht geteilt")),
                     ("geviert", _("vier Felder")), ("eichenlaub", _("mit Eichenlaub"))), nur),
            auswahl(_("Schildumriss:"), "wappen_umriss",
                    (("klassisch", _("klassisch")), ("spitz", _("spitz")),
                     ("halbrund", _("unten rund")), ("geschweift", _("geschweift")))
                    + self._zierschilde(), nur)]

        def benennen(*_a):
            """Selbst gestaltet: der Eintrag nennt Farbe, Muster und Umriss."""
            wahl = [c.get_active_id() for c in wappen]
            text = _("Ritterschild")
            if tuple(wahl) != WAPPEN_GRUND:
                teile = [c.get_active_text() for c in wappen]
                text += ": " + ", ".join(teile[:2] + (teile[2:] if wahl[2] != "klassisch" else []))
            for eintrag in form.get_model():
                if eintrag[1] == "wappen":
                    eintrag[0] = text
            form.set_tooltip_text(text if form.get_active_id() == "wappen" else
                                  _("Form und Farbe der Schilder mit den Namen"))
        for c in wappen + [form]:
            c.connect("changed", benennen)
        for zelle in form.get_cells():           # lange Namen verbreitern das Fenster nicht
            zelle.set_property("ellipsize", Pango.EllipsizeMode.END)
            zelle.set_property("width-chars", 34)
        benennen()
        # in Schwarz-Weiß gibt es keine Farben
        bunt = self.werte.get("baumart") != "schwarzweiss"
        nur_wenn(form, lambda: form.get_active_id() == "wappen" and bunt, wappen[:1])
        nur_wenn(form, lambda: form.get_active_id() == "wappen", wappen[1:])
        schieber(_("Größe der Schilder:"), "schild_groesse", 0.6, 1.8, 0.05,
                 ((0.6, _("klein")), (1, ""), (1.8, _("groß"))),
                 _("Wie groß die Schilder der Personen sind, samt Schrift. Die Abstände im Baum "
                   "wachsen mit."), 2)
        auswahl(_("Daten:"), "datum", (("jahr", _("nur Jahr")), ("voll", _("volles Datum"))),
                _("Nur das Jahr oder das ganze Datum auf den Schildern"))
        auswahl(_("Vornamen:"), "vornamen", (("alle", _("alle Vornamen")),
                                              ("ruf", _("Rufname"))),
                _("Alle Vornamen oder nur den Rufnamen zeigen"))
        haken(_("Geburtsort anzeigen"), "geburtsort",
              _("Geburtsort unter dem Geburtsdatum auf den Schildern"))
        schrift(_("Schrift der Schilde:"), "schrift",
                _("Schriftart für Namen und Daten auf den Schildern"))

        # --- Stamm und Wuchs ---------------------------------------------
        ueberschrift(_("Stamm und Wuchs"))
        schieber(_("Wuchs:"), "knorrig", 0, 2, 0.1,
                 ((0, _("fast akkurat")), (2, _("sehr knorrig"))),
                 _("Wie unregelmäßig Stamm und Äste wachsen"), 1)
        schieber(_("Erste Äste:"), "ast_start", 0, 12, 0.1,
                 ((0, _("unten")), (12, _("oben"))),
                 _("Wie hoch am Stamm die ersten Äste beginnen"), 1)
        dicker = Gtk.Button(label=_("Stamm und Wurzeln bearbeiten …"))
        dicker.connect("clicked", lambda _b: self.pult.oeffnen())
        neu("", dicker, _("Den Stamm bis zu den ersten Ästen mit der Maus dicker oder dünner ziehen. "
                          "Auch mit einem Rechtsklick auf den Stamm im Bild."))
        schieber(_("Neigung:"), "neigung", -15, 15, 1,
                 ((-15, _("links")), (0, ""), (15, _("rechts"))),
                 _("Neigt den Baum leicht nach links oder rechts"), 0)
        auswahl(_("Neigen:"), "neigen", (("baum", _("ganzer Baum")),
                                          ("stamm", _("nur der Stamm"))),
                _("Ganzer Baum oder nur der Stamm bis zur ersten Astreihe wird geneigt"))
        schieber(_("Stamm gespalten:"), "spalt", 0, 1, 0.02,
                 ((0, _("kein Spalt")), (1, _("tief gespalten"))),
                 _("Der untere Stamm ist der Länge nach aufgerissen"), 2)
        schieber(_("Größe des Hochzeitsbands:"), "band_groesse", 0.6, 2.5, 0.05,
                 ((0.6, _("klein")), (1, ""), (2.5, _("groß"))),
                 _("Wie groß das Band mit dem Hochzeitsdatum am Stamm ist"), 2)

        # --- Wurzeln und Boden -------------------------------------------
        ueberschrift(_("Wurzeln und Boden"))
        auswahl(_("Wurzeln:"), "wurzel_form",
                (("kraeftig", _("kräftig und knorrig")), ("gedrungen", _("kurz und gedrungen")),
                 ("ausladend", _("weit ausladend")), ("flach", _("flach über dem Boden")),
                 ("fein", _("viele feine Wurzeln"))),
                _("Wie die Wurzeln am Fuß der Eiche wachsen. Eine andere Form ersetzt "
                  "selbst bearbeitete Wurzeln."))
        eigene = Gtk.Button(label=_("Stamm und Wurzeln bearbeiten …"))
        eigene.connect("clicked", lambda _b: self.pult.oeffnen())
        neu("", eigene, _("Wurzeln mit der Maus länger ziehen, breiter machen, verzweigen oder entfernen. "
                          "Auch mit einem Rechtsklick auf eine Wurzel im Bild."))
        schieber(_("Gras am Fuß:"), "gras", 0, 2, 0.1,
                 ((0, _("kein")), (2, _("üppig"))),
                 _("Wie viel Gras am Fuß der Eiche wächst"), 1)

        # --- Banner ------------------------------------------------------
        ueberschrift(_("Familienbanner"))
        auswahl(_("Banner:"), "banner_pos", (("unten", _("unten")), ("oben", _("oben"))),
                _("Ob das Banner mit dem Familiennamen unter oder über dem Baum steht"))
        band = auswahl(_("Bannerform:"), "banner_form", self._bannerformen(),
                _("Ein Band, eine japanische Form oder ein Zierschild"))
        schieber(_("Größe des Banners:"), "banner_groesse", 0.4, 2.5, 0.05,
                 ((0.4, _("klein")), (1, ""), (2.5, _("groß"))),
                 _("Wie groß das Banner mit der Überschrift ist, samt Schrift. "
                   "Auch mit einem Rechtsklick auf das Banner einstellbar."), 2)
        biegung = schieber(_("Biegung des Banners:"), "banner_biegung", -1, 1, 0.05,
                 ((-1, _("nach unten")), (0, ""), (1, _("nach oben"))),
                 _("Wölbt die Mitte des Banners nach oben oder lässt sie nach unten durchhängen; "
                   "die Schrift folgt der Biegung"), 2)
        eintrag = Gtk.Entry()
        eintrag.set_text(self.werte["banner_text"])
        eintrag.set_placeholder_text(_("Stammbaum der Familie …"))
        eintrag.set_width_chars(28)
        eintrag.connect("activate", lambda w: self._setze("banner_text", w.get_text()))
        eintrag.connect("focus-out-event",
                        lambda w, e: self._setze("banner_text", w.get_text()) and False)
        neu(_("Banner-Text:"), eintrag,
            _("Eigener Text im Banner. Leer lassen für „Stammbaum der Familie …“"))
        nur_wenn(band, lambda: not eichenbaum_kartusche.ist_tafel(band.get_active_id() or ""), [biegung])
        jahre = haken(_("Zeitraum im Banner"), "zeitraum",
              _("Zeigt unter dem Text die Jahre vom ältesten bis zum jüngsten Eintrag"))
        schrift(_("Schrift der Überschrift:"), "schrift_banner", _("Schriftart des Textes im Banner"))
        unten = schrift(_("Schrift des Zeitraums:"), "schrift_banner_unter",
                        _("Schriftart der Jahreszahlen im Banner"))
        nur_wenn(jahre, jahre.get_active, [unten])

        # --- Fotos -------------------------------------------------------
        ueberschrift(_("Fotos"))
        self._foto_liste = Gtk.Grid(column_spacing=6, row_spacing=4)
        self._foto_liste.set_margin_start(12)
        grid.attach(self._foto_liste, 0, zeile[0], 2, 1)
        zeile[0] += 1
        self._foto_liste_fuellen()
        auswahl(_("Bilderrahmen:"), "foto_rahmen",
                (("gold", _("Gold, verziert")), ("holz", _("Eichenholz")),
                 ("silber", _("Silber")), ("schwarz", _("Schlicht, dunkel")),
                 ("oval", _("Oval, Gold")), ("keiner", _("Kein Rahmen"))),
                _("Rahmen um die Fotos neben dem Baum"))
        schieber(_("Überblenden:"), "foto_blende", 0, 2, 0.05,
                 ((0, _("scharf")), (2, _("weich"))),
                 _("Wie weich das Foto zu den Seiten hin in den Hintergrund übergeht"), 2)

        # --- Platz auf dem Blatt -----------------------------------------
        ueberschrift(_("Platz auf dem Blatt"))
        schieber(_("Baum seitlich:"), "blatt_x", -1, 1, 0.05,
                 ((-1, _("links")), (0, ""), (1, _("rechts"))),
                 _("Rückt den Stammbaum auf dem Blatt nach links oder rechts. "
                   "Geht auch mit der Maus: den Stamm anfassen und ziehen."), 2)
        schieber(_("Baum in der Höhe:"), "blatt_y", -1, 1, 0.05,
                 ((-1, _("unten")), (0, ""), (1, _("oben"))),
                 _("Rückt den Stammbaum auf dem Blatt nach unten oder oben"), 2)
        schieber(_("Freier Rand:"), "blatt_rand", 0, 1, 0.05,
                 ((0, _("schmal")), (1, _("breit"))),
                 _("Zusätzlicher Platz rings um den Stammbaum"), 2)

        # --- Hintergrund -------------------------------------------------
        ueberschrift(_("Hintergrund und Rahmen"))
        grund = auswahl(_("Hintergrund:"), "hintergrund", self._hintergruende(),
                _("Fläche hinter dem Baum. Bei „kein Hintergrund“ bleibt sie leer; als Bild (PNG) "
                  "gespeichert ist sie durchsichtig."))
        wechseln = Gtk.Button(label=_("Hintergrundbild …"))
        wechseln.connect("clicked", lambda _b: self._hintergrund_einstellungen())
        neu("", wechseln, _("Eigenes Bild oder Foto als Hintergrund wählen, aufhellen und verschieben. "
                            "Auch mit einem Rechtsklick auf eine freie Stelle im Bild."))
        ziehen = Gtk.Button(label=_("Hintergrundbild mit der Maus anpassen …"))
        ziehen.connect("clicked", lambda _b: self._bild_anpassen())
        neu("", ziehen, _("Das Hintergrundbild an den Ecken anpacken und größer oder kleiner ziehen oder "
                          "verschieben. Auch mit einem Rechtsklick auf eine freie Stelle im Bild."))
        schieber(_("Bildgröße:"), "hintergrund_groesse", 0.2, 3, 0.05,
                 ((0.2, _("klein")), (1, _("füllt das Blatt")), (3, _("groß"))),
                 _("Größe des Hintergrundbildes, unabhängig vom Baum. Ist es kleiner als das Blatt, "
                   "läuft es am Rand weich aus. Wirkt bei Fotos und eigenen Bildern."), 2)
        angleichen = schieber(_("Farben an Hintergrund anpassen:"), "angleichen", 0, 1, 0.05,
                 ((0, _("gar nicht")), (1, _("stark"))),
                 _("Laub und Holz nähern sich dem Farbton und der Helligkeit des Hintergrundbildes an. "
                   "Schilder und Schrift bleiben, wie sie sind. Wirkt nur mit einem Hintergrundbild und "
                   "nicht bei Baumarten, die nur aus ein, zwei Farbtönen bestehen."), 2)
        farbig = (self.werte.get("baumart") or "eiche") in zeichnen.eichenbaum_kunst.ANGLEICHBAR
        nur_wenn(grund, lambda: farbig and grund.get_active_id() not in ("weiss", "keiner"), [angleichen])
        haken(_("Rahmen"), "rahmen", _("Zierrahmen um das ganze Bild"))
        # Mausrad über Reglern und Auswahllisten: nur blättern, nichts verstellen
        def rad(_w, ev):
            adj = rollen.get_vadjustment()
            schritt = max(30.0, adj.get_page_size() * 0.12)
            ok, _dx, dy = ev.get_scroll_deltas()
            if not ok:
                dy = {Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(ev.direction, 0)
            wert = adj.get_value() + dy * schritt
            adj.set_value(max(adj.get_lower(), min(adj.get_upper() - adj.get_page_size(), wert)))
            return True

        def alle(w):
            if isinstance(w, (Gtk.Scale, Gtk.ComboBox, Gtk.SpinButton)):
                w.connect("scroll-event", rad)
            if isinstance(w, Gtk.Container):
                for kind in w.get_children():
                    alle(kind)
        alle(grid)
        grid.show_all()
        return pop

    @staticmethod
    def _bilderfilter():
        f = Gtk.FileFilter()
        f.set_name(_("Bilder"))
        for muster in ("*.jpg", "*.jpeg", "*.png", "*.tif", "*.tiff", "*.bmp", "*.gif", "*.webp",
                       "*.JPG", "*.JPEG", "*.PNG", "*.TIF", "*.TIFF"):
            f.add_pattern(muster)
        return f

    def _foto_liste_fuellen(self):
        """Foto 1, 2, 3 … im Reiter Gestaltung, darunter „Foto hinzufügen …“."""
        liste = getattr(self, "_foto_liste", None)
        if liste is None:
            return False
        for kind in liste.get_children():
            kind.destroy()
        n = 0
        for n, pfad in enumerate(self.werte.get("fotos") or [], 1):
            da = os.path.isfile(pfad)
            name = Gtk.Label(label=os.path.basename(pfad) if da else _("Datei nicht gefunden"), xalign=0)
            name.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
            name.set_width_chars(16)
            name.set_max_width_chars(16)
            name.set_hexpand(True)
            name.set_tooltip_text(pfad)
            ein = Gtk.Button(label=_("Einstellungen …"))
            ein.set_sensitive(da)
            ein.set_tooltip_text(_("Titel, Rahmen und Überblenden nur für dieses Foto"))
            ein.connect("clicked", lambda _b, p=pfad: self._foto_einstellen(p))
            weg = Gtk.Button(label=_("Entfernen"))
            weg.connect("clicked", lambda _b, p=pfad: self._foto_entfernen(p))
            for spalte, w in enumerate((Gtk.Label(label=_("Foto %d") % n + ":", xalign=0), name, ein, weg)):
                liste.attach(w, spalte, n - 1, 1, 1)
        dazu = Gtk.Button(label=_("Foto hinzufügen …"))
        dazu.set_tooltip_text(_("Geht auch mit einem Rechtsklick auf eine freie Stelle im Bild. "
                                "Jedes Foto lässt sich im Bild mit der Maus verschieben."))
        dazu.connect("clicked", lambda _b: self._fotos_hinzufuegen())
        liste.attach(dazu, 0, n, 4, 1)
        liste.show_all()
        return False

    def _fotos_auswahl(self):
        dlg = Gtk.FileChooserDialog(title=_("Fotos auswählen"),
                                    parent=self.uistate.window,
                                    action=Gtk.FileChooserAction.OPEN)
        dlg.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL,
                        _("Öffnen"), Gtk.ResponseType.OK)
        dlg.set_select_multiple(True)
        dlg.add_filter(self._bilderfilter())
        antwort = dlg.run()
        dateien = list(dlg.get_filenames()) if antwort == Gtk.ResponseType.OK else []
        dlg.destroy()
        return dateien

    def _fotos_hinzufuegen(self, punkt=None):
        """Fotos auswählen und ins Bild setzen; punkt: angeklickte Stelle."""
        gewaehlt = self._fotos_auswahl()
        liste = list(self.werte.get("fotos") or [])
        dazu = [p for p in dict.fromkeys(gewaehlt) if p not in liste]
        if gewaehlt and not dazu:
            from gramps.gui.dialog import OkDialog
            OkDialog(_("Dieses Foto ist schon im Bild."), parent=self.uistate.window)
        if not dazu:
            return
        info = dict(self.werte.get("foto_info") or {})
        seiten = [(info.get(p) or {}).get("seite") for p in liste if not (info.get(p) or {}).get("frei")]
        for p in dazu:
            seite = "links" if seiten.count("links") <= seiten.count("rechts") else "rechts"
            seiten.append(seite)
            info[p] = dict(info.get(p) or {}, seite=seite, dx=0.0, dy=0.0, frei=punkt is not None)
        if punkt is not None and self.plan is not None:
            platz = zeichnen.fotos_plaetze(self.plan, self.stil, liste + dazu, info)
            x0, y0, x1, y1 = self.plan.bbox
            for n, p in enumerate(q for q in dazu if q in platz):
                f = platz[p]
                x = max(x0 + 60, min(x1 - 60 - f["w"], punkt[0] - f["w"] / 2 + 60 * n))
                y = max(y0 + 60, min(y1 - 110 - f["h"], punkt[1] - f["h"] / 2 + 60 * n))
                info[p].update(dx=x - f["bx"], dy=y - f["by"])
        self._fotos_setze(liste + dazu, info)

    def _fotos_setze(self, liste, info):
        """Neue Liste der Fotos. Von Hand verschobene Fotos bleiben stehen,
        auch wenn die übrigen neu untereinander gerückt werden."""
        if self.plan is not None:
            neu = zeichnen.fotos_plaetze(self.plan, self.stil, liste, info)
            for f in self.plan.fotos:
                e, n = info.get(f["pfad"]) or {}, neu.get(f["pfad"])
                if n and (e.get("dx") or e.get("dy")):
                    info[f["pfad"]] = dict(e, dx=e.get("dx", 0.0) + f["bx"] - n["bx"],
                                           dy=e.get("dy", 0.0) + f["by"] - n["by"])
        self._setze("foto_info", info)
        self._setze("fotos", liste)
        GLib.idle_add(self._foto_liste_fuellen)

    @staticmethod
    def _schriftknopf(familie):
        """Knopf, der die Auswahl der Schriftart öffnet (ohne Größe)."""
        fb = Gtk.FontButton()
        fb.set_font(familie + " 12")
        fb.set_show_size(False)
        try:
            fb.set_level(Gtk.FontChooserLevel.FAMILY)
        except Exception:
            pass
        return fb

    @staticmethod
    def _schriftart(fb):
        desc = fb.get_font_desc()
        return desc.get_family() if desc else None

    def _schrift(self, fb, key):
        fam = self._schriftart(fb)
        if fam:
            self._setze(key, fam)

    # --- Einstellungen ändern -----------------------------------------------

    # Einstellungen, die bestimmen, welche Personen im Baum stehen; alle
    # anderen betreffen nur das Aussehen (dann kein neues Einlesen nötig)
    DATEN_SCHLUESSEL = ("stammvater", "endperson", "datum", "vornamen", "ast_generationen",
                        "krone_generationen", "toechter", "toechter_kinder", "partner")

    def _setze(self, key, wert):
        if self.werte.get(key) == wert:
            return False
        self.werte[key] = wert
        if key == "banner_pos":              # neuer Platz: Verschiebung vergessen
            self.werte["banner_x"] = self.werte["banner_y"] = 0.0
        if key == "wurzel_form" and self.werte.get("wurzeln"):
            if self.pult is not None:
                self.pult.sichern()
            self.werte["wurzeln"] = []
        if key in self.DATEN_SCHLUESSEL:
            self._baum = None
        # Regler melden beim Ziehen viele Zwischenwerte: erst nach einer
        # kurzen Ruhepause neu aufbauen, sonst stockt die Bedienung
        if getattr(self, "_setze_id", None):
            GLib.source_remove(self._setze_id)
        self._setze_id = GLib.timeout_add(260, self._setze_jetzt)
        return False

    def _zeige_nachweis(self):
        """Urheber der Hintergrundfotos neben der Baumart nennen."""
        fotos = eichenbaum_foto.nachweis(self.werte.get("baumart") or "eiche", self.werte.get("hintergrund"))
        if fotos:
            self.nachweis.set_markup("<small>%s</small>" % GLib.markup_escape_text(
                "\n".join([_("Bild: %s") % fotos[0]] + list(fotos[1:]))))
            self.nachweis.set_tooltip_text(_("Urheber der verwendeten Fotos. Mehr dazu steht in der "
                                             "Anleitung (Knopf „Info …“)."))
        self.nachweis.set_visible(bool(fotos))

    def _baumart(self, wahl):
        """Andere Baumart: ihre eigene Gestaltung laden und neu zeichnen."""
        neu = wahl.get_active_id()
        if not neu or not wechsle_baumart(self.werte, neu):
            return
        if getattr(self, "_setze_id", None):
            GLib.source_remove(self._setze_id)
            self._setze_id = None
        speichere_einstellungen(self.werte)
        self._zeige_nachweis()
        # die Regler zeigen jetzt die Werte der neuen Baumart
        self._regler_neu()
        self.neu_aufbauen(einpassen=False)

    def _regler_neu(self):
        """Den Reiter Gestaltung mit den jetzigen Werten neu aufbauen."""
        alt = self.knopf_gestaltung.get_popover()
        self.knopf_gestaltung.set_popover(self._gestaltung())
        if alt is not None:
            alt.destroy()

    def _setze_jetzt(self):
        self._setze_id = None
        speichere_einstellungen(self.werte)
        self._zeige_nachweis()
        self._nur_gestaltung = True
        try:
            self.neu_aufbauen(einpassen=False)
        finally:
            self._nur_gestaltung = False
        return False

    def _spin(self, spin, key):
        self._setze(key, int(spin.get_value()))

    def _stammvater_waehlen(self, _knopf):
        from gramps.gui.selectors import SelectorFactory
        sel = SelectorFactory("Person")(self.dbstate, self.uistate, [], _("Stammvater wählen"))
        person = sel.run()
        if person:
            self._setze_passend("stammvater", person)

    def _setze_passend(self, key, person):
        """Setzt Stammvater oder Endperson. Passt die andere Person nicht
        dazu (keine männliche Linie), wird sie passend gemacht: zu einem
        neuen Stammvater erst die längste Linie; danach klappt das Menü mit
        seinen Nachkommen auf."""
        db = self.dbstate.db
        h = person.get_handle()
        quelle = daten.GrampsQuelle(db)
        if key == "stammvater":
            ende = self._person_id(self.werte.get("endperson")) or self.get_active()
            linie = daten.mannesstamm(quelle, h)
            if ende != h and ende not in [e[0] for e in linie]:
                ende = max(linie, key=lambda e: e[1])[0] if linie else h
            self.werte["endperson"] = db.get_person_from_handle(ende).get_gramps_id()
        else:
            start = self._person_id(self.werte.get("stammvater"))
            try:
                if start:
                    daten.stammlinie(quelle, start, h)
            except daten.Fehler:
                neu = stammvater_suchen(db, h)
                self.werte["stammvater"] = db.get_person_from_handle(neu).get_gramps_id()
        self.werte[key] = person.get_gramps_id()
        speichere_einstellungen(self.werte)
        self.neu_aufbauen(einpassen=True)
        if key == "stammvater":
            GLib.idle_add(lambda: self._ende_menue(leer_zeigen=False) and False)

    # --- Endperson: Aufklappmenü mit den Nachkommen des Stammvaters -------

    def _ende_menue(self, _knopf=None, leer_zeigen=True):
        db = self.dbstate.db
        if db is None or not db.is_open():
            return
        ende = self._person_id(self.werte.get("endperson")) or self.get_active()
        start = self._person_id(self.werte.get("stammvater"))
        if not start and ende:
            start = stammvater_suchen(db, ende)
        if not start:
            return
        quelle = daten.GrampsQuelle(db, datum=self.werte["datum"])
        liste = daten.mannesstamm(quelle, start)
        if not liste and not leer_zeigen:
            return
        self._ende_klappe = self._ende_liste(quelle, start, liste, ende)
        self._ende_klappe.popup()

    def _ende_liste(self, quelle, start, liste, bisher):
        def name(h):
            m = quelle.person(h)
            return ("%s %s" % (m.vorname, m.nachname)).strip() or "?"

        klappe = Gtk.Popover.new(self.knopf_ende)
        klappe.set_position(Gtk.PositionType.BOTTOM)
        # erst nach dem Zuklappen wegräumen, nicht mittendrin
        klappe.connect("closed", lambda w: GLib.idle_add(lambda: w.destroy() and False))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_border_width(8)
        klappe.add(box)
        if not liste:
            box.pack_start(Gtk.Label(label=_("Von %s sind keine Söhne bekannt.") % name(start)),
                           False, False, 0)
            box.show_all()
            return klappe
        zeile = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        suche = Gtk.SearchEntry()
        suche.set_placeholder_text(_("Name oder Jahr"))
        zeile.pack_start(suche, True, True, 0)
        letzte = Gtk.CheckButton(label=_("nur die Letzten jeder Linie"))
        letzte.set_tooltip_text(_("Nur Männer zeigen, von denen keine Söhne bekannt sind"))
        zeile.pack_start(letzte, False, False, 0)
        box.pack_start(zeile, False, False, 0)

        # Handle, Generation, Name, Geburt, Tod, Vater, Letzter, Jahr, Suchtext
        daten_liste = Gtk.ListStore(str, int, str, str, str, str, bool, int, str)
        # die längsten Linien zuerst, sonst nach dem Geburtsjahr
        for h, gen, vater, ende in sorted(
                liste, key=lambda e: (-e[1], quelle.person(e[0]).jahr or 9999)):
            m = quelle.person(h)
            daten_liste.append([h, gen, name(h), m.geburt, m.tod, name(vater), ende, m.jahr or 0,
                                " ".join((name(h), m.geburt, m.tod, m.gramps_id)).lower()])
        gefiltert = daten_liste.filter_new()

        def zeigen(modell, i, _d=None):
            if letzte.get_active() and not modell[i][6]:
                return False
            return all(w in modell[i][8] for w in suche.get_text().lower().split())
        gefiltert.set_visible_func(zeigen)
        sortiert = Gtk.TreeModelSort(model=gefiltert)
        tabelle = Gtk.TreeView(model=sortiert)
        tabelle.set_enable_search(False)
        for titel, spalte, ordnung, breit in ((_("Name"), 2, 2, True),
                                              (_("Geburt"), 3, 7, False), (_("Tod"), 4, None, False),
                                              (_("Vater"), 5, 5, True), (_("Generation"), 1, 1, False)):
            r = Gtk.CellRendererText()
            if breit:
                r.set_property("ellipsize", Pango.EllipsizeMode.END)
            c = Gtk.TreeViewColumn(titel, r, text=spalte)
            c.set_expand(breit)
            c.set_resizable(True)
            if ordnung is not None:
                c.set_sort_column_id(ordnung)
            tabelle.append_column(c)
        rollen = Gtk.ScrolledWindow()
        rollen.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        rollen.set_shadow_type(Gtk.ShadowType.IN)
        # so hoch wie die Liste, höchstens aber bis zum unteren Fensterrand
        platz = self.scroll.get_allocated_height() - 110
        rollen.set_propagate_natural_height(True)
        rollen.set_max_content_height(max(160, min(520, platz)))
        rollen.set_min_content_height(min(rollen.get_max_content_height(), 28 * (len(liste) + 1)))
        rollen.set_size_request(min(720, max(420, self.scroll.get_allocated_width() - 40)), -1)
        rollen.add(tabelle)
        box.pack_start(rollen, True, True, 0)
        auswahl = tabelle.get_selection()

        def gewaehlt():
            modell, i = auswahl.get_selected()
            return modell[i][0] if i is not None else None

        def markiere(h):
            """Zeile dieser Person wählen, sonst die oberste."""
            ziel = None
            for r in sortiert:
                if ziel is None or r[0] == h:
                    ziel = r.path
                if r[0] == h:
                    break
            if ziel is not None:
                auswahl.select_path(ziel)
                tabelle.scroll_to_cell(ziel, None, True, 0.4, 0)

        def neu(*_a):
            h = gewaehlt()
            gefiltert.refilter()
            markiere(h)
        def nimm(_w, pfad=None, _spalte=None):
            h = sortiert[pfad][0] if pfad is not None else gewaehlt()
            klappe.popdown()
            if h is not None:
                self._setze_passend("endperson", self.dbstate.db.get_person_from_handle(h))
        suche.connect("search-changed", neu)
        suche.connect("activate", nimm)
        letzte.connect("toggled", neu)
        tabelle.set_activate_on_single_click(True)
        tabelle.connect("row-activated", nimm)
        markiere(bisher)
        klappe.teile = (suche, letzte, tabelle)
        box.show_all()
        return klappe

    def _aktive_person(self, _knopf=None):
        h = self.get_active()
        if not h:
            return
        db = self.dbstate.db
        p = db.get_person_from_handle(h)
        start = db.get_person_from_handle(stammvater_suchen(db, h))
        self.werte["endperson"] = p.get_gramps_id()
        self.werte["stammvater"] = start.get_gramps_id()
        speichere_einstellungen(self.werte)
        self.neu_aufbauen(einpassen=True)

    # --- Baum aufbauen ----------------------------------------------------

    def _person_id(self, gid):
        if not gid:
            return None
        p = self.dbstate.db.get_person_from_gramps_id(gid)
        return p.get_handle() if p else None

    def _anker(self, plan):
        """Feste Punkte im Baum: jedes Schild und der Fuß des Stamms."""
        punkte, zahl = {}, {}
        for t in plan.schilde:
            h = t[4].handle
            zahl[h] = zahl.get(h, 0) + 1     # manche Personen stehen mehrfach im Baum
            punkte[h, zahl[h]] = (t[0] + t[2] / 2, t[1] + t[3] / 2)
        punkte["fuss"] = (plan.stamm_mitte(plan.y_boden), plan.y_boden)
        return punkte

    def _ist_eingepasst(self):
        """Zeigt das Fenster gerade den ganzen Baum?"""
        if self.plan is None or self.zoom is None:
            return True
        x0, y0, x1, y1 = self.plan.bbox
        b, h = (a.get_page_size() for a in (self.scroll.get_hadjustment(), self.scroll.get_vadjustment()))
        z = max(ZOOM_MIN, min(ZOOM_MAX, min((b - 4) / (x1 - x0), (h - 4) / (y1 - y0))))
        return abs(self.zoom / z - 1) < 0.02

    def neu_aufbauen(self, einpassen=None, festhalten=True):
        """Baut das Bild neu auf. einpassen=None: Der Ausschnitt bleibt, wie
        er ist; nur ein anderer Baum wird ganz gezeigt."""
        if not hasattr(self, "flaeche") or self._baut:
            return
        ha, va = self.scroll.get_hadjustment(), self.scroll.get_vadjustment()
        vorher, wer = self.plan, getattr(self, "_wer", None)
        ganz = self._ist_eingepasst()
        blick = ha.get_value(), va.get_value()
        self._baut = True
        try:
            self._aufbauen()
        except Exception:
            LOG.error("Eichen-Stammbaum", exc_info=True)
            self.plan = None
            self.meldung = _("Beim Zeichnen ist ein Fehler aufgetreten (Einzelheiten in der Konsole).")
        finally:
            self._baut = False
        if einpassen is None:
            einpassen = wer is None or wer != getattr(self, "_wer", None)
        z = self.zoom
        c = self.cache if self.cache is not None else getattr(self, "_altbild", None)
        self._altbild = None
        weg = None
        if vorher is None or self.plan is None or not z:
            pass
        elif not einpassen and ganz and vorher.bbox != self.plan.bbox and not (self.pult and self.pult.aktiv):
            einpassen = festhalten             # der ganze Baum war zu sehen: das bleibt so
        elif not einpassen and festhalten:
            weg = self._ausschnitt_halten(vorher, z, blick, ha, va)
        # bis das neue Bild fertig ist, das alte als Vorschau zeigen
        if weg is not None and c is not None and c[0] == z:
            self._altbild = (c[0], c[1] + weg[0], c[2] + weg[1]) + tuple(c[3:])
        self.uebersicht = None
        self._ablage = self._baum_zug = None
        self.cache = None
        self._banner_ganz = None
        if einpassen:
            self.zoom = None
            self._banner_scharf = None
            # gleich hier, nicht erst beim Zeichnen: dort überhört GTK die neue
            # Größe, und ein kleiner Baum klebt am linken Rand
            self._einpassen()
        if self.zoom is None or not einpassen:
            self._groesse_setzen()
        self.flaeche.queue_draw()

    def _ausschnitt_halten(self, vorher, z, blick, ha, va):
        """Nach einer Änderung liegt dieselbe Stelle des Baums wieder unter
        der Bildmitte. Liefert, um wie viel das Bild dafür gerückt ist."""
        alt, neu = self._anker(vorher), self._anker(self.plan)
        (ax, ay), (nx, ny) = vorher.bbox[:2], self.plan.bbox[:2]
        mx = (blick[0] + ha.get_page_size() / 2) / z + ax
        my = (blick[1] + va.get_page_size() / 2) / z + ay
        gleich = [k for k in alt if k in neu]
        k = min(gleich, key=lambda k: math.hypot(alt[k][0] - mx, alt[k][1] - my))
        dx = ((neu[k][0] - nx) - (alt[k][0] - ax)) * z
        dy = ((neu[k][1] - ny) - (alt[k][1] - ay)) * z
        ziel = blick[0] + dx, blick[1] + dy

        def rollen():
            x0, y0, x1, y1 = self.plan.bbox if self.plan is not None else (0, 0, 0, 0)
            for a, wert, laenge in ((ha, ziel[0], x1 - x0), (va, ziel[1], y1 - y0)):
                a.set_upper(max(a.get_page_size(), int(laenge * z) + 1))
                a.set_value(max(0, min(wert, a.get_upper() - a.get_page_size())))
            return False
        rollen()
        if abs(dx) > 0.5 or abs(dy) > 0.5:
            plan = self.plan                 # noch einmal, wenn das Fenster die neue Größe kennt
            GLib.idle_add(lambda: self.plan is plan and self.zoom == z
                          and not getattr(self, "_ziehen", None) and rollen())
        return dx, dy

    def _aufbauen(self):
        db = self.dbstate.db
        self.plan = self._wer = None
        self._schwebe = None
        self.meldung = ""
        if db is None or not db.is_open():
            self.meldung = _("Kein Stammbaum geöffnet.")
            self._knoepfe(None, None)
            return
        w = self.werte
        ende = self._person_id(w.get("endperson")) or self.get_active()
        if not ende:
            self.meldung = _("Bitte eine Person wählen.")
            self._knoepfe(None, None)
            return
        start = self._person_id(w.get("stammvater"))
        if not start:
            start = stammvater_suchen(db, ende)
        self._wer = (start, ende)
        quelle = daten.GrampsQuelle(db, datum=w["datum"], vornamen=w["vornamen"])
        self._knoepfe(quelle.person(start), quelle.person(ende))
        schluessel = (start, ende) + tuple(repr(w.get(k)) for k in self.DATEN_SCHLUESSEL)
        alt = getattr(self, "_baum", None)
        if getattr(self, "_nur_gestaltung", False) and alt and alt[0] == schluessel:
            # nur das Aussehen hat sich geändert: Personen nicht neu einlesen
            self._fertig_aufbauen(alt[1], alt[2])
            return
        einst = daten.Einstellungen(
            ast_generationen=int(w["ast_generationen"]),
            krone_generationen=int(w["krone_generationen"]),
            toechter=bool(w["toechter"]), toechter_kinder=bool(w["toechter_kinder"]),
            partner=bool(w["partner"]))
        try:
            stamm, info = daten.baue_baum(quelle, start, ende, einst)
        except daten.Fehler:
            self.info.set_text("")
            self.meldung = _("Die Endperson stammt nicht in männlicher Linie vom Stammvater ab. "
                             "Bitte Stammvater oder Endperson ändern.")
            return
        self._baum = (schluessel, stamm, info)
        self._fertig_aufbauen(stamm, info)

    def _fertig_aufbauen(self, stamm, info):
        w = self.werte
        sv = stamm[0].mensch
        familie = sv.nachname
        titel = w["banner_text"].strip() or (_("Stammbaum der Familie %s") % familie)
        unter = ""
        if w["zeitraum"]:
            jahre = [k.mensch.jahr for k in stamm if k.mensch.jahr]
            if jahre:
                unter = "%d – %d" % (min(jahre), max(jahre)) if min(jahre) < max(jahre) else str(jahre[0])
        self.stil = zeichnen.Stil(
            art=w.get("baumart") or "eiche",
            form=(w["form"] if w["form"] != "wappen" else "wappen_%s_%s_%s" % (
                w["wappen_farbe"], w["wappen_muster"], w["wappen_umriss"])),
            laub=int(w["laub"]), jahreszeit=w["jahreszeit"],
            hintergrund=w["hintergrund"], hintergrund_bild=w["hintergrund_bild"],
            hintergrund_hell=float(w["hintergrund_hell"]), hintergrund_lage=float(w["hintergrund_lage"]),
            hintergrund_hoch=w["hintergrund_hoch"], hintergrund_groesse=float(w["hintergrund_groesse"]),
            angleichen=float(w["angleichen"]),
            blatt_x=float(w["blatt_x"]), blatt_y=float(w["blatt_y"]), blatt_rand=float(w["blatt_rand"]),
            rahmen=bool(w["rahmen"]), geburtsort=bool(w.get("geburtsort", True)),
            banner_pos=w["banner_pos"], banner_form=w["banner_form"],
            banner_groesse=float(w["banner_groesse"]), banner_biegung=float(w["banner_biegung"]),
            banner_x=float(w["banner_x"]), banner_y=float(w["banner_y"]),
            wurzel_form=w.get("wurzel_form", "kraeftig"), wurzeln=w.get("wurzeln") or [],
            neigung=float(w["neigung"]), neigen=w["neigen"], spalt=float(w["spalt"]), gras=float(w["gras"]), eicheln=float(w["eicheln"]),
            blatt_groesse=float(w["blatt_groesse"]), eichel_groesse=float(w["eichel_groesse"]),
            band_groesse=float(w["band_groesse"]), krone_form=w["krone_form"],
            krone_hoehe=float(w["krone_hoehe"]),
            fotos=list(w["fotos"] or []),
            foto_rahmen=w["foto_rahmen"], foto_blende=float(w["foto_blende"]),
            foto_info=dict(w["foto_info"] or {}),
            banner_text=titel, banner_unter=unter,
            schrift=w["schrift"], schrift_banner=w["schrift_banner"],
            schrift_banner_unter=w["schrift_banner_unter"],
            banner_titel_groesse=float(w["banner_titel_groesse"]),
            banner_unter_groesse=float(w["banner_unter_groesse"]),
            familienname=familie, ausgeglichen=bool(w["ausgeglichen"]),
            stamm_dicke=w["stamm_dicke"], ast_start=float(w["ast_start"]),
            schild_groesse=float(w["schild_groesse"]),
            knorrig=float(w["knorrig"]))
        self.plan = zeichnen.anordnen(stamm, self.stil)
        text = _("%d Personen, %d Generationen am Stamm") % (info["personen"], len(stamm))
        if info["gekappt"]:
            text += " – " + _("zu viele Personen, nicht alle gezeigt")
        self.info.set_text(text)

    def _knoepfe(self, start, ende):
        def name(m):
            if m is None:
                return "…"
            return ("%s %s" % (m.vorname, m.nachname)).strip() or "?"
        self.knopf_start.set_label(name(start))
        self.name_ende.set_text(name(ende))
        if start is None:
            self.info.set_text("")

    # --- Zeichnen ---------------------------------------------------------

    def _groesse(self, *_a):
        if self.zoom is None and self.plan is not None:
            self._einpassen()

    def _einpassen(self):
        if self.plan is None:
            return
        alloc = self.scroll.get_allocation()
        if alloc.width < 20 or alloc.height < 20:
            return
        x0, y0, x1, y1 = self.plan.bbox
        z = min((alloc.width - 4) / (x1 - x0), (alloc.height - 4) / (y1 - y0))
        self.zoom = max(ZOOM_MIN, min(ZOOM_MAX, z))
        self.cache = None
        self._groesse_setzen()
        self.flaeche.queue_draw()

    def _zoom_um(self, faktor, mitte=None):
        if self.plan is None:
            return
        alt = self.zoom or 1.0
        neu = max(ZOOM_MIN, min(ZOOM_MAX, alt * faktor))
        ha, va = self.scroll.get_hadjustment(), self.scroll.get_vadjustment()
        # Rand links und oben, wenn der Baum kleiner ist als das Fenster
        x0, y0, x1, y1 = self.plan.bbox
        ox = max(0, (ha.get_page_size() - (x1 - x0) * alt) / 2)
        oy = max(0, (va.get_page_size() - (y1 - y0) * alt) / 2)
        if mitte is None:
            mitte = (ha.get_value() + ha.get_page_size() / 2 - ox,
                     va.get_value() + va.get_page_size() / 2 - oy)
        fx, fy = mitte[0] / alt, mitte[1] / alt
        sx = mitte[0] + ox - ha.get_value()
        sy = mitte[1] + oy - va.get_value()
        self.zoom = neu
        self._groesse_setzen()
        self._spaeter_scharf()

        def nachher():
            ha.set_value(max(0, fx * neu - sx))
            va.set_value(max(0, fy * neu - sy))
            return False
        GLib.idle_add(nachher)
        self.flaeche.queue_draw()

    def _spaeter_scharf(self):
        """Während gezoomt wird, nur die vorhandenen Bilder vergrößert oder
        verkleinert zeigen; erst nach einer kurzen Pause fein neu zeichnen."""
        if getattr(self, "_scharf_id", None):
            GLib.source_remove(self._scharf_id)
        self._scharf_id = GLib.timeout_add(220, self._scharf)

    def _scharf(self):
        self._scharf_id = None
        self.flaeche.queue_draw()
        return False

    def _auftrag_starten(self, z, sx, sy, sw, sh):
        """Merkt vor, welcher Ausschnitt scharf gezeichnet werden soll. Das
        Zeichnen läuft in einem eigenen Arbeitsgang neben der Bedienung."""
        x0, y0, x1, y1 = self.plan.bbox
        gesamt_w, gesamt_h = (x1 - x0) * z, (y1 - y0) * z
        # kleiner Vorratsrand fürs Verschieben (großer Rand kostet viel Zeit)
        rx = max(0, sx - sw * 0.25)
        ry = max(0, sy - sh * 0.25)
        rw = max(1, int(min(gesamt_w - rx, sw * 1.5)) + 1)
        rh = max(1, int(min(gesamt_h - ry, sh * 1.5)) + 1)
        if getattr(self.plan, "ohne_banner", None) is None:
            self.plan.ohne_banner = copy.copy(self.plan)
            self.plan.ohne_banner.banner = None
        self._auftrag = {"z": z, "banner": None, "mitte": self.plan.banner[:2], "rx": rx, "ry": ry, "rw": rw, "rh": rh,
                         "plan": self.plan, "stil": self.stil, "surf": None,
                         "ganz": rx <= 0 and ry <= 0 and rw >= gesamt_w - 1 and rh >= gesamt_h - 1}
        if getattr(self, "_arbeiter", None) is None:
            self._arbeit_beginnen(self._auftrag)

    def _arbeit_beginnen(self, a):
        import threading
        self._arbeiter = a

        def arbeit():
            try:
                surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, a["rw"], a["rh"])
                ctx = cairo.Context(surf)
                ctx.rectangle(0, 0, a["rw"], a["rh"])
                ctx.clip()
                ctx.translate(-a["rx"], -a["ry"])
                ctx.scale(a["z"], a["z"])
                x0, y0, _x1, _y1 = a["plan"].bbox
                ctx.translate(-x0, -y0)
                if a["stil"].hintergrund == "keiner":     # im Fenster weißes Papier
                    ctx.set_source_rgb(1, 1, 1)
                    ctx.paint()
                zeichnen.zeichne(ctx, a["plan"].ohne_banner, a["stil"], fotos=False)
                surf.flush()
                self._banner_bild(a)
                del ctx
                a["surf"] = surf
            except Exception:
                # nicht hier melden: Gramps öffnet bei Fehlern ein Fenster, und
                # das bringt es aus einem Nebenlauf heraus zum Absturz
                a["fehler"] = traceback.format_exc()
            GLib.idle_add(self._arbeit_fertig, a)

        threading.Thread(target=arbeit, daemon=True).start()

    @staticmethod
    def _banner_bild(a):
        """Das Banner als eigenes Bild, soweit es im Ausschnitt liegt."""
        z = a["z"]
        x0, y0, _x1, _y1 = a["plan"].bbox
        l, o, r, u = zeichnen.banner_feld(a["plan"])
        l, o = max(l, x0 + a["rx"] / z), max(o, y0 + a["ry"] / z)
        r, u = min(r, x0 + (a["rx"] + a["rw"]) / z), min(u, y0 + (a["ry"] + a["rh"]) / z)
        if r <= l or u <= o:
            return
        # auf ganze Bildpunkte des Baumbilds legen, sonst wird es unscharf
        px, py = math.floor((l - x0) * z), math.floor((o - y0) * z)
        b, h = int((r - l) * z) + 2, int((u - o) * z) + 2
        bild = cairo.ImageSurface(cairo.FORMAT_ARGB32, b, h)
        ctx = cairo.Context(bild)
        ctx.rectangle(0, 0, b, h)
        ctx.clip()
        ctx.translate(-px, -py)
        ctx.scale(z, z)
        ctx.translate(-x0, -y0)
        eichenbaum_kunst.male_banner(ctx, a["plan"], a["stil"])
        bild.flush()
        a["banner"] = (z, px / z + x0, py / z + y0, bild, a["mitte"])

    def _banner_malen(self, cr, z, tx, ty):
        """Banner an seinem jetzigen Platz; P im Plan liegt bei P * z + (tx, ty)."""
        if self.plan is None or not self.plan.banner:
            return
        scharf, ganz = self._banner_scharf, self._banner_ganz
        for b in ((ganz, scharf) if ganz is not scharf else (scharf,)):
            if b is None:
                continue
            zb, x, y, bild, mitte = b
            cr.save()
            cr.translate((x + self.plan.banner[0] - mitte[0]) * z + tx,
                         (y + self.plan.banner[1] - mitte[1]) * z + ty)
            if abs(zb - z) > 1e-9:
                cr.scale(z / zb, z / zb)
            cr.set_source_surface(bild, 0, 0)
            cr.paint()
            cr.restore()

    def _arbeit_fertig(self, a):
        self._arbeiter = None
        if a.get("fehler"):
            LOG.warning("Eichen-Stammbaum: Zeichnen\n%s", a["fehler"])
        aktuell = getattr(self, "_auftrag", None)
        if a is aktuell and a["surf"] is not None and a["plan"] is self.plan \
                and a["z"] == self.zoom:
            self.cache = (a["z"], a["rx"], a["ry"], a["rw"], a["rh"], a["surf"])
            self._altbild = self._ablage = None
            if self.pult is not None:
                self.pult.bild_fertig()
            if self.bildpult is not None and self.bildpult.aktiv:
                self.bildpult.bild_fertig()
            self._banner_scharf = a["banner"]
            if a["ganz"]:
                self._banner_ganz = a["banner"]
            if a["ganz"] and (getattr(self, "uebersicht", None) is None
                              or a["z"] > self.uebersicht[0]):
                # ganzer Baum im Bild: als Vorschau fürs Zoomen merken
                self.uebersicht = (a["z"], a["surf"])
            self._auftrag = None
        elif aktuell is not None and aktuell is not a:
            # inzwischen wird ein anderer Ausschnitt gebraucht
            self._arbeit_beginnen(aktuell)
        elif a["surf"] is None and a["plan"] is self.plan:
            # misslungen: Meldung zeigen statt es endlos neu zu versuchen
            self._zeichenfehler()
        else:
            self._auftrag = None
        self.flaeche.queue_draw()
        return False

    def _vorschau(self, cr, z):
        """Schnelle Darstellung aus vorhandenen Bildern, skaliert."""
        cr.set_source_rgb(0.85, 0.85, 0.85)
        cr.paint()
        self._bilder_malen(cr, z, self.uebersicht,
                           self.cache if self.cache is not None else getattr(self, "_altbild", None))

    @staticmethod
    def _bilder_malen(cr, z, uebersicht, c):
        if uebersicht is not None:
            zu, surf = uebersicht
            cr.save()
            cr.scale(z / zu, z / zu)
            cr.set_source_surface(surf, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_FAST)
            cr.paint()
            cr.restore()
        if c is not None:
            f = z / c[0]
            cr.save()
            cr.scale(f, f)
            cr.set_source_surface(c[5], c[1], c[2])
            cr.get_source().set_filter(cairo.FILTER_FAST)
            cr.paint()
            cr.restore()

    # --- Baum mit der Maus auf dem Blatt verschieben ----------------------

    def _ganz_sichtbar(self):
        """Ist das ganze Blatt im Fenster zu sehen (nichts zu rollen)?"""
        x0, y0, x1, y1 = self.plan.bbox
        z = self.zoom or 1.0
        return ((x1 - x0) * z <= self.scroll.get_hadjustment().get_page_size() + 3
                and (y1 - y0) * z <= self.scroll.get_vadjustment().get_page_size() + 3)

    def _zug_bilder(self):
        """Die vorhandenen Bilder des Baums mit ihrer Lage im Plan."""
        c = self.cache if self.cache is not None else getattr(self, "_altbild", None)
        if c is None and self.uebersicht is None:
            return self._ablage
        # Farben des Hintergrunds von oben nach unten für den neuen Platz
        z, surf, rx, ry = (self.uebersicht + (0, 0)) if self.uebersicht else (c[0], c[5], c[1], c[2])
        _x0, y0, _x1, _y1 = self.plan.bbox
        daten_b, zeile = surf.get_data(), surf.get_stride()
        spalte, hoch, toene = int(surf.get_width() * 0.04), surf.get_height(), []
        for i in range(13):
            y = int(hoch * (0.03 + 0.94 * i / 12.0))
            b, g, r, a = daten_b[y * zeile + spalte * 4:y * zeile + spalte * 4 + 4]
            toene.append(((y + ry) / z + y0, (r / 255.0, g / 255.0, b / 255.0) if a > 200 else (0.93, 0.93, 0.93)))
        return {"uebersicht": self.uebersicht, "cache": c, "bbox": self.plan.bbox, "toene": toene}

    def _blatt_vorschau(self, cr, bilder, blatt, z, tx, ty, zug=(0.0, 0.0)):
        """Schnelle Vorschau: der Baum auf dem neuen Blatt. Eine Stelle P des
        Plans liegt im Fenster bei P * z + (tx, ty). Fotos und Banner machen
        den Zug des Baums nicht mit."""
        cr.set_source_rgb(0.85, 0.85, 0.85)
        cr.paint()
        x0, y0, x1, y1 = blatt
        cr.save()
        cr.rectangle(x0 * z + tx, y0 * z + ty, (x1 - x0) * z, (y1 - y0) * z)
        cr.clip()
        toene = bilder["toene"]
        von, bis = toene[0][0], toene[-1][0]
        g = cairo.LinearGradient(0, von * z + ty, 0, bis * z + ty)
        for y, farbe in toene:
            g.add_color_stop_rgb((y - von) / max(1e-6, bis - von), *farbe)
        cr.set_source(g)
        cr.paint()
        # nur der Baum selbst, ohne den bisherigen freien Platz und Zierrahmen
        a, b, c, d = self.plan.baum_box
        a, b, c, d = a + 40, b + 40, c - 40, d - 25
        cr.rectangle(a * z + tx, b * z + ty, (c - a) * z, (d - b) * z)
        cr.clip()
        cr.translate(bilder["bbox"][0] * z + tx, bilder["bbox"][1] * z + ty)
        self._bilder_malen(cr, z, bilder["uebersicht"], bilder["cache"])
        cr.restore()
        self._banner_malen(cr, z, tx - zug[0] * z, ty - zug[1] * z)
        if self.plan.fotos:
            cr.save()
            cr.translate(tx - zug[0] * z, ty - zug[1] * z)
            cr.scale(z, z)
            zeichnen._fotos(cr, self.plan, self.stil)
            cr.restore()
        cr.rectangle(x0 * z + tx + 0.5, y0 * z + ty + 0.5, (x1 - x0) * z - 1, (y1 - y0) * z - 1)
        cr.set_source_rgba(0.25, 0.20, 0.12, 0.7)
        cr.set_line_width(1)
        cr.stroke()

    def _zug_zeichnen(self, cr):
        zug = self._baum_zug
        blatt = zeichnen.blatt(self.plan, *zug["q"])
        z = self.zoom or 1.0
        if zug["ganz"]:                      # so, wie es nach dem Loslassen aussieht
            alloc = self.scroll.get_allocation()
            z = min((alloc.width - 4) / (blatt[2] - blatt[0]), (alloc.height - 4) / (blatt[3] - blatt[1]))
            tx, ty = -blatt[0] * z, -blatt[1] * z
        else:                                # vergrößert: der Baum folgt der Maus
            tx = (zug["q"][0] - zug["q0"][0] - self.plan.bbox[0]) * z
            ty = (zug["q"][1] - zug["q0"][1] - self.plan.bbox[1]) * z
        self._blatt_vorschau(cr, zug["bilder"], blatt, z, tx, ty,
                             (zug["q"][0] - zug["q0"][0], zug["q"][1] - zug["q0"][1]))

    def _zug_bewegen(self, ev):
        zug = self._baum_zug
        dx, dy = ev.x_root - zug["maus"][0], ev.y_root - zug["maus"][1]
        if zug["q"] is None:
            if math.hypot(dx, dy) < 6:       # noch ein Klick, kein Ziehen
                return
            zug["bilder"] = self._zug_bilder()
            if zug["bilder"] is None:        # der Baum ist noch gar nicht gezeichnet
                self._baum_zug = None
                return
            self._klick = None
            self._zeiger_setzen("grabbing")
        z = self.zoom or 1.0
        wx, wy = zeichnen.blatt_weg(self.plan)
        zug["q"] = (max(-wx, min(wx, zug["q0"][0] + dx / z)), max(-wy, min(wy, zug["q0"][1] + dy / z)))
        self.flaeche.queue_draw()

    def _zug_ablegen(self):
        """Der Baum bleibt, wo er losgelassen wurde."""
        zug, self._baum_zug = self._baum_zug, None
        wx, wy = zeichnen.blatt_weg(self.plan)
        self.werte["blatt_x"] = round(zug["q"][0] / wx, 3)
        self.werte["blatt_y"] = round(-zug["q"][1] / wy, 3)
        speichere_einstellungen(self.werte)
        alt, z = self.plan.bbox, self.zoom or 1.0
        ha, va = self.scroll.get_hadjustment(), self.scroll.get_vadjustment()
        h0, v0 = ha.get_value(), va.get_value()
        banner = self._banner_scharf, self._banner_ganz
        self._nur_gestaltung = True
        try:
            self.neu_aufbauen(einpassen=zug["ganz"], festhalten=False)
        finally:
            self._nur_gestaltung = False
        self._banner_scharf, self._banner_ganz = banner
        self._zeiger_setzen("default")
        self._regler_neu()
        if self.plan is None:
            return
        self._ablage = zug["bilder"]         # Vorschau, bis das neue Bild fertig ist
        if not zug["ganz"]:
            neu = self.plan.bbox

            def rollen():
                ha.set_value(max(0, h0 + (alt[0] - neu[0] - zug["q"][0] + zug["q0"][0]) * z))
                va.set_value(max(0, v0 + (alt[1] - neu[1] - zug["q"][1] + zug["q0"][1]) * z))
                return False
            GLib.idle_add(rollen)

    def _zeiger_setzen(self, name):
        fenster = self.flaeche.get_window()
        if fenster is not None and getattr(self, "_zeiger", None) != name:
            self._zeiger = name
            fenster.set_cursor(Gdk.Cursor.new_from_name(fenster.get_display(), name))

    def _groesse_setzen(self):
        if self.plan is None or self.zoom is None:
            self.flaeche.set_size_request(-1, -1)
            self.flaeche.set_halign(Gtk.Align.FILL)
            self.flaeche.set_valign(Gtk.Align.FILL)
            return
        # ein Baum, der kleiner ist als das Fenster, steht in der Mitte
        self.flaeche.set_halign(Gtk.Align.CENTER)
        self.flaeche.set_valign(Gtk.Align.CENTER)
        x0, y0, x1, y1 = self.plan.bbox
        self.flaeche.set_size_request(int((x1 - x0) * self.zoom) + 1,
                                      int((y1 - y0) * self.zoom) + 1)

    def _zeichne(self, widget, cr):
        """Zeichnet die Ansicht. Ein Fehler darf hier nie bis zu Gramps
        durchkommen: Dessen Fehlerfenster ginge mitten im Zeichnen auf und
        Gramps bliebe hängen."""
        try:
            return self._zeichne_ansicht(widget, cr)
        except Exception:
            LOG.warning("Eichen-Stammbaum: Anzeige", exc_info=True)
            self._zeichenfehler()
            return True

    def _zeichenfehler(self):
        """Meldung statt Baum, bis wieder etwas geändert wird."""
        self.plan = None
        self._auftrag = None
        self.meldung = _("Beim Zeichnen ist ein Fehler aufgetreten (Einzelheiten in der Konsole).")
        GLib.idle_add(lambda: self.flaeche.queue_draw() and False)

    def _zeichne_ansicht(self, widget, cr):
        if self.plan is None:
            alloc = widget.get_allocation()
            cr.set_source_rgb(0.95, 0.92, 0.85)
            cr.paint()
            cr.set_source_rgb(0.3, 0.2, 0.1)
            lay = widget.create_pango_layout(self.meldung or "")
            lay.set_width(max(100, alloc.width - 80) * 1024)
            cr.move_to(40, 40)
            from gi.repository import PangoCairo
            PangoCairo.show_layout(cr, lay)
            return True
        if self.zoom is None:
            self._einpassen()
            if self.zoom is None:
                return True
        z = self.zoom
        if self._baum_zug and self._baum_zug["q"] is not None:
            self._zug_zeichnen(cr)
            return True
        x0, y0, x1, y1 = self.plan.bbox
        ha, va = self.scroll.get_hadjustment(), self.scroll.get_vadjustment()
        sx, sy = ha.get_value(), va.get_value()
        sw, sh = ha.get_page_size() or 800, va.get_page_size() or 600
        # Ist das Fenster größer als der Baum, zählt nur der Baum: sonst
        # gälte das fertige Bild nie als ausreichend und würde endlos neu
        # gezeichnet
        sw = max(1.0, min(sw, (x1 - x0) * z - sx))
        sh = max(1.0, min(sh, (y1 - y0) * z - sy))
        c = self.cache
        deckt = bool(c and c[0] == z and c[1] <= sx and c[2] <= sy
                     and c[1] + c[3] >= sx + sw and c[2] + c[4] >= sy + sh)
        vorschau = c is not None and (
            (getattr(self, "_scharf_id", None) and c[0] != z)
            or (not deckt and getattr(self, "_ziehen", None)))
        if vorschau:
            # während Zoomen/Ziehen: schnell aus vorhandenen Bildern
            self._vorschau(cr, z)
            if getattr(self, "_ziehen", None) and not getattr(self, "_scharf_id", None):
                self._spaeter_scharf()
            self._fotos_zeichnen(cr)
            return True
        if not deckt:
            # Das scharfe Bild entsteht in Streifen im Hintergrund; bis es
            # fertig ist, wird die Vorschau gezeigt – Gramps bleibt bedienbar
            a = getattr(self, "_auftrag", None)
            passt = bool(a and a["z"] == z and a["rx"] <= sx and a["ry"] <= sy
                         and a["rx"] + a["rw"] >= sx + sw and a["ry"] + a["rh"] >= sy + sh
                         and a["plan"] is self.plan)
            if not passt:
                self._auftrag_starten(z, sx, sy, sw, sh)
            if self._ablage and self.cache is None:
                self._blatt_vorschau(cr, self._ablage, self.plan.bbox, z, -x0 * z, -y0 * z)
                return True
            self._vorschau(cr, z)
            self._fotos_zeichnen(cr)
            return True
        cr.set_source_rgb(0.85, 0.85, 0.85)
        cr.paint()
        cr.set_source_surface(c[5], c[1], c[2])
        cr.paint()
        self._fotos_zeichnen(cr)
        return True

    # --- Fotos: obenauf gezeichnet, mit der Maus verschiebbar -------------

    def _fotos_zeichnen(self, cr):
        """Banner und Fotos: sie liegen obenauf und lassen sich einzeln verschieben."""
        if self.plan is None:
            return
        self._banner_und_fotos(cr)
        werkzeug = self._werkzeug()
        if werkzeug is not None:
            werkzeug.malen(cr)

    def _werkzeug(self):
        """Das Pult, dem die Maus gerade gehört (Wurzeln oder Hintergrund)."""
        return next((p for p in (self.pult, self.bildpult) if p is not None and p.aktiv), None)

    def _banner_und_fotos(self, cr):
        z = self.zoom or 1.0
        x0, y0, _x1, _y1 = self.plan.bbox
        self._banner_malen(cr, z, -x0 * z, -y0 * z)
        if not getattr(self.plan, "fotos", None):
            return
        cr.save()
        cr.scale(z, z)
        cr.translate(-x0, -y0)
        zeichnen._fotos(cr, self.plan, self.stil)
        cr.restore()

    def _foto_merken(self, f, **neu):
        """Verschiebung/Titel eines Fotos in den Einstellungen speichern."""
        info = dict(self.werte.get("foto_info") or {})
        e = dict(info.get(f["pfad"]) or {})
        e.update(neu)
        info[f["pfad"]] = e
        self.werte["foto_info"] = info
        if self.stil is not None:
            self.stil.foto_info = dict(info)
        speichere_einstellungen(self.werte)

    def _foto_menue(self, ev, i):
        f = self.plan.fotos[i]
        menu = Gtk.Menu()
        kopf = Gtk.MenuItem(label=_("Foto %d") % f["nummer"])
        kopf.set_sensitive(False)
        menu.append(kopf)
        for text, fn in ((_("Einstellungen dieses Bildes …"), lambda *_a: self._foto_einstellungen(i)),
                         (_("Zurück an den Ausgangsplatz"), lambda *_a: self._foto_zurueck(i)),
                         (_("Foto entfernen"), lambda *_a: self._foto_entfernen(f["pfad"]))):
            item = Gtk.MenuItem(label=text)
            item.connect("activate", fn)
            menu.append(item)
        menu.show_all()
        menu.attach_to_widget(self.flaeche, None)
        menu.popup_at_pointer(ev)

    def _foto_einstellungen(self, i):
        """Titel, Rahmen und Überblenden nur für dieses eine Foto."""
        f = self.plan.fotos[i]
        dlg = Gtk.Dialog(title="%s – %s" % (_("Foto %d") % f["nummer"], _("Einstellungen dieses Bildes")),
                         transient_for=self.uistate.window, modal=True)
        dlg.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL,
                        _("Übernehmen"), Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)
        grid = Gtk.Grid(column_spacing=10, row_spacing=8)
        grid.set_border_width(12)
        dlg.get_content_area().add(grid)
        # Titel
        eingabe = Gtk.Entry()
        eingabe.set_text(f.get("titel", ""))
        eingabe.set_activates_default(True)
        eingabe.set_width_chars(36)
        # Rahmen: „wie bei allen Fotos“ oder eine eigene Art
        combo = Gtk.ComboBoxText()
        combo.append("", _("wie bei allen Fotos"))
        for wert, name in (("gold", _("Gold, verziert")), ("holz", _("Eichenholz")),
                           ("silber", _("Silber")), ("schwarz", _("Schlicht, dunkel")),
                           ("oval", _("Oval, Gold")), ("keiner", _("Kein Rahmen"))):
            combo.append(wert, name)
        combo.set_active_id(f.get("rahmen") or "")
        # Überblenden
        eigen = Gtk.CheckButton(label=_("eigenes Überblenden"))
        blende = f.get("blende")
        eigen.set_active(blende is not None)
        regler = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 2, 0.05)
        regler.set_value(float(blende if blende is not None else self.werte.get("foto_blende", 0.5)))
        regler.set_draw_value(False)
        regler.set_size_request(220, -1)
        regler.add_mark(0, Gtk.PositionType.BOTTOM, _("scharf"))
        regler.add_mark(2, Gtk.PositionType.BOTTOM, _("weich"))
        regler.set_sensitive(eigen.get_active())
        eigen.connect("toggled", lambda w: regler.set_sensitive(w.get_active()))
        for zeile, (text, widget) in enumerate(((_("Titel unter dem Foto:"), eingabe),
                                                (_("Bilderrahmen:"), combo),
                                                (_("Überblenden:"), eigen),
                                                ("", regler))):
            lab = Gtk.Label(label=text, xalign=0)
            grid.attach(lab, 0, zeile, 1, 1)
            grid.attach(widget, 1, zeile, 1, 1)
        dlg.show_all()
        antwort = dlg.run()
        titel = eingabe.get_text().strip()
        rahmen = combo.get_active_id() or None
        neue_blende = round(regler.get_value(), 2) if eigen.get_active() else None
        dlg.destroy()
        if antwort != Gtk.ResponseType.OK:
            return
        info = dict(self.werte.get("foto_info") or {})
        e = dict(info.get(f["pfad"]) or {})
        e.update(titel=titel, rahmen=rahmen, blende=neue_blende)
        info[f["pfad"]] = e
        # Rahmen ändern die Größe: neu anordnen und zeichnen
        self._setze("foto_info", info)

    # --- Banner der Überschrift: Rechtsklick öffnet seine Einstellungen ----

    @staticmethod
    def _zierschilde():
        """Die alten Schildformen aus eichenbaum_kartusche mit ihren Namen."""
        return (("oval", _("Oval")),
                ("tropfen", _("Tropfen")),
                ("rund", _("Rund")),
                ("dachschild", _("Wimpelschild")),
                ("rechteckig", _("Rechteckig mit Spitze")),
                ("raute", _("Raute")),
                ("rollwerk", _("Rollwerk")),
                ("rahmen", _("Rahmen mit Lilie")),
                ("renaissance", _("Renaissance mit Rolle")),
                ("spangen", _("Rollwerk mit Spangen")),
                ("akanthus", _("Schild mit Akanthusblättern")),
                ("zierraute", _("Zierraute mit Maske")),
                ("turnier", _("Turnierschild")))

    @staticmethod
    def _bannerformen():
        return (("haengend", _("Hängende Enden")),
                ("schwalbe", _("Schwalbenschwanz")),
                ("bogen", _("Hoher Bogen")),
                ("rollen", _("Eingerollte Enden")),
                ("flatternd", _("Flatternde Enden")),
                ("welle", _("Geschwungen mit Schnecken")),
                ("jp_querrolle", _("Japanische Querrolle")),
                ("jp_haengerolle", _("Japanische Hängerolle")),
                ("jp_vorhang", _("Japanischer Vorhang (Noren)")),
                ("jp_faecher", _("Japanischer Fächer")),
                ("jp_holztafel", _("Japanische Holztafel (Ema)"))) + EichenbaumView._zierschilde()

    def _banner_fenster(self):
        """Fenster mit allen Einstellungen des Banners.
        Liefert (Fenster, Funktion für die gewählten Werte)."""
        w = self.werte
        dlg = Gtk.Dialog(title=_("Einstellungen des Banners"),
                         transient_for=self.uistate.window, modal=True)
        dlg.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL,
                        _("Übernehmen"), Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)
        grid = Gtk.Grid(column_spacing=10, row_spacing=8)
        grid.set_border_width(12)
        dlg.get_content_area().add(grid)

        def groesse(key, von, bis, null=1, namen=(_("klein"), _("groß"))):
            sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, von, bis, 0.05)
            sc.set_value(float(w[key]))
            sc.set_draw_value(False)
            sc.set_size_request(280, -1)
            for wert, name in ((von, namen[0]), (null, _("normal")), (bis, namen[1])):
                sc.add_mark(wert, Gtk.PositionType.BOTTOM, name)
            return sc
        regler = groesse("banner_groesse", 0.4, 2.5)
        biegung = groesse("banner_biegung", -1, 1, 0, (_("nach unten"), _("nach oben")))
        titel_gr = groesse("banner_titel_groesse", 0.5, 1.8)
        unter_gr = groesse("banner_unter_groesse", 0.5, 2.2)
        titel_art = self._schriftknopf(w["schrift_banner"])
        unter_art = self._schriftknopf(w["schrift_banner_unter"] or w["schrift_banner"])
        geaendert = []                       # sonst folgt der Zeitraum der Überschrift
        unter_art.connect("font-set", lambda _b: geaendert.append(True))

        def titel_gewaehlt(_b):
            if not geaendert and not w["schrift_banner_unter"]:
                unter_art.set_font((self._schriftart(titel_art) or w["schrift_banner"]) + " 12")
        titel_art.connect("font-set", titel_gewaehlt)
        eingabe = Gtk.Entry()
        eingabe.set_text(w["banner_text"])
        eingabe.set_placeholder_text(_("Stammbaum der Familie …"))
        eingabe.set_activates_default(True)
        form = Gtk.ComboBoxText()
        for wert, name in self._bannerformen():
            form.append(wert, name)
        form.set_active_id(w["banner_form"])

        def biegsam(*_a):                    # nur ein Band lässt sich biegen
            biegung.set_sensitive(not eichenbaum_kartusche.ist_tafel(form.get_active_id() or ""))
        form.connect("changed", biegsam)
        biegsam()
        lage = Gtk.ComboBoxText()
        for wert, name in (("unten", _("unten")), ("oben", _("oben"))):
            lage.append(wert, name)
        lage.set_active_id(w["banner_pos"])
        jahre = Gtk.CheckButton(label=_("Zeitraum im Banner"))
        jahre.set_active(bool(w["zeitraum"]))

        def jahre_da(*_a):
            for widget in (unter_art, unter_gr):
                widget.set_sensitive(jahre.get_active())
        jahre.connect("toggled", jahre_da)
        jahre_da()
        heim = Gtk.Button(label=_("Zurück an den Ausgangsplatz"))
        heim.set_tooltip_text(_("Das Banner lässt sich im Bild mit der Maus verschieben. "
                                "Hier kommt es wieder an seinen üblichen Platz."))
        heim.set_sensitive(bool(w["banner_x"] or w["banner_y"]))
        zurueck = []

        def heim_holen(knopf):
            zurueck.append(True)
            knopf.set_sensitive(False)
        heim.connect("clicked", heim_holen)
        for zeile, (text, widget) in enumerate(((_("Größe des Banners:"), regler),
                                                (_("Banner-Text:"), eingabe),
                                                (_("Bannerform:"), form),
                                                (_("Biegung des Banners:"), biegung),
                                                (_("Banner:"), lage),
                                                ("", heim),
                                                (_("Schrift der Überschrift:"), titel_art),
                                                (_("Größe der Überschrift:"), titel_gr),
                                                ("", jahre),
                                                (_("Schrift des Zeitraums:"), unter_art),
                                                (_("Größe des Zeitraums:"), unter_gr))):
            grid.attach(Gtk.Label(label=text, xalign=0), 0, zeile, 1, 1)
            grid.attach(widget, 1, zeile, 1, 1)
        regler.grab_focus()

        def werte():
            platz = {"banner_x": 0.0, "banner_y": 0.0} if zurueck else {}
            return {**platz, "banner_groesse": round(regler.get_value(), 2),
                    "banner_biegung": round(biegung.get_value(), 2),
                    "banner_text": eingabe.get_text().strip(),
                    "banner_form": form.get_active_id() or w["banner_form"],
                    "banner_pos": lage.get_active_id() or w["banner_pos"],
                    "schrift_banner": self._schriftart(titel_art) or w["schrift_banner"],
                    "schrift_banner_unter": ((self._schriftart(unter_art) or "") if geaendert
                                             else w["schrift_banner_unter"]),
                    "banner_titel_groesse": round(titel_gr.get_value(), 2),
                    "banner_unter_groesse": round(unter_gr.get_value(), 2),
                    "zeitraum": jahre.get_active()}
        return dlg, werte

    def _banner_einstellungen(self):
        dlg, werte = self._banner_fenster()
        dlg.show_all()
        antwort = dlg.run()
        neu = werte()
        dlg.destroy()
        if antwort == Gtk.ResponseType.OK:
            self._werte_uebernehmen(neu)

    def _werte_uebernehmen(self, neu):
        for key, wert in neu.items():
            self._setze(key, wert)
        self._regler_neu()

    # --- Hintergrund: Rechtsklick auf eine freie Stelle -------------------

    def _hintergruende(self, mit_bild=False):
        """Auswahl der Hintergründe; das eigene Bild nur, wenn es eines gibt."""
        eiche = (self.werte.get("baumart") or "eiche") in ("eiche", "eiche_gemalt")
        paare = [("pergament", _("Pergament") if eiche else _("passend zur Baumart")),
                 ("weiss", _("weiß")), ("keiner", _("kein Hintergrund")),
                 ("foto_herbstwald.jpg", _("Bild: Herbstwald")),
                 ("foto_see.jpg", _("Bild: See im Morgennebel")),
                 ("foto_burg.jpg", _("Bild: Tal mit Burgruine")),
                 ("foto_bambus.jpg", _("Bild: Bambuswald")),
                 ("foto_alpen.jpg", _("Bild: Alpensee")),
                 ("foto_dorf.jpg", _("Bild: Altes Dorf")),
                 ("foto_buchenwald.jpg", _("Bild: Buchenwald im Frühling")),
                 ("foto_winter.jpg", _("Bild: Winterlandschaft")),
                 ("foto_kueste.jpg", _("Bild: Ostseeküste")),
                 ("foto_rhein.jpg", _("Bild: Burg am Rhein")),
                 ("foto_sterne.jpg", _("Bild: Sternennacht")),
                 ("foto_herbst.jpg", _("Bild: Herbsttal"))]
        if mit_bild or self.werte.get("hintergrund_bild"):
            paare.append(("bild", _("eigenes Bild")))
        return paare

    def _hintergrund_fenster(self):
        """Fenster zum Wechseln des Hintergrunds.
        Liefert (Fenster, Funktion für die gewählten Werte, Bild setzen)."""
        w = self.werte
        dlg = Gtk.Dialog(title=_("Hintergrund einstellen"),
                         transient_for=self.uistate.window, modal=True)
        dlg.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL,
                        _("Übernehmen"), Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)
        grid = Gtk.Grid(column_spacing=10, row_spacing=8)
        grid.set_border_width(12)
        dlg.get_content_area().add(grid)
        art = Gtk.ComboBoxText()
        for wert, name in self._hintergruende(True):
            art.append(wert, name)
        art.set_active_id(w["hintergrund"])
        waehlen = Gtk.Button(label=_("Bild auswählen …"))
        hinweis = Gtk.Label(xalign=0)
        hinweis.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        hinweis.set_max_width_chars(40)
        vorschau = Gtk.Image()
        vorschau.set_size_request(300, 170)
        regler = []
        # ohne eigene Höhe steht der Regler dort, wo das Bild jetzt liegt
        eigen = w["hintergrund"] == "bild"
        hoch = w["hintergrund_hoch"] if w["hintergrund_hoch"] is not None else w["hintergrund_lage"] if eigen else 1.0
        for wert_, von, bis, marken in (
                (w["hintergrund_hell"], 0, 0.8, ((0, _("gar nicht")), (0.8, _("stark")))),
                (w["hintergrund_groesse"], 0.2, 3, ((0.2, _("klein")), (1, _("füllt das Blatt")), (3, _("groß")))),
                (w["hintergrund_lage"], 0, 1, ((0, _("links")), (1, _("rechts")))),
                (hoch, 0, 1, ((0, _("oben")), (1, _("unten"))))):
            sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, von, bis, 0.05)
            sc.set_value(float(wert_))
            sc.set_draw_value(False)
            sc.set_size_request(300, -1)
            for wert, name in marken:
                sc.add_mark(wert, Gtk.PositionType.BOTTOM, name)
            regler.append(sc)
        hoch_vorher = regler[3].get_value()
        pfad = [w["hintergrund_bild"]]

        def zeigen(*_a):
            wahl = art.get_active_id()
            foto = wahl in eichenbaum_foto.LANDSCHAFTEN
            # Bild des Plugins oder die geänderte Fassung aus dem Bilderordner
            vorlage = wahl if foto else (w.get("baumart") or "eiche") if wahl == "pergament" else None
            geaendert = eichenbaum_foto.ersatz(vorlage)
            datei = pfad[0] if wahl == "bild" else geaendert or eichenbaum_foto.original(vorlage) or ""
            hinweis.set_text(os.path.basename(pfad[0]) if wahl == "bild" and pfad[0]
                             else _("noch kein Bild ausgewählt") if wahl == "bild"
                             else _("Von Ihnen geändertes Bild") if geaendert else "")
            bild = None
            if datei:
                try:
                    bild = GdkPixbuf.Pixbuf.new_from_file_at_scale(datei, 300, 170, True)
                    bild = bild.apply_embedded_orientation() or bild
                except GLib.Error:
                    bild = None
                    hinweis.set_text(_("Dieses Bild lässt sich nicht lesen. Bitte ein anderes wählen."))
            vorschau.set_from_pixbuf(bild)
            for sc in regler:
                sc.set_sensitive(bild is not None and (wahl != "pergament" or bool(geaendert or eichenbaum_foto.original(vorlage))))
            dlg.set_response_sensitive(Gtk.ResponseType.OK, wahl != "bild" or bild is not None)

        def nimm(datei):
            pfad[0] = datei
            art.set_active_id("bild")
            zeigen()

        def datei_waehlen(_b):
            wahl = Gtk.FileChooserDialog(title=_("Bild für den Hintergrund auswählen"), parent=dlg,
                                         action=Gtk.FileChooserAction.OPEN)
            wahl.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL, _("Öffnen"), Gtk.ResponseType.OK)
            wahl.add_filter(self._bilderfilter())
            if pfad[0] and os.path.isdir(os.path.dirname(pfad[0])):
                wahl.set_current_folder(os.path.dirname(pfad[0]))
            datei = wahl.get_filename() if wahl.run() == Gtk.ResponseType.OK else None
            wahl.destroy()
            if datei:
                nimm(datei)
        waehlen.connect("clicked", datei_waehlen)
        ordner = Gtk.Button(label=_("Bilderordner öffnen"))
        ordner.set_tooltip_text(_("Öffnet den Ordner mit allen Hintergrundbildern. Dort können Sie jedes Bild "
                                  "bearbeiten oder durch ein anderes mit demselben Namen ersetzen. "
                                  "Ein gelöschtes Bild wird wieder zum Original."))

        def ordner_oeffnen(_b):
            try:
                ziel = eichenbaum_foto.bilder_anlegen()
            except OSError:
                hinweis.set_text(_("Der Bilderordner lässt sich nicht anlegen."))
                return
            from gramps.gui.utils import open_file_with_default_application
            open_file_with_default_application(ziel, self.uistate)
        ordner.connect("clicked", ordner_oeffnen)
        art.connect("changed", zeigen)
        for zeile, (text, widget) in enumerate(((_("Hintergrund:"), art), ("", waehlen), ("", ordner),
                                                ("", vorschau), ("", hinweis), (_("Aufhellen:"), regler[0]),
                                                (_("Bildgröße:"), regler[1]),
                                                (_("Bild seitlich:"), regler[2]), (_("Bild in der Höhe:"), regler[3]))):
            grid.attach(Gtk.Label(label=text, xalign=0), 0, zeile, 1, 1)
            grid.attach(widget, 1, zeile, 1, 1)
        zeigen()

        def werte():
            return {"hintergrund": art.get_active_id(), "hintergrund_bild": pfad[0],
                    "hintergrund_hell": round(regler[0].get_value(), 2),
                    "hintergrund_groesse": round(regler[1].get_value(), 2),
                    "hintergrund_lage": round(regler[2].get_value(), 2),
                    "hintergrund_hoch": w["hintergrund_hoch"] if regler[3].get_value() == hoch_vorher
                    else round(regler[3].get_value(), 2)}
        return dlg, werte, nimm

    def _hintergrund_einstellungen(self):
        self.knopf_gestaltung.set_active(False)
        dlg, werte, _nimm = self._hintergrund_fenster()
        dlg.show_all()
        antwort = dlg.run()
        neu = werte()
        dlg.destroy()
        if antwort == Gtk.ResponseType.OK:
            self._werte_uebernehmen(neu)

    def _bild_anpassen(self):
        """Hintergrundbild mit der Maus; steht noch keines da, erst eines wählen."""
        if not self.bildpult.oeffnen():
            self._hintergrund_einstellungen()

    def _hintergrund_menue(self, ev, px, py):
        """Rechtsklick auf eine freie Stelle."""
        menu = Gtk.Menu()
        eintraege = [(_("Foto hinzufügen …"), lambda: self._fotos_hinzufuegen((px, py))),
                     (_("Hintergrundbild wechseln …"), self._hintergrund_einstellungen)]
        if self.bildpult is not None and self.bildpult.moeglich():
            eintraege.append((_("Hintergrundbild mit der Maus anpassen …"), self.bildpult.oeffnen))
        if self.pult is not None and self.pult.moeglich():
            wurzeln = (_("Stamm und Wurzeln bearbeiten …"), lambda: self.pult.oeffnen((px, py)))
            eintraege.insert(0 if zeichnen.treffer_stamm(self.plan, px, py) else len(eintraege), wurzeln)
        for text, fn in eintraege:
            item = Gtk.MenuItem(label=text)
            # erst nach dem Mausklick öffnen, sonst hält das Fenster die Maus fest
            item.connect("activate", lambda _i, f=fn: GLib.idle_add(lambda: f() and False))
            menu.append(item)
        menu.show_all()
        menu.attach_to_widget(self.flaeche, None)
        menu.popup_at_pointer(ev)

    def _foto_einstellen(self, pfad):
        """Einstellungen eines Fotos aus dem Reiter Gestaltung öffnen."""
        self.knopf_gestaltung.set_active(False)
        for i, f in enumerate(self.plan.fotos if self.plan is not None else ()):
            if f["pfad"] == pfad:
                self._foto_einstellungen(i)
                return

    def _foto_zurueck(self, i):
        f = self.plan.fotos[i]
        if (self.werte.get("foto_info") or {}).get(f["pfad"], {}).get("frei"):
            # selbst ins Bild gesetzt: reiht sich jetzt neben dem Baum ein
            info = dict(self.werte["foto_info"])
            info[f["pfad"]] = dict(info[f["pfad"]], dx=0.0, dy=0.0, frei=False)
            self._fotos_setze(list(self.werte["fotos"]), info)
            return
        f["x"], f["y"] = f["bx"], f["by"]
        self._foto_merken(f, dx=0.0, dy=0.0)
        self.flaeche.queue_draw()

    def _foto_entfernen(self, pfad):
        liste = [p for p in self.werte.get("fotos") or [] if p != pfad]
        info = dict(self.werte.get("foto_info") or {})
        # Titel und Rahmen merken, falls das Foto wiederkommt, den Platz nicht
        info[pfad] = {k: v for k, v in (info.get(pfad) or {}).items()
                      if k not in ("dx", "dy", "seite", "frei")}
        self._fotos_setze(liste, info)

    # --- Hinweise am Mauszeiger -------------------------------------------

    def _tipp(self, _w, x, y, _tastatur, tooltip):
        if self.plan is None or self._ziehen or self._baum_zug or self._banner_zug \
                or self._werkzeug() is not None:
            return False
        px, py = self._plan_punkt(x, y)
        foto = zeichnen.treffer_foto(self.plan, px, py)
        if foto is not None:
            tooltip.set_text(_("Foto %d") % self.plan.fotos[foto]["nummer"] + "\n"
                             + _("Ziehen: Foto verschieben · Rechtsklick: Einstellungen dieses Bildes"))
            return True
        if self._schwebe:
            tooltip.set_text(_("Klicken: Person bearbeiten · Rechtsklick: weitere Möglichkeiten"))
            return True
        if zeichnen.treffer_banner(self.plan, px, py):
            tooltip.set_text(_("Ziehen: Banner verschieben · Rechtsklick: Größe und Aussehen des Banners"))
            return True
        x0, y0, x1, y1 = self.plan.bbox
        if x0 <= px <= x1 and y0 <= py <= y1:
            if self._ganz_sichtbar() or zeichnen.treffer_stamm(self.plan, px, py):
                tooltip.set_text(_("Ziehen: Stammbaum verschieben · Rechtsklick: Foto hinzufügen oder Hintergrund wechseln"))
            else:
                tooltip.set_text(_("Rechtsklick: Foto hinzufügen oder Hintergrund wechseln"))
            return True
        return False

    def _verlassen(self, _w, _ev):
        self._schwebe = None
        return False

    def _betreten(self, _w, _ev):
        """Hat der Nutzer inzwischen ein Bild im Bilderordner geändert?"""
        stand = eichenbaum_foto.stand()
        if stand != self._bilder_stand:
            self._bilder_stand = stand
            if self.plan is not None:
                self._setze_jetzt()
        return False

    # --- Maus ----------------------------------------------------------

    def _plan_punkt(self, ex, ey):
        z = self.zoom or 1.0
        x0, y0, _x1, _y1 = self.plan.bbox
        return ex / z + x0, ey / z + y0

    def _druck(self, widget, ev):
        widget.grab_focus()
        if self.plan is None:
            return False
        if ev.type != Gdk.EventType.BUTTON_PRESS:      # Doppelklick u. ä. nicht doppelt
            return True
        px, py = self._plan_punkt(ev.x, ev.y)
        werkzeug = self._werkzeug()
        if werkzeug is not None:
            if not werkzeug.druck(ev, px, py):      # daneben: Bild verschieben
                self._ziehen = (ev.x_root, ev.y_root, self.scroll.get_hadjustment().get_value(),
                                self.scroll.get_vadjustment().get_value())
            return True
        foto = zeichnen.treffer_foto(self.plan, px, py)
        if foto is not None:
            if ev.button == 3:
                self._foto_menue(ev, foto)
                return True
            if ev.button == 1:
                f = self.plan.fotos[foto]
                self._foto_zug = (foto, ev.x_root, ev.y_root, f["x"], f["y"])
                return True
        auf_banner = zeichnen.treffer_banner(self.plan, px, py, eng=True)
        hit = None if auf_banner else zeichnen.treffer(self.plan, px, py)
        if ev.button == 1 and not hit and zeichnen.treffer_banner(self.plan, px, py):
            self._banner_zug = (ev.x_root, ev.y_root) + tuple(self.plan.banner[:2])
            return True
        if ev.button == 3 and hit:
            self._menue(ev, hit[0])
            return True
        if ev.button == 3 and zeichnen.treffer_banner(self.plan, px, py):
            # erst nach dem Mausklick öffnen, sonst hält das Fenster die Maus fest
            GLib.idle_add(lambda: self._banner_einstellungen() and False)
            return True
        if ev.button == 3:
            self._hintergrund_menue(ev, px, py)
            return True
        if ev.button == 1:
            # Klick auf eine Person öffnet sie beim Loslassen, wenn nicht gezogen wurde
            self._klick = (ev.x_root, ev.y_root, hit[0] if hit else None)
            # Ist das ganze Blatt zu sehen, verschiebt jedes Ziehen den Baum;
            # vergrößert nur, wenn er am Stamm angefasst wird
            ganz = self._ganz_sichtbar()
            if ganz or zeichnen.treffer_stamm(self.plan, px, py):
                self._baum_zug = {"maus": (ev.x_root, ev.y_root), "q0": self.plan.blatt_q, "q": None,
                                  "ganz": ganz, "bilder": None}
                return True
            self._ziehen = (ev.x_root, ev.y_root,
                            self.scroll.get_hadjustment().get_value(),
                            self.scroll.get_vadjustment().get_value())
            return True
        return False

    def _los(self, _w, ev):
        werkzeug = self._werkzeug()
        if werkzeug is not None and werkzeug.zug is not None:
            werkzeug.los()
            return True
        zug = getattr(self, "_foto_zug", None)
        if zug is not None:
            self._foto_zug = None
            f = self.plan.fotos[zug[0]] if self.plan and zug[0] < len(self.plan.fotos) else None
            if f is not None and (f["x"], f["y"]) != (zug[3], zug[4]):
                self._foto_merken(f, dx=f["x"] - f["bx"], dy=f["y"] - f["by"])
            return True
        zug, self._banner_zug = self._banner_zug, None
        if zug is not None:
            if self.plan is not None and tuple(self.plan.banner[:2]) != zug[2:]:
                dx, dy = zeichnen.banner_setzen(self.plan, self.stil, *self.plan.banner[:2])
                self.werte["banner_x"], self.werte["banner_y"] = round(dx, 1), round(dy, 1)
                speichere_einstellungen(self.werte)
                self.stil.banner_x, self.stil.banner_y = dx, dy
            return True
        if self._baum_zug and self._baum_zug["q"] is not None:
            self._zug_ablegen()
            return True
        self._baum_zug = None
        klick = getattr(self, "_klick", None)
        self._klick = None
        self._ziehen = None
        if (klick and klick[2] is not None and ev.button == 1
                and abs(ev.x_root - klick[0]) < 5 and abs(ev.y_root - klick[1]) < 5):
            self._bearbeiten(klick[2].handle)
            return True
        return False

    def _bewegung(self, _w, ev):
        zug = getattr(self, "_foto_zug", None)
        if zug is not None and self.plan is not None:
            i, mx, my, fx, fy = zug
            f = self.plan.fotos[i]
            z = self.zoom or 1.0
            x0, y0, x1, y1 = self.plan.bbox
            # innerhalb der Bildfläche bleiben
            f["x"] = max(x0 + 10, min(x1 - f["w"] - 10, fx + (ev.x_root - mx) / z))
            f["y"] = max(y0 + 10, min(y1 - f["h"] - zeichnen.FOTO_TITEL_H - 10,
                                      fy + (ev.y_root - my) / z))
            self.flaeche.queue_draw()
            return True
        zug = self._banner_zug
        if zug is not None and self.plan is not None:
            dx, dy = ev.x_root - zug[0], ev.y_root - zug[1]
            if tuple(self.plan.banner[:2]) == zug[2:] and math.hypot(dx, dy) < 6:
                return True
            z = self.zoom or 1.0
            x0, y0, x1, y1 = self.plan.bbox
            a, b, c, d = self.plan.banner_mass   # innerhalb des Blattes bleiben
            zeichnen.banner_setzen(self.plan, self.stil, max(x0 - a, min(x1 - c, zug[2] + dx / z)),
                                   max(y0 - b, min(y1 - d, zug[3] + dy / z)))
            self.flaeche.queue_draw()
            return True
        if self._baum_zug and self.plan is not None:
            self._zug_bewegen(ev)
            return True
        if self._ziehen:
            x, y, h0, v0 = self._ziehen
            self.scroll.get_hadjustment().set_value(h0 - (ev.x_root - x))
            self.scroll.get_vadjustment().set_value(v0 - (ev.y_root - y))
            return True
        if self.plan is None:
            return False
        px, py = self._plan_punkt(ev.x, ev.y)
        werkzeug = self._werkzeug()
        if werkzeug is not None:
            self._schwebe = None
            werkzeug.bewegung(ev, px, py)
            return True
        if zeichnen.treffer_foto(self.plan, px, py) is not None:
            self._schwebe = None
            self._zeiger_setzen("move")
            return False
        eng = zeichnen.treffer_banner(self.plan, px, py, eng=True)
        hit = self._schwebe = None if eng else zeichnen.treffer(self.plan, px, py)
        if not hit and zeichnen.treffer_banner(self.plan, px, py):
            self._zeiger_setzen("move")
            return False
        # Mauszeiger: Hand über Personen, greifende Hand am Stamm
        self._zeiger_setzen("pointer" if hit else
                            "grab" if zeichnen.treffer_stamm(self.plan, px, py) else "default")
        return False

    def _rad(self, _w, ev):
        """Mausrad zoomt zur Mausposition hin (Verschieben: mit der Maus ziehen)."""
        richtung = ev.direction
        if richtung == Gdk.ScrollDirection.SMOOTH:
            ok, _dx, dy = ev.get_scroll_deltas()
            if not dy:
                return True
            faktor = 1.15 ** (-max(-3.0, min(3.0, dy)))
        elif richtung in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.DOWN):
            faktor = 1.15 if richtung == Gdk.ScrollDirection.UP else 1 / 1.15
        else:
            return False
        self._schwebe = None
        self._zoom_um(faktor, (ev.x, ev.y))
        return True

    def _menue(self, ev, mensch):
        menu = Gtk.Menu()
        for text, fn in ((_("Person bearbeiten …"), lambda *_a: self._bearbeiten(mensch.handle)),
                         (_("Als Stammvater nehmen"), lambda *_a: self._setze_person("stammvater", mensch)),
                         (_("Als Endperson nehmen"), lambda *_a: self._setze_person("endperson", mensch)),
                         (_("Zur aktiven Person machen"), lambda *_a: self.change_active(mensch.handle))):
            item = Gtk.MenuItem(label=text)
            item.connect("activate", fn)
            menu.append(item)
        menu.show_all()
        menu.attach_to_widget(self.flaeche, None)
        menu.popup_at_pointer(ev)

    def _setze_person(self, key, mensch):
        p = self.dbstate.db.get_person_from_handle(mensch.handle)
        if p is not None:
            # erst nach dem Mausklick: es kann ein Menü aufklappen
            GLib.idle_add(lambda: self._setze_passend(key, p) and False)

    def _bearbeiten(self, handle):
        from gramps.gui.editors import EditPerson
        p = self.dbstate.db.get_person_from_handle(handle)
        if p is None:
            return
        try:
            EditPerson(self.dbstate, self.uistate, [], p)
        except WindowActiveError:
            pass

    # --- Speichern -----------------------------------------------------

    def _speichern(self, _knopf):
        if self.plan is None:
            return
        dlg = Gtk.FileChooserDialog(title=_("Eichen-Stammbaum speichern"),
                                    parent=self.uistate.window,
                                    action=Gtk.FileChooserAction.SAVE)
        dlg.add_buttons(_("Abbrechen"), Gtk.ResponseType.CANCEL,
                        _("Speichern"), Gtk.ResponseType.OK)
        dlg.set_do_overwrite_confirmation(True)
        filter_ = {}
        for endung, name in (("pdf", _("PDF (zum Drucken, beliebig groß)")),
                             ("png", _("PNG-Bild")),
                             ("svg", _("SVG (zum Weiterbearbeiten)"))):
            f = Gtk.FileFilter()
            f.set_name(name)
            f.add_pattern("*." + endung)
            dlg.add_filter(f)
            filter_[f] = endung
        # Größe: Auflösung für PDF und PNG
        groessen = (("gross", _("Groß (300 dpi, für große Drucke)"), 300.0),
                    ("mittel", _("Mittel (200 dpi)"), 200.0),
                    ("klein", _("Klein (100 dpi, für Bildschirm und E-Mail)"), 100.0))
        zusatz = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        zusatz.pack_start(Gtk.Label(label=_("Größe:")), False, False, 0)
        wahl = Gtk.ComboBoxText()
        for key, text, _dpi in groessen:
            wahl.append(key, text)
        wahl.set_active_id(self.werte.get("speicher_groesse", "mittel"))
        if wahl.get_active_id() is None:
            wahl.set_active_id("mittel")
        zusatz.pack_start(wahl, False, False, 0)
        zusatz.show_all()
        dlg.set_extra_widget(zusatz)
        familie = self.stil.familienname if self.stil else ""
        dlg.set_current_name(("Stammbaum %s.pdf" % familie).replace("  ", " "))
        if self.werte.get("ordner") and os.path.isdir(self.werte["ordner"]):
            dlg.set_current_folder(self.werte["ordner"])
        if dlg.run() == Gtk.ResponseType.OK:
            pfad = dlg.get_filename()
            endung = filter_.get(dlg.get_filter(), "pdf")
            if "." not in os.path.basename(pfad)[-5:]:
                pfad += "." + endung
            art = pfad.rsplit(".", 1)[-1].lower()
            if art not in ("pdf", "png", "svg"):
                art = endung
                pfad += "." + art
            self.werte["ordner"] = os.path.dirname(pfad)
            groesse = wahl.get_active_id() or "mittel"
            self.werte["speicher_groesse"] = groesse
            speichere_einstellungen(self.werte)
            dpi = {k: d for k, _t, d in groessen}[groesse]
            dlg.destroy()
            self._speichern_mit_anzeige(pfad, art, dpi)
            return
        dlg.destroy()

    def _speichern_mit_anzeige(self, pfad, art, dpi):
        """Speichert im Hintergrund und zeigt Fortschritt und Restzeit."""
        import threading
        import time
        fenster = Gtk.Dialog(title=_("Eichen-Stammbaum speichern"),
                             transient_for=self.uistate.window, modal=True)
        fenster.add_button(_("Abbrechen"), Gtk.ResponseType.CANCEL)
        box = fenster.get_content_area()
        box.set_spacing(8)
        box.set_border_width(14)
        kopf = Gtk.Label(label=_("Speichere %s …") % os.path.basename(pfad))
        kopf.set_xalign(0)
        balken = Gtk.ProgressBar()
        balken.set_show_text(True)
        balken.set_size_request(420, -1)
        rest = Gtk.Label(label=_("Restzeit wird berechnet …"))
        rest.set_xalign(0)
        for w in (kopf, balken, rest):
            box.pack_start(w, False, False, 0)
        zustand = {"abbruch": False, "fertig": False, "start": time.time()}

        def zeit_text(sek):
            sek = int(round(sek))
            if sek < 60:
                return _("%d Sekunden") % max(1, sek)
            return _("%(m)d Min. %(s)02d s") % {"m": sek // 60, "s": sek % 60}

        def anzeigen(i, n):
            if zustand["fertig"]:
                return False
            balken.set_fraction(i / max(1, n))
            balken.set_text(_("Teil %(i)d von %(n)d") % {"i": min(i + 1, n), "n": n})
            if zustand["abbruch"]:
                rest.set_text(_("Wird abgebrochen …"))
            elif i > 0:
                vergangen = time.time() - zustand["start"]
                rest.set_text(_("Noch etwa %s") % zeit_text(vergangen / i * (n - i)))
            return False

        def melde(i, n):
            GLib.idle_add(anzeigen, i, n)
            return not zustand["abbruch"]

        def ende(fehler):
            zustand["fertig"] = True
            fenster.destroy()
            if fehler == "abbruch":
                try:
                    os.remove(pfad)
                except OSError:
                    pass
                self.info.set_text(_("Speichern abgebrochen"))
            elif fehler is not None:
                from gramps.gui.dialog import ErrorDialog
                ErrorDialog(_("Speichern fehlgeschlagen"), str(fehler),
                            parent=self.uistate.window)
            else:
                self.info.set_text(_("Gespeichert: %s") % pfad)
            return False

        def arbeit():
            fehler = None
            try:
                zeichnen.speichern(self.plan, self.stil, pfad, art,
                                   png_faktor=dpi / 72.0, dpi=dpi, fortschritt=melde)
            except zeichnen.Abbruch:
                fehler = "abbruch"
            except Exception as err:
                LOG.warning("Speichern", exc_info=True)
                fehler = err
            GLib.idle_add(ende, fehler)

        def antwort(_d, _r):
            zustand["abbruch"] = True
            rest.set_text(_("Wird abgebrochen …"))

        fenster.connect("response", antwort)
        fenster.connect("delete-event", lambda *_a: True)
        fenster.show_all()
        threading.Thread(target=arbeit, daemon=True).start()
