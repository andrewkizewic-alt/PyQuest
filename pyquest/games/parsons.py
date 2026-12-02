"""Code Puzzles (Parsons problems): put shuffled lines in order and indent them."""

from __future__ import annotations

import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QListWidget, QListWidgetItem

from ..appctx import ctx
from ..grader import grade
from ..theme import C, code_font
from ..widgets.common import CheckList, button, card, hrow, label, repolish
from ..widgets.worker import run_in_background
from .base import GameBase

ROUNDS = 5
INDENT_ROLE = Qt.ItemDataRole.UserRole
TEXT_ROLE = Qt.ItemDataRole.UserRole + 1


class LineList(QListWidget):
    """Drag-to-reorder list of code lines. Tab / Shift+Tab change indentation."""

    def __init__(self):
        super().__init__()
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setFont(code_font(ctx().font_size + 1))
        self.setSpacing(2)
        self.setStyleSheet(f"QListWidget::item {{ background: {C.PANEL_2}; border-radius: 6px;"
                           f" padding: 8px; margin: 2px; }}"
                           f"QListWidget::item:selected {{ background: {C.ACCENT_DARK}; }}")

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Tab:
            self.indent(1)
        elif e.key() == Qt.Key.Key_Backtab:
            self.indent(-1)
        elif e.modifiers() & Qt.KeyboardModifier.AltModifier and e.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            self.move(-1 if e.key() == Qt.Key.Key_Up else 1)
        else:
            super().keyPressEvent(e)

    def focusNextPrevChild(self, nxt: bool) -> bool:
        return False  # keep Tab for indenting

    def add_line(self, text: str, indent: int = 0):
        item = QListWidgetItem()
        item.setData(TEXT_ROLE, text)
        item.setData(INDENT_ROLE, indent)
        self._render(item)
        self.addItem(item)

    def _render(self, item: QListWidgetItem):
        indent = item.data(INDENT_ROLE)
        item.setText("    " * indent + item.data(TEXT_ROLE))

    def indent(self, delta: int):
        item = self.currentItem()
        if item:
            item.setData(INDENT_ROLE, max(0, min(4, item.data(INDENT_ROLE) + delta)))
            self._render(item)

    def move(self, delta: int):
        row = self.currentRow()
        new = row + delta
        if row < 0 or not 0 <= new < self.count():
            return
        item = self.takeItem(row)
        self.insertItem(new, item)
        self.setCurrentRow(new)

    def code(self) -> str:
        lines = []
        for i in range(self.count()):
            item = self.item(i)
            lines.append("    " * item.data(INDENT_ROLE) + item.data(TEXT_ROLE))
        return "\n".join(lines) + "\n"


class ParsonsGame(GameBase):
    KEY = "parsons"
    TITLE = "Code Puzzles"
    ICON = "🧩"

    def __init__(self):
        super().__init__()
        goal, gl = card(margins=16)
        self.puzzle_title = label("", "H2")
        self.goal = label("")
        gl.addWidget(self.puzzle_title)
        gl.addWidget(self.goal)
        gl.addWidget(label("Drag lines into the right order (or select one and use the arrows). "
                           "Use ⇥ / ⇤ or Tab / Shift+Tab to indent lines that belong inside a block.",
                           "Muted"))
        self.play_lay.addWidget(goal)
        self.lines = LineList()
        self.play_lay.addWidget(self.lines, 1)
        self.check_btn = button("✔  Check", "Primary", self._check)
        self.skip_btn = button("Skip", on_click=self._skip)
        self.play_lay.addLayout(hrow(
            button("⬆", on_click=lambda: self.lines.move(-1), tip="Move up (Alt+Up)"),
            button("⬇", on_click=lambda: self.lines.move(1), tip="Move down (Alt+Down)"),
            button("⇤ Un-indent", on_click=lambda: self.lines.indent(-1), tip="Shift+Tab"),
            button("Indent ⇥", on_click=lambda: self.lines.indent(1), tip="Tab"),
            None, self.skip_btn, self.check_btn))
        self.checks = CheckList()
        self.play_lay.addWidget(self.checks)
        self.result, rl = card("OkCard", margins=12)
        self.result_lbl = label("")
        self.next_btn = button("Next puzzle  →", "Success", self._next)
        rl.addLayout(hrow(self.result_lbl, None, self.next_btn))
        self.play_lay.addWidget(self.result)

    def begin(self):
        self.items = random.sample(self.pool, min(ROUNDS, len(self.pool)))
        self.index = -1
        self.solved_count = 0
        self._next()

    def _next(self):
        self.index += 1
        if self.index >= len(self.items):
            self.show_summary(f"{self.solved_count} of {len(self.items)} puzzles solved 🧩")
            return
        self.item = self.items[self.index]
        self.puzzle_title.setText(self.item.title)
        self.goal.setText(self.item.goal)
        lines = [text for text, _ in self.item.lines()]
        shuffled = lines[:]
        for _ in range(20):
            random.shuffle(shuffled)
            if shuffled != lines or len(lines) < 2:
                break
        self.lines.clear()
        for text in shuffled:
            self.lines.add_line(text, 0)
        self.lines.setCurrentRow(0)
        self.lines.setFocus()
        self.wrong = 0
        self.solved = False
        self.result.hide()
        self.checks.clear()
        self.check_btn.setEnabled(True)
        self.skip_btn.setEnabled(True)
        self.round_lbl.setText(f"Puzzle {self.index + 1}/{len(self.items)}")
        self.extra_lbl.setText("")

    def _check(self):
        self.check_btn.setEnabled(False)
        self.checks.show_message("Running your program…")
        code, spec = self.lines.code(), self.item.check
        run_in_background(lambda: grade(code, spec, ctx().timeout), self._checked)

    def _checked(self, result):
        if self.solved:
            return
        self.check_btn.setEnabled(True)
        if isinstance(result, Exception):
            self.checks.show_message(str(result), C.RED)
            return
        if result.passed:
            self.solved = True
            pts = max(50, 250 - 40 * self.wrong)
            self.score += pts
            self.solved_count += 1
            self.update_score()
            ctx().bump("parsons_solved")
            self.checks.show_result(result)
            self.result.setObjectName("OkCard")
            repolish(self.result)
            self.result_lbl.setText(f"🎉 Solved! +{pts} pts")
            self._finish()
        else:
            self.wrong += 1
            self.extra_lbl.setText(f"❌ {self.wrong}")
            self.checks.show_result(result)

    def _skip(self):
        self.solved = True
        self.lines.clear()
        for text, indent in self.item.lines():
            self.lines.add_line(text, indent)
        self.result.setObjectName("InfoCard")
        repolish(self.result)
        self.result_lbl.setText("Skipped. Here's the correct order.")
        self.checks.clear()
        self._finish()

    def _finish(self):
        self.check_btn.setEnabled(False)
        self.skip_btn.setEnabled(False)
        self.next_btn.setText("See results" if self.index + 1 >= len(self.items) else "Next puzzle  →")
        self.result.show()
