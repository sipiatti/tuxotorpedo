"""TuxoTorpedo rules: a long sea track, hidden enemy fleet, radar fog, shots, movement, enemy fire, shop.

Coordinates: (x, y) with x = lane 0..4 (A..E) and y = track row, 0 = start, growing upwards (towards the harbor).
Pure Python, no pygame - the simulation and the tests drive it headless.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

COLS = 5
VIEW_ROWS = 7
VIEW_BEHIND = 1                    # rows of the viewport below the ship (ship sits on viewport row 2 of 7)
EXPEDITION_LEVELS = 8
LANES = "ABCDE"

# difficulty knobs for the enemy fleet
FLEET_EXTRA = {"easy": 0, "hard": 0}           # extra enemy ships per level
RANGE_BONUS = {"easy": 0, "hard": 0}           # added to every enemy gun range
FIRST_VOLLEY = {"easy": 1.0, "hard": 1.0}      # chance that a newly revealed ship fires back at once
REACT_LEVELS = {"easy": 4, "hard": 3}          # reaction volleys only up to this level
REACT_ACC = {"easy": 0.32, "hard": 0.55}       # reaction hit chance (no distance penalty: it shoots when spotted)
# enemy classes: size -> (key, gun range, shell strength, [unused: every ship fires every turn])
KINDS = {1: ("patrol", 2, 1, 2), 2: ("destroyer", 3, 1, 2), 3: ("cruiser", 3, 1, 3), 4: ("battleship", 4, 2, 3)}

WEAPONS = ("torpedo", "heavy", "salvo", "depth", "buoy")
SHOP_ITEMS = ("heavy", "salvo", "depth", "buoy", "repair", "hull", "radar")
PRICES = {"heavy": 25, "salvo": 35, "depth": 45, "buoy": 20, "repair": 20, "hull": 60, "radar": 70}
MAX_HULL_UPGRADES = 4
MAX_RADAR = 4
REPAIR_AMOUNT = 2

DIFF = {
    #             armor radar coins  inventory                  accuracy  +acc/level  lives  harbor repair  extra track
    "easy": dict(armor=10, radar=3, coins=50, inv={"heavy": 1, "buoy": 1}, acc=0.33, acc_lvl=0.015, acc_dist=0.04, acc_cap=0.90, lives=4, repair=3, extra=0),
    "hard": dict(armor=10, radar=2, coins=80, inv={"buoy": 1}, acc=0.50, acc_lvl=0.0, acc_dist=0.03, acc_cap=0.90, lives=2, repair=9, extra=0),
}
DIRS = {"left": -1, "up": 0, "right": 1}


def cheb(a, b) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def coord_name(c, view_bottom: int) -> str:
    """'C4' style name of a cell, rows counted 1..7 from the bottom of the viewport."""
    return f"{LANES[c[0]]}{c[1] - view_bottom + 1}"


def parse_coord(s: str, view_bottom: int):
    s = (s or "").strip().upper()
    if len(s) < 2 or s[0] not in LANES or not s[1:].isdigit():
        return None
    row = int(s[1:])
    if not 1 <= row <= VIEW_ROWS:
        return None
    return (LANES.index(s[0]), view_bottom + row - 1)


def track_length(level: int, difficulty: str) -> int:
    return min(64, 20 + 4 * (level - 1)) + DIFF[difficulty]["extra"]


@dataclass
class Ship:
    cells: list                    # [(x, y), ...]
    armored: bool = False
    hp: dict = field(default_factory=dict)       # "x,y" -> hits left
    cooldown: int = 0

    def __post_init__(self):
        if not self.hp:
            h = self.cell_hp
            self.hp = {f"{x},{y}": h for x, y in self.cells}

    @property
    def size(self) -> int:
        return len(self.cells)

    @property
    def cell_hp(self) -> int:
        return 2 if self.armored else 1

    @property
    def kind(self) -> str:
        return KINDS[self.size][0]

    @property
    def gun_range(self) -> int:
        return KINDS[self.size][1] + RANGE_BONUS[self.difficulty_hint]

    difficulty_hint = "easy"

    @property
    def reload(self) -> int:
        return KINDS[self.size][3]

    @property
    def horizontal(self) -> bool:
        return self.size > 1 and self.cells[0][1] == self.cells[1][1]

    def hp_at(self, c) -> int:
        return self.hp.get(f"{c[0]},{c[1]}", 0)

    @property
    def sunk(self) -> bool:
        return all(v <= 0 for v in self.hp.values())

    def alive_cells(self):
        return [c for c in self.cells if self.hp_at(c) > 0]

    def distance(self, c) -> int:
        cells = self.alive_cells()
        return min(cheb(a, c) for a in cells) if cells else 99

    def reward(self) -> int:
        return 8 * self.size * (2 if self.armored else 1)

    def to_dict(self):
        return {"cells": [list(c) for c in self.cells], "armored": self.armored, "hp": dict(self.hp),
                "cooldown": self.cooldown}

    @classmethod
    def from_dict(cls, d):
        return cls([tuple(c) for c in d["cells"]], bool(d.get("armored")), dict(d["hp"]), int(d.get("cooldown", 0)))


def fleet_sizes(level: int, difficulty: str, length: int, rng: random.Random) -> list:
    n = max(4, round((length - 6) / 4.5) + 1) + (FLEET_EXTRA[difficulty])
    max_size = min(4, 2 + level // 2)
    weights = {1: 3, 2: 4, 3: 3 if level >= 2 else 0, 4: 2 if level >= 4 else 0}
    sizes = []
    for _ in range(n):
        opts = [s for s in weights if s <= max_size and weights[s]]
        sizes.append(rng.choices(opts, [weights[s] for s in opts])[0])
    if level >= 4 and 4 not in sizes:
        sizes[0] = 4
    return sorted(sizes, reverse=True)


def armored_chance(level: int, difficulty: str, size: int) -> float:
    start = 4 if difficulty == "easy" else 3
    if level < start:
        return 0.0
    if size >= 3:
        return min(0.8, 0.4 + 0.1 * (level - start))
    if size == 2 and level >= start + 2:
        return min(0.6, 0.25 + 0.1 * (level - start - 2))
    return 0.0


def path_exists(blocked: set, length: int, start_x: int = 2) -> bool:
    cur = {start_x}
    for y in range(1, length):
        nxt = set()
        for x in cur:
            for dx in (-1, 0, 1):
                nx = x + dx
                if 0 <= nx < COLS and (nx, y) not in blocked:
                    nxt.add(nx)
        if not nxt:
            return False
        cur = nxt
    return True


def generate_fleet(level: int, difficulty: str, length: int, rng: random.Random) -> list:
    for _attempt in range(400):
        ships, blocked, halo = [], set(), set()
        ok = True
        for size in fleet_sizes(level, difficulty, length, rng):
            placed = False
            for _ in range(200):
                horiz = size > 1 and rng.random() < 0.5
                if horiz:
                    x0, y0 = rng.randrange(0, COLS - size + 1), rng.randrange(5, length - 2)
                    cells = [(x0 + i, y0) for i in range(size)]
                else:
                    x0, y0 = rng.randrange(0, COLS), rng.randrange(5, length - 1 - size)
                    cells = [(x0, y0 + i) for i in range(size)]
                if any(c in halo for c in cells):
                    continue
                ships.append(Ship(cells, rng.random() < armored_chance(level, difficulty, size)))
                blocked.update(cells)
                halo.update((x + dx, y + dy) for x, y in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                placed = True
                break
            if not placed:
                ok = False
                break
        if ok and path_exists(blocked, length):
            for sh in ships:
                sh.difficulty_hint = difficulty
            return ships
    return []


class Game:
    def __init__(self, difficulty: str = "easy", mode: str = "expedition", seed: int | None = None,
                 start_level: int = 1):
        self.difficulty = difficulty if difficulty in DIFF else "easy"
        self.mode = mode if mode in ("expedition", "endless") else "expedition"
        self.seed = seed if seed is not None else random.randrange(1 << 30)
        cfg = DIFF[self.difficulty]
        self.level = start_level
        self.max_armor = cfg["armor"]
        self.armor = self.max_armor
        self.radar = cfg["radar"]
        self.coins = cfg["coins"]
        self.inventory = {w: 0 for w in WEAPONS if w != "torpedo"}
        self.inventory.update(cfg["inv"])
        self.hull_upgrades = 0
        self.lives = cfg["lives"]          # attempts left for the whole expedition (the running one included)
        self.anchored = False              # a radar buoy was deployed this turn: the ship cannot advance
        self.score = 0
        self.status = "shop"            # shop -> playing -> level_won -> shop ... / lost / won
        self.phase = "aim"              # aim -> move (within a turn)
        self.turn = 0
        # statistics
        self.ships_sunk = 0
        self.shots_fired = 0
        self.hits_taken = 0
        self.coins_earned = 0
        self.retries = 0
        self.last_bonus: dict = {}
        self.checkpoint: dict | None = None
        self.new_level()
        self.status = "shop"

    # ------------------------------------------------------------ level
    def rng(self, salt: str = "") -> random.Random:
        return random.Random(f"{self.seed}-{self.level}-{self.turn}-{self.retries}-{salt}")

    def new_level(self):
        self.length = track_length(self.level, self.difficulty)
        self.ships = generate_fleet(self.level, self.difficulty, self.length, self.rng("fleet"))
        self.x, self.y = 2, 0
        self.turn = 0
        self.phase = "aim"
        self.anchored = False
        self.seen: set = set()
        self.marks: dict = {}           # "x,y" -> "miss" | "hit"
        self.level_damage = 0
        self.level_coins = 0
        self.update_radar()

    def start_level(self):
        """Leave the shop and sail: remembers a checkpoint for a retry after sinking."""
        self.status = "playing"
        self.checkpoint = None
        self.checkpoint = self.to_dict()

    @property
    def is_last_level(self) -> bool:
        return self.mode == "expedition" and self.level >= EXPEDITION_LEVELS

    @property
    def pos(self):
        return (self.x, self.y)

    @property
    def view_bottom(self) -> int:
        return self.y - VIEW_BEHIND

    def in_view(self, c) -> bool:
        return 0 <= c[0] < COLS and self.view_bottom <= c[1] < self.view_bottom + VIEW_ROWS

    def update_radar(self):
        r = self.radar
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                x, y = self.x + dx, self.y + dy
                if 0 <= x < COLS:
                    self.seen.add((x, y))

    def ship_at(self, c):
        for s in self.ships:
            if tuple(c) in s.cells:
                return s
        return None

    def blocked(self, c) -> bool:
        s = self.ship_at(c)
        return s is not None and s.hp_at(c) > 0

    def known_enemy(self, s: Ship) -> bool:
        return any(c in self.seen for c in s.cells)

    def danger(self, c) -> int:
        """How many known, living enemies could shoot at cell c (their gun range covers it)."""
        return sum(1 for s in self.ships if not s.sunk and self.known_enemy(s) and s.distance(c) <= s.gun_range)

    # ------------------------------------------------------------ player shot
    def pattern(self, weapon: str, target):
        x, y = target
        if weapon == "salvo":
            cells = [(x - 1, y), (x, y), (x + 1, y)]
        elif weapon == "depth":
            cells = [(x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]
        elif weapon == "buoy":
            cells = [(x + dx, y + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
        else:
            cells = [(x, y)]
        return [c for c in cells if 0 <= c[0] < COLS]

    def can_use(self, weapon: str) -> bool:
        return weapon == "torpedo" or self.inventory.get(weapon, 0) > 0

    def fire(self, weapon: str, target) -> list:
        """Player action of the aim phase. Returns events; the buoy uses up the shot and anchors the ship."""
        target = tuple(target)
        if self.status != "playing" or self.phase != "aim" or not self.in_view(target) or not self.can_use(weapon):
            return []
        if weapon != "torpedo":
            self.inventory[weapon] -= 1
        cells = self.pattern(weapon, target)
        if weapon == "buoy":
            known_before = {id(s) for s in self.ships if self.known_enemy(s)}
            for c in cells:
                self.seen.add(c)
            self.phase = "move"
            self.anchored = True          # deploying the buoy is the turn's shot and the ship stays put
            return [{"type": "buoy", "target": target, "cells": cells}] + self.reaction_fire(known_before)
        known_before = {id(s) for s in self.ships if self.known_enemy(s)}
        dmg = 2 if weapon == "heavy" else 1
        self.shots_fired += 1
        results = []
        for c in cells:
            s = self.ship_at(c)
            key = f"{c[0]},{c[1]}"
            if s is None or s.hp_at(c) <= 0:
                if s is None:
                    self.marks[key] = "miss"
                results.append({"cell": c, "result": "miss"})
                continue
            s.hp[key] = max(0, s.hp[key] - dmg)
            self.seen.add(c)
            self.marks[key] = "hit"
            if s.sunk:
                for sc in s.cells:
                    self.seen.add(sc)
                    self.marks[f"{sc[0]},{sc[1]}"] = "hit"
                reward = s.reward()
                self.coins += reward
                self.coins_earned += reward
                self.level_coins += reward
                self.score += reward
                self.ships_sunk += 1
                results.append({"cell": c, "result": "sunk", "reward": reward, "kind": s.kind})
            else:
                results.append({"cell": c, "result": "hit" if s.hp[key] <= 0 else "dent"})
        self.phase = "move"
        events = [{"type": "shot", "weapon": weapon, "target": target, "results": results}]
        events += self.reaction_fire(known_before)
        return events

    def skip_shot(self):
        if self.status == "playing" and self.phase == "aim":
            self.phase = "move"

    # ------------------------------------------------------------ movement
    def move_options(self) -> dict:
        """dir -> destination cell or None (blocked / off the track)."""
        out = {}
        if self.anchored:
            return {d: None for d in DIRS}
        ny = self.y + 1
        for d, dx in DIRS.items():
            nx = self.x + dx
            ok = 0 <= nx < COLS and ny < self.length and not self.blocked((nx, ny))
            out[d] = (nx, ny) if ok else None
        return out

    def must_hold(self) -> bool:
        return all(v is None for v in self.move_options().values())

    def move(self, direction: str) -> list:
        """Move phase: advance (straight / sidestep) or hold when every way is blocked, then the enemies fire."""
        if self.status != "playing" or self.phase != "move":
            return []
        opts = self.move_options()
        events = []
        if direction == "hold":
            if not self.must_hold():
                return []
            events.append({"type": "hold"})
        else:
            dest = opts.get(direction)
            if dest is None:
                return []
            self.x, self.y = dest
            events.append({"type": "move", "dir": direction, "to": dest})
        known_before = {id(s) for s in self.ships if self.known_enemy(s)}
        self.update_radar()
        self.turn += 1
        self.phase = "aim"
        self.anchored = False
        if self.y >= self.length - 1:
            events += self.finish_level()
            return events
        events += self.reaction_fire(known_before)
        if self.status == "playing":
            events += self.enemy_fire()
        return events

    # ------------------------------------------------------------ enemies
    def accuracy(self, s: Ship, known_before: bool) -> float:
        cfg = DIFF[self.difficulty]
        acc = cfg["acc"] + cfg["acc_lvl"] * (self.level - 1) - cfg["acc_dist"] * (s.distance(self.pos) - 1)
        if not known_before:
            acc *= 0.5                   # shooting out of the fog: aimed at a guess
        return max(0.1, min(cfg["acc_cap"], acc))

    def shell(self, s: Ship) -> int:
        base = KINDS[s.size][2]
        if self.difficulty == "hard" and s.size == 3 and self.level >= 7:
            base = 2
        if self.level > EXPEDITION_LEVELS + 2 and s.size >= 2:
            base += 1                    # endless depths
        return base

    def reaction_fire(self, known_before: set) -> list:
        """Ships just revealed by this shot may fire back at once (a reaction volley)."""
        chance = FIRST_VOLLEY[self.difficulty]
        if chance <= 0 or self.status != "playing" or self.level > REACT_LEVELS[self.difficulty]:
            return []
        rng = self.rng("react")
        events = []
        for s in self.ships:
            if id(s) in known_before or not any(c in self.seen for c in s.cells):
                continue
            if not any(self.in_view(c) for c in s.cells):
                continue
            if rng.random() >= chance:
                continue
            gun = min(s.cells, key=lambda c: cheb(c, self.pos))
            hit = rng.random() < REACT_ACC[self.difficulty]
            ev = {"type": "enemy_fire", "from": gun, "kind": s.kind, "hit": hit, "fog": False, "reaction": True}
            if hit:
                dmg = self.shell(s)
                ev["damage"] = dmg
                self.hits_taken += 1
                self.level_damage += dmg
                if self.armor <= 0:
                    ev["sunk_player"] = True
                    events.append(ev)
                    self.status = "lost"
                    self.lives = max(0, self.lives - 1)
                    break
                self.armor = max(0, self.armor - dmg)
                ev["target"] = self.pos
            else:
                opts = [(self.x + dx, self.y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                        if (dx or dy) and 0 <= self.x + dx < COLS and self.y + dy >= 0 and not self.blocked((self.x + dx, self.y + dy))]
                ev["target"] = rng.choice(opts) if opts else self.pos
            events.append(ev)
        return events

    def enemy_fire(self) -> list:
        rng = self.rng("fire")
        ready = []
        for s in self.ships:
            if s.sunk:
                continue
            if s.distance(self.pos) <= s.gun_range:
                ready.append(s)
        ready.sort(key=lambda s: (s.distance(self.pos), -s.size))
        events = []
        for s in ready:             # every living ship in range fires, every turn
            known_before = self.known_enemy(s)
            gun = min(s.alive_cells(), key=lambda c: cheb(c, self.pos))
            self.seen.add(gun)           # the muzzle flash gives the gun away
            hit = rng.random() < self.accuracy(s, known_before)
            ev = {"type": "enemy_fire", "from": gun, "kind": s.kind, "hit": hit, "fog": not known_before}
            if hit:
                dmg = self.shell(s)
                ev["damage"] = dmg
                self.hits_taken += 1
                self.level_damage += dmg
                if self.armor <= 0:
                    ev["sunk_player"] = True
                    events.append(ev)
                    self.status = "lost"
                    self.lives = max(0, self.lives - 1)
                    break
                self.armor = max(0, self.armor - dmg)
                ev["target"] = self.pos
            else:
                opts = [(self.x + dx, self.y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                        if (dx or dy) and 0 <= self.x + dx < COLS and self.y + dy >= 0 and not self.blocked((self.x + dx, self.y + dy))]
                ev["target"] = rng.choice(opts) if opts else self.pos
            events.append(ev)
        return events

    # ------------------------------------------------------------ level end / shop
    def can_auto_finish(self) -> bool:
        """Finish line in view and no unsunk enemy left ahead of (or beside) the ship: the ship sails in by itself."""
        if self.status != "playing" or self.y >= self.length - 1:
            return False
        if not self.in_view((self.x, self.length - 1)):
            return False
        return not any(c[1] >= self.y for s in self.ships if not s.sunk for c in s.alive_cells())

    def auto_finish(self) -> list:
        """Sail straight into the finish line without shooting or steering; nobody can catch up from behind."""
        if not self.can_auto_finish():
            return []
        start = self.y
        self.y = self.length - 1
        self.update_radar()
        self.turn += self.y - start
        self.phase = "aim"
        self.anchored = False
        return [{"type": "auto_finish", "from": start, "to": self.y}] + self.finish_level()

    def finish_level(self) -> list:
        bonus = {"level": 25 + 5 * self.level, "armor": 5 * self.armor}
        if self.level_damage == 0:
            bonus["perfect"] = 15
        coins = bonus["level"] + bonus.get("perfect", 0)
        self.coins += coins
        self.coins_earned += coins
        self.score += sum(bonus.values()) + 50 * self.level
        bonus["score_level"] = 50 * self.level
        repair = min(DIFF[self.difficulty]["repair"], self.max_armor - self.armor)
        self.armor += repair
        bonus["repair"] = repair
        bonus["coins"] = coins
        bonus["sunk_coins"] = self.level_coins
        self.last_bonus = bonus
        self.status = "won" if self.is_last_level else "level_won"
        return [{"type": "finish", "bonus": bonus}]

    def next_level(self):
        """After the level summary: go to the shop for the next level."""
        if self.status != "level_won":
            return
        self.level += 1
        self.new_level()
        self.status = "shop"

    def price(self, item: str) -> int:
        return PRICES[item]

    def can_buy(self, item: str) -> bool:
        if self.status != "shop" or item not in PRICES or self.coins < PRICES[item]:
            return False
        if item == "repair":
            return self.armor < self.max_armor
        if item == "hull":
            return self.hull_upgrades < MAX_HULL_UPGRADES
        if item == "radar":
            return self.radar < MAX_RADAR
        return True

    def buy(self, item: str) -> bool:
        if not self.can_buy(item):
            return False
        self.coins -= PRICES[item]
        if item == "repair":
            self.armor = min(self.max_armor, self.armor + REPAIR_AMOUNT)
        elif item == "hull":
            self.hull_upgrades += 1
            self.max_armor += 1
            self.armor += 1
        elif item == "radar":
            self.radar += 1
            self.update_radar()
        else:
            self.inventory[item] += 1
        return True

    def retry_level(self) -> "Game":
        """After sinking: a fresh copy of the level-start state (coins, armor, items as they were)."""
        if not self.checkpoint:
            raise ValueError("no checkpoint")
        g = Game.from_dict(self.checkpoint)
        g.lives = self.lives
        g.retries = self.retries + 1
        g.checkpoint = dict(self.checkpoint)
        g.status = "playing"
        return g

    # ------------------------------------------------------------ save
    FIELDS = ("difficulty", "mode", "seed", "level", "max_armor", "armor", "radar", "coins", "hull_upgrades",
              "score", "status", "phase", "turn", "ships_sunk", "shots_fired", "hits_taken", "coins_earned",
              "retries", "lives", "anchored", "length", "x", "y", "level_damage", "level_coins", "last_bonus")

    def to_dict(self) -> dict:
        d = {k: getattr(self, k) for k in self.FIELDS}
        d["inventory"] = dict(self.inventory)
        d["ships"] = [s.to_dict() for s in self.ships]
        d["seen"] = sorted([list(c) for c in self.seen])
        d["marks"] = dict(self.marks)
        d["checkpoint"] = self.checkpoint
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Game":
        g = cls.__new__(cls)
        for k in cls.FIELDS:
            if k in ("lives", "anchored") and k not in d:
                d = {**d, "lives": DIFF.get(d.get("difficulty"), DIFF["easy"])["lives"], "anchored": False}
            setattr(g, k, d[k])
        if g.difficulty not in DIFF or g.mode not in ("expedition", "endless"):
            raise ValueError("bad save")
        g.inventory = {w: int(d["inventory"].get(w, 0)) for w in WEAPONS if w != "torpedo"}
        g.ships = [Ship.from_dict(s) for s in d["ships"]]
        for sh in g.ships:
            sh.difficulty_hint = g.difficulty
        g.seen = {tuple(c) for c in d["seen"]}
        g.marks = dict(d["marks"])
        g.checkpoint = d.get("checkpoint")
        g.last_bonus = dict(d.get("last_bonus") or {})
        return g
