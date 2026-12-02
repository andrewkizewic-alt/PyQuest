"""Shared app state: progress store, content library and app-wide signals."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from .badges import check_new_badges
from .content import Library
from .progress import Progress, level_title


class AppContext(QObject):
    progress_changed = Signal()
    toast = Signal(str, str)          # message, kind ("xp", "badge", "level", "info")
    font_size_changed = Signal(int)

    def __init__(self, progress: Progress, library: Library):
        super().__init__()
        self.progress = progress
        self.library = library

    # --- settings ------------------------------------------------------------------
    @property
    def font_size(self) -> int:
        return int(self.progress.setting("font_size", "12"))

    def set_font_size(self, size: int) -> None:
        self.progress.set_setting("font_size", size)
        self.font_size_changed.emit(size)

    @property
    def timeout(self) -> float:
        return float(self.progress.setting("timeout", "5"))

    @property
    def unlock_all(self) -> bool:
        return self.progress.setting("unlock_all", "0") == "1"

    # --- unlocking -----------------------------------------------------------------
    def unit_unlocked(self, number: int) -> bool:
        if self.unlock_all or number <= 1:
            return True
        done = self.progress.done_lessons()
        needed = self.unlock_requirement(number)
        prev = next((u for u in self.library.units if u.number == needed), None)
        return prev is None or all(l.id in done for l in prev.lessons)

    def unlock_requirement(self, number: int) -> int:
        """The unit you must finish to unlock this one (usually the one before it)."""
        unit = next((u for u in self.library.units if u.number == number), None)
        return (unit.unlock_after if unit else 0) or number - 1

    def unlocked_units(self) -> set[int]:
        return {u.number for u in self.library.units if self.unit_unlocked(u.number)}

    # --- rewards -------------------------------------------------------------------
    def award_xp(self, amount: int, reason: str, label: str = "") -> None:
        if amount <= 0:
            return
        before = self.progress.level_info().level
        self.progress.add_xp(amount, reason)
        self.toast.emit(f"+{amount} XP  {label}".strip(), "xp")
        after = self.progress.level_info().level
        if after > before:
            self.toast.emit(f"⬆️ Level up! You're now level {after}: {level_title(after)}", "level")
        self.check_badges()

    def bump(self, stat: str, by: int = 1) -> None:
        self.progress.bump(stat, by)
        self.check_badges()

    def check_badges(self) -> None:
        for badge in check_new_badges(self.progress, self.library):
            self.toast.emit(f"{badge.icon}  Badge earned: {badge.name}", "badge")
        self.progress_changed.emit()


_ctx: AppContext | None = None


def init(progress: Progress, library: Library) -> AppContext:
    global _ctx
    _ctx = AppContext(progress, library)
    return _ctx


def ctx() -> AppContext:
    assert _ctx is not None, "App context not initialised"
    return _ctx
