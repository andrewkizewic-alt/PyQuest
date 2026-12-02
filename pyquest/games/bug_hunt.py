"""Bug Hunt: each program has one bug. Fix it so the checks pass."""

from __future__ import annotations

import random
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QSplitter, QVBoxLayout, QWidget

from ..appctx import ctx
from ..grader import grade
from ..theme import C
from ..widgets.code_editor import CodeEditor
from ..widgets.common import CheckList, button, card, hrow, label, repolish
from ..widgets.output_panel import OutputPanel
from ..widgets.worker import run_in_background
from .base import GameBase

ROUNDS = 5
HINT_COST = 50


class BugHuntGame(GameBase):
    KEY = "bugs"
    TITLE = "Bug Hunt"
    ICON = "🐛"

    def __init__(self):
        super().__init__()
        split = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 10, 0)
        goal, gl = card(margins=16)
        self.bug_title = label("", "H2")
        self.goal = label("")
        gl.addWidget(self.bug_title)
        gl.addWidget(label("What it should do:", "Muted"))
        gl.addWidget(self.goal)
        ll.addWidget(goal)
        self.hint_lbl = label("")
        self.hint_lbl.setStyleSheet(f"color: {C.YELLOW};")
        ll.addWidget(self.hint_lbl)
        ll.addWidget(label("Checks", "H3"))
        self.checks = CheckList()
        ll.addWidget(self.checks)
        self.result, rl = card("OkCard", margins=12)
        self.result_lbl = label("")
        self.next_btn = button("Next bug  →", "Success", self._next)
        rl.addWidget(self.result_lbl)
        rl.addLayout(hrow(self.next_btn, None))
        ll.addWidget(self.result)
        ll.addStretch(1)
        split.addWidget(left)

        right = QWidget()
        rlay = QVBoxLayout(right)
        rlay.setContentsMargins(10, 0, 0, 0)
        self.check_btn = button("✔  Run the checks", "Primary", self._check)
        self.run_btn = button("▶  Run", on_click=self._run)
        self.hint_btn = button(f"💡 Hint (−{HINT_COST})", on_click=self._hint)
        self.skip_btn = button("Skip", on_click=self._skip)
        self.reset_btn = button("↺", on_click=self._reset, tip="Put the buggy code back")
        rlay.addLayout(hrow(self.check_btn, self.run_btn, self.hint_btn, None, self.skip_btn,
                            self.reset_btn))
        vs = QSplitter(Qt.Orientation.Vertical)
        self.editor = CodeEditor(font_size=ctx().font_size)
        self.editor.run_requested.connect(self._run)
        self.output = OutputPanel(min_height=90)
        self.output.goto_line.connect(self.editor.mark_error_line)
        vs.addWidget(self.editor)
        vs.addWidget(self.output)
        vs.setSizes([360, 160])
        rlay.addWidget(vs, 1)
        split.addWidget(right)
        split.setSizes([360, 640])
        self.play_lay.addWidget(split, 1)
        self.clock = QTimer(self)
        self.clock.setInterval(1000)
        self.clock.timeout.connect(self._tick)

    def begin(self):
        self.items = random.sample(self.pool, min(ROUNDS, len(self.pool)))
        self.index = -1
        self.fixed = 0
        self._next()

    def _next(self):
        self.index += 1
        if self.index >= len(self.items):
            self.show_summary(f"{self.fixed} of {len(self.items)} bugs squashed 🐛")
            return
        self.item = self.items[self.index]
        self.bug_title.setText(self.item.title)
        self.goal.setText(self.item.goal)
        self.editor.set_code(self.item.code)
        self.output.clear()
        self.hint_lbl.setText("")
        self.hints = 0
        self.solved = False
        self.result.hide()
        self.checks.show_message("Find the bug, fix it, then run the checks.")
        for b in (self.check_btn, self.hint_btn, self.skip_btn):
            b.setEnabled(True)
        self.hint_btn.setEnabled(bool(self.item.hint))
        self.round_lbl.setText(f"Bug {self.index + 1}/{len(self.items)}")
        self.started = time.monotonic()
        self._tick()
        self.clock.start()

    def _tick(self):
        secs = int(time.monotonic() - self.started)
        self.extra_lbl.setText(f"⏱ {secs // 60}:{secs % 60:02d}")

    def _run(self):
        if not self.output.is_running():
            self.output.run_code(self.editor.code())

    def _reset(self):
        self.editor.set_code(self.item.code)

    def _hint(self):
        self.hints += 1
        self.hint_lbl.setText(f"💡 {self.item.hint}")
        self.hint_btn.setEnabled(False)

    def _skip(self):
        self.clock.stop()
        self.solved = True
        self.editor.set_code(self.item.fix)
        self.result.setObjectName("InfoCard")
        repolish(self.result)
        self.result_lbl.setText(f"Skipped. Here's the fixed version in the editor. 💡 {self.item.hint}")
        self._finish_round()

    def _check(self):
        self.check_btn.setEnabled(False)
        self.checks.show_message("Running the checks…")
        code, spec = self.editor.code(), self.item.check
        run_in_background(lambda: grade(code, spec, ctx().timeout), self._checked)

    def _checked(self, result):
        self.check_btn.setEnabled(not self.solved)
        if isinstance(result, Exception):
            self.checks.show_message(str(result), C.RED)
            return
        self.checks.show_result(result)
        if result.output or result.error:
            self.output.clear()
            self.output.append(result.output)
            if result.error:
                self.output.append(result.error, True)
        if result.passed and not self.solved:
            self.clock.stop()
            self.solved = True
            secs = int(time.monotonic() - self.started)
            pts = max(50, 300 - secs * 2) - HINT_COST * self.hints
            pts = max(25, pts)
            self.score += pts
            self.fixed += 1
            self.update_score()
            ctx().bump("bugs_fixed")
            self.result.setObjectName("OkCard")
            repolish(self.result)
            self.result_lbl.setText(f"🎉 Bug squashed in {secs}s! +{pts} pts")
            self._finish_round()

    def _finish_round(self):
        for b in (self.check_btn, self.hint_btn, self.skip_btn):
            b.setEnabled(False)
        self.next_btn.setText("See results" if self.index + 1 >= len(self.items) else "Next bug  →")
        self.result.show()

    def stop_timers(self):
        self.clock.stop()
        self.output.stop()
