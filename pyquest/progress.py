"""Save progress: finished lessons, XP, streaks, badges, high scores, drafts."""

from __future__ import annotations

import datetime as dt
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from .paths import data_dir

SCHEMA = """
CREATE TABLE IF NOT EXISTS lessons_done (lesson_id TEXT PRIMARY KEY, completed_at TEXT,
                                         used_solution INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS quiz_done (lesson_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS xp_log (id INTEGER PRIMARY KEY AUTOINCREMENT, amount INTEGER,
                                   reason TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS activity_days (day TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS badges (badge_id TEXT PRIMARY KEY, earned_at TEXT);
CREATE TABLE IF NOT EXISTS high_scores (game TEXT PRIMARY KEY, score INTEGER, ts TEXT);
CREATE TABLE IF NOT EXISTS stats (key TEXT PRIMARY KEY, value INTEGER);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS drafts (key TEXT PRIMARY KEY, code TEXT);
CREATE TABLE IF NOT EXISTS snippets (name TEXT PRIMARY KEY, code TEXT, updated_at TEXT);
"""


def xp_for_level(level: int) -> int:
    """Total XP needed to reach ``level`` (level 1 = 0 XP). Each level needs 50 more."""
    return 25 * (level - 1) * level


@dataclass
class LevelInfo:
    level: int
    xp: int
    into_level: int
    level_size: int

    @property
    def fraction(self) -> float:
        return self.into_level / self.level_size if self.level_size else 1.0


LEVEL_TITLES = ["Newbie", "Tinkerer", "Scripter", "Coder", "Builder", "Debugger",
                "Pythonista", "Hacker", "Engineer", "Wizard", "Guru"]


def level_title(level: int) -> str:
    return LEVEL_TITLES[min(level - 1, len(LEVEL_TITLES) - 1)]


