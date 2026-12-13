"""Rules, shop, save / resume, coordinate typing (incl. the IBus / Hungarian keyboard path) and app flow."""
import json
import unittest

from tests.helpers import TempData
import pygame

from tuxotorpedo import app as A
from tuxotorpedo import engine as E
from tuxotorpedo.engine import COLS, VIEW_ROWS
from tuxotorpedo.i18n import S, set_lang


def key(k=0, uni="", sc=0):
    return pygame.event.Event(pygame.KEYDOWN, {"key": k, "unicode": uni, "mod": 0, "scancode": sc})


def ibus(ch):
    """What IBus delivers on Linux Mint for a letter key: key code 0, the character in unicode."""
    return key(0, ch)


def run(app, frames=1, events=()):
    app.step(1 / 60, list(events))
    for _ in range(frames - 1):
        app.step(1 / 60, [])


def settle(app, frames=200):
    run(app, frames)


def fixed_game(diff="easy", ships=(), level=1):
    g = E.Game(diff, "expedition", seed=1, start_level=level)
    g.ships = [E.Ship(list(c), armored=a) for c, a in ships]
    g.seen = set()
    g.update_radar()
    g.start_level()
    return g


class TestRules(unittest.TestCase):
    def test_fleet_fair(self):
        for diff in ("easy", "hard"):
            for lv in range(1, 12):
                for seed in range(15):
                    g = E.Game(diff, seed=seed, start_level=lv)
                    self.assertTrue(g.ships)
                    blocked = {c for s in g.ships for c in s.cells}
                    self.assertTrue(E.path_exists(blocked, g.length))
                    self.assertTrue(all(c[1] >= 5 and c[1] < g.length - 1 for c in blocked))

    def test_coords(self):
        self.assertEqual(E.parse_coord("c4", 10), (2, 13))
        self.assertEqual(E.parse_coord("A1", -1), (0, -1))
        self.assertIsNone(E.parse_coord("F2", 0))
        self.assertIsNone(E.parse_coord("A8", 0))
        self.assertEqual(E.coord_name((4, 6), 0), "E7")

    def test_shot_hit_sink_reward(self):
        g = fixed_game(ships=[([(1, 3), (2, 3)], False)])
        coins = g.coins
        ev = g.fire("torpedo", (1, 3))
        self.assertEqual(ev[0]["results"][0]["result"], "hit")
        self.assertEqual(g.phase, "move")
        g.move("up")
        g.fire("torpedo", (2, 3))
        self.assertTrue(g.ships[0].sunk)
        self.assertEqual(g.coins, coins + 16)

    def test_armored_needs_two_and_heavy(self):
        g = fixed_game(ships=[([(0, 4)], True)])
        self.assertEqual(g.fire("torpedo", (0, 4))[0]["results"][0]["result"], "dent")
        g.move("up")
        g.inventory["heavy"] = 1
        g2 = fixed_game(ships=[([(0, 4)], True)])
        g2.inventory["heavy"] = 1
        self.assertEqual(g2.fire("heavy", (0, 4))[0]["results"][0]["result"], "sunk")
        self.assertEqual(g2.inventory["heavy"], 0)

    def test_patterns_and_buoy(self):
        g = fixed_game()
        self.assertEqual(len(g.pattern("salvo", (0, 3))), 2)
        self.assertEqual(len(g.pattern("depth", (2, 3))), 5)
        g.inventory["buoy"] = 1
        ev = g.fire("buoy", (2, 5))
        self.assertEqual(ev[0]["type"], "buoy")
        self.assertIn((3, 6), g.seen)
        self.assertEqual(g.phase, "move")         # the buoy IS the turn's shot ...
        self.assertTrue(g.anchored)               # ... and the ship cannot advance

    def test_fire_only_in_view(self):
        g = fixed_game()
        self.assertEqual(g.fire("torpedo", (2, 9)), [])
        self.assertEqual(g.fire("torpedo", (2, 5)) != [], True)

    def test_movement_blocked_and_hold(self):
        g = fixed_game(ships=[([(2, 1)], False)])
        g.skip_shot()
        opts = g.move_options()
        self.assertIsNone(opts["up"])
        self.assertEqual(opts["left"], (1, 1))
        self.assertEqual(g.move("hold"), [])       # holding is only allowed when every way is blocked
        g.x = 2
        g.ships = [E.Ship([(1, 1), (2, 1), (3, 1)])]
        self.assertTrue(g.must_hold())
        self.assertEqual(g.move("hold")[0]["type"], "hold")
        self.assertEqual(g.y, 0)

    def test_enemy_fire_limits_and_sinking(self):
        g = fixed_game(ships=[([(0, 2)], False), ([(4, 2)], False), ([(2, 3), (2, 4)], False)])
        for s in g.ships:
            s.cooldown = 0
        g.skip_shot()
        g.x = 2
        g.ships[2].cells = [(1, 3), (1, 4)]
        g.ships[2].hp = {"1,3": 1, "1,4": 1}
        ev = g.move("up")
        fire = [e for e in ev if e["type"] == "enemy_fire"]
        self.assertEqual(len(fire), 3)            # every living ship in range fires, every turn
        g.armor = 0
        g.status, g.phase = "playing", "move"
        E.DIFF["easy"]["acc"], old = 5.0, E.DIFF["easy"]["acc"]
        try:
            for s in g.ships:
                s.cooldown = 0
            opts = [d for d, c in g.move_options().items() if c]
            g.move(opts[0])
        finally:
            E.DIFF["easy"]["acc"] = old
        self.assertEqual(g.status, "lost")
        g2 = g.retry_level()
        self.assertEqual(g2.status, "playing")
        self.assertEqual(g2.armor, g2.max_armor)
        self.assertEqual(g2.retries, 1)

    def test_buoy_costs_the_turn(self):
        g = fixed_game(ships=[([(0, 2)], False)])      # a patrol boat in range of the anchored ship
        g.inventory["buoy"] = 1
        g.fire("buoy", (2, 4))
        self.assertTrue(g.must_hold())
        self.assertTrue(all(v is None for v in g.move_options().values()))
        self.assertEqual(g.move("up"), [])
        ev = g.move("hold")
        self.assertEqual(ev[0]["type"], "hold")
        self.assertEqual((g.y, g.turn, g.phase, g.anchored), (0, 1, "aim", False))
        self.assertTrue(any(e["type"] == "enemy_fire" for e in ev))   # the enemy still gets its turn

    def test_every_afloat_ship_fires_every_turn(self):
        g = fixed_game(ships=[([(1, 2)], False), ([(3, 2)], False)])
        for turn in range(4):
            g.skip_shot()
            ev = g.move("up" if turn == 0 else "hold" if g.must_hold() else "up")
            self.assertEqual(len([e for e in ev if e["type"] == "enemy_fire"]), 2, turn)
            if g.status != "playing":
                break

    def test_lives_are_expedition_wide(self):
        self.assertEqual(E.Game("easy").lives, 4)
        self.assertEqual(E.Game("hard").lives, 2)
        old = E.DIFF["hard"]["acc"]
        E.DIFF["hard"]["acc"] = 5.0
        try:
            g = fixed_game("hard", ships=[([(2, 1)], False), ([(1, 2)], False)])
            g.armor = 0
            g.skip_shot()
            g.move("left")
            self.assertEqual((g.status, g.lives), ("lost", 1))
            g2 = g.retry_level()
            self.assertEqual((g2.status, g2.lives, g2.armor), ("playing", 1, g2.max_armor))
            g2.armor = 0
            g2.skip_shot()
            g2.move("left")
            self.assertEqual((g2.status, g2.lives), ("lost", 0))        # attempts exhausted
        finally:
            E.DIFF["hard"]["acc"] = old

    def test_more_enemies_early(self):
        self.assertGreaterEqual(len(E.Game("easy", seed=1).ships), 4)
        self.assertGreaterEqual(len(E.Game("hard", seed=1).ships), 4)
        self.assertGreaterEqual(len(E.Game("easy", seed=1, start_level=8).ships), 9)

    def test_auto_finish_rules(self):
        g = fixed_game(ships=[([(2, 16)], False)])
        self.assertFalse(g.can_auto_finish())                 # finish line not in view yet
        g.y = g.length - 6
        g.update_radar()
        self.assertFalse(g.can_auto_finish())                 # an unsunk enemy lies ahead
        g.ships[0].hp = {"2,16": 0}
        self.assertTrue(g.can_auto_finish())                  # sunk wrecks do not count
        g.ships = [E.Ship([(0, 3)])]                          # an enemy far behind does not hold us either
        self.assertTrue(g.can_auto_finish())
        ev = g.auto_finish()
        self.assertEqual(ev[0]["type"], "auto_finish")
        self.assertEqual((g.y, g.status), (g.length - 1, "level_won"))
        self.assertEqual(ev[-1]["type"], "finish")
        self.assertFalse(g.can_auto_finish())

    def test_finish_and_shop(self):
        g = fixed_game()
        g.y = g.length - 2
        g.skip_shot()
        ev = g.move("up")
        self.assertEqual(ev[-1]["type"], "finish")
        self.assertEqual(g.status, "level_won")
        g.next_level()
        self.assertEqual((g.level, g.status), (2, "shop"))
        g.coins = 1000
        self.assertTrue(g.buy("hull"))
        self.assertTrue(g.buy("radar"))
        self.assertTrue(g.buy("salvo"))
        g.armor = 1
        self.assertTrue(g.buy("repair"))
        self.assertEqual(g.armor, 3)
        for _ in range(5):
            g.buy("hull")
        self.assertEqual(g.hull_upgrades, E.MAX_HULL_UPGRADES)
        g.coins = 0
        self.assertFalse(g.buy("heavy"))

    def test_save_roundtrip(self):
        g = E.Game("hard", "endless", seed=9, start_level=3)
        g.start_level()
        g.fire("torpedo", (2, 4))
        d = json.loads(json.dumps(g.to_dict()))
        g2 = E.Game.from_dict(d)
        self.assertEqual(g2.to_dict(), json.loads(json.dumps(g.to_dict())))
        self.assertEqual(g2.phase, "move")
        self.assertEqual((g2.lives, g2.anchored), (g.lives, g.anchored))


