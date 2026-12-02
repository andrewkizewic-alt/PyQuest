"""Speed Challenge: solve 3 small problems against hidden tests before time runs out."""

from __future__ import annotations

import random

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QProgressBar, QSplitter, QVBoxLayout, QWidget

from ..appctx import ctx
from ..grader import grade
from ..theme import C
from ..widgets.code_editor import CodeEditor
from ..widgets.common import button, card, hrow, label
from ..widgets.markdown_view import MarkdownView
from ..widgets.output_panel import OutputPanel
from ..widgets.worker import run_in_background
from .base import GameBase

ROUNDS = 3
TOTAL_SECONDS = 300
SOLVE_POINTS = 300


class SpeedGame(GameBase):
    KEY = "speed"
    TITLE = "Speed Challenge"
    ICON = "⚡"

    def __init__(self):
        super().__init__()
        self.time_bar = QProgressBar()
        self.time_bar.setObjectName("Timer")
        self.time_bar.setMaximum(TOTAL_SECONDS)
        self.time_bar.setFixedHeight(8)
        self.play_lay.addWidget(self.time_bar)

        split = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 10, 0)
        task, tl = card(margins=16)
        self.task_title = label("", "H2")
        self.prompt = MarkdownView(auto_height=True, base_pt=11)
        tl.addWidget(self.task_title)
        tl.addWidget(self.prompt)
        ll.addWidget(task)
        self.feedback = label("")
        ll.addWidget(self.feedback)
        ll.addWidget(label("Tests are hidden. Read the task carefully, and use ▶ Run to try "
                           "your code yourself.", "Muted"))
        ll.addStretch(1)
        split.addWidget(left)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(10, 0, 0, 0)
        self.submit_btn = button("🚀  Submit", "Primary", self._submit)
        self.run_btn = button("▶  Run", on_click=self._run)
        self.skip_btn = button("Skip  →", on_click=self._advance)
        rl.addLayout(hrow(self.submit_btn, self.run_btn, None, self.skip_btn))
        vs = QSplitter(Qt.Orientation.Vertical)
        self.editor = CodeEditor(font_size=ctx().font_size)
        self.editor.run_requested.connect(self._run)
        self.output = OutputPanel(min_height=90)
        self.output.goto_line.connect(self.editor.mark_error_line)
        vs.addWidget(self.editor)
        vs.addWidget(self.output)
        vs.setSizes([360, 160])
        rl.addWidget(vs, 1)
        split.addWidget(right)
        split.setSizes([380, 620])
        self.play_lay.addWidget(split, 1)

        self.clock = QTimer(self)
        self.clock.setInterval(1000)
        self.clock.timeout.connect(self._tick)

    def begin(self):
        self.items = random.sample(self.pool, min(ROUNDS, len(self.pool)))
        self.index = -1
        self.solved = 0
        self.remaining = TOTAL_SECONDS
        self.time_bar.setValue(self.remaining)
        self.clock.start()
        self._advance()

    def _tick(self):
        self.remaining -= 1
        self.time_bar.setValue(max(0, self.remaining))
        m, s = divmod(max(0, self.remaining), 60)
        self.extra_lbl.setText(f"⏱ {m}:{s:02d}")
        self.extra_lbl.setStyleSheet(f"color: {C.RED if self.remaining <= 30 else C.TEXT};")
        if self.remaining <= 0:
            self._end("⏱ Time's up!")

    def _advance(self):
        self.index += 1
        if self.index >= len(self.items):
            self._end("All challenges attempted!")
            return
        self.item = self.items[self.index]
        self.task_title.setText(self.item.title)
        self.prompt.set_markdown(self.item.prompt)
        self.editor.set_code(self.item.starter)
        self.editor.setFocus()
        self.output.clear()
        self.feedback.setText("")
        self.submit_btn.setEnabled(True)
        self.round_lbl.setText(f"Challenge {self.index + 1}/{len(self.items)}")
        self.skip_btn.setText("Finish" if self.index + 1 >= len(self.items) else "Skip  →")

    def _run(self):
        if not self.output.is_running():
            self.output.run_code(self.editor.code())

    def _submit(self):
        self.submit_btn.setEnabled(False)
        self.feedback.setText("Running hidden tests…")
        self.feedback.setStyleSheet(f"color: {C.MUTED};")
        code, spec = self.editor.code(), self.item.check
        run_in_background(lambda: grade(code, spec, ctx().timeout), self._graded)

    def _graded(self, result):
        if self.pages.currentIndex() != 0:
            return  # game already ended
        self.submit_btn.setEnabled(True)
        if isinstance(result, Exception):
            self.feedback.setText(str(result))
            return
        total = len(result.items)
        if result.passed:
            self.solved += 1
            self.score += SOLVE_POINTS
            self.update_score()
            ctx().bump("speed_solved")
            ctx().toast.emit(f"⚡ Solved! +{SOLVE_POINTS} pts", "xp")
            self._advance()
            return
        first_fail = next(i for i in result.items if not i.passed)
        detail = first_fail.label
        if first_fail.message and ("error" in first_fail.label.lower() or "Line" in first_fail.message):
            detail += f": {first_fail.message}"
        self.feedback.setText(f"❌ {result.passed_count}/{total} checks passed. First problem: {detail}")
        self.feedback.setStyleSheet(f"color: {C.RED};")
        if result.error:
            self.output.clear()
            self.output.append(result.output)
            self.output.append(result.error, True)

    def _end(self, reason: str):
        self.clock.stop()
        bonus = 0
        if self.items and self.solved == len(self.items):
            bonus = max(0, self.remaining) * 2
            self.score += bonus
            ctx().bump("speed_perfect")
        self.update_score()
        detail = f"{reason}  {self.solved} of {len(self.items)} solved"
        if bonus:
            detail += f" · time bonus +{bonus}"
        self.show_summary(detail)

    def stop_timers(self):
        self.clock.stop()
        self.output.stop()
