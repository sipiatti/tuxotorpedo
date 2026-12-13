"""Keyboard helpers that survive input methods (IBus, fcitx) on pygame 2 / SDL2.

(Shared with TuxoTorpedo; ``typed_char`` was added for TuxoRovás' word guess.)

On some Linux desktops (e.g. Linux Mint with IBus and the Hungarian layout)
letter keys arrive as KEYDOWN events whose ``key`` is 0 (K_UNKNOWN) and the
character is only in ``event.unicode``.  Arrow keys, Esc and Enter are not
affected.  TuxoTorpedo therefore

* calls ``pygame.key.stop_text_input()`` after opening the window (and only
  turns text input on while the player types a name), and
* matches letter commands by ``event.key``, then ``event.unicode``, then the
  physical scancode (only when the key code is unknown).
"""
from __future__ import annotations

import pygame


def _scan(letter: str):
    return getattr(pygame, f"KSCAN_{letter.upper()}", None)


def is_key(event, key: int, letters: str = "") -> bool:
    """True for a KEYDOWN of ``key`` (a pygame K_* constant) or of one of ``letters``."""
    if getattr(event, "type", None) != pygame.KEYDOWN:
        return False
    k = getattr(event, "key", None)
    if k == key:
        return True
    uni = getattr(event, "unicode", "") or ""
    if letters and len(uni) == 1 and uni in letters:
        return True
    if letters and k in (0, None, getattr(pygame, "K_UNKNOWN", 0)):
        sc = getattr(event, "scancode", None)
        if sc is not None and any(sc == _scan(ch) for ch in letters if ch.isalpha()):
            return True
    return False


def letter(event) -> str:
    """The command letter of a KEYDOWN (lower case), or '' – works with IBus-style events."""
    if getattr(event, "type", None) != pygame.KEYDOWN:
        return ""
    k = getattr(event, "key", 0) or 0
    if pygame.K_a <= k <= pygame.K_z:
        return chr(k)
    uni = (getattr(event, "unicode", "") or "").lower()
    if len(uni) == 1 and "a" <= uni <= "z":
        return uni
    sc = getattr(event, "scancode", None)
    if k == 0 and sc is not None:
        for ch in "abcdefghijklmnopqrstuvwxyz":
            if sc == _scan(ch):
                return ch
    return ""


def disable_text_input() -> None:
    try:
        pygame.key.stop_text_input()
    except (AttributeError, pygame.error):
        pass


def enable_text_input() -> None:
    try:
        pygame.key.start_text_input()
    except (AttributeError, pygame.error):
        pass


# Physical keys of the Hungarian (QWERTZ) layout, used only as the very last resort when an input
# method delivers neither a key code nor a character (key == 0 and unicode == "").
_HU_SCAN = {"KSCAN_0": "ö", "KSCAN_MINUS": "ü", "KSCAN_EQUALS": "ó", "KSCAN_LEFTBRACKET": "ő",
            "KSCAN_RIGHTBRACKET": "ú", "KSCAN_SEMICOLON": "é", "KSCAN_APOSTROPHE": "á", "KSCAN_BACKSLASH": "ű",
            "KSCAN_NONUSBACKSLASH": "í", "KSCAN_Y": "z", "KSCAN_Z": "y"}
HU_LETTERS = set("aábcdeéfghiíjklmnoóöőpqrstuúüűvwxyz")


def _hu_scan_map() -> dict:
    out = {}
    for ch in "abcdefghijklmnopqrstuvwx":
        sc = _scan(ch)
        if sc is not None:
            out[sc] = ch
    for name, ch in _HU_SCAN.items():
        sc = getattr(pygame, name, None)
        if sc is not None:
            out[sc] = ch
    return out


def typed_char(event) -> str:
    """The (lower case) Hungarian letter typed in a KEYDOWN event, or ''.

    Order: ``event.unicode`` (what the layout / input method produced), then the key code itself
    (SDL2 key codes of printable keys are their Unicode code points, e.g. K for 'é' is 0xE9), then the
    physical key on a Hungarian keyboard - but only when the key code is unknown (IBus: key == 0).
    Works without text input (``pygame.key.stop_text_input()``), which TuxoRovás keeps switched off.
    """
    if getattr(event, "type", None) != pygame.KEYDOWN:
        return ""
    if getattr(event, "mod", 0) & (pygame.KMOD_CTRL | pygame.KMOD_ALT | getattr(pygame, "KMOD_GUI", 0)) \
            and not getattr(event, "mod", 0) & getattr(pygame, "KMOD_MODE", 0):
        return ""
    uni = (getattr(event, "unicode", "") or "").lower()
    if len(uni) == 1 and uni in HU_LETTERS:
        return uni
    if len(uni) == 1 and uni in "õôûũ":                 # Latin-1 look-alikes of ő / ű
        return uni
    k = getattr(event, "key", 0) or 0
    if 0 < k < 0x110000:
        ch = chr(k).lower()
        if ch in HU_LETTERS:
            return ch
    if k in (0, getattr(pygame, "K_UNKNOWN", 0)) and not uni:
        sc = getattr(event, "scancode", None)
        if sc is not None:
            return _hu_scan_map().get(sc, "")
    return ""
