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
"""Einträge „Ortshierarchie …“ und „Verbindungen zeigen …“ im Rechtsklick-Menü der Orte,
dazu der Knopf „Ort suchen …“ am Ortsfeld eines Ereignisses.

Gramps ruft `load_on_reg` beim Start auf, bevor die Ansichten entstehen. Bewusst
ohne weitere Importe, damit der Start von Gramps nicht langsamer wird.
"""

import logging
from xml.sax.saxutils import escape

from gramps.gen.const import GRAMPS_LOCALE as glocale

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

LOG = logging.getLogger(".ortshierarchie")
EINTRAG = """
      <section>
        <item>
          <attribute name="action">win.Ortshierarchie</attribute>
          <attribute name="label">%s</attribute>
        </item>
        <item>
          <attribute name="action">win.Ortsverbindungen</attribute>
          <attribute name="label">%s</attribute>
        </item>
      </section>
    </menu>""" % (escape(_("Place Hierarchy …")), escape(_("Show connections …")))


def mit_eintrag(teile):
    """Menübeschreibung einer Ansicht um den Eintrag im Rechtsklick-Menü ergänzen."""
    ergebnis = []
    for teil in teile:
        if '<menu id="Popup">' in teil and "win.Ortshierarchie" not in teil:
            vorne, ende, hinten = teil.rpartition("</menu>")
            if ende:
                teil = vorne.rstrip() + EINTRAG + hinten
        ergebnis.append(teil)
    return ergebnis


def verbindungen(dbstate, uistate, handle):
    """Fenster mit allen Verbindungen dieses Ortes als Flussdiagramm."""
    from gramps.gui.pluginmanager import GuiPluginManager

    verwalter = GuiPluginManager.get_instance()
    modul = verwalter.load_plugin(verwalter.get_plugin("ortshierarchie"))
    if modul:
        modul.verbindungen.zeige(dbstate, uistate, handle)
    else:
        LOG.warning(_("Place Hierarchy could not be loaded"))


def oeffne(dbstate, uistate, handle):
    """Fenster für diesen Ort öffnen oder das offene Fenster umstellen."""
    from gramps.gui.pluginmanager import GuiPluginManager
    from gramps.gui.viewmanager import run_plugin

    verwalter = GuiPluginManager.get_instance()
    eintrag = verwalter.get_plugin("ortshierarchie")
    modul = verwalter.load_plugin(eintrag)
    if modul and modul.zeige_offenes(handle):
        return
    if modul:
        modul.START_ORT.append(handle)
    run_plugin(eintrag, dbstate, uistate)  # meldet auch Fehler beim Laden


def einbauen(klasse):
    """Ortsansichten (Baum und Liste) erweitern, höchstens einmal."""
    if getattr(klasse, "_ortshierarchie", False):
        return
    original = klasse.define_actions

    def define_actions(ansicht):
        original(ansicht)
        try:

            def bei_klick(tun):
                def geklickt(*_args):
                    handle = ansicht.first_selected()
                    if handle and ansicht.dbstate.is_open():
                        tun(ansicht.dbstate, ansicht.uistate, handle)

                return geklickt

            ansicht._add_action("Ortshierarchie", bei_klick(oeffne))
            ansicht._add_action("Ortsverbindungen", bei_klick(verbindungen))
            # Gramps hat das Menü schon beim Erzeugen der Ansicht zusammengestellt
            # (additional_uis); die Vorlage gilt nach einem Wechsel des Kartendienstes
            ansicht.additional_uis = [mit_eintrag(t) for t in ansicht.additional_uis]
            ansicht.additional_ui = mit_eintrag(ansicht.additional_ui)
        except Exception:  # die Ortsansicht selbst muss immer funktionieren
            LOG.warning(_("Context menu entry not possible"), exc_info=True)

    klasse.define_actions = define_actions
    klasse._ortshierarchie = True


def suche_ort(feld):
    """Ort suchen, der noch nicht erfasst ist, und in dieses Ortsfeld eintragen."""
    from gramps.gui.pluginmanager import GuiPluginManager

    verwalter = GuiPluginManager.get_instance()
    modul = verwalter.load_plugin(verwalter.get_plugin("ortshierarchie"))
    if not modul:
        LOG.warning(_("Place Hierarchy could not be loaded"))
        return
    handle, wikipedia = modul.ortsuche.frage(
        feld.dbstate, feld.uistate, feld.track, feld.share.get_toplevel()
    )
    if not handle:
        return
    feld.obj_added(feld.db.get_place_from_handle(handle))
    if wikipedia:
        oeffne(feld.dbstate, feld.uistate, handle)
        if modul.OFFEN:
            modul.OFFEN[0].suche_ort(handle, 1)


def ortsfeld(klasse):
    """Knopf „Ort suchen …“ neben dem Ortsfeld, solange dort kein Ort steht."""
    if getattr(klasse, "_ortshierarchie", False):
        return
    anfang, knoepfe = klasse.__init__, klasse.set_button

    def __init__(feld, *args, **kwargs):
        anfang(feld, *args, **kwargs)
        try:
            from gi.repository import Gtk

            # nicht 'share': Im Ereignis einer Person liegt dieser Knopf außerhalb der Zeile
            reihe = feld.label_event_box.get_parent()
            if feld.db.readonly or not isinstance(reihe, Gtk.Box):
                return
            knopf = Gtk.Button(label=_("Search place …"))
            knopf.set_tooltip_text(
                _(
                    "Is the place still missing in Gramps? Search for it here in GOV and "
                    "Ariadne and create it with its enclosing places (Place Hierarchy)"
                )
            )
            knopf.connect("clicked", lambda _k: suche_ort(feld))
            knopf.set_no_show_all(True)
            reihe.pack_end(knopf, False, False, 0)
            feld._oh_suche = knopf
            knopf.set_visible(not feld.get_val())
        except Exception:  # das Ereignis selbst muss sich immer bearbeiten lassen
            LOG.warning(_("“Search place” button not possible"), exc_info=True)

    def set_button(feld, belegt):
        knoepfe(feld, belegt)
        knopf = getattr(feld, "_oh_suche", None)
        if knopf is not None:
            knopf.set_visible(not belegt)

    klasse.__init__, klasse.set_button = __init__, set_button
    klasse._ortshierarchie = True


def load_on_reg(_dbstate, uistate, _plugin):
    if uistate is not None:
        from gramps.gui.editors.objectentries import PlaceEntry
        from gramps.plugins.lib.libplaceview import PlaceBaseView

        einbauen(PlaceBaseView)
        ortsfeld(PlaceEntry)
    return []
