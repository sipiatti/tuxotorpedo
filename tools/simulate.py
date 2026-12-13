#!/usr/bin/env python3
"""Headless balance check: a STRONG autoplay bot (close to a good human) plays the Expedition many times.

    python3 tools/simulate.py [games_per_difficulty]

The bot plans each turn: for every shot (weapon x target) and every advance (straight / sidestep / hold) it
estimates how much damage it will take, what it kills and what it reveals, and picks the best combination.
It sinks the nearest shooting enemies first, uses special weapons and the buoy, sidesteps out of gun ranges,
and shops for repairs, hull and weapons.  Prints win rates and the armor lost per level for Easy and Hard.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tuxotorpedo.engine import COLS, EXPEDITION_LEVELS, DIFF, KINDS, RANGE_BONUS, Game  # noqa: E402


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Shadow:
    """A copy of the part of the game that a shot / a move changes (ships, marks, seen, position)."""

    __slots__ = ("ships", "pos", "seen", "marks", "inv", "level", "difficulty", "radar")

    def __init__(self, g: Game):
        self.ships = [{"cells": list(s.cells), "hp": [s.hp_at(c) for c in s.cells], "size": s.size,
                       "armored": s.armored, "known": g.known_enemy(s)} for s in g.ships]
        self.pos = g.pos
        self.seen = set(g.seen)
        self.marks = set(k for k, v in g.marks.items() if v == "miss")
        self.inv = dict(g.inventory)
        self.level, self.difficulty, self.radar = g.level, g.difficulty, g.radar

    def copy(self):
        n = Shadow.__new__(Shadow)
        n.ships = [dict(s, cells=s["cells"], hp=list(s["hp"]), size=s["size"], armored=s["armored"], known=s["known"])
                   for s in self.ships]
        n.pos, n.seen, n.marks, n.inv = self.pos, set(self.seen), set(self.marks), dict(self.inv)
        n.level, n.difficulty, n.radar = self.level, self.difficulty, self.radar
        return n

    def ship_at(self, c):
        for i, s in enumerate(self.ships):
            if c in s["cells"]:
                return i
        return None

    def alive(self, i):
        return any(h > 0 for h in self.ships[i]["hp"])

    def blocked(self, c):
        i = self.ship_at(c)
        return i is not None and self.ships[i]["hp"][self.ships[i]["cells"].index(c)] > 0

    def dist(self, i, c):
        s = self.ships[i]
        d = [cheb(a, c) for a, h in zip(s["cells"], s["hp"]) if h > 0]
        return min(d) if d else 99

    def update_radar(self):
        x0, y0 = self.pos
        r = self.radar
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if 0 <= x0 + dx < COLS:
                    self.seen.add((x0 + dx, y0 + dy))
        for s in self.ships:
            if not s["known"] and any(h > 0 and c in self.seen for c, h in zip(s["cells"], s["hp"])):
                s["known"] = True

    def shoot(self, weapon, target, g: Game):
        dmg = 2 if weapon == "heavy" else 1
        for c in g.pattern(weapon, target):
            i = self.ship_at(c)
            if i is None:
                self.marks.add(f"{c[0]},{c[1]}")
                continue
            s = self.ships[i]
            k = s["cells"].index(c)
            if s["hp"][k] <= 0:
                continue
            s["hp"][k] = max(0, s["hp"][k] - dmg)
            self.seen.add(c)
            s["known"] = True
            if not self.alive(i):
                for cc in s["cells"]:
                    self.seen.add(cc)

    def deploy(self, target, g: Game):
        for c in g.pattern("buoy", target):
            self.seen.add(c)
        self.update_radar()

    def danger(self, c) -> float:
        """Expected damage at cell c: every ship in range hits with p, others with q (unknown)."""
        exp = 0.0
        for i, s in enumerate(self.ships):
            if not self.alive(i):
                continue
            d = self.dist(i, c)
            shell = shell_of(self.difficulty, self.level, s["size"])
            if d <= KINDS[s["size"]][1] + RANGE_BONUS[self.difficulty]:
                known_before = s["known"]
                p = acc_of(self.difficulty, self.level, d, known_before)
            else:
                p = 0.05 if not s["known"] else 0.0        # ships that come into range next turn
            exp += p * shell
        return exp

    def shooters(self):
        return [i for i in range(len(self.ships)) if self.alive(i)]


def acc_of(diff, level, dist, known_before=True):
    cfg = DIFF[diff]
    a = cfg["acc"] + cfg["acc_lvl"] * (level - 1) - cfg["acc_dist"] * (dist - 1)
    if not known_before:
        a *= 0.5
    return max(0.1, min(cfg["acc_cap"], a))


def shell_of(diff, level, size):
    base = KINDS[size][2]
    if diff == "hard" and size == 3 and level >= DIFF["hard"].get("cruiser2", 7):
        base = 2
    if level > EXPEDITION_LEVELS + 2 and size >= 2:
        base += 1
    return base


def candidates(g: Game):
    vb = g.view_bottom
    out = []
    for y in range(vb, vb + 7):
        for x in range(COLS):
            out.append((x, y))
    return out


def plan_turn(g: Game):
    """Returns (weapon or None, target or None): the shot the best plan starts with."""
    base = Shadow(g)
    opts = []
    cells = candidates(g)
    shots = [("torpedo", c) for c in cells if f"{c[0]},{c[1]}" not in base.marks or base.ship_at(c) is not None]
    for w in ("heavy", "salvo", "depth"):
        if base.inv.get(w, 0) > 0:
            shots += [(w, c) for c in cells]
    if base.inv.get("buoy", 0) > 0 and not g.anchored:
        shots += [("buoy", c) for c in cells if sum(1 for d in g.pattern("buoy", c) if d not in base.seen) >= 2]
    shots.append((None, None))
    best, best_score = (None, None), -1e9
    for w, c in shots:
        s = base.copy()
        anchored = False
        if w == "buoy":
            s.deploy(c, g)
            anchored = True
        elif w:
            s.shoot(w, c, g)
        # value of what the shot achieves
        score0 = 0.0
        for i, (sh, sh0) in enumerate(zip(s.ships, base.ships)):
            lost = sum(sh0["hp"]) - sum(sh["hp"])
            score0 += 2.2 * lost
            if not any(h > 0 for h in sh["hp"]) and any(h > 0 for h in sh0["hp"]):
                score0 += 2.0 * sh["size"] * (2 if sh["armored"] else 1)
        if w == "buoy":
            score0 += 0.6 * len(s.seen - base.seen)
        score0 -= {"heavy": 1.5, "salvo": 1.2, "depth": 1.2, "buoy": 1.0}.get(w, 0.0)
        x, y = s.pos
        moves = []
        if anchored:
            moves = [None]
        else:
            for dx in (-1, 0, 1):
                nx = x + dx
                if 0 <= nx < COLS and not s.blocked((nx, y + 1)):
                    moves.append((nx, y + 1))
            if not moves:
                moves = [None]
        for m in moves:
            s2 = s.copy()
            if m is not None:
                s2.pos = m
                s2.update_radar()
            dmg = s2.danger(s2.pos)
            center_bonus = -0.25 * abs(s2.pos[0] - 2)
            ahead_clear = 0.3 * sum(1 for yy in range(s2.pos[1] + 1, s2.pos[1] + 4) if (2, yy) in s2.seen)
            score = score0 - 6.0 * dmg + center_bonus + 0.05 * ahead_clear - (0.6 if m is None and not anchored else 0)
            if score > best_score + 1e-9 or (abs(score - best_score) < 1e-9 and random.random() < 0.5):
                best_score, best = score, (w, c)
    return best


def shop(g: Game):
    guard = 0
    while guard < 6:
        guard += 1
        missing = g.max_armor - g.armor
        if missing >= 2 and g.buy("repair"):
            continue
        if g.buy("hull"):
            continue
        if missing >= 1 and g.armor <= g.max_armor * 0.7 and g.buy("repair"):
            continue
        if g.radar < 4 and g.coins >= 70 + 40 and g.buy("radar"):
            continue
        if g.inventory["heavy"] < 3 and g.buy("heavy"):
            continue
        if g.inventory["salvo"] < 2 and g.buy("salvo"):
            continue
        if g.inventory["depth"] < 1 and g.buy("depth"):
            continue
        if g.inventory["buoy"] < 2 and g.buy("buoy"):
            continue
        break


def choose_move(g: Game, shadow=None):
    opts = {d: c for d, c in g.move_options().items() if c is not None}
    if not opts:
        return "hold"
    s = Shadow(g)
    best, best_key = None, None
    for d, c in opts.items():
        s2 = s.copy()
        s2.pos = c
        s2.update_radar()
        key = round(s2.danger(c), 3) + 0.04 * abs(c[0] - 2)
        if best_key is None or key < best_key:
            best_key, best = key, d
    return best


def play_level(g: Game, max_turns=400, stats=None) -> None:
    for _ in range(max_turns):
        if g.status != "playing":
            return
        if g.can_auto_finish():
            g.auto_finish()
            return
        if g.phase == "aim":
            w, c = plan_turn(g)
            if w:
                g.fire(w, c)
            else:
                g.skip_shot()
        if g.status == "playing" and g.can_auto_finish():
            g.auto_finish()
            return
        if g.status == "playing":
            g.move("hold" if g.anchored else choose_move(g))


def play_game(diff: str, seed: int) -> dict:
    g = Game(diff, "expedition", seed=seed)
    reached, sunk = 1, 0
    lv_lost = {}
    while True:
        shop(g)
        g.start_level()
        armor0 = g.armor
        while True:
            play_level(g)
            if g.status == "lost" and g.lives > 0:
                g = g.retry_level()
                sunk += 1
                continue
            break
        lv_lost[g.level] = (g.level_damage if g.status != "lost" else g.max_armor, g.max_armor, g.status != "lost")
        if g.status == "lost":
            return {"reached": reached, "won": False, "score": g.score, "sunk": sunk + 1, "lost": lv_lost}
        if g.status == "won":
            return {"reached": EXPEDITION_LEVELS + 1, "won": True, "score": g.score, "sunk": sunk, "lost": lv_lost}
        g.next_level()
        reached = g.level


def report(n=300, seed0=0):
    out = {}
    for diff in ("easy", "hard"):
        res = [play_game(diff, s) for s in range(seed0, seed0 + n)]
        win = sum(r["won"] for r in res) / n
        per, lost, cleared_lost = [], [], []
        for lv in range(1, EXPEDITION_LEVELS + 1):
            started = sum(1 for r in res if r["reached"] >= lv)
            cleared = sum(1 for r in res if r["reached"] > lv)
            per.append(f"L{lv} {100 * cleared / max(1, started):3.0f}%")
            vals = [r["lost"][lv] for r in res if lv in r["lost"]]
            lost.append(sum(v[0] for v in vals) / max(1, len(vals)))
            ok = [v for v in vals if v[2]]
            cleared_lost.append(sum(v[0] / v[1] for v in ok) / max(1, len(ok)))
        out[diff] = (win, lost)
        print(f"{diff:5s} win {100 * win:5.1f}%  sinkings/game {sum(r['sunk'] for r in res) / n:.2f}")
        print("      per-level clear (with lives): " + "  ".join(per))
        print("      avg armor lost per level (abs, sinking counted as max armor): " + "  ".join(f"L{i+1} {v:.1f}" for i, v in enumerate(lost)))
        print("      avg armor lost per CLEARED level, % of max armor:            " + "  ".join(f"L{i+1} {100*v:.0f}%" for i, v in enumerate(cleared_lost)))
    return out


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    report(n)
