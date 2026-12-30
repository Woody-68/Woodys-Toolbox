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
"""Direkte Auswertung über die kostenpflichtige Programmschnittstelle von Claude.

Bewusst ohne das Python-Paket von Anthropic: Gramps bringt es nicht mit, und
Zusatzpakete lassen sich im Gramps-Ordner nicht verlässlich nachinstallieren.
"""

import base64
import ctypes
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request

from gramps.gen.const import GRAMPS_LOCALE as glocale
from gramps.gen.const import USER_DATA

import oh_kern as kern

try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext

ADRESSE = "https://api.anthropic.com/v1/messages"
KONSOLE = "https://platform.claude.com/keys/api-keys"
# außerhalb des Plugin-Ordners, damit der Schlüssel nie mit weitergegeben wird
DATEI = os.path.join(USER_DATA, "ortshierarchie_claude.key")
# Kennung: (Name, Dollar je Million Eingabe-Token, je Million Ausgabe-Token)
MODELLE = {
    "claude-opus-5-6": (_("Claude Opus 5.6 (most thorough)"), 4.0, 20.0),
    "claude-sonnet-5-6": (_("Claude Sonnet 5.6 (half the price)"), 2.0, 10.0),
    "claude-haiku-5-5": (_("Claude Haiku 5.5 (cheapest)"), 0.1, 0.5),
}
STANDARD_MODELL = "claude-opus-5-6"
VERSUCHE = 3


class ClaudeFehler(Exception):
    pass


class Abgebrochen(Exception):
    pass


# ---------------------------------------------------------------- Schlüssel
class _Block(ctypes.Structure):
    _fields_ = [
        ("laenge", ctypes.c_uint32),
        ("daten", ctypes.POINTER(ctypes.c_char)),
    ]


def _windows_schutz(daten, sperren):
    """Mit dem Windows-Konto ver- oder entschlüsseln (DPAPI)."""
    crypt, kernel = ctypes.WinDLL("crypt32"), ctypes.WinDLL("kernel32")
    funktion = crypt.CryptProtectData if sperren else crypt.CryptUnprotectData
    funktion.argtypes = [ctypes.POINTER(_Block)] + [ctypes.c_void_p] * 4 + [
        ctypes.c_uint32, ctypes.POINTER(_Block),
    ]  # fmt: skip
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    puffer = ctypes.create_string_buffer(daten, len(daten))
    ein = _Block(len(daten), ctypes.cast(puffer, ctypes.POINTER(ctypes.c_char)))
    aus = _Block()
    ohne_rueckfrage = 1
    if not funktion(
        ctypes.byref(ein), None, None, None, None, ohne_rueckfrage, ctypes.byref(aus)
    ):
        raise OSError(_("Windows could not encrypt or decrypt the key."))
    try:
        return ctypes.string_at(aus.daten, aus.laenge)
    finally:
        kernel.LocalFree(ctypes.cast(aus.daten, ctypes.c_void_p))


