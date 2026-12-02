"""Predict the Output: read code, pick what it prints before the timer runs out."""

from __future__ import annotations

import random

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QProgressBar

from ..appctx import ctx
from ..theme import C
from ..widgets.common import button, card, hrow, label
from ..widgets.quiz import QuizWidget
from .base import GameBase

ROUNDS = 10
SECONDS = 20


class PredictGame(GameBase):
    KEY = "predict"
    TITLE = "Predict the Output"
    ICON = "🔮"

    def __init__(self):
        super().__init__()
        self.timer_bar = QProgressBar()
        self.timer_bar.setObjectName("Timer")
        self.timer_bar.setMaximum(SECONDS * 10)
        self.timer_bar.setFixedHeight(8)
        self.play_lay.addWidget(self.timer_bar)
        frame, fl = card(margins=22)
        fl.addWidget(label("What does this code print?", "H3"))
        self.quiz = QuizWidget(ctx().font_size + 1)
        self.quiz.answered.connect(self._answered)
        fl.addWidget(self.quiz)
        self.points_lbl = label("")
        self.next_btn = button("Next  →", "Primary", self._next)
        fl.addLayout(hrow(self.points_lbl, None, self.next_btn))
        self.play_lay.addWidget(frame)
        self.play_lay.addStretch(1)
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self._tick)

    def begin(self):
        self.items = random.sample(self.pool, min(ROUNDS, len(self.pool)))
        self.index = -1
        self.streak = 0
        self.best_streak = 0
        self.correct = 0
        self._next()

    def _next(self):
        self.index += 1
        if self.index >= len(self.items):
            self.show_summary(f"{self.correct} of {len(self.items)} correct · best streak "
                              f"{self.best_streak} 🔥")
            return
        item = self.items[self.index]
        choices = [item.output] + random.sample(item.wrong, min(3, len(item.wrong)))
        random.shuffle(choices)
        self.quiz.set_question("", choices, choices.index(item.output), item.code, item.explain)
        self.next_btn.hide()
        self.points_lbl.setText("")
        self.round_lbl.setText(f"Round {self.index + 1}/{len(self.items)}")
        self.extra_lbl.setText(f"🔥 {self.streak}" if self.streak else "")
        self.remaining = SECONDS * 10
        self.timer_bar.setValue(self.remaining)
        self.timer.start()

    def _tick(self):
        self.remaining -= 1
        self.timer_bar.setValue(self.remaining)
        if self.remaining <= 0:
            self.timer.stop()
            self.quiz.timeout()

    def _answered(self, correct: bool):
        self.timer.stop()
        if correct:
            self.streak += 1
            self.correct += 1
            self.best_streak = max(self.best_streak, self.streak)
            ctx().progress.set_max("best_predict_streak", self.streak)
            mult = min(3.0, 1 + 0.25 * (self.streak - 1))
            pts = int((100 + self.remaining // 2) * mult)
            self.score += pts
            self.points_lbl.setText(f"+{pts} pts" + (f"  (×{mult:g} streak bonus)" if mult > 1 else ""))
            self.points_lbl.setStyleSheet(f"color: {C.GREEN}; font-weight: 700;")
            ctx().check_badges()
        else:
            self.streak = 0
            self.points_lbl.setText("Streak reset")
            self.points_lbl.setStyleSheet(f"color: {C.MUTED};")
        self.extra_lbl.setText(f"🔥 {self.streak}" if self.streak else "")
        self.update_score()
        self.next_btn.setText("See results" if self.index + 1 >= len(self.items) else "Next  →")
        self.next_btn.show()
        self.next_btn.setFocus()

    def stop_timers(self):
        self.timer.stop()
