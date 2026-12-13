"""TuxoTorpedo pygame application: menu, shop, sea voyage, overlays, records, help, settings."""
from __future__ import annotations

import argparse
import math
import os
import random
import sys

import pygame

from . import __version__, theme
from .audio import Audio
from .engine import (DIFF, COLS, EXPEDITION_LEVELS, LANES, PRICES, SHOP_ITEMS, VIEW_ROWS, WEAPONS, Game,
                     parse_coord)
from .i18n import set_lang, tr
from .keyinput import disable_text_input, enable_text_input, letter
from .resources import font, icon_path, image
from .storage import Store, key_of
from .ui import Button, IconButton, Particles, Slider, Snow, card, draw_background, mix, rainbow_title, text, wrap

W, H = theme.WIDTH, theme.HEIGHT
T = 84
BX, BY = (W - COLS * T) // 2, 66
BOARD = pygame.Rect(BX, BY, COLS * T, VIEW_ROWS * T)
LEFT_X, RIGHT_X = 34, BX + COLS * T + 46
SEA = (150, 212, 255)
SEA_DEEP = (118, 188, 246)
FOG = (222, 214, 246)
HARBOR = (255, 236, 200)
DANGER = (255, 96, 128)
HULL = (176, 170, 210)
HULL_EDGE = (92, 82, 140)
SHIP_FLAG = (255, 122, 162)
WEAPON_COLORS = {"torpedo": theme.BTN_BLUE, "heavy": theme.BTN_PURPLE, "salvo": theme.BTN_ORANGE,
                 "depth": theme.BTN_PINK, "buoy": theme.BTN_MINT}
SHOP_COLORS = {"repair": theme.BTN_MINT, "hull": theme.BTN_YELLOW, "radar": theme.BTN_BLUE}
MOVE_KEYS = {pygame.K_LEFT: "left", pygame.K_UP: "up", pygame.K_RIGHT: "right", pygame.K_KP7: "left",
             pygame.K_KP8: "up", pygame.K_KP9: "right"}


def diff_name(d):
    return tr(d)


def mode_name(m):
    return tr(m)


def digit(event) -> str:
    """'1'..'9' typed in a KEYDOWN (top row or keypad), IBus-safe (key == 0 → unicode / scancode)."""
    if getattr(event, "type", None) != pygame.KEYDOWN:
        return ""
    k = getattr(event, "key", 0) or 0
    if pygame.K_1 <= k <= pygame.K_9:
        return chr(k)
    if pygame.K_KP1 <= k <= pygame.K_KP9:
        return str(k - pygame.K_KP1 + 1)
    uni = getattr(event, "unicode", "") or ""
    if len(uni) == 1 and "1" <= uni <= "9":
        return uni
    if k in (0, getattr(pygame, "K_UNKNOWN", 0)):
        sc = getattr(event, "scancode", None)
        for i in range(1, 10):
            if sc is not None and sc == getattr(pygame, f"KSCAN_{i}", -1):
                return str(i)
    return ""


# ===================================================================== drawing
_CACHE: dict = {}


