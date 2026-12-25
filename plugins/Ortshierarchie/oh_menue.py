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
"""Einträge „Ortshierarchie …“ und „Verbindungen zeigen …“ im Rechtsklick-Menü der Orte.

Gramps ruft `load_on_reg` beim Start auf, bevor die Ansichten entstehen. Bewusst
ohne weitere Importe, damit der Start von Gramps nicht langsamer wird.
"""

import logging

LOG = logging.getLogger(".ortshierarchie")
EINTRAG = """
      <section>
        <item>
          <attribute name="action">win.Ortshierarchie</attribute>
          <attribute name="label">Ortshierarchie …</attribute>
        </item>
        <item>
          <attribute name="action">win.Ortsverbindungen</attribute>
          <attribute name="label">Verbindungen zeigen …</attribute>
        </item>
      </section>
    </menu>"""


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
        LOG.warning("Ortshierarchie ließ sich nicht laden")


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
            LOG.warning("Rechtsklick-Eintrag nicht möglich", exc_info=True)

    klasse.define_actions = define_actions
    klasse._ortshierarchie = True


def load_on_reg(_dbstate, uistate, _plugin):
    if uistate is not None:
        from gramps.plugins.lib.libplaceview import PlaceBaseView

        einbauen(PlaceBaseView)
    return []
