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
"""
Lange Gebietsnamen kürzen und Abkürzungen wieder ausschreiben (ohne GTK).

Kgr., Hzm., Fsm., Kurfsm. und Mgft. nach dem Abkürzungsverzeichnis des Handwörterbuchs zur
deutschen Rechtsgeschichte, Gft., Lgft., Bt., Ebt., Ldkr., Reg.-Bez. und Prov. nach den
Verzeichnissen der Reihe Städteforschung (Münster) und der Universität Würzburg.
Ghzm. ist nach dem Muster von Hzm. gebildet. „Fst.“ bedeutet Fürst, nicht Fürstentum.
"""

import re

KUERZEN = False  # neue Orte gleich mit kurzem Namen anlegen (Einstellung)
REICH = "Heiliges Römisches Reich"
# (ausgeschrieben, Abkürzung, andere übliche oder falsche Formen)
WORTE = (
    ("Königreich", "Kgr.", ("Kgr", "Kgrch", "Kgt")),
    ("Großherzogtum", "Ghzm.", ("Ghzm", "Ghzt", "Großhzm", "Großhzgt", "Ghzgt")),
    ("Herzogtum", "Hzm.", ("Hzm", "Hzgt", "Hzt", "Htm", "Hztm")),
    ("Kurfürstentum", "Kurfsm.", ("Kurfsm", "Kurft", "Kfsm", "Kurfstm")),
    ("Fürstentum", "Fsm.", ("Fsm", "Fstm", "Ftm", "Fst")),
    ("Markgrafschaft", "Mgft.", ("Mgft", "Mkgft")),
    ("Landgrafschaft", "Lgft.", ("Lgft",)),
    ("Grafschaft", "Gft.", ("Gft", "Grft")),
    ("Erzbistum", "Ebt.", ("Ebt", "Erzbt")),
    ("Bistum", "Bt.", ("Bt", "Btm")),
    ("Regierungsbezirk", "Reg.-Bez.", (r"Reg\.-Bez", "RegBez", r"Reg\.\s?Bez", "RB")),
    ("Landkreis", "Ldkr.", ("Ldkr", "Lkr", "Landkr")),
    ("Provinz", "Prov.", ("Prov",)),
)
_LANG = [(re.compile(r"^%s\s+(?=\S)" % l, re.I), k) for l, k, _a in WORTE]
_KURZ = [(re.compile(r"^(?:%s)(?:\.\s*|\s+)(?=\w)" % "|".join(a)), l) for l, _k, a in WORTE]
# Ein und dasselbe Reich, das erst später den Zusatz „Deutscher Nation“ trug. Belegt ab
# 1474, 1512 auf dem Reichstag zu Köln; ein förmlicher Titel war es wohl nie.
WECHSEL = 1512
NATION = REICH + " Deutscher Nation"
_ENDE = r"(?=$|\s*\()"
_ANFANG = r"^(?:Heiliges|Hl\.)\s+(?:Römisches|Röm\.)\s+Reich"
_REICHE = (  # (ausgeschrieben erkannt, kurz erkannt, ausgeschrieben, kurz)
    (
        re.compile(_ANFANG + r"\s+(?:Deutscher|Dt\.)\s+Nation(?:en)?" + _ENDE, re.I),
        re.compile(r"^H\.?\s?R\.?\s?R\.?\s?[Dd]\.?\s?N\.?" + _ENDE), NATION, "HRR DN",
    ),
    (
        re.compile(_ANFANG + _ENDE, re.I),
        re.compile(r"^H\.?\s?R\.?\s?R\.?" + _ENDE), REICH, "HRR",
    ),
)  # fmt: skip


def voll(name):
    """„Kgr. Böhmen“ → „Königreich Böhmen“; sonst unverändert"""
    for _lang, abk, voller, _kurz in _REICHE:
        if abk.match(name):
            return abk.sub(voller, name)
    for muster, lang in _KURZ:
        if muster.match(name):
            return muster.sub(lang + " ", name, count=1)
    return name



# weltliche Ränge, aufsteigend; ein Bistum ist ein anderes Gebiet als das Herzogtum daneben
STUFEN = (
    "Grafschaft", "Pfalzgrafschaft", "Landgrafschaft", "Markgrafschaft", "Fürstentum",
    "Großfürstentum", "Herzogtum", "Erzherzogtum", "Kurfürstentum", "Großherzogtum",
    "Königreich", "Zarentum", "Kaisertum", "Kaiserreich",
)  # fmt: skip
_RANG = re.compile(r"^(%s)\s+(\S.*)$" % "|".join(STUFEN), re.I)


def rang(name):
    """„Kgr. Böhmen“ → ("Königreich", "böhmen"); None ohne Rang im Namen"""
    fund = _RANG.match(voll(name).strip())
    if not fund:
        return None
    return fund.group(1).capitalize(), " ".join(fund.group(2).casefold().split())


def reichsform(name):
    """REICH, NATION oder None, wenn ein anderer Ort gemeint ist"""
    lang = voll(name)
    return next((v for muster, _a, v, _k in _REICHE if muster.match(lang)), None)


def kurz(name):
    """„Königreich Böhmen“ → „Kgr. Böhmen“; auch falsche Abkürzungen werden berichtigt"""
    lang = voll(name)
    for muster, _abk, _voll, kuerzel in _REICHE:
        if muster.match(lang):
            return muster.sub(kuerzel, lang)
    for muster, abk in _LANG:
        if muster.match(lang):
            return muster.sub(abk + " ", lang, count=1)
    return name
