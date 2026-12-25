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
# Eichen-Stammbaum – Eintrag im Menü Werkzeuge › Woodys Toolbox.
# Öffnet die Ansicht "Eichen-Stammbaum" unter Diagramme.
#

from gramps.gui.plug import tool

VIEW_ID = "eichenbaum_view"


def ansicht_oeffnen(uistate):
    vm = getattr(uistate, "viewmanager", None)
    if vm is None or not vm.get_views():
        return False
    for cat_num, cat_views in enumerate(vm.get_views()):
        for view_num, page_def in enumerate(cat_views):
            if page_def[0].id == VIEW_ID:
                vm.goto_page(cat_num, view_num)
                return True
    return False


class EichenbaumOeffnen(tool.Tool):
    def __init__(self, dbstate, user, options_class, name, callback=None):
        tool.Tool.__init__(self, dbstate, options_class, name)
        ansicht_oeffnen(user.uistate)


class EichenbaumOeffnenOptions(tool.ToolOptions):
    def __init__(self, name, person_id=None):
        tool.ToolOptions.__init__(self, name, person_id)
