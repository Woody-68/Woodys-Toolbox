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
# Rechtsklick in den Referenzen-Listen von Gramps: Netzdiagramm öffnen.
#
# Gramps zeigt Referenzen an zwei Stellen: in der Leiste „Referenzen“ unter
# den Ansichten (Gramplet) und im Reiter „Referenzen“ der Bearbeiten-Fenster.
# Beide bekommen bei Personen (und bei Familien für beide Partner) den Eintrag
# „Netzdiagramm öffnen“. Das Netz öffnet sich in einem eigenen Fenster, Gramps
# bleibt stehen, wo es ist. Alle anderen Zeilen verhalten sich wie bisher.
#
# Gramps lädt diese Datei beim Start (load_on_reg), bevor die Listen entstehen.
#
import logging

from gi.repository import Gtk

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.display.name import displayer as name_displayer
from gramps.gen.plug import BasePluginManager
from gramps.gui.editors.displaytabs.backreflist import BackRefList
from gramps.gui.utils import edit_object

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:  # Sprache ohne Übersetzung: Englisch
    _trans = glocale.translation
_ = _trans.gettext

LOG = logging.getLogger(".beziehungsansicht_referenzen")
_gramps = glocale.translation.gettext      # Einträge, die es in Gramps schon gibt
VIEW_ID = "grampsmodern_relview"
_MARKE = "_mrv_netz"                       # schon erweitert?


def netz_oeffnen(uistate, handle):
    """Wechselt zu „Modern view“ und zeigt dort das Netz dieser Person."""
    vm = getattr(uistate, "viewmanager", None)
    if vm is None or not handle:
        return False
    for cat_num, cat_views in enumerate(vm.get_views()):
        for view_num, page_def in enumerate(cat_views):
            if page_def[0].id == VIEW_ID:
                page = vm.goto_page(cat_num, view_num)
                if hasattr(page, "show_net"):
                    page.show_net(handle)
                    return True
    return False


def netz_fenster(dbstate, uistate, handle):
    """Netz dieser Person in einem eigenen Fenster; geht das nicht, wie früher in Gramps."""
    pmgr = BasePluginManager.get_instance()
    pdata = pmgr.get_plugin(VIEW_ID)
    module = pmgr.load_plugin(pdata) if pdata is not None else None
    klasse = getattr(module, "NetzFenster", None)
    if klasse is None:
        return netz_oeffnen(uistate, handle)
    klasse.zeige(dbstate, uistate, handle, lambda person: netz_oeffnen(uistate, person))
    return True


def netz_eintraege(db, objclass, handle):
    """[(Beschriftung, Person)] für das Menü; leer, wenn es nichts zu zeigen gibt."""
    if objclass == "Person":
        return [(_("Open network diagram"), handle)] if db.has_person_handle(handle) else []
    if objclass != "Family" or not db.has_family_handle(handle):
        return []
    family = db.get_family_from_handle(handle)
    result = []
    for partner in (family.get_father_handle(), family.get_mother_handle()):
        if partner and db.has_person_handle(partner):
            name = name_displayer.display(db.get_person_from_handle(partner))
            result.append((_("Open network diagram of %s") % name, partner))
    return result


def _menue(owner, event, objclass, handle, aktivieren):
    """Menü zeigen. False, wenn die Zeile keine Person und keine Familie ist."""
    eintraege = netz_eintraege(owner.dbstate.db, objclass, handle)
    if not eintraege:
        return False
    menu = Gtk.Menu()
    owner._mrv_menu = menu                 # festhalten, sonst verschwindet es

    def dazu(text, funktion, mnemonic=False):
        item = Gtk.MenuItem.new_with_mnemonic(text) if mnemonic else Gtk.MenuItem(label=text)
        item.connect("activate", lambda _i: funktion())
        menu.append(item)

    for text, person in eintraege:
        dazu(text, lambda p=person: netz_fenster(owner.dbstate, owner.uistate, p))
    menu.append(Gtk.SeparatorMenuItem())
    dazu(_gramps("_Edit"), lambda: edit_object(owner.dbstate, owner.uistate, objclass, handle), True)
    if aktivieren:
        dazu(_gramps("_Make Active %s") % _gramps(objclass),
             lambda: owner.uistate.set_active(handle, objclass), True)
    menu.show_all()
    menu.popup_at_pointer(event)
    return True


def _erweitere_leiste(cls):
    """Gramplet „Referenzen“ (Klasse Backlinks)."""
    original = getattr(cls, "cb_right_click", None)     # gibt es erst ab Gramps 6.0

    def cb_right_click(self, treeview, event):
        try:
            # die Zeile unter der Maus nehmen, nicht die zuvor gewählte
            row = self.top.get_path_at_pos(int(event.x), int(event.y))
            if row:
                self.top.get_selection().select_path(row[0])
            model, iter_ = self.top.get_selection().get_selected()
            if iter_ and _menue(self, event, model.get_value(iter_, 5), model.get_value(iter_, 4), True):
                return True
        except Exception:
            LOG.warning("Menü der Referenzen", exc_info=True)
        return original(self, treeview, event) if original else True

    cls.cb_right_click = cb_right_click
    if original is None:
        aufbau = cls.build_gui

        def build_gui(self):
            widget = aufbau(self)
            self.model.right_click = self.cb_right_click
            return widget

        cls.build_gui = build_gui


def _erweitere_reiter(cls):
    """Reiter „Referenzen“ in den Bearbeiten-Fenstern (Klasse BackRefList)."""
    original = cls.right_click

    def right_click(self, obj, event):
        try:
            objclass, handle = self.find_node()
            if handle and _menue(self, event, objclass, handle, False):
                return True
        except Exception:
            LOG.warning("Menü der Referenzen", exc_info=True)
        return original(self, obj, event)

    cls.right_click = right_click


def load_on_reg(dbstate, uistate, plugin):
    """Beim Start von Gramps: beide Listen erweitern (nur einmal)."""
    if uistate is None:                    # Gramps ohne Oberfläche
        return []
    pmgr = BasePluginManager.get_instance()
    pdata = pmgr.get_plugin("Event Backlinks")
    module = pmgr.load_plugin(pdata) if pdata is not None else None
    for cls, erweitere in ((getattr(module, "Backlinks", None), _erweitere_leiste),
                           (BackRefList, _erweitere_reiter)):
        if cls is not None and _MARKE not in vars(cls):
            erweitere(cls)
            setattr(cls, _MARKE, True)
    return []
