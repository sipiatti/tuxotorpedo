#!/usr/bin/env python3
"""Headless balance check: a moderately skilled autoplay bot plays the Expedition many times.

    python3 tools/simulate.py [games_per_difficulty]
Prints the share of games that reach / clear every level for Easy and Hard.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tuxotorpedo.engine import COLS, EXPEDITION_LEVELS, Game  # noqa: E402

SKILL = 0.7          # chance that the bot picks the safest move instead of a random legal one


def choose_shot(g: Game, rng: random.Random):
    """Weapon + target: finish damaged ships, shoot at known ones (biggest threat first), else blind."""
    vb = g.view_bottom
    known = []
    for s in g.ships:
        if s.sunk:
            continue
        for c in s.alive_cells():
            if c in g.seen and g.in_view(c):
                known.append((s.distance(g.pos) - s.gun_range, -s.size, c, s))
    if known:
        known.sort(key=lambda k: (k[0], k[1]))
        _, _, c, s = known[0]
        if s.hp_at(c) >= 2 and g.inventory.get("heavy", 0):
            return "heavy", c
        row = [k for k in known if k[2][1] == c[1] and abs(k[2][0] - c[0]) <= 1]
        if len(row) >= 2 and g.inventory.get("salvo", 0) and rng.random() < 0.6:
            return "salvo", c
        return "torpedo", c
    fog = [(x, y) for y in range(g.y + 1, vb + 7) for x in range(COLS)
           if (x, y) not in g.seen and f"{x},{y}" not in g.marks]
    if fog and g.inventory.get("buoy", 0) and rng.random() < 0.25:
        return "buoy", min(fog, key=lambda c: (c[1], abs(c[0] - 2)))
    if fog:
        near = min(c[1] for c in fog)
        return "torpedo", rng.choice([c for c in fog if c[1] <= near + 1])
    return None, None


def choose_move(g: Game, rng: random.Random) -> str:
    opts = {d: c for d, c in g.move_options().items() if c is not None}
    if not opts:
        return "hold"
    if rng.random() < SKILL:
        return min(opts, key=lambda d: (g.danger(opts[d]), d != "up", rng.random()))
    return rng.choice(list(opts))


def shop(g: Game, rng: random.Random):
    while g.armor <= g.max_armor - 2 and g.buy("repair"):
        pass
    for item in ("hull", "radar", "heavy", "buoy", "salvo", "depth"):
        if item == "radar" and g.radar >= 4:
            continue
        if rng.random() < 0.7:
            g.buy(item)


def play_level(g: Game, rng: random.Random, max_turns=400) -> None:
    for _ in range(max_turns):
        if g.status != "playing":
            return
        if g.can_auto_finish():
            g.auto_finish()                # finish line in view, nothing left ahead: the ship sails in itself
            return
        if g.phase == "aim":
            w, c = choose_shot(g, rng)
            if w == "buoy":
                g.fire(w, c)               # the buoy is the turn's shot: the ship stays at anchor
            elif w:
                g.fire(w, c)
            else:
                g.skip_shot()
        if g.status == "playing" and g.can_auto_finish():
            g.auto_finish()
            return
        g.move("hold" if g.anchored else choose_move(g, rng))


def play_game(diff: str, seed: int) -> dict:
    """One Expedition with the lives of the difficulty (Easy 4 attempts, Hard 2, shared by the whole expedition)."""
    rng = random.Random(seed * 7 + 1)
    g = Game(diff, "expedition", seed=seed)
    reached, sunk = 1, 0
    while True:
        shop(g, rng)
        g.start_level()
        while True:
            play_level(g, rng)
            if g.status == "lost" and g.lives > 0:
                g = g.retry_level()          # straight back to the level, level-start state
                sunk += 1
                continue
            break
        if g.status == "lost":
            return {"reached": reached, "won": False, "score": g.score, "sunk": sunk + 1}
        if g.status == "won":
            return {"reached": EXPEDITION_LEVELS + 1, "won": True, "score": g.score, "sunk": sunk}
        g.next_level()
        reached = g.level


def report(n=300):
    for diff in ("easy", "hard"):
        res = [play_game(diff, s) for s in range(n)]
        win = sum(r["won"] for r in res) / n
        per = []
        for lv in range(1, EXPEDITION_LEVELS + 1):
            started = sum(1 for r in res if r["reached"] >= lv)
            cleared = sum(1 for r in res if r["reached"] > lv)
            per.append(f"L{lv} {100 * cleared / max(1, started):5.1f}%")
        print(f"{diff:5s} win {100 * win:5.1f}%  sinkings/game {sum(r['sunk'] for r in res) / n:.2f}  "
              f"first-try clear: see below\n      per-level clear (of those who reached it, with lives): " + "  ".join(per))


def first_try(n=300):
    """Share of fresh level attempts that are cleared without sinking (shows raw difficulty per level)."""
    for diff in ("easy", "hard"):
        att = [0] * 9
        ok = [0] * 9
        for s in range(n):
            rng = random.Random(s * 7 + 1)
            g = Game(diff, "expedition", seed=s)
            while True:
                lv = g.level
                shop(g, rng)
                g.start_level()
                play_level(g, rng)
                att[lv] += 1
                if g.status == "lost":
                    break
                ok[lv] += 1
                if g.status == "won":
                    break
                g.next_level()
        print(f"{diff:5s} single-attempt clear (lives ignored, stop at first sinking): "
              + "  ".join(f"L{lv} {100 * ok[lv] / max(1, att[lv]):5.1f}%" for lv in range(1, 9)))


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    report(n)
    first_try(n)
