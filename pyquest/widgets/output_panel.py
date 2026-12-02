"""Console output with live input() support and friendly error explanations."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import QLineEdit, QPlainTextEdit, QSplitter, QVBoxLayout, QWidget

from ..appctx import ctx
from ..errors import TIMEOUT_EXPLANATION, Explanation, explain
from ..platform_text import localize
from ..theme import C, code_font
from .common import ErrorCard, button, hrow, label
from .run_session import CodeRun, RunOutcome


class OutputPanel(QWidget):
    goto_line = Signal(int)
    finished = Signal(object)      # RunOutcome
    running_changed = Signal(bool)

    def __init__(self, title: str = "Output", min_height: int = 70):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        self.title = label(f"<b>{title}</b>", rich=True, wrap=False)
        self.status = label("", wrap=False)
        self.status.setObjectName("Muted")
        self.stop_btn = button("■ Stop", on_click=self.stop)
        self.stop_btn.hide()
        clear_btn = button("Clear", on_click=self.clear)
        lay.addLayout(hrow(self.title, self.status, None, self.stop_btn, clear_btn))

        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setFont(code_font(ctx().font_size))
        self.console.setMinimumHeight(min_height)
        self.console.setPlaceholderText(localize("Click ▶ Run (or press Ctrl+Enter) to see what your code prints."))
        lay.addWidget(self.console, 1)

        self.input = QLineEdit()
        self.input.setPlaceholderText("Your program is waiting for input. Type here and press Enter")
        self.input.setFont(code_font(ctx().font_size))
        self.input.returnPressed.connect(self._send)
        self.send_btn = button("Send", "Primary", self._send)
        self.input_row = QWidget()
        r = hrow(self.input, self.send_btn)
        r.setContentsMargins(0, 0, 0, 0)
        self.input_row.setLayout(r)
        self.input_row.hide()
        lay.addWidget(self.input_row)

        self.error_card = ErrorCard()
        self.error_card.goto_line.connect(self.goto_line)
        lay.addWidget(self.error_card)

        self.run = CodeRun(self)
        self.run.output.connect(self.append)
        self.run.waiting_for_input.connect(self._on_waiting)
        self.run.finished.connect(self._on_finished)

        self.fmt_out = QTextCharFormat()
        self.fmt_out.setForeground(QColor(C.TEXT))
        self.fmt_err = QTextCharFormat()
        self.fmt_err.setForeground(QColor(C.RED))
        self.fmt_in = QTextCharFormat()
        self.fmt_in.setForeground(QColor(C.CYAN))
        self.fmt_info = QTextCharFormat()
        self.fmt_info.setForeground(QColor(C.MUTED))
        ctx().font_size_changed.connect(self._set_font)

    def _set_font(self, size: int):
        self.console.setFont(code_font(size))
        self.input.setFont(code_font(size))

    # --- running -------------------------------------------------------------------
    def run_code(self, code: str, files: dict[str, str] | None = None,
                 edit: str = "main.py") -> None:
        self.clear()
        self.edit = edit
        self.status.setText("● Running…")
        self.status.setStyleSheet(f"color: {C.YELLOW};")
        self.stop_btn.show()
        self.running_changed.emit(True)
        self.run.start(code, ctx().timeout, files, edit)
        if self.run.has_window:
            self.status.setText("🪟 Window open. Close it (or click Stop) to finish. "
                                "Can't see it? It may be behind this one.")

    def stop(self):
        self.run.stop()

    def is_running(self) -> bool:
        return self.run.is_running()

    def clear(self):
        self.console.clear()
        self.error_card.hide()
        self.input_row.hide()
        self.status.setText("")

    def append(self, text: str, is_error: bool = False, fmt: QTextCharFormat | None = None):
        cur = self.console.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        cur.insertText(text, fmt or (self.fmt_err if is_error else self.fmt_out))
        self.console.setTextCursor(cur)
        self.console.ensureCursorVisible()

    def _on_waiting(self):
        self.input_row.show()
        self.input.setFocus()
        self.status.setText("⌨ Waiting for your input…")
        self.status.setStyleSheet(f"color: {C.CYAN};")

    def _send(self):
        text = self.input.text()
        self.input.clear()
        self.input_row.hide()
        self.append(text + "\n", fmt=self.fmt_in)
        self.status.setText("● Running…")
        self.status.setStyleSheet(f"color: {C.YELLOW};")
        self.run.send_input(text)

    def _on_finished(self, outcome: RunOutcome):
        self.stop_btn.hide()
        self.input_row.hide()
        self.running_changed.emit(False)
        c = ctx()
        c.bump("runs")
        if outcome.timed_out:
            self.append(f"\n⏱ Stopped after {c.timeout:g} seconds.\n", fmt=self.fmt_info)
            self.show_error(TIMEOUT_EXPLANATION)
        elif outcome.too_much_output:
            self.append("\n✋ Stopped: too much output (over 100,000 characters).\n", fmt=self.fmt_info)
            self.show_error(Explanation("Output", "", "Too much output",
                                         "Your program printed a huge amount, which usually means "
                                         "a loop that never ends.",
                                         "Check your loop's condition changes each time round."))
        elif outcome.stopped:
            self.append("\n■ Stopped.\n", fmt=self.fmt_info)
            self.status.setText("Stopped")
            self.status.setStyleSheet(f"color: {C.MUTED};")
        elif outcome.exit_code == 0 and "Traceback" in outcome.stderr and self.run.has_window:
            # an error inside a button click doesn't stop a window program
            e = explain(outcome.stderr, self.edit)
            if e:
                self.show_error(e)
        elif outcome.exit_code == 0:
            if not outcome.stdout and not outcome.stderr:
                self.append("(Your program ran but didn't print anything. Use print() to show output.)\n",
                            fmt=self.fmt_info)
            self.status.setText("✓ Finished")
            self.status.setStyleSheet(f"color: {C.GREEN};")
        else:
            e = explain(outcome.stderr, self.edit)
            if e:
                self.show_error(e)
            else:
                self.status.setText("✗ Error")
                self.status.setStyleSheet(f"color: {C.RED};")
        self.finished.emit(outcome)

    def show_error(self, e: Explanation):
        ctx().bump("errors")
        self.status.setText("✗ Error")
        self.status.setStyleSheet(f"color: {C.RED};")
        self.error_card.show_explanation(e)
        QTimer.singleShot(0, self._make_room)
        if e.line:
            self.goto_line.emit(e.line)

    def _make_room(self):
        """Grow this panel inside its splitter so the explanation isn't squashed."""
        child, splitter = self, self.parentWidget()
        while splitter is not None and not isinstance(splitter, QSplitter):
            child, splitter = splitter, splitter.parentWidget()
        if splitter is None or splitter.orientation() != Qt.Orientation.Vertical:
            return
        idx = splitter.indexOf(child)
        sizes = splitter.sizes()
        card_h = self.error_card.layout().totalHeightForWidth(max(200, self.width()))
        need = 40 + 110 + card_h
        if sizes[idx] >= need:
            return
        other = idx - 1 if idx > 0 else idx + 1
        give = min(need - sizes[idx], max(0, sizes[other] - 120))
        sizes[idx] += give
        sizes[other] -= give
        splitter.setSizes(sizes)
