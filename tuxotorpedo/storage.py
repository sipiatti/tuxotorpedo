"""Persist settings, statistics, high scores and the game in progress as JSON.

Location: $TUXOTORPEDO_DATA_DIR, else $XDG_DATA_HOME/tuxotorpedo, else ~/.local/share/tuxotorpedo
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

MAX_SCORES = 10
DIFFS = ("easy", "hard")
MODES = ("expedition", "endless")
KEYS = tuple(f"{m}_{d}" for m in MODES for d in DIFFS)


def data_dir() -> Path:
    env = os.environ.get("TUXOTORPEDO_DATA_DIR")
    if env:
        return Path(env)
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / "tuxotorpedo"


def _empty_stats() -> dict:
    return {"played": 0, "won": 0, "best_score": 0, "best_level": 0, "ships_sunk": 0, "shots": 0,
            "hits_taken": 0, "retries": 0}


def default_save() -> dict:
    return {
        "version": 1,
        "stats": {k: _empty_stats() for k in KEYS},
        "scores": {k: [] for k in KEYS},       # [{"name", "score", "level", "won", "date"}]
        "current": None,
        "settings": {"lang": "hu", "fullscreen": False, "music_volume": 0.5, "sfx_volume": 0.8,
                     "music_muted": False, "sfx_muted": False, "difficulty": "easy", "player": "Tux"},
    }


def key_of(mode: str, diff: str) -> str:
    return f"{mode if mode in MODES else 'expedition'}_{diff if diff in DIFFS else 'easy'}"


class Store:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "progress.json"
        self.data = default_save()
        self.load()

    def load(self) -> None:
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(loaded, dict):
            return
        base = default_save()
        if isinstance(loaded.get("settings"), dict):
            base["settings"].update(loaded["settings"])
        if base["settings"].get("difficulty") not in DIFFS:
            base["settings"]["difficulty"] = "easy"
        for k in KEYS:
            st = (loaded.get("stats") or {}).get(k)
            if isinstance(st, dict):
                base["stats"][k].update(st)
            sc = (loaded.get("scores") or {}).get(k)
            if isinstance(sc, list):
                good = [e for e in sc if isinstance(e, dict) and isinstance(e.get("score"), int)]
                base["scores"][k] = sorted(good, key=lambda e: -e["score"])[:MAX_SCORES]
        if isinstance(loaded.get("current"), dict):
            base["current"] = loaded["current"]
        self.data = base

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            pass

    @property
    def settings(self) -> dict:
        return self.data["settings"]

    def stats(self, key: str) -> dict:
        return self.data["stats"][key]

    def scores(self, key: str) -> list:
        return self.data["scores"][key]

    # ------------------------------------------------------------ game in progress
    def save_game(self, game_dict: dict | None) -> None:
        self.data["current"] = dict(game_dict) if game_dict else None
        self.save()

    def current(self) -> dict | None:
        return self.data.get("current")

    # ------------------------------------------------------------ results
    def qualifies(self, key: str, score: int) -> bool:
        if score <= 0:
            return False
        sc = self.scores(key)
        return len(sc) < MAX_SCORES or score > sc[-1]["score"]

    def add_score(self, key: str, name: str, score: int, level: int, won: bool) -> int | None:
        """Insert into the top list; returns the 0-based rank or None."""
        if not self.qualifies(key, score):
            return None
        name = (name or "Tux").strip()[:14] or "Tux"
        sc = self.scores(key)
        entry = {"name": name, "score": int(score), "level": int(level), "won": bool(won),
                 "date": time.strftime("%Y-%m-%d")}
        rank = next((i for i, e in enumerate(sc) if score > e["score"]), len(sc))
        sc.insert(rank, entry)
        del sc[MAX_SCORES:]
        self.settings["player"] = name
        self.save()
        return rank

    def record(self, game, won: bool) -> dict:
        """Count a finished game (expedition won, or lost / given up). Returns {"best_score", "best_level"}."""
        key = key_of(game.mode, game.difficulty)
        st = self.data["stats"][key]
        st["played"] += 1
        if won:
            st["won"] += 1
        st["ships_sunk"] += game.ships_sunk
        st["shots"] += game.shots_fired
        st["hits_taken"] += game.hits_taken
        st["retries"] += game.retries
        flags = {"best_score": game.score > st["best_score"], "best_level": game.level > st["best_level"]}
        st["best_score"] = max(st["best_score"], game.score)
        st["best_level"] = max(st["best_level"], game.level)
        self.data["current"] = None
        self.save()
        return flags
