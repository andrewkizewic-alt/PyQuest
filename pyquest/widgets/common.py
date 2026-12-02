"""Small reusable UI pieces."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer, Signal
from PySide6.QtWidgets import (QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel,
                               QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from ..errors import Explanation
from ..grader import CheckResult
from ..theme import C, code_font
from .code_editor import CodeEditor


def label(text: str = "", name: str = "", wrap: bool = True, rich: bool = False) -> QLabel:
    lab = QLabel(text)
    if name:
        lab.setObjectName(name)
    lab.setWordWrap(wrap)
    if rich:
        lab.setTextFormat(Qt.TextFormat.RichText)
        lab.setOpenExternalLinks(False)
    lab.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return lab


def button(text: str, name: str = "", on_click=None, tip: str = "") -> QPushButton:
    b = QPushButton(text)
    if name:
        b.setObjectName(name)
    if on_click:
        b.clicked.connect(on_click)
    if tip:
        b.setToolTip(tip)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def repolish(widget: QWidget) -> None:
    """Re-apply the stylesheet after changing objectName or a dynamic property."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def card(name: str = "Card", margins: int = 16, spacing: int = 10) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName(name)
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(margins, margins, margins, margins)
    lay.setSpacing(spacing)
    return frame, lay


def hrow(*widgets, spacing: int = 8, stretch_at: int | None = None) -> QHBoxLayout:
    lay = QHBoxLayout()
    lay.setSpacing(spacing)
    for i, w in enumerate(widgets):
        if w is None:
            lay.addStretch(1)
        elif isinstance(w, QWidget):
            lay.addWidget(w)
        else:
            lay.addLayout(w)
    if stretch_at is not None:
        lay.insertStretch(stretch_at, 1)
    return lay


class CodeView(CodeEditor):
    """Read-only, highlighted code that sizes itself to its content."""

    def __init__(self, code: str = "", font_size: int = 12, max_lines: int = 18):
        super().__init__(read_only=True, font_size=font_size)
        self.max_lines = max_lines
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setPlaceholderText("")
        self.set_code(code)

    def set_code(self, code: str) -> None:
        code = code.strip("\n")
        self.setPlainText(code)
        self.clear_error_line()
        lines = max(1, min(self.max_lines, code.count("\n") + 1))
        self.setFixedHeight(int(lines * self.fontMetrics().lineSpacing()
                                + 2 * self.document().documentMargin() + 8))

    def set_font_size(self, size: int) -> None:
        super().set_font_size(size)
        self.set_code(self.code())


class ErrorCard(QFrame):
    """Friendly explanation of an error, with a button to jump to the line."""

    goto_line = Signal(int)

    def __init__(self):
        super().__init__()
        self.setObjectName("ErrorCard")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(4)
        self.title = label("", "H3")
        self.title.setStyleSheet(f"color: {C.RED};")
        self.body = label()
        self.tip = label()
        self.tip.setStyleSheet(f"color: {C.YELLOW};")
        self.line_btn = button("Show me the line", on_click=self._goto)
        top = QHBoxLayout()
        top.addWidget(self.title, 1)
        top.addWidget(self.line_btn, 0, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(top)
        lay.addWidget(self.body)
        lay.addWidget(self.tip)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        self._line = None
        self.hide()

    def show_explanation(self, e: Explanation) -> None:
        where = f"  (line {e.line})" if e.line else ""
        self.title.setText(f"🤔  {e.title}{where}")
        self.body.setText(e.explanation)
        self.tip.setText(f"💡 {e.tip}" if e.tip else "")
        self.tip.setVisible(bool(e.tip))
        self._line = e.line
        self.line_btn.setVisible(e.line is not None)
        self.show()

    def _goto(self):
        if self._line:
            self.goto_line.emit(self._line)


class CheckList(QWidget):
    """Shows each check in a grading result as ✓ or ✗."""

    def __init__(self):
        super().__init__()
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(4)

    def clear(self):
        while self.lay.count():
            item = self.lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def show_result(self, result: CheckResult, hide_details: bool = False) -> None:
        self.clear()
        for item in result.items:
            icon = "✅" if item.passed else "❌"
            text = f"{icon}  {item.label}"
            lab = label(text)
            lab.setStyleSheet(f"color: {C.GREEN if item.passed else C.TEXT};")
            self.lay.addWidget(lab)
            if not item.passed and item.message and not hide_details:
                msg = label(item.message)
                msg.setFont(code_font(10))
                msg.setStyleSheet(f"color: {C.MUTED}; padding-left: 26px;")
                self.lay.addWidget(msg)

    def show_message(self, text: str, color: str = C.MUTED):
        self.clear()
        lab = label(text)
        lab.setStyleSheet(f"color: {color};")
        self.lay.addWidget(lab)


class Toast(QLabel):
    """A message that slides in at the bottom right of the window and fades away."""

    COLORS = {"xp": C.ACCENT, "badge": C.YELLOW, "level": C.GREEN, "info": C.BORDER,
              "error": C.RED}

    def __init__(self, parent: QWidget, text: str, kind: str = "info", index: int = 0):
        super().__init__(text, parent)
        self.setObjectName("Toast")
        self.setStyleSheet(f"border-color: {self.COLORS.get(kind, C.ACCENT)};")
        self.adjustSize()
        self.index = index
        self.reposition()
        effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(effect)
        self.anim = QPropertyAnimation(effect, b"opacity", self)
        self.anim.setDuration(300)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.show()
        self.raise_()
        self.anim.start()
        QTimer.singleShot(2800 + 400 * index, self._fade)

    def reposition(self):
        p = self.parentWidget()
        self.move(p.width() - self.width() - 24, p.height() - (self.height() + 12) * (self.index + 1) - 16)

    def _fade(self):
        self.anim.setDirection(QPropertyAnimation.Direction.Backward)
        self.anim.finished.connect(self.deleteLater)
        self.anim.start()