class Progress:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else data_dir() / "progress.db"
        self.db = sqlite3.connect(self.path)
        self.db.executescript(SCHEMA)
        self.db.commit()

    # --- helpers -------------------------------------------------------------------
    @staticmethod
    def _now() -> str:
        return dt.datetime.now().isoformat(timespec="seconds")

    def _scalar(self, sql: str, args=()):
        row = self.db.execute(sql, args).fetchone()
        return row[0] if row else None

    def touch_today(self) -> None:
        self.db.execute("INSERT OR IGNORE INTO activity_days VALUES (?)",
                        (dt.date.today().isoformat(),))
        self.db.commit()

    # --- lessons -------------------------------------------------------------------
    def is_done(self, lesson_id: str) -> bool:
        return self._scalar("SELECT 1 FROM lessons_done WHERE lesson_id=?", (lesson_id,)) is not None

    def done_lessons(self) -> set[str]:
        return {r[0] for r in self.db.execute("SELECT lesson_id FROM lessons_done")}

    def complete_lesson(self, lesson_id: str, used_solution: bool = False) -> bool:
        """Mark a lesson done. Returns True only the first time."""
        if self.is_done(lesson_id):
            return False
        self.db.execute("INSERT INTO lessons_done VALUES (?,?,?)",
                        (lesson_id, self._now(), int(used_solution)))
        self.db.commit()
        self.touch_today()
        return True

    def complete_quiz(self, lesson_id: str) -> bool:
        cur = self.db.execute("INSERT OR IGNORE INTO quiz_done VALUES (?)", (lesson_id,))
        self.db.commit()
        return cur.rowcount > 0

    def quiz_done(self, lesson_id: str) -> bool:
        return self._scalar("SELECT 1 FROM quiz_done WHERE lesson_id=?", (lesson_id,)) is not None

    # --- xp & levels ---------------------------------------------------------------
    def add_xp(self, amount: int, reason: str) -> None:
        if amount <= 0:
            return
        self.db.execute("INSERT INTO xp_log (amount, reason, ts) VALUES (?,?,?)",
                        (amount, reason, self._now()))
        self.db.commit()
        self.touch_today()

    def xp(self) -> int:
        return self._scalar("SELECT COALESCE(SUM(amount),0) FROM xp_log") or 0

    def xp_today(self) -> int:
        today = dt.date.today().isoformat()
        return self._scalar("SELECT COALESCE(SUM(amount),0) FROM xp_log WHERE ts LIKE ?",
                            (today + "%",)) or 0

    def level_info(self) -> LevelInfo:
        xp = self.xp()
        level = 1
        while xp >= xp_for_level(level + 1):
            level += 1
        start, end = xp_for_level(level), xp_for_level(level + 1)
        return LevelInfo(level, xp, xp - start, end - start)

    # --- streaks -------------------------------------------------------------------
    def streak(self) -> int:
        days = {r[0] for r in self.db.execute("SELECT day FROM activity_days")}
        day = dt.date.today()
        if day.isoformat() not in days:
            day -= dt.timedelta(days=1)  # streak still alive if you practised yesterday
        count = 0
        while day.isoformat() in days:
            count += 1
            day -= dt.timedelta(days=1)
        return count

    def active_days(self) -> int:
        return self._scalar("SELECT COUNT(*) FROM activity_days") or 0

    # --- stats ---------------------------------------------------------------------
    def stat(self, key: str) -> int:
        return self._scalar("SELECT value FROM stats WHERE key=?", (key,)) or 0

    def bump(self, key: str, by: int = 1) -> int:
        value = self.stat(key) + by
        self.db.execute("INSERT OR REPLACE INTO stats VALUES (?,?)", (key, value))
        self.db.commit()
        return value

    def set_max(self, key: str, value: int) -> None:
        if value > self.stat(key):
            self.db.execute("INSERT OR REPLACE INTO stats VALUES (?,?)", (key, value))
            self.db.commit()

    # --- badges --------------------------------------------------------------------
    def has_badge(self, badge_id: str) -> bool:
        return self._scalar("SELECT 1 FROM badges WHERE badge_id=?", (badge_id,)) is not None

    def award_badge(self, badge_id: str) -> bool:
        cur = self.db.execute("INSERT OR IGNORE INTO badges VALUES (?,?)", (badge_id, self._now()))
        self.db.commit()
        return cur.rowcount > 0

    def badges(self) -> set[str]:
        return {r[0] for r in self.db.execute("SELECT badge_id FROM badges")}

    # --- high scores ---------------------------------------------------------------
    def best_score(self, game: str) -> int:
        return self._scalar("SELECT score FROM high_scores WHERE game=?", (game,)) or 0

    def record_score(self, game: str, score: int) -> bool:
        """Store the score if it's a personal best. Returns True when it is."""
        if score > self.best_score(game):
            self.db.execute("INSERT OR REPLACE INTO high_scores VALUES (?,?,?)",
                            (game, score, self._now()))
            self.db.commit()
            return True
        return False

    # --- settings ------------------------------------------------------------------
    def setting(self, key: str, default: str = "") -> str:
        v = self._scalar("SELECT value FROM settings WHERE key=?", (key,))
        return default if v is None else v

    def set_setting(self, key: str, value) -> None:
        self.db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key, str(value)))
        self.db.commit()

    # --- drafts & snippets ---------------------------------------------------------
    def draft(self, key: str) -> str | None:
        return self._scalar("SELECT code FROM drafts WHERE key=?", (key,))

    def save_draft(self, key: str, code: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO drafts VALUES (?,?)", (key, code))
        self.db.commit()

    def snippets(self) -> list[str]:
        return [r[0] for r in self.db.execute("SELECT name FROM snippets ORDER BY updated_at DESC")]

    def snippet(self, name: str) -> str | None:
        return self._scalar("SELECT code FROM snippets WHERE name=?", (name,))

    def save_snippet(self, name: str, code: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO snippets VALUES (?,?,?)", (name, code, self._now()))
        self.db.commit()

    def delete_snippet(self, name: str) -> None:
        self.db.execute("DELETE FROM snippets WHERE name=?", (name,))
        self.db.commit()

    # --- reset ---------------------------------------------------------------------
    def reset(self, keep_settings: bool = True) -> None:
        tables = ["lessons_done", "quiz_done", "xp_log", "activity_days", "badges",
                  "high_scores", "stats", "drafts"]
        if not keep_settings:
            tables.append("settings")
        for t in tables:
            self.db.execute(f"DELETE FROM {t}")
        self.db.commit()