class TestKeys(unittest.TestCase):
    def test_digit_paths(self):
        self.assertEqual(A.digit(key(pygame.K_4, "4")), "4")
        self.assertEqual(A.digit(key(0, "4")), "4")                       # IBus
        self.assertEqual(A.digit(key(pygame.K_KP3, "3")), "3")
        self.assertEqual(A.digit(key(0, "", pygame.KSCAN_5)), "5")        # nothing but the physical key
        self.assertEqual(A.digit(key(0, "ö", pygame.KSCAN_0)), "")       # HU 0-key gives ö


class TestApp(unittest.TestCase):
    def setUp(self):
        self.tmp = TempData()
        self.tmp.__enter__()
        set_lang("hu")
        self.app = A.App(headless=True, audio=False)

    def tearDown(self):
        self.tmp.__exit__(None, None, None)

    def play(self, g):
        p = A.PlayScene(self.app, g)
        self.app.goto(p)
        run(self.app, 2)
        return p

    def test_languages_complete(self):
        for k, v in S.items():
            self.assertEqual(len(v), 2, k)
            self.assertTrue(v[0] and v[1], k)

    def test_new_game_shop_then_sail(self):
        self.app.new_game("expedition")
        self.assertIsInstance(self.app.scene, A.ShopScene)
        self.app.scene.buy("buoy")
        self.app.scene.sail()
        self.assertIsInstance(self.app.scene, A.PlayScene)
        self.assertEqual(self.app.store.current()["status"], "playing")

    def test_typed_coordinate_ibus_and_hu(self):
        g = fixed_game(ships=[([(2, 5)], False)])
        p = self.play(g)
        run(self.app, 1, [ibus("c"), key(0, "7")])          # IBus: key == 0 for letters and digits
        self.assertEqual(p.typed, "C7")                     # row 7 of the viewport = track row 5
        run(self.app, 1, [key(pygame.K_RETURN, "\r")])
        settle(self.app)
        self.assertTrue(g.ships[0].sunk)
        self.assertEqual(g.phase, "move")

    def test_typed_coordinate_scancode_only(self):
        g = fixed_game()
        p = self.play(g)
        run(self.app, 1, [key(0, "", pygame.KSCAN_B), key(0, "", pygame.KSCAN_6)])
        self.assertEqual(p.typed, "B6")

    def test_digit_selects_weapon_and_m_s_toggles(self):
        g = fixed_game()
        g.inventory["salvo"] = 1
        p = self.play(g)
        run(self.app, 1, [key(0, "3")])
        self.assertEqual(p.weapon, "salvo")
        muted = self.app.audio.sfx_muted
        run(self.app, 1, [ibus("s")])
        self.assertNotEqual(muted, self.app.audio.sfx_muted)

    def test_mouse_fire_and_move(self):
        g = fixed_game()
        p = self.play(g)
        r = p.cell_rect((2, 4))
        run(self.app, 1, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": r.center, "button": 1})])
        settle(self.app)
        self.assertEqual(g.phase, "move")
        run(self.app, 1, [key(pygame.K_RIGHT)])
        settle(self.app)
        self.assertEqual(g.pos, (3, 1))
        self.assertEqual(g.phase, "aim")

    def test_auto_finish_in_app(self):
        g = fixed_game(ships=[([(2, 18)], False)])
        g.y = g.length - 6
        g.update_radar()
        p = self.play(g)
        run(self.app, 30)
        self.assertEqual(g.status, "playing")                 # an enemy is still ahead: no auto-sail
        r = p.cell_rect((2, 18))
        run(self.app, 1, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": r.center, "button": 1})])
        settle(self.app, 400)                                 # sink it -> the ship sails in on its own
        self.assertTrue(g.ships[0].sunk)
        self.assertEqual((g.status, g.y), ("level_won", g.length - 1))
        self.assertIsInstance(p.overlay, A.LevelOverlay)


    def test_auto_sail_draws_water_everywhere(self):
        """While the ship sails into the finish by itself, no board cell stays blank (white card background)."""
        n = len(range(4, A.T - 4, 4))
        for back in (4, 6):
            g = E.Game("easy", "expedition", seed=4)
            g.start_level()
            for sh in g.ships:
                sh.hp = {k: 0 for k in sh.hp}
            g.y = g.length - back
            g.update_radar()
            play = self.play(g)
            frames = 0
            while frames < 240:
                run(self.app, 3)
                frames += 3
                if play.overlay is not None:      # the harbor summary covers the board
                    break
                surf = self.app.screen
                for row in range(VIEW_ROWS):
                    for col in range(COLS):
                        # a blank (undrawn) cell is the pure white card background over nearly the whole tile;
                        # the finish line's checker squares are white only in part of the tile
                        white = 0
                        for dy in range(4, A.T - 4, 4):
                            for dx in range(4, A.T - 4, 4):
                                c = surf.get_at((A.BX + col * A.T + dx, A.BY + row * A.T + dy))
                                white += c[0] > 245 and c[1] > 245 and c[2] > 245
                        self.assertLess(white, 0.8 * n * n,
                                        f"blank cell at view row {row}, col {col}, frame {frames}, scroll {play.scroll}")

    def test_buoy_in_app_holds_position_and_enemies_fire(self):
        g = fixed_game(ships=[([(0, 2)], False)])
        g.inventory["buoy"] = 1
        p = self.play(g)
        p.select("buoy")
        p.fire_at((2, 5))
        settle(self.app, 300)
        self.assertEqual((g.y, g.turn, g.phase), (0, 1, "aim"))
        self.assertEqual(g.inventory["buoy"], 0)

    def test_attempts_run_out_ends_expedition(self):
        g = fixed_game("hard", ships=[([(2, 1)], False)])
        g.lives = 1
        g.armor = 0
        g.status = "playing"
        E.DIFF["hard"]["acc"], old = 5.0, E.DIFF["hard"]["acc"]
        try:
            p = self.play(g)
            run(self.app, 1, [key(pygame.K_SPACE, " ")])
            run(self.app, 1, [key(pygame.K_LEFT)])
            settle(self.app, 400)
        finally:
            E.DIFF["hard"]["acc"] = old
        self.assertEqual(g.lives, 0)
        self.assertIsInstance(p.overlay, A.ResultOverlay)
        self.assertEqual(p.overlay.kind, "final")
        self.assertIsNone(self.app.store.current())

    def test_resume_mid_level(self):
        g = fixed_game()
        p = self.play(g)
        run(self.app, 1, [key(pygame.K_SPACE, " ")])
        run(self.app, 1, [key(pygame.K_UP)])
        settle(self.app)
        p.save()
        app2 = A.App(headless=True, audio=False)
        self.assertEqual(app2.store.current()["y"], 1)
        app2.continue_game()
        self.assertIsInstance(app2.scene, A.PlayScene)
        self.assertEqual(app2.scene.game.pos, g.pos)
        self.assertEqual(app2.scene.game.turn, 1)

    def test_lost_offers_retry_from_menu(self):
        g = fixed_game()
        g.status = "lost"
        self.app.store.save_game(g.to_dict())
        menu = A.MenuScene(self.app)
        self.assertIn("újra", menu.buttons[0].label)
        self.app.continue_game()
        self.assertEqual(self.app.scene.game.status, "playing")

    def test_screens_render(self):
        g = fixed_game(ships=[([(1, 3), (2, 3)], True)])
        g.seen.add((1, 3))
        p = self.play(g)
        for ov in (A.PauseOverlay(self.app, p), A.ResultOverlay(self.app, p, "lost")):
            p.overlay = ov
            run(self.app, 3)
        for sc in (A.HelpScene(self.app), A.RecordsScene(self.app), A.SettingsScene(self.app)):
            self.app.goto(sc)
            run(self.app, 3)
        set_lang("en")
        self.app.goto(A.MenuScene(self.app))
        run(self.app, 3)


class TestAccuracy(unittest.TestCase):
    def test_accuracy_raised_and_hard_sharper(self):
        e, h = E.DIFF["easy"], E.DIFF["hard"]
        self.assertGreaterEqual(e["acc"], 0.30)
        self.assertGreater(h["acc"], e["acc"])
        self.assertLess(h["acc_dist"], e["acc_dist"])
        g = E.Game("hard", seed=1)
        s = g.ships[0]
        self.assertLessEqual(g.accuracy(s, True), h["acc_cap"])
        near = min(g.ships, key=lambda t: t.distance(g.pos))
        near.cells = [(g.x, g.y + 1)] + near.cells[1:]
        near.hp = {f"{c[0]},{c[1]}": near.cell_hp for c in near.cells}
        self.assertGreater(g.accuracy(near, True), g.accuracy(near, False))

    def test_hard_armor_not_above_easy_and_reaction(self):
        self.assertLessEqual(E.DIFF["hard"]["armor"], E.DIFF["easy"]["armor"])
        self.assertGreaterEqual(E.DIFF["hard"]["acc"], 0.50)
        self.assertEqual(E.REACT_LEVELS["easy"], 4)
        self.assertEqual(E.REACT_LEVELS["hard"], 3)
        # a newly revealed ship fires a reaction volley on level 1
        for diff in ("easy", "hard"):
            g = E.Game(diff, seed=3)
            g.start_level()
            s0 = min(g.ships, key=lambda t: min(c[1] for c in t.cells))
            for c in s0.cells:
                g.seen.add(c)
            known = {id(s) for s in g.ships if s is not s0 and g.known_enemy(s)}
            ev = g.reaction_fire(known)
            self.assertTrue(any(e.get("reaction") for e in ev), diff)
        # not after the early levels
        g = E.Game("hard", seed=3)
        g.start_level()
        g.level = 4
        for s0 in g.ships:
            for c in s0.cells:
                g.seen.add(c)
        self.assertEqual(g.reaction_fire(set()), [])


class TestAutoplay(unittest.TestCase):
    def test_expedition_balance(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
        import simulate
        easy = [simulate.play_game("easy", s) for s in range(40)]
        hard = [simulate.play_game("hard", s) for s in range(40)]
        self.assertGreaterEqual(sum(r["won"] for r in easy), 20)      # strong bot: Easy ~70% of expeditions
        self.assertLessEqual(sum(r["won"] for r in hard), 16)         # strong bot: Hard ~15-25%
        self.assertLess(sum(r["won"] for r in hard), sum(r["won"] for r in easy))
        self.assertTrue(all(r["reached"] >= 2 for r in easy))


if __name__ == "__main__":
    unittest.main()