def schluessel_speichern(schluessel):
    daten = schluessel.strip().encode("utf-8")
    if sys.platform == "win32":
        daten = _windows_schutz(daten, True)
    os.makedirs(os.path.dirname(DATEI), exist_ok=True)
    # unter Linux und macOS nur für den Benutzer selbst lesbar
    with os.fdopen(
        os.open(DATEI, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb"
    ) as datei:
        datei.write(base64.b64encode(daten))


def schluessel_laden():
    """Gespeicherter Schlüssel, sonst ANTHROPIC_API_KEY, sonst leer."""
    try:
        with open(DATEI, "rb") as datei:
            daten = base64.b64decode(datei.read())
        if sys.platform == "win32":
            daten = _windows_schutz(daten, False)
        return daten.decode("utf-8")
    except (OSError, ValueError):
        return os.environ.get("ANTHROPIC_API_KEY", "").strip()


def schluessel_loeschen():
    if os.path.exists(DATEI):
        os.remove(DATEI)


# ---------------------------------------------------------------- Abfrage
def _anfrage(text, schluessel, modell):
    kopf = {
        "Content-Type": "application/json",
        "User-Agent": kern.AGENT,
        "anthropic-version": "2026-10-21",
        "x-api-key": schluessel,
    }
    inhalt = {
        "model": modell,
        "max_tokens": 32000,
        "stream": True,
        "output_config": {"effort": "medium"},
        "messages": [{"role": "user", "content": text}],
    }
    if "haiku" not in modell:
        # Lehnt die Sicherheitsprüfung ab, übernimmt ein anderes Claude-Modell.
        kopf["anthropic-beta"] = "server-side-fallback-2026-07-01"
        inhalt["fallbacks"] = "default"
    return urllib.request.Request(
        ADRESSE, data=json.dumps(inhalt).encode("utf-8"), headers=kopf
    )


def _fehlertext(code, daten):
    """Verständliche Meldung zu einer Fehlerantwort."""
    try:
        fehler = json.loads(daten)["error"]
        meldung = str(fehler.get("message", ""))
        art = (fehler.get("details") or {}).get("error_code")
    except (ValueError, KeyError, TypeError, AttributeError):
        meldung, art = "", None
    if code == 401:
        text = _("The API key is invalid or has expired.")
    elif code == 402 or "credit balance" in meldung:
        text = (
            _(
                "There is no credit on the account. You can add some at platform.claude.com "
                "under Billing."
            )
        )
    elif art == "enforced_spend_limit_reached":
        text = _("The monthly spending limit of the account has been reached.")
    elif code == 429:
        text = _("Too many requests in a short time. Please try again a little later.")
    elif code in (403, 404):
        text = _("This key is not allowed to use the chosen model.")
    elif code >= 500:
        text = _("Claude is overloaded or disrupted right now. Please try again later.")
    else:
        text = _("Claude did not accept the request (error %s).") % code
    return text + (_("\n\nMessage from Claude: ") + meldung if meldung else "")


def _oeffnen(anfrage, abbruch, oeffne, warte):
    for versuch in range(1, VERSUCHE + 1):
        try:
            return oeffne(anfrage)
        except urllib.error.HTTPError as err:
            wunsch = err.headers.get("x-should-retry") if err.headers else None
            nochmal = err.code in (408, 409, 429) or err.code >= 500
            if wunsch in ("true", "false"):
                nochmal = wunsch == "true"
            try:
                pause = float(err.headers.get("retry-after"))
            except (TypeError, ValueError, AttributeError):
                pause = 2.0**versuch
            if not nochmal or versuch == VERSUCHE or pause > 60:
                raise ClaudeFehler(_fehlertext(err.code, err.read())) from err
        for _nr in range(int(pause * 5)):
            if abbruch():
                raise Abgebrochen()
            warte(0.2)


def _netz(anfrage):
    return urllib.request.urlopen(
        anfrage, timeout=120, context=ssl.create_default_context()
    )


def frage(text, schluessel, modell, abbruch=lambda: False, oeffne=_netz, warte=time.sleep):
    """
    Frage stellen und auf die vollständige Antwort warten.
    Liefert (Antworttext, ungefähre Kosten in Dollar).
    """
    teile, grund, fertig, ein, aus = [], None, False, 0, 0
    try:
        with _oeffnen(_anfrage(text, schluessel, modell), abbruch, oeffne, warte) as strom:
            for zeile in strom:
                if abbruch():
                    raise Abgebrochen()
                if not zeile.startswith(b"data:"):
                    continue
                ereignis = json.loads(zeile[5:])
                art = ereignis.get("type")
                if art == "message_start":
                    nutzung = ereignis["message"].get("usage") or {}
                    ein = nutzung.get("input_tokens") or 0
                elif art == "content_block_delta":
                    if ereignis["delta"].get("type") == "text_delta":
                        teile.append(ereignis["delta"]["text"])
                elif art == "message_delta":
                    grund = ereignis["delta"].get("stop_reason") or grund
                    aus = (ereignis.get("usage") or {}).get("output_tokens") or aus
                elif art == "message_stop":
                    fertig = True
                elif art == "error":
                    raise ClaudeFehler(_fehlertext(500, zeile[5:]))
    except (OSError, ValueError, KeyError) as err:
        raise ClaudeFehler(_("The connection to Claude failed: %s") % err) from err
    if grund == "refusal":
        raise ClaudeFehler(_("Claude declined to evaluate this article."))
    if not fertig or grund != "end_turn":
        raise ClaudeFehler(
            _("Claude's answer is incomplete (%s). Nothing was applied.")
            % (grund or _("Connection lost"))
        )
    _name, preis_ein, preis_aus = MODELLE[modell]
    return "".join(teile), (ein * preis_ein + aus * preis_aus) / 1e6
