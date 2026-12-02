"""A beginner-friendly Python code editor."""

from __future__ import annotations

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QPainter, QTextCursor, QTextFormat
from PySide6.QtWidgets import QPlainTextEdit, QTextEdit, QWidget

from ..theme import C, code_font
from .highlighter import PythonHighlighter

# how to comment out a line in each language: (start, end)
COMMENTS = {"python": ("#", ""), "js": ("//", ""), "css": ("/*", "*/"),
            "html": ("<!--", "-->"), "json": ("", ""), "text": ("", "")}

INDENT = "    "


class _LineNumbers(QWidget):
    def __init__(self, editor: "CodeEditor"):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self) -> QSize:
        return QSize(self.editor.line_number_width(), 0)

    def paintEvent(self, event):
        self.editor.paint_line_numbers(event)


class CodeEditor(QPlainTextEdit):
    """Line numbers, auto-indent, Tab = 4 spaces, Ctrl+/ comments, error line marking."""

    run_requested = Signal()

    def __init__(self, parent=None, *, read_only: bool = False, font_size: int = 12):
        super().__init__(parent)
        self.setFont(code_font(font_size))
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)
        self.setReadOnly(read_only)
        self.language = "python"
        self.highlighter = PythonHighlighter(self.document())
        self._numbers = _LineNumbers(self)
        self._error_line: int | None = None
        self.blockCountChanged.connect(self._update_margin)
        self.updateRequest.connect(self._on_update_request)
        self.cursorPositionChanged.connect(self._refresh_selections)
        self._update_margin()
        self._refresh_selections()
        self.setPlaceholderText("# Type your Python code here…")

    # --- public API ----------------------------------------------------------------
    def code(self) -> str:
        return self.toPlainText()

    def set_code(self, code: str) -> None:
        self.setPlainText(code.rstrip("\n") + "\n" if code.strip() else "")
        self.clear_error_line()

    def set_language(self, lang: str) -> None:
        """"python", "html", "css", "js", "json" or "text"."""
        if lang != self.language:
            self.language = lang
            self.highlighter.language = lang
            self.highlighter.rehighlight()

    def set_font_size(self, size: int) -> None:
        self.setFont(code_font(size))
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)
        self._update_margin()

    def mark_error_line(self, line: int | None) -> None:
        self._error_line = line
        self._refresh_selections()
        if line:
            block = self.document().findBlockByNumber(line - 1)
            if block.isValid():
                cur = QTextCursor(block)
                self.setTextCursor(cur)
                self.centerCursor()
                self.setFocus()

    def clear_error_line(self) -> None:
        self._error_line = None
        self._refresh_selections()

    # --- line numbers --------------------------------------------------------------
    def line_number_width(self) -> int:
        digits = max(2, len(str(self.blockCount())))
        return 16 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_margin(self, *_):
        self.setViewportMargins(self.line_number_width(), 0, 0, 0)

    def _on_update_request(self, rect: QRect, dy: int):
        if dy:
            self._numbers.scroll(0, dy)
        else:
            self._numbers.update(0, rect.y(), self._numbers.width(), rect.height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self._numbers.setGeometry(QRect(cr.left(), cr.top(), self.line_number_width(), cr.height()))

    def paint_line_numbers(self, event):
        painter = QPainter(self._numbers)
        painter.fillRect(event.rect(), QColor(C.EDITOR_BG))
        block = self.firstVisibleBlock()
        number = block.blockNumber()
        top = round(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + round(self.blockBoundingRect(block).height())
        current = self.textCursor().blockNumber()
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                if self._error_line == number + 1:
                    color = QColor(C.RED)
                elif number == current:
                    color = QColor(C.TEXT)
                else:
                    color = QColor(C.MUTED)
                painter.setPen(color)
                painter.drawText(0, top, self._numbers.width() - 8, self.fontMetrics().height(),
                                 Qt.AlignmentFlag.AlignRight, str(number + 1))
            block = block.next()
            top = bottom
            bottom = top + round(self.blockBoundingRect(block).height())
            number += 1

    def _refresh_selections(self):
        selections = []
        if not self.isReadOnly():
            sel = QTextEdit.ExtraSelection()
            sel.format.setBackground(QColor(C.LINE_HL))
            sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            sel.cursor = self.textCursor()
            sel.cursor.clearSelection()
            selections.append(sel)
        if self._error_line:
            block = self.document().findBlockByNumber(self._error_line - 1)
            if block.isValid():
                sel = QTextEdit.ExtraSelection()
                sel.format.setBackground(QColor("#4a2533"))
                sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
                sel.cursor = QTextCursor(block)
                selections.append(sel)
        self.setExtraSelections(selections)
        self._numbers.update()

    # --- editing behaviour ---------------------------------------------------------
    def keyPressEvent(self, e: QKeyEvent):
        if self.isReadOnly():
            return super().keyPressEvent(e)
        key, mods = e.key(), e.modifiers()
        ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)
        if ctrl and key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.run_requested.emit()
            return
        if ctrl and key == Qt.Key.Key_Slash:
            self._toggle_comment()
            return
        if key == Qt.Key.Key_Backtab:
            self._shift_lines(-1)
            return
        if key == Qt.Key.Key_Tab:
            if self.textCursor().hasSelection():
                self._shift_lines(1)
            else:
                cur = self.textCursor()
                col = cur.positionInBlock()
                cur.insertText(" " * (4 - col % 4))
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.clear_error_line()
            cur = self.textCursor()
            line = cur.block().text()[:cur.positionInBlock()]
            indent = line[:len(line) - len(line.lstrip(" "))]
            first = line.strip()
            if self.language != "python":
                if first.endswith(("{", "[", "(")):
                    indent += "  "
            elif first.endswith(":") and not first.startswith("#"):
                indent += INDENT
            elif first in ("return", "break", "continue", "pass", "raise") or \
                    first.startswith(("return ", "raise ")):
                indent = indent[:-4]  # these end a block, so step back out
            cur.insertText("\n" + indent)
            self.ensureCursorVisible()
            return
        if key == Qt.Key.Key_Backspace and not self.textCursor().hasSelection():
            cur = self.textCursor()
            before = cur.block().text()[:cur.positionInBlock()]
            if before and before.strip() == "" and len(before) % 4 == 0:
                for _ in range(4):
                    cur.deletePreviousChar()
                return
        if self._error_line and e.text():
            self.clear_error_line()
        super().keyPressEvent(e)

    def _selected_blocks(self):
        cur = self.textCursor()
        doc = self.document()
        start = doc.findBlock(cur.selectionStart()).blockNumber()
        end_pos = cur.selectionEnd()
        end_block = doc.findBlock(end_pos)
        end = end_block.blockNumber()
        if cur.hasSelection() and end > start and end_pos == end_block.position():
            end -= 1
        return start, end

    def _shift_lines(self, direction: int):
        start, end = self._selected_blocks()
        cur = self.textCursor()
        cur.beginEditBlock()
        for n in range(start, end + 1):
            block = self.document().findBlockByNumber(n)
            c = QTextCursor(block)
            if direction > 0:
                c.insertText(INDENT)
            else:
                text = block.text()
                remove = min(4, len(text) - len(text.lstrip(" ")))
                for _ in range(remove):
                    c.deleteChar()
        cur.endEditBlock()

    def _toggle_comment(self):
        start, end = self._selected_blocks()
        blocks = [self.document().findBlockByNumber(n) for n in range(start, end + 1)]
        non_blank = [b for b in blocks if b.text().strip()]
        opening, closing = COMMENTS.get(self.language, ("#", ""))
        if not opening:
            return
        uncomment = non_blank and all(b.text().lstrip().startswith(opening) for b in non_blank)
        cur = self.textCursor()
        cur.beginEditBlock()
        for b in non_blank:
            text = b.text()
            indent = len(text) - len(text.lstrip(" "))
            c = QTextCursor(b)
            c.movePosition(QTextCursor.MoveOperation.Right, n=indent)
            if uncomment:
                body = text.strip()
                n = len(opening) + (1 if body.startswith(opening + " ") else 0)
                for _ in range(n):
                    c.deleteChar()
                if closing and body.endswith(closing):
                    end_cur = QTextCursor(b)
                    end_cur.movePosition(QTextCursor.MoveOperation.EndOfBlock)
                    for _ in range(len(closing) + (1 if body.endswith(" " + closing) else 0)):
                        end_cur.deletePreviousChar()
            else:
                c.insertText(opening + " ")
                if closing:
                    c.movePosition(QTextCursor.MoveOperation.EndOfBlock)
                    c.insertText(" " + closing)
        cur.endEditBlock()
