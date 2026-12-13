#!/usr/bin/env python3
"""Render screenshots headlessly into a folder (default: ../tuxotorpedo_screens)."""
from __future__ import annotations

import os
import random
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
os.environ["TUXOTORPEDO_DATA_DIR"] = tempfile.mkdtemp(prefix="tuxotorpedo-shots-")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import pygame  # noqa: E402

import simulate  # noqa: E402
from tuxotorpedo import app as A  # noqa: E402
from tuxotorpedo.engine import Game  # noqa: E402
from tuxotorpedo.i18n import set_lang  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "tuxotorpedo_screens"


def run(app, frames=1, events=()):
    app.step(1 / 60, list(events))
    for _ in range(frames - 1):
        app.step(1 / 60, [])


def shot(app, name):
    OUT.mkdir(parents=True, exist_ok=True)
    pygame.image.save(app.screen, str(OUT / f"{name}.png"))
    print(OUT / f"{name}.png")


def midgame(app, seed=5, level=4, turns=9, diff="easy"):
    g = Game(diff, "expedition", seed=seed, start_level=level)
    rng = random.Random(seed)
    g.inventory.update({"heavy": 2, "salvo": 1, "depth": 1, "buoy": 1})
    g.coins = 85
    g.score = 640
    g.start_level()
    for _ in range(turns):
        if g.status != "playing":
            break
        w, c = simulate.choose_shot(g, rng)
        if w and w != "buoy":
            g.fire(w, c)
        else:
            g.skip_shot()
        g.move(simulate.choose_move(g, rng))
    play = A.PlayScene(app, g)
    app.goto(play)
    run(app, 30)
    play.msg_t = 0
    return play


def main():
    set_lang("hu")
    app = A.App(headless=True, audio=False)
    run(app, 40)
    shot(app, "01_menu")
    play = midgame(app)
    play.hover_cell = None
    for i in range(3):
        if play.game.status == "playing" and play.game.phase == "aim":
            break
    tgt = next(((x, y) for y in range(play.game.y + 2, play.game.view_bottom + 7) for x in range(5)
                if (x, y) in play.game.seen and play.game.blocked((x, y))), (2, play.game.y + 3))
    play.hover_cell = tgt
    play.weapon = "salvo"
    run(app, 2)
    shot(app, "02_gameplay_radar_fog")
    # an enemy firing: force one shot animation mid-flight
    g = play.game
    s = next((s for s in g.ships if not s.sunk and g.known_enemy(s)), None) or next(s for s in g.ships if not s.sunk)
    gun = s.alive_cells()[0]
    g.seen.add(gun)
    play.hover_cell = None
    play.queue = [{"type": "enemy_fire", "from": gun, "kind": s.kind, "hit": True, "damage": 1, "fog": False,
                   "target": g.pos}]
    run(app, 1)
    run(app, 22)
    shot(app, "03_enemy_fire")
    run(app, 30)
    play.anim, play.queue = None, []
    g.phase = "move"
    play.msg_t = 0
    run(app, 4)
    shot(app, "04_move_phase")
    # shop
    g2 = Game("easy", "expedition", seed=3, start_level=3)
    g2.coins = 120
    app.goto(A.ShopScene(app, g2))
    run(app, 20)
    shot(app, "05_shop")
    app.goto(A.HelpScene(app))
    run(app, 10)
    shot(app, "06_help")
    # level won
    play = midgame(app, seed=8, level=2, turns=0)
    g = play.game
    g.y = g.length - 2
    g.x = next(x for x in range(5) if not g.blocked((x, g.length - 1)))
    g.update_radar()
    g.phase = "move"
    play.do_move("up")
    run(app, 80)
    shot(app, "07_harbor")
    # game over
    play = midgame(app, seed=11, level=5, turns=4, diff="hard")
    play.game.status = "lost"
    play.overlay = A.ResultOverlay(app, play, "lost")
    run(app, 30)
    shot(app, "08_game_over")
    play.game.lives = 0
    play.overlay = A.ResultOverlay(app, play, "final")
    run(app, 30)
    shot(app, "08b_game_over_no_attempts")
    play.game.status = "won"
    play.overlay = A.ResultOverlay(app, play, "won")
    run(app, 40)
    shot(app, "09_victory")
    # the ship sails into the finish by itself
    g3 = Game("easy", "expedition", seed=4, start_level=1)
    g3.start_level()
    for sh_ in g3.ships:
        sh_.hp = {k: 0 for k in sh_.hp}
    g3.y = g3.length - 6
    g3.update_radar()
    g3.lives = 3
    play = A.PlayScene(app, g3)
    app.goto(play)
    run(app, 40)
    shot(app, "11_auto_sail_to_finish")
    play.msg_t = 3
    run(app, 2)
    shot(app, "11b_auto_sail_midway")
    set_lang("en")
    app.goto(A.MenuScene(app))
    run(app, 30)
    shot(app, "10_menu_en")
    pygame.quit()


if __name__ == "__main__":
    main()
