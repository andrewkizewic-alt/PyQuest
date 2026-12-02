"""Multiple-choice question with optional code, used by lessons and games."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ..theme import C
from .common import CodeView, button, label


class QuizWidget(QWidget):
    answered = Signal(bool)

    def __init__(self, font_size: int = 12):
        super().__init__()
        self.font_size = font_size
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(10)
        self.question = label("", "H3")
        self.code = CodeView("", font_size)
        self.choices_box = QVBoxLayout()
        self.choices_box.setSpacing(8)
        self.feedback = label()
        self.explain = label()
        self.explain.setObjectName("Muted")
        self.lay.addWidget(self.question)
        self.lay.addWidget(self.code)
        self.lay.addLayout(self.choices_box)
        self.lay.addWidget(self.feedback)
        self.lay.addWidget(self.explain)
        self.buttons = []
        self.locked = False

    def set_question(self, question: str, choices: list[str], answer: int,
                     code: str = "", explain: str = "", choice_is_code: bool = True) -> None:
        self.question.setText(question)
        self.question.setVisible(bool(question))
        self.code.set_code(code)
        self.code.setVisible(bool(code))
        self.answer = answer
        self.explain_text = explain
        for b in self.buttons:
            b.deleteLater()
        self.buttons = []
        for i, choice in enumerate(choices):
            text = choice if choice != "" else "(nothing is printed)"
            b = button(text, "Choice" if choice_is_code else "Choice")
            b.setProperty("state", "")
            b.clicked.connect(lambda _=False, i=i: self.pick(i))
            self.choices_box.addWidget(b)
            self.buttons.append(b)
        self.feedback.setText("")
        self.explain.setText("")
        self.locked = False

    def _set_state(self, b, state: str):
        b.setProperty("state", state)
        b.style().unpolish(b)
        b.style().polish(b)

    def pick(self, i: int) -> None:
        if self.locked:
            return
        self.locked = True
        correct = i == self.answer
        self._set_state(self.buttons[self.answer], "right")
        if not correct and 0 <= i < len(self.buttons):
            self._set_state(self.buttons[i], "wrong")
        if correct:
            self.feedback.setText("✅  Correct!")
            self.feedback.setStyleSheet(f"color: {C.GREEN}; font-weight: 700;")
        elif i < 0:
            self.feedback.setText("⏱  Time's up!")
            self.feedback.setStyleSheet(f"color: {C.YELLOW}; font-weight: 700;")
        else:
            self.feedback.setText("❌  Not quite. The right answer is highlighted in green.")
            self.feedback.setStyleSheet(f"color: {C.RED}; font-weight: 700;")
        self.explain.setText(self.explain_text)
        self.answered.emit(correct)

    def timeout(self) -> None:
        self.pick(-1)