def draw_lives(surf, g, midright, size):
    """Hearts = attempts left in this expedition (full) / used (grey)."""
    total = DIFF[g.difficulty]["lives"]
    x = midright[0] - total * (size + 2)
    for i in range(total):
        ic = image("icons/heart.png" if i < g.lives else "icons/heart_empty.png", size)
        surf.blit(ic, (x + i * (size + 2), midright[1] - size // 2))


def wave_tile(kind: str) -> pygame.Surface:
    """A sea / fog / harbor tile of T px."""
    if kind in _CACHE:
        return _CACHE[kind]
    s = pygame.Surface((T, T), pygame.SRCALPHA)
    if kind == "sea":
        s.fill(SEA)
        for i, (y, x0) in enumerate(((20, 10), (46, 36), (70, 4))):
            pygame.draw.arc(s, (205, 236, 255), (x0, y, 26, 14), 0.2, 2.9, 3)
            pygame.draw.arc(s, (205, 236, 255), (x0 + 22, y, 26, 14), 0.2, 2.9, 3)
        pygame.draw.rect(s, (132, 198, 250), s.get_rect(), 1)
    elif kind == "fog":
        s.fill(FOG)
        for (cx, cy, r) in ((22, 26, 16), (44, 20, 18), (64, 30, 14), (30, 58, 18), (58, 60, 20)):
            pygame.draw.circle(s, (238, 232, 252), (cx, cy), r)
        for (cx, cy, r) in ((40, 40, 4), (16, 70, 3), (70, 12, 3)):
            pygame.draw.circle(s, (206, 196, 238), (cx, cy), r)
        pygame.draw.rect(s, (206, 196, 238), s.get_rect(), 1)
    elif kind == "harbor":
        s.fill(HARBOR)
        for y in range(0, T, 14):
            pygame.draw.line(s, (232, 200, 150), (0, y), (T, y), 2)
        pygame.draw.line(s, (232, 200, 150), (T // 2, 0), (T // 2, T), 2)
    elif kind == "finish":
        s.blit(wave_tile("sea"), (0, 0))
        sq = T // 6
        for i in range(6):
            for j in range(2):
                col = theme.WHITE if (i + j) % 2 == 0 else (72, 58, 112)
                pygame.draw.rect(s, col, (i * sq, T // 2 - sq + j * sq, sq, sq))
    _CACHE[kind] = s
    return s


def ship_surface(size: int, horizontal: bool, armored: bool, sunk: bool) -> pygame.Surface:
    """A whole enemy ship (pastel grey hull, portholes, turrets) covering size cells."""
    key = ("ship", size, horizontal, armored, sunk)
    if key in _CACHE:
        return _CACHE[key]
    L = size * T
    s = pygame.Surface((T, L), pygame.SRCALPHA)        # drawn vertical (bow at the bottom), rotated if needed
    hull = mix(HULL, (150, 150, 160), 0.6) if sunk else HULL
    edge = (110, 108, 120) if sunk else HULL_EDGE
    m = 12
    pts = [(m, m + 6), (T // 2, 4), (T - m, m + 6), (T - m, L - m - 14), (T // 2, L - 4), (m, L - m - 14)]
    if size == 1:
        pts = [(m, 22), (T // 2, 6), (T - m, 22), (T - m, L - 26), (T // 2, L - 6), (m, L - 26)]
    pygame.draw.polygon(s, (0, 0, 0, 40), [(x + 3, y + 5) for x, y in pts])
    pygame.draw.polygon(s, hull, pts)
    pygame.draw.polygon(s, edge, pts, 4)
    pygame.draw.line(s, mix(hull, theme.WHITE, 0.4), (m + 8, 24), (m + 8, L - 30), 4)
    for i in range(size):
        cy = i * T + T // 2
        tur = mix(hull, edge, 0.35)
        pygame.draw.circle(s, tur, (T // 2, cy), 13)
        pygame.draw.circle(s, edge, (T // 2, cy), 13, 3)
        pygame.draw.rect(s, edge, (T // 2 - 3, cy + 8, 6, 18), border_radius=3)
        if armored:
            for dx in (-22, 22):
                for dy in (-20, 20):
                    pygame.draw.circle(s, mix(edge, theme.WHITE, 0.25), (T // 2 + dx, cy + dy), 4)
    if armored:
        pygame.draw.polygon(s, (210, 190, 120) if not sunk else (150, 145, 135), pts, 3)
    if not sunk:
        pygame.draw.line(s, edge, (T // 2, T // 2 - 6), (T // 2, T // 2 - 32), 3)
        pygame.draw.polygon(s, SHIP_FLAG, [(T // 2, T // 2 - 32), (T // 2 + 16, T // 2 - 27), (T // 2, T // 2 - 22)])
    else:
        s.set_alpha(190)
    if horizontal:
        s = pygame.transform.rotate(s, 90)
    _CACHE[key] = s
    return s


def player_boat(hull_level: int) -> pygame.Surface:
    key = ("boat", hull_level)
    if key in _CACHE:
        return _CACHE[key]
    s = pygame.Surface((T, T), pygame.SRCALPHA)
    pts = [(14, 40), (T // 2, 8), (T - 14, 40), (T - 16, T - 8), (16, T - 8)]
    pygame.draw.polygon(s, (0, 0, 0, 40), [(x + 2, y + 4) for x, y in pts])
    pygame.draw.polygon(s, theme.WHITE, pts)
    pygame.draw.polygon(s, (74, 111, 165), pts, 4)
    pygame.draw.line(s, (255, 122, 162), (17, T - 22), (T - 17, T - 22), 5)
    for i in range(min(4, hull_level)):                  # hull upgrades: golden plates
        pygame.draw.rect(s, (255, 209, 102), (20 + i * 12, T - 34, 9, 7), border_radius=2)
    peng = image("penguins/sailor.png", 58)
    s.blit(peng, peng.get_rect(midbottom=(T // 2, T - 16)))
    _CACHE[key] = s
    return s


def weapon_icon(w: str, size: int) -> pygame.Surface:
    key = ("wicon", w, size)
    if key in _CACHE:
        return _CACHE[key]
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    ink = (74, 61, 107)

    def torp(cx, cy, col, length=40, wdt=12):
        r = pygame.Rect(0, 0, wdt, length)
        r.center = (cx, cy)
        pygame.draw.rect(s, col, r, border_radius=wdt // 2)
        pygame.draw.rect(s, ink, r, 3, border_radius=wdt // 2)
        pygame.draw.polygon(s, ink, [(cx - wdt // 2 - 3, r.bottom), (cx + wdt // 2 + 3, r.bottom), (cx, r.bottom - 7)])

    if w == "torpedo":
        torp(32, 30, (255, 255, 255))
    elif w == "heavy":
        torp(32, 30, (178, 145, 255), 44, 18)
        pygame.draw.line(s, ink, (26, 22), (38, 22), 3)
    elif w == "salvo":
        for cx in (14, 32, 50):
            torp(cx, 32, (255, 209, 102), 34, 10)
    elif w == "depth":
        for c in ((32, 14), (14, 32), (32, 32), (50, 32), (32, 50)):
            pygame.draw.circle(s, (255, 143, 171), c, 8)
            pygame.draw.circle(s, ink, c, 8, 3)
    elif w == "buoy":
        pygame.draw.circle(s, (255, 255, 255), (32, 36), 18)
        pygame.draw.circle(s, (255, 92, 120), (32, 36), 18, 6)
        pygame.draw.circle(s, ink, (32, 36), 19, 2)
        for r in (8, 14):
            pygame.draw.arc(s, (52, 170, 110), (32 - r, 14 - r, 2 * r, 2 * r), 0.6, 2.5, 3)
    elif w == "repair":
        pygame.draw.line(s, ink, (16, 48), (44, 20), 12)
        pygame.draw.line(s, (214, 220, 245), (16, 48), (44, 20), 6)
        pygame.draw.circle(s, ink, (46, 18), 12)
        pygame.draw.circle(s, (214, 220, 245), (46, 18), 7)
    elif w == "hull":
        pts = [(32, 6), (54, 14), (52, 38), (32, 58), (12, 38), (10, 14)]
        pygame.draw.polygon(s, (255, 209, 102), pts)
        pygame.draw.polygon(s, ink, pts, 4)
        text(s, "+1", 22, ink, "black", center=(32, 32))
    elif w == "radar":
        pygame.draw.circle(s, (155, 246, 255), (32, 32), 26)
        pygame.draw.circle(s, ink, (32, 32), 26, 3)
        for r in (9, 17):
            pygame.draw.circle(s, ink, (32, 32), r, 2)
        pygame.draw.line(s, (52, 170, 110), (32, 32), (50, 14), 5)
    elif w == "coin":
        pygame.draw.circle(s, (255, 214, 10), (32, 32), 24)
        pygame.draw.circle(s, (211, 158, 0), (32, 32), 24, 4)
        text(s, "T", 28, (211, 158, 0), "black", center=(32, 34))
    elif w == "shield":
        pts = [(32, 6), (54, 14), (52, 38), (32, 58), (12, 38), (10, 14)]
        pygame.draw.polygon(s, (116, 185, 255), pts)
        pygame.draw.polygon(s, ink, pts, 4)
    out = pygame.transform.smoothscale(s, (size, size))
    _CACHE[key] = out
    return out


# ===================================================================== scenes
class Scene:
    music: str | None = "menu"      # background track for this scene (None = keep current)
    typing = False

    def __init__(self, app: "App"):
        self.app = app
        self.buttons: list[Button] = []
        self.t = 0.0

    def handle(self, event):
        for b in self.buttons:
            if b.handle(event):
                return True
        return False

    def update(self, dt):
        self.t += dt
        for b in self.buttons:
            b.update(dt)
        self.refresh_audio_buttons()

    def draw(self, surf):
        for b in self.buttons:
            b.draw(surf)

    def audio_buttons(self, positions, size=52):
        """Round music / effects / settings (/ help) buttons."""
        app = self.app
        out = [IconButton(positions[0], "icons/music.png", theme.BTN_MINT, app.toggle_music, size, tr("tip_music")),
               IconButton(positions[1], "icons/speaker.png", theme.BTN_BLUE, app.toggle_sfx, size, tr("tip_sfx"))]
        if len(positions) > 2:
            out.append(IconButton(positions[2], "icons/gear.png", theme.BTN_PURPLE,
                                  lambda: app.goto(SettingsScene(app, self)), size, tr("tip_settings")))
        if len(positions) > 3:
            out.append(IconButton(positions[3], "icons/question.png", theme.BTN_ORANGE,
                                  lambda: app.goto(HelpScene(app, self)), size, tr("tip_help")))
        self.sound_btns = out
        self.buttons += out
        return out

    def refresh_audio_buttons(self):
        btns = getattr(self, "sound_btns", None)
        if not btns:
            return
        a = self.app.audio
        btns[0].icon = "icons/music_off.png" if a.music_muted else "icons/music.png"
        btns[0].colors = theme.BTN_GREY if a.music_muted else theme.BTN_MINT
        btns[1].icon = "icons/speaker_off.png" if a.sfx_muted else "icons/speaker.png"
        btns[1].colors = theme.BTN_GREY if a.sfx_muted else theme.BTN_BLUE

    def on_language(self):
        """Called after a language switch; scenes rebuild their labels."""


class MenuNav:
    """Keyboard focus for a column/row of buttons: arrows / Tab move, Enter / Space press the focused one."""

    PREV = (pygame.K_UP, pygame.K_LEFT)
    NEXT = (pygame.K_DOWN, pygame.K_RIGHT)

    def __init__(self, buttons, default: int = 0):
        self.buttons = buttons
        self.default = default
        self.focus: int | None = None

    def _show(self):
        for i, b in enumerate(self.buttons):
            b.hover = i == self.focus

    def move(self, d: int):
        n = len(self.buttons)
        start = self.default if self.focus is None else self.focus
        self.focus = start if self.focus is None and d else (start + d) % n
        if Button.on_hover:
            Button.on_hover()
        self._show()

    def draw(self, surf, t: float = 0.0):
        if self.focus is None or self.focus >= len(self.buttons):
            return
        b = self.buttons[self.focus]
        r = b.rect.move(0, -int(b._lift)).inflate(14, 14)
        r.h += 6
        pulse = 0.5 + 0.5 * math.sin(t * 6)
        pygame.draw.rect(surf, mix(theme.TEXT, theme.WHITE, 0.15 * pulse), r, width=4, border_radius=b.radius + 7)

    def handle(self, event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            self.focus = None
            return False
        if event.type != pygame.KEYDOWN:
            return False
        if event.key in self.PREV or (event.key == pygame.K_TAB and event.mod & pygame.KMOD_SHIFT):
            self.move(-1)
            return True
        if event.key in self.NEXT or event.key == pygame.K_TAB:
            self.move(1)
            return True
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            b = self.buttons[self.default if self.focus is None else self.focus]
            if b.action and b.enabled:
                if Button.on_click:
                    Button.on_click()
                b.action()
            return True
        return False


class ConfirmDialog:
    """Modal yes / cancel card drawn on top of a scene. "Cancel" has the keyboard focus by default."""

    def __init__(self, title: str, lines: list[str], on_yes, on_cancel, note: str | None = None):
        self.title, self.lines, self.note = title, lines, note
        self.on_yes, self.on_cancel = on_yes, on_cancel
        self.t = 0.0
        y = 430
        self.yes_btn = Button((W // 2 - 230, y, 210, 58), tr("yes"), theme.BTN_ORANGE, icon="icons/restart.png",
                              action=on_yes)
        self.cancel_btn = Button((W // 2 + 20, y, 210, 58), tr("cancel"), theme.BTN_MINT, action=on_cancel)
        self.buttons = [self.yes_btn, self.cancel_btn]
        self.nav = MenuNav(self.buttons, default=1)
        self.nav.focus = 1
        self.nav._show()

    def handle(self, event) -> bool:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.on_cancel()
            return True
        if self.nav.handle(event):
            return True
        for b in self.buttons:
            if b.handle(event):
                return True
        return True

    def update(self, dt):
        self.t += dt
        for b in self.buttons:
            b.update(dt)

    def draw(self, surf):
        v = pygame.Surface((W, H), pygame.SRCALPHA)
        v.fill((70, 50, 110, 150))
        surf.blit(v, (0, 0))
        box = pygame.Rect(W // 2 - 340, 170, 680, 360)
        card(surf, box, radius=30)
        rainbow_title(surf, self.title, 50, (W // 2, 218), self.t, wave=3)
        y = 290
        f = font(24, "bold")
        for line in self.lines:
            for part in wrap(line, f, box.w - 80):
                text(surf, part, 24, theme.TEXT, "bold", center=(W // 2, y))
                y += 32
        if self.note:
            text(surf, self.note, 20, theme.TEXT_SOFT, "bold", center=(W // 2, y + 8))
        for b in self.buttons:
            b.draw(surf)
        self.nav.draw(surf, self.t)




# ===================================================================== menu
class MenuScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.confirm: ConfirmDialog | None = None
        self.build()

    def build(self):
        app = self.app
        cur = app.store.current()
        x, w = W // 2 - 200, 400
        y = 250
        self.buttons = []
        if cur:
            key = "retry_game" if cur.get("status") == "lost" else "continue_game"
            self.buttons.append(Button((x, y, w, 52), tr(key, m=mode_name(cur.get("mode", "expedition")),
                                                         d=diff_name(cur.get("difficulty", "easy")).lower(),
                                                         l=cur.get("level", 1)),
                                       theme.BTN_MINT, size=22, action=app.continue_game))
            y += 60
        self.diff_btn = Button((x, y, w, 52), "", theme.BTN_BLUE, icon="icons/level.png", size=24, action=self.flip_diff)
        self.exp_btn = Button((x, y + 60, w, 52), tr("btn_expedition"), theme.BTN_ORANGE, icon="icons/star.png",
                              size=24, action=lambda: self.ask_new("expedition"))
        self.end_btn = Button((x, y + 120, w, 52), tr("btn_endless"), theme.BTN_PINK, icon="icons/infinity.png",
                              size=24, action=lambda: self.ask_new("endless"))
        self.buttons += [
            self.diff_btn, self.exp_btn, self.end_btn,
            Button((x, y + 180, w, 52), tr("howto"), theme.BTN_PURPLE, icon="icons/question.png", size=24,
                   action=lambda: app.goto(HelpScene(app, self))),
            Button((x, y + 240, w, 52), tr("records"), theme.BTN_YELLOW, icon="icons/trophy.png", size=24,
                   action=lambda: app.goto(RecordsScene(app, self))),
            Button((x, y + 300, w, 52), tr("quit"), theme.BTN_GREY, size=24, action=app.quit),
        ]
        nav_buttons = list(self.buttons)
        self.audio_buttons([(46, H - 46), (108, H - 46), (170, H - 46)], 50)
        self.nav = MenuNav(nav_buttons)
        self._label_diff()

    def _label_diff(self):
        d = self.app.store.settings.get("difficulty", "easy")
        self.diff_btn.label = tr("difficulty", d=diff_name(d))
        self.diff_btn.colors = theme.BTN_BLUE if d == "easy" else theme.BTN_PURPLE

    def flip_diff(self):
        s = self.app.store.settings
        s["difficulty"] = "hard" if s.get("difficulty", "easy") == "easy" else "easy"
        self.app.store.save()
        self._label_diff()

    def ask_new(self, mode):
        cur = self.app.store.current()
        if cur:
            self.confirm = ConfirmDialog(tr("confirm_title"), [tr("confirm_text")], lambda: self.do_new(mode),
                                         self.cancel, note=tr("confirm_now", m=mode_name(cur.get("mode", "expedition")),
                                                              l=cur.get("level", 1), s=cur.get("score", 0)))
        else:
            self.do_new(mode)

    def cancel(self):
        self.confirm = None

    def do_new(self, mode):
        self.confirm = None
        self.app.abandon_saved()
        self.app.new_game(mode)

    def on_language(self):
        self.build()

    def update(self, dt):
        super().update(dt)
        if self.confirm:
            self.confirm.update(dt)

    def draw_mini_sea(self, surf, cx, cy):
        s = 56
        x0, y0 = cx - 5 * s // 2, cy - 5 * s // 2
        card(surf, (x0 - 12, y0 - 12, 5 * s + 24, 5 * s + 24), radius=22)
        for j in range(5):
            for i in range(5):
                kind = "fog" if j < 2 else "sea"
                surf.blit(pygame.transform.smoothscale(wave_tile(kind), (s, s)), (x0 + i * s, y0 + j * s))
        ship = pygame.transform.smoothscale(ship_surface(2, True, False, False), (2 * s, s))
        surf.blit(ship, (x0 + 2 * s, y0 + 2 * s))
        pygame.draw.circle(surf, theme.WHITE, (x0 + int(0.5 * s), y0 + int(2.5 * s)), 9, 3)
        boat = pygame.transform.smoothscale(player_boat(0), (s, s))
        bob = math.sin(self.t * 3) * 3
        surf.blit(boat, (x0 + 1 * s, y0 + 4 * s + bob))

    def draw(self, surf):
        rainbow_title(surf, "TuxoTorpedo", 100, (W // 2, 98), self.t)
        text(surf, tr("subtitle"), 40, (92, 184, 255), "black", center=(W // 2, 172), outline=theme.WHITE, outline_w=3)
        text(surf, tr("tagline"), 22, theme.TEXT_SOFT, "bold", center=(W // 2, 214))
        self.draw_mini_sea(surf, 190, 440)
        bob = math.sin(self.t * 2.2) * 8
        img = image("penguins/sailor_happy.png", 240)
        surf.blit(img, img.get_rect(midbottom=(W - 190, 610 + bob)))
        super().draw(surf)
        self.nav.draw(surf, self.t)
        info = None
        if self.diff_btn.hover:
            info = tr(f"diff_info_{self.app.store.settings.get('difficulty', 'easy')}")
        elif self.exp_btn.hover:
            info = tr("mode_info_expedition")
        elif self.end_btn.hover:
            info = tr("mode_info_endless")
        if info:
            text(surf, info, 21, theme.TEXT, "bold", center=(W // 2, H - 24))
        text(surf, f"v{__version__}", 18, theme.TEXT_SOFT, "medium", midright=(W - 16, H - 20))
        if self.confirm:
            self.confirm.draw(surf)

    def handle(self, event):
        if self.confirm:
            return self.confirm.handle(event)
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.quit()
            return True
        if self.nav.handle(event):
            return True
        return super().handle(event)


# ===================================================================== shop
class ShopScene(Scene):
    music = "menu"

    def __init__(self, app, game: Game):
        super().__init__(app)
        self.game = game
        self.msg = None
        self.msg_t = 0.0
        self.particles = Particles()
        self.build()

    def build(self):
        self.buttons = []
        self.items = []
        cw, ch, gap = 260, 150, 18
        x0 = (W - (4 * cw + 3 * gap)) // 2
        for i, item in enumerate(SHOP_ITEMS):
            r = pygame.Rect(x0 + (i % 4) * (cw + gap), 150 + (i // 4) * (ch + gap), cw, ch)
            if i >= 4:
                r.x += (cw + gap) // 2
            b = Button(r, "", WEAPON_COLORS.get(item, SHOP_COLORS.get(item, theme.BTN_BLUE)), size=20, radius=22,
                       action=lambda it=item: self.buy(it))
            self.items.append((item, b))
            self.buttons.append(b)
        self.sail_btn = Button((W // 2 + 20, 560, 300, 64), tr("shop_sail"), theme.BTN_MINT, icon="icons/arrow_right.png",
                               size=28, action=self.sail)
        self.menu_btn = Button((W // 2 - 320, 560, 300, 64), tr("save_menu"), theme.BTN_PURPLE, icon="icons/home.png",
                               size=24, action=self.to_menu)
        self.buttons += [self.menu_btn, self.sail_btn]
        self.nav = MenuNav(self.buttons, default=len(self.buttons) - 1)
        self.audio_buttons([(46, H - 40), (108, H - 40), (170, H - 40), (232, H - 40)], 48)

    def on_language(self):
        self.build()

    def item_name(self, item):
        return tr(f"w_{item}") if item in WEAPONS else tr(f"i_{item}")

    def buy(self, item):
        g = self.game
        if g.buy(item):
            self.app.audio.play("hint_gain")
            self.msg = tr("bought", i=self.item_name(item))
            b = dict(self.items)[item]
            self.particles.sparkle(b.rect.centerx, b.rect.centery, 16, theme.HINT_GLOW)
            self.app.store.save_game(g.to_dict())
        else:
            self.app.audio.play("denied")
            self.msg = tr("too_poor")
        self.msg_t = 2.5

    def sail(self):
        self.game.start_level()
        self.app.store.save_game(self.game.to_dict())
        self.app.goto(PlayScene(self.app, self.game))

    def to_menu(self):
        self.app.store.save_game(self.game.to_dict())
        self.app.goto(MenuScene(self.app))

    def update(self, dt):
        super().update(dt)
        self.particles.update(dt)
        self.msg_t = max(0.0, self.msg_t - dt)
        for item, b in self.items:
            b.enabled = True
            b.colors = (WEAPON_COLORS.get(item) or SHOP_COLORS.get(item)) if self.game.can_buy(item) else theme.BTN_GREY

    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.to_menu()
            return True
        if self.nav.handle(event):
            return True
        return super().handle(event)

    def draw(self, surf):
        g = self.game
        rainbow_title(surf, tr("shop_title"), 60, (W // 2, 50), self.t, wave=3)
        text(surf, tr("shop_sub", n=g.level) + " · " + diff_name(g.difficulty), 24, theme.TEXT_SOFT, "bold",
             center=(W // 2, 100))
        # wallet / ship status
        surf.blit(weapon_icon("coin", 44), (60, 40))
        text(surf, str(g.coins), 40, theme.TEXT, "black", midleft=(112, 64))
        surf.blit(weapon_icon("shield", 38), (W - 270, 30))
        text(surf, f"{g.armor}/{g.max_armor}", 30, theme.TEXT, "black", midleft=(W - 226, 50))
        draw_lives(surf, g, (W - 56, 126), 24)
        surf.blit(weapon_icon("radar", 38), (W - 270, 74))
        text(surf, str(g.radar), 30, theme.TEXT, "black", midleft=(W - 226, 94))
        super().draw(surf)
        for item, b in self.items:
            r = b.rect.move(0, -int(b._lift))
            surf.blit(weapon_icon(item, 56), (r.x + 14, r.y + 14))
            text(surf, self.item_name(item), 22, theme.WHITE, "black", midleft=(r.x + 80, r.y + 34),
                 outline=b.colors[1], outline_w=2)
            for j, line in enumerate(wrap(tr(f"d_{item}"), font(16, "bold"), r.w - 28)[:2]):
                text(surf, line, 16, theme.WHITE, "bold", topleft=(r.x + 14, r.y + 58 + j * 19), outline=b.colors[1],
                     outline_w=1)
            surf.blit(weapon_icon("coin", 26), (r.right - 74, r.bottom - 36))
            text(surf, str(PRICES[item]), 22, theme.WHITE, "black", midleft=(r.right - 44, r.bottom - 22),
                 outline=b.colors[1])
            have = g.inventory.get(item) if item in g.inventory else None
            if item == "repair":
                have = f"{g.armor}/{g.max_armor}"
            elif item == "hull":
                have = f"{g.hull_upgrades}/4"
            elif item == "radar":
                have = f"{g.radar}/4"
            text(surf, tr("shop_have", n=have), 16, theme.WHITE, "black", midleft=(r.x + 14, r.bottom - 22),
                 outline=b.colors[1])
        self.nav.draw(surf, self.t)
        self.particles.draw(surf)
        if self.msg and self.msg_t > 0:
            text(surf, self.msg, 24, theme.TEXT, "black", center=(W // 2, 520))
        text(surf, tr("shop_keys"), 17, theme.TEXT_SOFT, "medium", center=(W // 2 + 120, H - 18))


# ===================================================================== play
class PlayScene(Scene):
    music = "game"

    def __init__(self, app, game: Game):
        super().__init__(app)
        self.game = game
        self.weapon = "torpedo"
        self.typed = ""
        self.hover_cell = None
        self.queue: list = []            # pending animation events
        self.anim = None                 # current {"ev", "t", "dur"}
        self.scroll = 0.0                # rows the viewport is still sliding up (1 after a move, more on auto-sail)
        self.scroll_rate = 1 / 0.28
        self.slide_dx = 0.0
        self.shake = 0.0
        self.particles = Particles()
        self.popups: list = []           # [x, y, text, color, age]
        self.msg = (tr("msg_start"), theme.TEXT)
        self.msg_t = 3.0
        self.overlay = None
        self.flash_cells: dict = {}      # cell -> seconds left (muzzle flash)
        self.build_buttons()

    def build_buttons(self):
        self.buttons = []
        self.weapon_btns = []
        for i, w in enumerate(WEAPONS):
            b = Button((RIGHT_X, 110 + i * 70, 330, 60), "", WEAPON_COLORS[w], size=20, radius=16,
                       action=lambda w=w: self.select(w))
            self.weapon_btns.append((w, b))
            self.buttons.append(b)
        self.audio_buttons([(RIGHT_X + 30, 540), (RIGHT_X + 92, 540), (RIGHT_X + 154, 540),
                            (RIGHT_X + 216, 540)], 48)
        self.buttons.append(IconButton((RIGHT_X + 278, 540), "icons/pause.png", theme.BTN_PINK, self.pause, 48,
                                       tr("tip_pause")))

    def on_language(self):
        self.build_buttons()

    # ------------------------------------------------------------ helpers
    def busy(self) -> bool:
        return self.anim is not None or bool(self.queue) or self.scroll > 0 or self.overlay is not None

    def say(self, msg, color=theme.TEXT, dur=2.4):
        self.msg = (msg, color)
        self.msg_t = dur

    def sfx(self, name, vol=1.0):
        self.app.audio.play(name, vol)

    def save(self):
        self.app.store.save_game(self.game.to_dict())

    def vb_float(self) -> float:
        return self.game.view_bottom - self.scroll

    def cell_rect(self, c) -> pygame.Rect:
        vb = self.vb_float()
        x = BX + c[0] * T
        y = BY + (VIEW_ROWS - 1 - (c[1] - vb)) * T
        return pygame.Rect(int(x), int(round(y)), T, T)

    def cell_center(self, c):
        return self.cell_rect(c).center

    def cell_at(self, pos):
        if not BOARD.collidepoint(pos):
            return None
        g = self.game
        col = (pos[0] - BX) // T
        row = g.view_bottom + (VIEW_ROWS - 1 - (pos[1] - BY) // T)
        return (col, row)

    def select(self, w):
        if w != "torpedo" and not self.game.can_use(w):
            self.sfx("denied")
            self.say(tr("msg_no_item"), theme.WRONG)
            return
        self.weapon = w
        self.sfx("flag", 0.6)

    def cycle(self, d):
        avail = [w for w in WEAPONS if self.game.can_use(w)]
        i = avail.index(self.weapon) if self.weapon in avail else 0
        self.weapon = avail[(i + d) % len(avail)]
        self.sfx("flag", 0.5)

    def typed_target(self):
        if len(self.typed) == 2:
            return parse_coord(self.typed, self.game.view_bottom)
        return None

    # ------------------------------------------------------------ actions
    def fire_at(self, target):
        g = self.game
        if self.busy() or g.status != "playing" or g.phase != "aim":
            return
        if not g.in_view(target):
            self.say(tr("msg_out_view"), theme.WRONG)
            self.sfx("denied")
            return
        if not g.can_use(self.weapon):
            self.weapon = "torpedo"
        evs = g.fire(self.weapon, target)
        self.typed = ""
        if not evs:
            self.sfx("denied")
            return
        if not g.can_use(self.weapon):
            self.weapon = "torpedo"
        self.queue += evs
        self.save()

    def hold_fire(self):
        g = self.game
        if not self.busy() and g.status == "playing" and g.phase == "aim":
            g.skip_shot()
            self.typed = ""
            self.save()

    def do_move(self, direction):
        g = self.game
        if self.busy() or g.status != "playing" or g.phase != "move":
            return
        if direction != "hold" and g.move_options().get(direction) is None:
            self.say(tr("msg_blocked"), theme.WRONG)
            self.sfx("denied")
            return
        old_x = g.x
        evs = g.move(direction)
        if not evs:
            return
        if evs[0]["type"] == "move":
            self.scroll = 1.0
            self.scroll_rate = 1 / 0.28
            self.slide_dx = old_x - g.x
            self.sfx("step")
        self.queue += evs[1:]
        self.save()

    def pause(self):
        if self.overlay is None and self.game.status == "playing":
            self.overlay = PauseOverlay(self.app, self)

    def leave_to_menu(self):
        self.save()
        self.app.goto(MenuScene(self.app))

    def ask_new(self):
        self.app.goto(MenuScene(self.app))
        self.app.scene.ask_new(self.game.mode)

    # ------------------------------------------------------------ events
    def handle(self, event):
        if self.overlay:
            return self.overlay.handle(event)
        if event.type == pygame.KEYDOWN:
            return self.handle_key(event)
        if event.type == pygame.MOUSEMOTION:
            self.hover_cell = self.cell_at(event.pos)
        if event.type == pygame.MOUSEWHEEL:
            self.cycle(-event.y if event.y else 0)
            return True
        if super().handle(event):
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            c = self.cell_at(event.pos)
            if c is None:
                return False
            g = self.game
            if g.phase == "aim":
                self.fire_at(c)
            elif g.phase == "move":
                if g.must_hold():
                    self.do_move("hold")
                else:
                    for d, dest in g.move_options().items():
                        if dest == c:
                            self.do_move(d)
            return True
        return False

    def handle_key(self, event) -> bool:
        g = self.game
        if event.key == pygame.K_ESCAPE:
            if self.typed:
                self.typed = ""
            else:
                self.pause()
            return True
        if letter(event) == "p":
            self.pause()
            return True
        if g.phase == "move":
            if event.key in MOVE_KEYS:
                self.do_move(MOVE_KEYS[event.key])
                return True
            if event.key in (pygame.K_SPACE, pygame.K_DOWN, pygame.K_KP2) and g.must_hold():
                self.do_move("hold")
                return True
            return False
        # aim phase
        ch = letter(event)
        if ch and ch.upper() in LANES:
            self.typed = ch.upper()
            return True
        d = digit(event)
        if d:
            if len(self.typed) == 1:
                self.typed += d
                if self.typed_target() is None:
                    self.say(tr("msg_bad_coord", c=self.typed), theme.WRONG)
                    self.typed = self.typed[0]
            elif "1" <= d <= str(len(WEAPONS)):
                self.select(WEAPONS[int(d) - 1])
            return True
        if event.key == pygame.K_BACKSPACE:
            self.typed = self.typed[:-1]
            return True
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            tgt = self.typed_target()
            if tgt:
                self.fire_at(tgt)
            elif self.typed:
                self.say(tr("msg_bad_coord", c=self.typed or "?"), theme.WRONG)
                self.sfx("denied")
            return True
        if event.key == pygame.K_TAB:
            self.cycle(-1 if event.mod & pygame.KMOD_SHIFT else 1)
            return True
        if event.key == pygame.K_SPACE:
            self.hold_fire()
            return True
        return False

    # ------------------------------------------------------------ animation
    def start_anim(self, ev):
        dur = {"shot": 0.42, "buoy": 0.5, "enemy_fire": 0.62, "finish": 0.3, "hold": 0.25}.get(ev["type"], 0.3)
        self.anim = {"ev": ev, "t": 0.0, "dur": dur}
        if ev["type"] == "shot":
            self.sfx("bot_go", 0.7)
        elif ev["type"] == "enemy_fire":
            self.sfx("drop", 0.7)
            self.flash_cells[tuple(ev["from"])] = 0.5
            if ev.get("fog"):
                self.say(tr("msg_fog_fire"), theme.WARN)

    def end_anim(self, ev):
        g = self.game
        t = ev["type"]
        if t == "shot":
            best = None
            for r in ev["results"]:
                cx, cy = self.cell_center(r["cell"])
                if r["result"] == "miss":
                    self.splash(cx, cy)
                else:
                    self.particles.sparkle(cx, cy, 18, (255, 140, 60))
                    self.particles.confetti(cx, cy, 10, 160)
                order = ["miss", "dent", "hit", "sunk"].index(r["result"])
                if best is None or order > ["miss", "dent", "hit", "sunk"].index(best["result"]):
                    best = r
            if best["result"] == "sunk":
                self.sfx("boom", 0.8)
                self.sfx("hint_gain", 0.6)
                self.say(tr("msg_sunk", k=tr("k_" + best["kind"]), c=best["reward"]), theme.GOOD)
                cx, cy = self.cell_center(best["cell"])
                self.popups.append([cx, cy, f"+{best['reward']}", (211, 158, 0), 0.0])
            elif best["result"] == "hit":
                self.sfx("smash")
                self.say(tr("msg_hit"), theme.GOOD, 1.5)
            elif best["result"] == "dent":
                self.sfx("flag")
                self.say(tr("msg_dent"), theme.TEXT, 2.0)
            else:
                self.sfx("unflag")
                self.say(tr("msg_miss"), theme.TEXT_SOFT, 1.2)
        elif t == "buoy":
            self.sfx("hint")
            self.say(tr("msg_buoy"), theme.GOOD)
            cx, cy = self.cell_center(ev["target"])
            self.particles.sparkle(cx, cy, 20, (110, 214, 160))
            if g.anchored and g.status == "playing":
                self.say(tr("msg_anchor"), theme.TEXT, 2.4)
                self.do_move("hold")             # the buoy is the turn's shot and the ship stays at anchor
        elif t == "enemy_fire":
            cx, cy = self.cell_center(ev["target"] if "target" in ev else g.pos)
            if ev["hit"]:
                self.sfx("boom")
                self.shake = 0.35
                self.particles.sparkle(cx, cy, 22, (255, 120, 80))
                if ev.get("sunk_player"):
                    pass
                else:
                    self.popups.append([cx, cy - 20, f"-{ev['damage']}", theme.WRONG, 0.0])
                    self.say(tr("msg_enemy_hit", d=ev["damage"]) if g.armor > 0 else tr("msg_last_armor"), theme.WRONG)
            else:
                self.splash(cx, cy)
                self.sfx("unflag", 0.6)
                if not ev.get("fog"):
                    self.say(tr("msg_enemy_miss"), theme.TEXT_SOFT, 1.4)
        elif t == "finish":
            self.sfx("victory" if g.status == "won" else "level")
            self.app.audio.duck()
            self.overlay = LevelOverlay(self.app, self)
        if g.status == "lost" and not self.queue:
            self.sfx("defeat")
            self.app.audio.duck()
            if g.lives > 0:
                self.app.store.save_game(g.to_dict())
                self.overlay = ResultOverlay(self.app, self, "lost")
            else:
                self.overlay = ResultOverlay(self.app, self, "final")

    def splash(self, cx, cy):
        self.particles.sparkle(cx, cy, 14, (255, 255, 255))
        self.particles.sparkle(cx, cy, 8, (150, 212, 255))

    def update(self, dt):
        super().update(dt)
        self.particles.update(dt)
        self.msg_t = max(0.0, self.msg_t - dt)
        self.shake = max(0.0, self.shake - dt)
        for c in list(self.flash_cells):
            self.flash_cells[c] -= dt
            if self.flash_cells[c] <= 0:
                del self.flash_cells[c]
        for p in self.popups:
            p[4] += dt
            p[1] -= 40 * dt
        self.popups = [p for p in self.popups if p[4] < 1.4]
        if self.overlay:
            self.overlay.update(dt)
            return
        if self.scroll > 0:
            self.scroll = max(0.0, self.scroll - dt * self.scroll_rate)
            if self.scroll > 0:
                return
        if self.anim:
            self.anim["t"] += dt
            if self.anim["t"] >= self.anim["dur"]:
                ev = self.anim["ev"]
                self.anim = None
                self.end_anim(ev)
        if self.anim is None and self.queue and self.overlay is None:
            self.start_anim(self.queue.pop(0))
        if not self.busy() and self.game.status == "playing" and self.game.can_auto_finish():
            self.auto_finish()
        for w, b in self.weapon_btns:
            b.colors = WEAPON_COLORS[w] if self.game.can_use(w) else theme.BTN_GREY

    def auto_finish(self):
        """No enemies left and the finish line in view: the ship sails in on its own (animated slide)."""
        g = self.game
        evs = g.auto_finish()
        if not evs:
            return
        rows = evs[0]["to"] - evs[0]["from"]
        self.scroll = float(rows)
        self.scroll_rate = rows / min(1.8, 0.3 * rows + 0.2)
        self.slide_dx = 0
        self.typed = ""
        self.sfx("step")
        self.say(tr("msg_auto"), theme.GOOD, 2.5)
        self.queue += evs[1:]
        self.save()

    # ------------------------------------------------------------ drawing
    def draw(self, surf):
        g = self.game
        ox = int(math.sin(self.shake * 60) * 6 * self.shake / 0.35) if self.shake else 0
        self.draw_board(surf, ox)
        self.draw_left(surf)
        self.draw_right(surf)
        self.particles.draw(surf)
        for x, y, msg, col, age in self.popups:
            text(surf, msg, 30, col, "black", center=(x, y), outline=theme.WHITE, outline_w=3)
        # bottom line: phase hint or message
        if self.msg and self.msg_t > 0:
            text(surf, self.msg[0], 24, self.msg[1], "black", center=(BX + COLS * T // 2, H - 26), outline=theme.WHITE)
        else:
            if self.busy():
                hint = tr("phase_enemy") if self.anim and self.anim["ev"]["type"] == "enemy_fire" else ""
            elif g.phase == "aim":
                hint = tr("phase_aim")
            else:
                hint = tr("phase_hold") if g.must_hold() else tr("phase_move")
            if hint:
                text(surf, hint, 16, theme.TEXT, "bold", center=(W // 2, H - 24))
        if self.overlay:
            self.overlay.draw(surf)

    def draw_board(self, surf, ox=0):
        g = self.game
        frame = BOARD.inflate(16, 16).move(ox, 0)
        card(surf, frame, color=(255, 255, 255), radius=16, shadow=6)
        clip = surf.get_clip()
        surf.set_clip(BOARD.move(ox, 0))
        vb = g.view_bottom
        # while the view slides (scroll > 0) lower rows come into sight at the bottom: draw them too,
        # otherwise they stay blank (white) during the auto-sail into the finish
        top = vb - self.scroll
        rows = range(math.floor(top) - 1, vb + VIEW_ROWS + 1)
        aim_cells = set()
        if not self.busy() and g.phase == "aim" and g.status == "playing":
            tgt = self.typed_target() or (self.hover_cell if self.hover_cell and g.in_view(self.hover_cell) else None)
            if tgt:
                aim_cells = set(g.pattern(self.weapon, tgt))
        show_danger = g.status == "playing"
        for row in rows:
            for col in range(COLS):
                c = (col, row)
                r = self.cell_rect(c).move(ox, 0)
                if row >= g.length:
                    surf.blit(wave_tile("harbor"), r)
                elif c not in g.seen and row >= 0:
                    surf.blit(wave_tile("fog"), r)
                elif row == g.length - 1:
                    surf.blit(wave_tile("finish"), r)
                else:
                    surf.blit(wave_tile("sea"), r)
                    if show_danger and row >= 0 and g.danger(c):
                        v = pygame.Surface((T, T), pygame.SRCALPHA)
                        v.fill((*DANGER, 46 + 24 * min(2, g.danger(c) - 1)))
                        surf.blit(v, r)
                mark = g.marks.get(f"{col},{row}")
                if mark == "miss":
                    pygame.draw.circle(surf, theme.WHITE, r.center, 14, 4)
                    pygame.draw.circle(surf, (205, 236, 255), r.center, 7, 2)
        # harbor pier + penguin flag
        if g.length - 1 + 1 <= vb + VIEW_ROWS:
            hr = self.cell_rect((0, g.length)).move(ox, 0)
            pygame.draw.rect(surf, (198, 139, 89), (BX + ox, hr.bottom - 14, COLS * T, 14))
            for i in range(COLS):
                pygame.draw.rect(surf, (138, 90, 50), (BX + ox + i * T + T // 2 - 5, hr.bottom - 26, 10, 26), border_radius=3)
        # enemy ships (only seen cells, sunk ships whole)
        for s in g.ships:
            vis = [c for c in s.cells if c in g.seen]
            if not vis:
                continue
            img = ship_surface(s.size, s.horizontal, s.armored, s.sunk)
            x0 = min(c[0] for c in s.cells)
            y_top = max(c[1] for c in s.cells)
            origin = self.cell_rect((x0, y_top)).move(ox, 0).topleft
            for c in vis:
                r = self.cell_rect(c).move(ox, 0)
                area = pygame.Rect(r.x - origin[0], r.y - origin[1], T, T)
                surf.blit(img, r, area)
                if s.sunk:
                    v = pygame.Surface((T, T), pygame.SRCALPHA)
                    v.fill((60, 90, 140, 60))
                    surf.blit(v, r)
                    for k in range(3):
                        bx = r.x + 18 + k * 22
                        by = r.y + 20 + int((self.t * 30 + k * 23 + c[1] * 7) % 50)
                        pygame.draw.circle(surf, (230, 245, 255), (bx, by), 4, 2)
                    continue
                hp = s.hp_at(c)
                if hp <= 0:
                    self.draw_fire(surf, r)
                elif s.armored and hp < s.cell_hp:
                    pygame.draw.lines(surf, (74, 61, 107), False, [(r.x + 22, r.y + 20), (r.x + 38, r.y + 38),
                                                                  (r.x + 32, r.y + 48), (r.x + 54, r.y + 64)], 4)
                if c in self.flash_cells:
                    pygame.draw.circle(surf, (255, 230, 90), r.center, int(10 + 40 * self.flash_cells[c]))
        # move arrows
        if not self.busy() and g.phase == "move" and g.status == "playing":
            for d, dest in g.move_options().items():
                if dest is None:
                    continue
                r = self.cell_rect(dest).move(ox, 0)
                v = pygame.Surface((T, T), pygame.SRCALPHA)
                pulse = 0.5 + 0.5 * math.sin(self.t * 6)
                pygame.draw.rect(v, (107, 214, 160, int(90 + 60 * pulse)), v.get_rect().inflate(-8, -8), border_radius=14)
                surf.blit(v, r)
                ang = {"left": 45, "up": 0, "right": -45}[d]
                arrow = pygame.Surface((40, 40), pygame.SRCALPHA)
                pygame.draw.polygon(arrow, theme.WHITE, [(20, 2), (38, 22), (27, 22), (27, 38), (13, 38), (13, 22), (2, 22)])
                pygame.draw.polygon(arrow, (52, 160, 110), [(20, 2), (38, 22), (27, 22), (27, 38), (13, 38), (13, 22), (2, 22)], 3)
                arrow = pygame.transform.rotate(arrow, ang)
                surf.blit(arrow, arrow.get_rect(center=r.center))
        # aim preview
        for c in aim_cells:
            if 0 <= c[0] < COLS:
                r = self.cell_rect(c).move(ox, 0).inflate(-6, -6)
                col = WEAPON_COLORS[self.weapon][1]
                pygame.draw.rect(surf, col, r, 4, border_radius=12)
                pygame.draw.line(surf, col, (r.centerx - 12, r.centery), (r.centerx + 12, r.centery), 3)
                pygame.draw.line(surf, col, (r.centerx, r.centery - 12), (r.centerx, r.centery + 12), 3)
        # the player's ship
        pr = self.cell_rect(g.pos).move(ox + int(self.slide_dx * self.scroll * T), int(self.scroll * T))
        if g.status != "lost" or self.queue or self.anim:
            surf.blit(player_boat(g.hull_upgrades), pr.move(0, int(math.sin(self.t * 3) * 2)))
        else:
            sad = image("penguins/sailor_sad.png", 70)
            surf.blit(sad, sad.get_rect(center=pr.center))
        # radar ring
        rr = g.radar * T + T // 2
        ring = pygame.Rect(0, 0, 2 * rr, 2 * rr)
        ring.center = pr.center
        pygame.draw.rect(surf, (92, 184, 255), ring, 2, border_radius=18)
        # projectile animations
        if self.anim:
            ev, p = self.anim["ev"], min(1.0, self.anim["t"] / self.anim["dur"])
            if ev["type"] in ("shot", "buoy"):
                tx, ty = self.cell_center(ev["target"])
                sx, sy = pr.center
                x, y = sx + (tx - sx) * p, sy + (ty - sy) * p
                if ev["type"] == "buoy":
                    pygame.draw.circle(surf, (255, 92, 120), (int(x), int(y - math.sin(p * math.pi) * 60)), 10)
                else:
                    pygame.draw.circle(surf, (230, 245, 255), (int(x), int(y)), 9)
                    pygame.draw.circle(surf, (74, 61, 107), (int(x), int(y)), 9, 3)
            elif ev["type"] == "enemy_fire":
                sx, sy = self.cell_center(ev["from"])
                tx, ty = self.cell_center(ev.get("target") or g.pos)
                x, y = sx + (tx - sx) * p, sy + (ty - sy) * p - math.sin(p * math.pi) * 90
                pygame.draw.circle(surf, (255, 110, 130), (int(x), int(y)), 10)
                pygame.draw.circle(surf, (120, 40, 60), (int(x), int(y)), 10, 3)
                tr_ = pygame.Rect(0, 0, T - 20, T - 20)
                tr_.center = (tx, ty)
                pygame.draw.rect(surf, DANGER, tr_, 3, border_radius=12)
        surf.set_clip(clip)
        # coordinate labels
        for i, ch in enumerate(LANES):
            text(surf, ch, 22, theme.TEXT_SOFT, "black", center=(BX + i * T + T // 2, BY - 22))
        for j in range(VIEW_ROWS):
            y = BY + (VIEW_ROWS - 1 - j) * T + T // 2
            text(surf, str(j + 1), 22, theme.TEXT_SOFT, "black", center=(BX - 24, y))
            text(surf, str(j + 1), 22, theme.TEXT_SOFT, "black", center=(BX + COLS * T + 24, y))

    def draw_fire(self, surf, r):
        for k, (dx, col) in enumerate(((-10, (255, 166, 43)), (8, (255, 92, 120)), (0, (255, 214, 10)))):
            h = 26 + 6 * math.sin(self.t * 9 + k)
            pygame.draw.ellipse(surf, col, (r.centerx + dx - 9, r.centery - h / 2 - 4, 18, h))
        for k in range(2):
            yy = r.y + 24 - ((self.t * 26 + k * 18) % 30)
            pygame.draw.circle(surf, (200, 196, 214), (r.centerx + 6 - k * 10, int(yy)), 7)

    def draw_left(self, surf):
        g = self.game
        x = LEFT_X
        card(surf, (x, 40, 350, 600), radius=24)
        lvl = tr("hud_level_of", n=g.level, m=EXPEDITION_LEVELS) if g.mode == "expedition" else tr("hud_level", n=g.level)
        text(surf, lvl, 32, theme.TEXT, "black", midleft=(x + 22, 76))
        text(surf, f"{mode_name(g.mode)} · {diff_name(g.difficulty)}", 18, theme.TEXT_SOFT, "bold", midleft=(x + 22, 108))
        draw_lives(surf, g, (x + 328, 110), 26)
        # voyage progress
        done = min(g.y, g.length - 1)
        text(surf, tr("hud_track", d=done, n=g.length - 1), 20, theme.TEXT, "bold", midleft=(x + 22, 146))
        bar = pygame.Rect(x + 22, 164, 306, 20)
        pygame.draw.rect(surf, (230, 238, 250), bar, border_radius=10)
        fill = bar.copy()
        fill.w = max(20, int(bar.w * done / max(1, g.length - 1)))
        pygame.draw.rect(surf, (116, 185, 255), fill, border_radius=10)
        boat = pygame.transform.smoothscale(player_boat(g.hull_upgrades), (34, 34))
        surf.blit(boat, boat.get_rect(center=(fill.right - 10, bar.centery)))
        # armor
        text(surf, tr("hud_armor"), 22, theme.TEXT, "black", midleft=(x + 22, 216))
        for i in range(g.max_armor):
            ic = weapon_icon("shield", 30)
            if i >= g.armor:
                ic = ic.copy()
                ic.set_alpha(60)
            surf.blit(ic, (x + 22 + (i % 9) * 34, 234 + (i // 9) * 34))
        if g.armor == 0:
            text(surf, "!", 30, theme.WRONG, "black", midleft=(x + 26, 252))
        # coins / score / radar
        surf.blit(weapon_icon("coin", 36), (x + 22, 300))
        text(surf, f"{g.coins}", 30, theme.TEXT, "black", midleft=(x + 66, 318))
        text(surf, tr("hud_coins"), 16, theme.TEXT_SOFT, "bold", midleft=(x + 150, 320))
        surf.blit(image("icons/star.png", 34), (x + 22, 346))
        text(surf, f"{g.score}", 30, theme.TEXT, "black", midleft=(x + 66, 364))
        text(surf, tr("hud_score"), 16, theme.TEXT_SOFT, "bold", midleft=(x + 150, 366))
        surf.blit(weapon_icon("radar", 36), (x + 22, 392))
        text(surf, tr("hud_radar", r=g.radar), 24, theme.TEXT, "black", midleft=(x + 66, 410))
        # typed target
        text(surf, tr("hud_target"), 22, theme.TEXT, "black", midleft=(x + 22, 466))
        field = pygame.Rect(x + 120, 444, 110, 46)
        pygame.draw.rect(surf, theme.WHITE, field, border_radius=12)
        pygame.draw.rect(surf, theme.SELECT if g.phase == "aim" else theme.CARD_BORDER, field, 3, border_radius=12)
        caret = "_" if g.phase == "aim" and int(self.t * 2) % 2 == 0 else ""
        text(surf, self.typed + caret, 28, theme.TEXT, "black", midleft=(field.x + 14, field.centery + 2))
        # penguin captain
        mood = "penguins/sailor_happy.png" if g.armor >= g.max_armor // 2 else "penguins/sailor_sad.png"
        img = image(mood, 120)
        surf.blit(img, img.get_rect(midbottom=(x + 175, 636 + math.sin(self.t * 2.5) * 3)))

    def draw_right(self, surf):
        g = self.game
        text(surf, tr("hud_weapons"), 26, theme.TEXT, "black", midleft=(RIGHT_X, 80))
        super().draw(surf)
        for i, (w, b) in enumerate(self.weapon_btns):
            r = b.rect.move(0, -int(b._lift))
            if w == self.weapon:
                pygame.draw.rect(surf, theme.TEXT, r.inflate(10, 10).move(0, 2), 4, border_radius=20)
            surf.blit(weapon_icon(w, 44), (r.x + 10, r.y + 8))
            text(surf, f"{i + 1}  {tr('w_' + w)}", 20, theme.WHITE, "black", midleft=(r.x + 62, r.centery + 2),
                 outline=b.colors[1])
            cnt = tr("unlimited") if w == "torpedo" else str(g.inventory.get(w, 0))
            text(surf, cnt, 26, theme.WHITE, "black", midright=(r.right - 16, r.centery + 2), outline=b.colors[1])
        text(surf, tr("d_" + self.weapon), 17, theme.TEXT_SOFT, "bold", midleft=(RIGHT_X, 470))


# ===================================================================== overlays
class Overlay:
    typing = False

    def __init__(self, app, play):
        self.app, self.play = app, play
        self.buttons: list = []
        self.t = 0.0

    def handle(self, event):
        for b in self.buttons:
            if b.handle(event):
                return True
        return True

    def update(self, dt):
        self.t += dt
        for b in self.buttons:
            b.update(dt)

    def veil(self, surf, alpha=150):
        v = pygame.Surface((W, H), pygame.SRCALPHA)
        v.fill((70, 50, 110, alpha))
        surf.blit(v, (0, 0))


class PauseOverlay(Overlay):
    def __init__(self, app, play):
        super().__init__(app, play)
        x = W // 2 - 160
        self.buttons = [
            Button((x, 236, 320, 58), tr("continue"), theme.BTN_MINT, action=self.close),
            Button((x, 304, 320, 58), tr("new_game"), theme.BTN_ORANGE, icon="icons/restart.png", action=self.new),
            Button((x, 372, 320, 58), tr("settings"), theme.BTN_PURPLE, icon="icons/gear.png",
                   action=lambda: app.goto(SettingsScene(app, play))),
            Button((x, 440, 320, 58), tr("howto"), theme.BTN_BLUE, icon="icons/question.png",
                   action=lambda: app.goto(HelpScene(app, play))),
            Button((x, 508, 320, 58), tr("save_menu"), theme.BTN_PINK, icon="icons/home.png", action=self.to_menu),
        ]
        self.nav = MenuNav(self.buttons)

    def close(self):
        self.play.overlay = None

    def new(self):
        self.play.overlay = None
        self.play.ask_new()

    def to_menu(self):
        self.play.overlay = None
        self.play.leave_to_menu()

    def handle(self, event):
        if event.type == pygame.KEYDOWN and (event.key == pygame.K_ESCAPE or letter(event) == "p"):
            self.close()
            return True
        if self.nav.handle(event):
            return True
        return super().handle(event)

    def draw(self, surf):
        self.veil(surf)
        card(surf, (W // 2 - 220, 140, 440, 450), radius=30)
        rainbow_title(surf, tr("paused"), 54, (W // 2, 190), self.t, wave=3)
        for b in self.buttons:
            b.draw(surf)
        self.nav.draw(surf, self.t)


class LevelOverlay(Overlay):
    """Harbor reached: bonus breakdown, then the shop (or the victory screen)."""

    def __init__(self, app, play):
        super().__init__(app, play)
        g = play.game
        self.particles = Particles()
        self.particles.confetti(W // 2, 200, 70)
        self.buttons = [
            Button((W // 2 - 300, 566, 280, 62), tr("save_menu"), theme.BTN_PURPLE, icon="icons/home.png", size=24,
                   action=self.menu),
            Button((W // 2 + 20, 566, 280, 62), tr("finish") if g.status == "won" else tr("next_level"), theme.BTN_MINT,
                   icon="icons/arrow_right.png", size=24, action=self.next),
        ]
        if g.status == "won":
            self.buttons = self.buttons[1:]
            self.buttons[0].rect.centerx = W // 2
        self.nav = MenuNav(self.buttons, default=len(self.buttons) - 1)

    def next(self):
        g, app = self.play.game, self.app
        if g.status == "won":
            self.play.overlay = ResultOverlay(app, self.play, "won")
            return
        g.next_level()
        app.store.save_game(g.to_dict())
        app.goto(ShopScene(app, g))

    def menu(self):
        g = self.play.game
        g.next_level()
        self.app.store.save_game(g.to_dict())
        self.app.goto(MenuScene(self.app))

    def update(self, dt):
        super().update(dt)
        self.particles.update(dt)

    def handle(self, event):
        if self.nav.handle(event):
            return True
        return super().handle(event)

    def draw(self, surf):
        g = self.play.game
        self.veil(surf, 120)
        box = pygame.Rect(W // 2 - 360, 90, 720, 570)
        card(surf, box, radius=32)
        rainbow_title(surf, tr("level_won"), 60, (W // 2, 148), self.t, wave=4)
        lvl = tr("hud_level_of", n=g.level, m=EXPEDITION_LEVELS) if g.mode == "expedition" else tr("hud_level", n=g.level)
        text(surf, lvl, 24, theme.TEXT_SOFT, "bold", center=(W // 2, 204))
        img = image("penguins/sailor_happy.png", 150)
        surf.blit(img, img.get_rect(center=(box.x + 110, 380 + math.sin(self.t * 3) * 6)))
        b = g.last_bonus
        rows = [("b_sunk", b.get("sunk_coins", 0), True), ("b_level", b.get("level", 0), True)]
        if b.get("perfect"):
            rows.append(("b_perfect", b["perfect"], True))
        rows.append(("b_armor", b.get("armor", 0), False))
        x0, x1 = box.x + 220, box.right - 60
        y = 252
        for i, (k, v, coin) in enumerate(rows):
            shown = min(1.0, max(0.0, self.t * 3 - i * 0.6))
            if shown <= 0:
                continue
            text(surf, tr(k), 24, theme.TEXT, "bold", midleft=(x0, y))
            text(surf, f"+{int(v * shown)}", 26, (211, 158, 0) if coin else theme.GOOD, "black", midright=(x1 - 34, y))
            surf.blit(weapon_icon("coin", 26) if coin else image("icons/star.png", 26), (x1 - 28, y - 13))
            y += 40
        if b.get("repair"):
            text(surf, tr("b_repair", n=b["repair"]), 20, theme.TEXT_SOFT, "bold", midleft=(x0, y + 4))
        pygame.draw.line(surf, theme.CARD_BORDER, (x0, 470), (x1, 470), 3)
        text(surf, tr("coins_total", c=g.coins), 24, (211, 158, 0), "black", midleft=(x0, 498))
        text(surf, tr("total"), 26, theme.TEXT, "black", midleft=(x0, 534))
        text(surf, str(g.score), 32, theme.TEXT, "black", midright=(x1, 534))
        self.particles.draw(surf)
        for bt in self.buttons:
            bt.draw(surf)
        self.nav.draw(surf, self.t)


class ResultOverlay(Overlay):
    """kind: 'lost' (retry or give up), 'won' (expedition complete) or 'final' (given up) - records the game."""

    def __init__(self, app, play, kind: str):
        super().__init__(app, play)
        self.kind = kind
        g = play.game
        store = app.store
        self.particles = Particles()
        self.rank = None
        self.entry = False
        self.flags = {}
        self.key = key_of(g.mode, g.difficulty)
        x = W // 2
        if kind == "lost":
            self.buttons = [
                Button((x - 300, 566, 280, 62), tr("give_up"), theme.BTN_GREY, icon="icons/home.png", action=self.give_up),
                Button((x + 20, 566, 280, 62), tr("retry"), theme.BTN_MINT, icon="icons/restart.png", action=self.retry),
            ]
            self.nav = MenuNav(self.buttons, default=1)
            return
        self.flags = store.record(g, kind == "won")
        self.entry = store.qualifies(self.key, g.score)
        self.name = store.settings.get("player", "Tux")[:14]
        if kind == "won":
            for i in range(3):
                self.particles.confetti(W // 2 + (i - 1) * 260, 230, 60)
        self.typing = self.entry
        if self.entry:
            enable_text_input()
        self.save_btn = Button((x + 155, 420, 150, 52), tr("save_score"), theme.BTN_MINT, size=22, action=self.commit)
        self.buttons = [
            Button((x - 300, 566, 280, 62), tr("menu"), theme.BTN_PURPLE, icon="icons/home.png",
                   action=lambda: self.leave(lambda: app.goto(MenuScene(app)))),
            Button((x + 20, 566, 280, 62), tr("play_again"), theme.BTN_PINK, icon="icons/restart.png",
                   action=lambda: self.leave(lambda: app.new_game(g.mode))),
        ]
        if self.entry:
            self.buttons.append(self.save_btn)
        self.nav = MenuNav(self.buttons[:2], default=1)

    def retry(self):
        g = self.play.game.retry_level()
        self.app.store.save_game(g.to_dict())
        self.app.goto(PlayScene(self.app, g))

    def give_up(self):
        self.play.overlay = ResultOverlay(self.app, self.play, "final")

    def commit(self):
        if self.entry and self.rank is None:
            g = self.play.game
            self.rank = self.app.store.add_score(self.key, self.name, g.score, g.level, self.kind == "won")
            self.entry = False
            self.typing = False
            disable_text_input()
            if self.save_btn in self.buttons:
                self.buttons.remove(self.save_btn)
            self.app.audio.play("hint_gain")

    def leave(self, then):
        self.commit()
        then()

    def update(self, dt):
        super().update(dt)
        self.particles.update(dt)
        if self.kind == "won" and random.random() < dt * 8:
            self.particles.rain(random.uniform(0, W))

    def handle(self, event):
        if self.entry:
            if event.type == pygame.TEXTINPUT:
                for ch in event.text:
                    if ch.isprintable() and len(self.name) < 14:
                        self.name += ch
                return True
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_BACKSPACE:
                    self.name = self.name[:-1]
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                    self.commit()
                return True
        elif self.nav.handle(event):
            return True
        return super().handle(event)

    def draw(self, surf):
        g = self.play.game
        self.veil(surf, 130)
        box = pygame.Rect(W // 2 - 400, 80, 800, 580)
        card(surf, box, radius=32)
        if self.kind == "won":
            rainbow_title(surf, tr("won_title"), 66, (W // 2, 140), self.t, wave=4)
            sub, img = tr("won_text"), image("penguins/sailor_crown.png", 170)
        else:
            rainbow_title(surf, tr("over_title"), 62, (W // 2, 140), self.t, wave=2)
            sub, img = tr("over_text", n=g.level), image("penguins/sailor_sad.png", 170)
        text(surf, sub, 24, theme.TEXT, "bold", center=(W // 2, 202))
        surf.blit(img, img.get_rect(center=(box.x + 120, 380 + math.sin(self.t * 3) * 6)))
        cx = W // 2 + 60
        text(surf, tr("res_score", s=g.score), 44, theme.TEXT, "black", center=(cx, 252))
        if self.flags.get("best_score") and g.score > 0:
            text(surf, tr("best_score"), 22, theme.GOOD, "black", center=(cx, 290))
        text(surf, tr("res_stats", k=g.ships_sunk, f=g.shots_fired, h=g.hits_taken), 19, theme.TEXT_SOFT, "bold",
             center=(cx, 324))
        if self.kind == "final" and g.status == "lost" and g.lives <= 0:
            text(surf, tr("no_lives"), 22, theme.WRONG, "black", center=(cx, 354))
        if self.kind == "lost":
            text(surf, tr("lives_left", n=g.lives), 26, theme.TEXT, "black", center=(cx, 372))
            draw_lives(surf, g, (cx + 2 * 38, 414), 36)
            for j, line in enumerate(wrap(tr("retry_note"), font(20, "bold"), 520)):
                text(surf, line, 20, theme.TEXT, "bold", center=(cx, 462 + j * 26))
        elif self.entry:
            text(surf, tr("new_record"), 24, theme.TEXT, "black", center=(cx, 394))
            field = pygame.Rect(cx - 250, 420, 315, 52)
            pygame.draw.rect(surf, theme.WHITE, field, border_radius=14)
            pygame.draw.rect(surf, theme.SELECT, field, 3, border_radius=14)
            caret = "|" if int(self.t * 2) % 2 == 0 else ""
            text(surf, self.name + caret, 28, theme.TEXT, "bold", midleft=(field.x + 16, field.centery + 2))
        elif self.rank is not None:
            text(surf, tr("rank", n=self.rank + 1), 28, theme.GOOD, "black", center=(cx, 430))
            surf.blit(image("icons/trophy.png", 54), (cx - 190, 404))
        self.particles.draw(surf)
        for b in self.buttons:
            b.draw(surf)
        self.nav.draw(surf, self.t)


class HelpScene(Scene):
    music = None
    LEFT = [("h_goal", "h_goal_t"), ("h_turn", "h_turn_t"), ("h_radar", "h_radar_t")]
    RIGHT = [("h_enemy", "h_enemy_t"), ("h_shop", "h_shop_t"), ("h_keys", "h_keys_t")]

    def __init__(self, app, back=None):
        super().__init__(app)
        self.back = back
        self.buttons = [Button((W // 2 - 120, H - 64, 240, 52), tr("ok"), theme.BTN_MINT, action=self.leave)]

    def leave(self):
        self.app.goto(self.back or MenuScene(self.app))

    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self.leave()
            return True
        return super().handle(event)

    def _column(self, surf, items, x, w, y, start_color=0):
        f = font(17, "medium")
        for i, (head, body) in enumerate(items):
            col = theme.TITLE_COLORS[(i + start_color) % len(theme.TITLE_COLORS)]
            pygame.draw.circle(surf, col, (x + 10, y + 12), 10)
            text(surf, tr(head), 22, col, "black", midleft=(x + 30, y + 12))
            lines = wrap(tr(body), f, w - 30)
            for j, line in enumerate(lines):
                text(surf, line, 17, theme.TEXT, "medium", midleft=(x + 30, y + 34 + j * 19))
            y += 40 + 19 * len(lines)
        return y

    def draw(self, surf):
        rainbow_title(surf, tr("help_title"), 52, (W // 2, 40), self.t, wave=3)
        card(surf, (24, 74, W - 48, 574), radius=28)
        self._column(surf, self.LEFT, 46, 600, 88)
        y = self._column(surf, self.RIGHT, 660, 580, 88, 3)
        for i, w in enumerate(WEAPONS):
            x = 680 + i * 110
            surf.blit(weapon_icon(w, 46), (x + 20, 560))
            text(surf, tr("w_" + w), 13, theme.TEXT, "bold", center=(x + 43, 620))
        text(surf, tr("h_credit"), 14, theme.TEXT_SOFT, "bold", center=(W // 2, 634))
        super().draw(surf)


# ===================================================================== records
class RecordsScene(Scene):
    def __init__(self, app, back=None):
        super().__init__(app)
        self.back = back
        self.buttons = [Button((W // 2 - 130, H - 80, 260, 60), tr("back"), theme.BTN_PINK, action=self.leave)]

    def leave(self):
        self.app.goto(self.back if isinstance(self.back, Scene) else MenuScene(self.app))

    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_BACKSPACE):
            self.leave()
            return True
        return super().handle(event)

    def draw(self, surf):
        rainbow_title(surf, tr("records_title"), 58, (W // 2, 50), self.t, wave=3)
        store = self.app.store
        cols = [("expedition", "easy"), ("expedition", "hard"), ("endless", "easy"), ("endless", "hard")]
        cw, gap = 296, 12
        x0 = (W - (4 * cw + 3 * gap)) // 2
        for i, (m, d) in enumerate(cols):
            key = key_of(m, d)
            x = x0 + i * (cw + gap)
            r = pygame.Rect(x, 96, cw, 520)
            card(surf, r, radius=24)
            col = (theme.BTN_ORANGE if m == "expedition" else theme.BTN_PINK)[1]
            title = mode_name(m)
            tw = font(23, "black").size(title)[0]
            surf.blit(image("icons/star.png" if m == "expedition" else "icons/infinity.png", 28),
                      (r.centerx - (tw + 36) // 2, 108))
            text(surf, title, 23, col, "black", midleft=(r.centerx - (tw + 36) // 2 + 36, 123))
            dcol = theme.BTN_BLUE[1] if d == "easy" else theme.BTN_PURPLE[1]
            text(surf, diff_name(d), 19, dcol, "black", center=(r.centerx, 150))
            st = store.stats(key)
            for j, line in enumerate(wrap(tr("st_line", p=st["played"], w=st["won"], l=st["best_level"]),
                                          font(14, "bold"), cw - 30)[:2]):
                text(surf, line, 14, theme.TEXT_SOFT, "bold", center=(r.centerx, 176 + j * 17))
            pygame.draw.line(surf, theme.CARD_BORDER, (x + 16, 206), (r.right - 16, 206), 2)
            sc = store.scores(key)
            if not sc:
                for j, line in enumerate(wrap(tr("no_scores"), font(18, "bold"), cw - 40)):
                    text(surf, line, 18, theme.TEXT_SOFT, "bold", center=(r.centerx, 300 + j * 24))
                img = image("penguins/sailor.png", 110)
                surf.blit(img, img.get_rect(center=(r.centerx, 440)))
            for j, e in enumerate(sc[:10]):
                y = 228 + j * 38
                medal = theme.TITLE_COLORS[j] if j < 3 else theme.CARD_BORDER
                pygame.draw.circle(surf, medal, (x + 30, y), 14)
                text(surf, str(j + 1), 16, theme.WHITE if j < 3 else theme.TEXT, "black", center=(x + 30, y + 1))
                name = e.get("name", "Tux")
                while font(19, "bold").size(name)[0] > 130 and len(name) > 1:
                    name = name[:-1]
                text(surf, name, 19, theme.TEXT, "bold", midleft=(x + 52, y - 2))
                lv = text(surf, tr("hud_level", n=e.get("level", 1)), 13, theme.TEXT_SOFT, "bold",
                          midleft=(x + 52, y + 14))
                if e.get("won"):
                    surf.blit(image("icons/trophy.png", 14), (lv.right + 4, lv.centery - 8))
                text(surf, str(e["score"]), 22, theme.TEXT, "black", midright=(r.right - 18, y))
        super().draw(surf)



class SettingsScene(Scene):
    """Music / effects volume + mute, language, fullscreen."""
    music = None

    def __init__(self, app, back: Scene | None = None):
        super().__init__(app)
        self.back = back
        self.build()

    def build(self):
        app = self.app
        a = app.audio
        x0 = 460
        self.music_slider = Slider((x0, 190, 400, 18), a.music_volume, theme.BTN_MINT, self._music_vol)
        self.sfx_slider = Slider((x0, 278, 400, 18), a.sfx_volume, theme.BTN_BLUE, self._sfx_vol)
        self.sliders = [self.music_slider, self.sfx_slider]
        self.music_btn = IconButton((930, 199), "icons/music.png", theme.BTN_MINT, app.toggle_music, 54, "M")
        self.sfx_btn = IconButton((930, 287), "icons/speaker.png", theme.BTN_BLUE, app.toggle_sfx, 54, "S")
        bx, bw = W // 2 - 270, 540
        self.lang_btn = Button((bx, 350, bw, 54), "", theme.BTN_ORANGE, icon="icons/globe.png", size=24,
                               action=self._lang)
        self.fs_btn = Button((bx, 420, bw, 54), "", theme.BTN_PURPLE, size=24, action=app.toggle_fullscreen)
        self.buttons = [self.music_btn, self.sfx_btn, self.lang_btn, self.fs_btn,
                        Button((W // 2 - 110, H - 96, 220, 54), tr("done"), theme.BTN_PINK, action=self.leave)]
        self.sound_btns = []

    def _music_vol(self, v):
        self.app.audio.set_music_volume(v)
        self.app.store.save()

    def _sfx_vol(self, v):
        self.app.audio.set_sfx_volume(v)
        self.app.audio.play("reveal")
        self.app.store.save()

    def _lang(self):
        s = self.app.store.settings
        s["lang"] = "en" if s.get("lang", "hu") == "hu" else "hu"
        set_lang(s["lang"])
        self.app.store.save()
        self.build()
        if self.back:
            self.back.on_language()
            if isinstance(self.back, PlayScene) and isinstance(self.back.overlay, PauseOverlay):
                self.back.overlay = PauseOverlay(self.app, self.back)

    def leave(self):
        self.app.store.save()
        self.app.goto(self.back or MenuScene(self.app))

    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self.leave()
            return True
        for sl in self.sliders:
            if sl.handle(event):
                return True
        return super().handle(event)

    def update(self, dt):
        super().update(dt)
        a, st = self.app.audio, self.app.store.settings
        self.music_slider.value = a.music_volume
        self.sfx_slider.value = a.sfx_volume
        self.music_btn.icon = "icons/music_off.png" if a.music_muted else "icons/music.png"
        self.music_btn.colors = theme.BTN_GREY if a.music_muted else theme.BTN_MINT
        self.sfx_btn.icon = "icons/speaker_off.png" if a.sfx_muted else "icons/speaker.png"
        self.sfx_btn.colors = theme.BTN_GREY if a.sfx_muted else theme.BTN_BLUE
        self.lang_btn.label = tr("language")
        self.fs_btn.label = tr("fullscreen", v=tr("on") if st.get("fullscreen") else tr("off"))
        self.fs_btn.colors = theme.BTN_PURPLE if st.get("fullscreen") else theme.BTN_GREY

    def draw(self, surf):
        rainbow_title(surf, tr("settings"), 60, (W // 2, 56), self.t, wave=3)
        card(surf, (200, 112, W - 400, 500), radius=30)
        a = self.app.audio
        for label, sl, muted, y in ((tr("music"), self.music_slider, a.music_muted, 199),
                                    (tr("sfx"), self.sfx_slider, a.sfx_muted, 287)):
            text(surf, label, 30, theme.TEXT, "black", midleft=(250, y))
            sl.draw(surf, dim=muted)
            pct = tr("muted") if muted else f"{int(round(sl.value * 100))} %"
            text(surf, pct, 19, theme.TEXT_SOFT, "medium", center=(sl.rect.centerx, y + 28))
        if not a.available:
            text(surf, tr("no_audio"), 20, theme.WRONG, "bold", center=(W // 2, 146))
        super().draw(surf)
        text(surf, tr("keys_settings"), 18, theme.TEXT_SOFT, "medium", center=(W // 2, H - 18))


# ======================================================================= app

# ======================================================================= app
class App:
    def __init__(self, headless: bool = False, fullscreen: bool | None = None, audio: bool = True):
        if headless:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        self.headless = headless or os.environ.get("SDL_VIDEODRIVER") == "dummy"
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_caption("TuxoTorpedo Advanced")
        try:
            pygame.display.set_icon(pygame.image.load(str(icon_path())))
        except pygame.error:
            pass
        self.store = Store()
        set_lang(self.store.settings.get("lang", "hu"))
        self.audio = Audio(self.store.settings, enable=audio)
        Button.on_hover = lambda: self.audio.play("hover", 0.6)
        Button.on_click = lambda: self.audio.play("click")
        fs = self.store.settings.get("fullscreen", False) if fullscreen is None else fullscreen
        self.screen = self._set_mode(fs)
        self.clock = pygame.time.Clock()
        self.snow = Snow(16)
        self.scene = MenuScene(self)
        self.audio.play_music(self.scene.music)
        self.running = True

    def _set_mode(self, fullscreen: bool):
        flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE)
        if self.headless:
            flags = 0
        try:
            screen = pygame.display.set_mode((W, H), flags)
        except pygame.error:
            screen = pygame.display.set_mode((W, H))
        disable_text_input()             # IBus would otherwise swallow letter keys (key == 0) - see keyinput.py
        return screen

    def goto(self, scene):
        if not getattr(scene, "typing", False):
            disable_text_input()
        self.scene = scene
        if scene.music:
            self.audio.play_music(scene.music)

    def new_game(self, mode="expedition", seed=None, difficulty=None):
        diff = difficulty or self.store.settings.get("difficulty", "easy")
        game = Game(diff if diff in ("easy", "hard") else "easy", mode, seed)
        self.store.save_game(game.to_dict())
        self.goto(ShopScene(self, game))

    def continue_game(self):
        cur = self.store.current()
        if not cur:
            return
        try:
            game = Game.from_dict(cur)
            if game.status == "lost" and game.lives <= 0:
                raise ValueError("no attempts left")
            if game.status == "lost":
                game = game.retry_level()
                self.store.save_game(game.to_dict())
        except (KeyError, TypeError, ValueError):
            self.store.save_game(None)
            self.goto(MenuScene(self))
            return
        if game.status == "shop":
            self.goto(ShopScene(self, game))
            return
        play = PlayScene(self, game)
        self.goto(play)
        if game.status in ("level_won", "won"):
            play.overlay = LevelOverlay(self, play)

    def abandon_saved(self):
        cur = self.store.current()
        if not cur:
            return
        try:
            game = Game.from_dict(cur)
        except (KeyError, TypeError, ValueError):
            self.store.save_game(None)
            return
        if game.turn > 0 or game.level > 1 or game.score > 0:
            self.store.record(game, False)
            self.store.add_score(key_of(game.mode, game.difficulty), self.store.settings.get("player", "Tux"),
                                 game.score, game.level, False)
        else:
            self.store.save_game(None)

    def toggle_music(self):
        self.audio.toggle_music()
        self.store.save()

    def toggle_sfx(self):
        self.audio.toggle_sfx()
        self.store.save()

    def toggle_fullscreen(self):
        s = self.store.settings
        s["fullscreen"] = not s.get("fullscreen", False)
        self.store.save()
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            self.screen = self._set_mode(s["fullscreen"])
        if not getattr(self.scene, "typing", False):
            disable_text_input()

    def quit(self):
        self.running = False

    def save_running_game(self):
        scene = self.scene
        if isinstance(scene, (SettingsScene, HelpScene)) and isinstance(scene.back, PlayScene):
            scene = scene.back
        if isinstance(scene, PlayScene) and scene.game.status in ("playing", "lost", "level_won", "won"):
            if scene.game.status != "won":
                scene.save()

    def typing_now(self) -> bool:
        sc = self.scene
        ov = getattr(sc, "overlay", None)
        return bool(getattr(sc, "typing", False) or (ov is not None and getattr(ov, "typing", False)))

    def step(self, dt, events=()):
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
                continue
            if event.type == pygame.KEYDOWN and not self.typing_now():
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                    continue
                ch = letter(event)
                if ch == "m":
                    self.toggle_music()
                    continue
                if ch == "s" and not event.mod & pygame.KMOD_CTRL:
                    self.toggle_sfx()
                    continue
            self.scene.handle(event)
        self.audio.update(dt)
        self.snow.update(dt)
        self.scene.update(dt)
        draw_background(self.screen, self.snow)
        self.scene.draw(self.screen)

    def run(self):
        while self.running:
            dt = min(self.clock.tick(theme.FPS) / 1000.0, 0.1)
            self.step(dt, pygame.event.get())
            pygame.display.flip()
        self.save_running_game()
        self.store.save()
        self.audio.shutdown()
        pygame.quit()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tuxotorpedo", description="TuxoTorpedo Advanced – pingvines torpedó / "
                                                                     "a souped-up penguin battleship")
    parser.add_argument("--fullscreen", action="store_true", help="teljes képernyő / fullscreen")
    parser.add_argument("--mute", action="store_true", help="hang nélkül / no audio")
    parser.add_argument("--lang", choices=("hu", "en"), help="nyelv / language")
    parser.add_argument("--version", action="version", version=f"TuxoTorpedo {__version__}")
    args = parser.parse_args(argv)
    app = App(fullscreen=True if args.fullscreen else None, audio=not args.mute)
    if args.lang:
        app.store.settings["lang"] = args.lang
        set_lang(args.lang)
        app.scene = MenuScene(app)
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
