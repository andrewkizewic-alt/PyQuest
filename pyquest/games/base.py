"""Shared pieces for games: header, scoring, end-of-round summary."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QStackedWidget, QVBoxLayout, QWidget

from ..appctx import ctx
from ..theme import C
from ..widgets.common import button, card, hrow, label


def xp_for_score(score: int) -> int:
    return max(5, min(60, score // 25)) if score > 0 else 0


class GameBase(QWidget):
    """A game page with a header, a play area and a summary page."""

    exit_game = Signal()
    KEY = "game"
    TITLE = "Game"
    ICON = "🎮"

    def __init__(self):
        super().__init__()
        self.setObjectName("Page")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 20, 28, 20)
        outer.setSpacing(12)
        self.round_lbl = label("", "Muted", wrap=False)
        self.score_lbl = label("", "H2", wrap=False)
        self.extra_lbl = label("", wrap=False)
        quit_btn = button("✕ Quit", on_click=self._quit)
        outer.addLayout(hrow(label(f"{self.ICON}  {self.TITLE}", "H1", wrap=False), None,
                             self.extra_lbl, self.round_lbl, self.score_lbl, quit_btn, spacing=18))
        self.pages = QStackedWidget()
        self.play = QWidget()
        self.play_lay = QVBoxLayout(self.play)
        self.play_lay.setContentsMargins(0, 0, 0, 0)
        self.play_lay.setSpacing(12)
        self.pages.addWidget(self.play)
        self.pages.addWidget(self._build_summary())
        outer.addWidget(self.pages, 1)
        self.score = 0
        self.pool: list = []

    # --- summary -------------------------------------------------------------------
    def _build_summary(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.addStretch(1)
        frame, fl = card(margins=32, spacing=12)
        frame.setMaximumWidth(560)
        self.sum_title = label("Round complete!", "H1")
        self.sum_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sum_score = label("", "Big")
        self.sum_score.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sum_score.setStyleSheet(f"font-size: 40pt; color: {C.ACCENT};")
        self.sum_detail = label("")
        self.sum_detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sum_best = label("")
        self.sum_best.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for w in (self.sum_title, self.sum_score, self.sum_detail, self.sum_best):
            fl.addWidget(w)
        fl.addLayout(hrow(None, button("↺  Play again", "Primary", self._again),
                          button("Back to games", on_click=self.exit_game.emit), None))
        lay.addLayout(hrow(None, frame, None))
        lay.addStretch(2)
        return page

    def show_summary(self, detail: str) -> None:
        self.stop_timers()
        c = ctx()
        best_before = c.progress.best_score(self.KEY)
        is_best = c.progress.record_score(self.KEY, self.score)
        self.sum_score.setText(str(self.score))
        self.sum_detail.setText(detail)
        if is_best and self.score > 0:
            self.sum_best.setText("🏆  New personal best!")
            self.sum_best.setStyleSheet(f"color: {C.YELLOW}; font-weight: 700; font-size: 13pt;")
        else:
            self.sum_best.setText(f"Personal best: {max(best_before, self.score)}")
            self.sum_best.setStyleSheet(f"color: {C.MUTED};")
        self.pages.setCurrentIndex(1)
        c.award_xp(xp_for_score(self.score), f"game:{self.KEY}", self.TITLE)
        c.progress_changed.emit()

    # --- lifecycle -----------------------------------------------------------------
    def start(self, pool: list) -> None:
        self.pool = pool
        self.score = 0
        self.pages.setCurrentIndex(0)
        self.update_score()
        self.begin()

    def _again(self):
        self.start(self.pool)

    def _quit(self):
        self.stop_timers()
        self.exit_game.emit()

    def update_score(self):
        self.score_lbl.setText(f"{self.score} pts")

    # hooks for subclasses
    def begin(self) -> None:
        raise NotImplementedError

    def stop_timers(self) -> None:
        pass
