"""Searchable Python cheat sheet and glossary."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QLineEdit, QListWidget, QListWidgetItem, QSplitter, QVBoxLayout,
                               QWidget)

from ..appctx import ctx
from ..widgets.common import label
from ..widgets.markdown_view import MarkdownView


class CheatSheetScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("Page")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(12)
        lay.addWidget(label("Cheat sheet", "H1"))
        lay.addWidget(label("Quick reminders for syntax and terms. Search for anything, "
                            "e.g. “loop”, “dict”, “f-string”.", "Muted"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("🔍  Search…")
        self.search.textChanged.connect(self._filter)
        lay.addWidget(self.search)

        split = QSplitter(Qt.Orientation.Horizontal)
        self.list = QListWidget()
        self.list.currentItemChanged.connect(self._show)
        self.view = MarkdownView()
        split.addWidget(self.list)
        split.addWidget(self.view)
        split.setSizes([300, 800])
        lay.addWidget(split, 1)

        self.entries = ctx().library.cheatsheet
        self._filter("")

    def _filter(self, text: str):
        text = text.lower().strip()
        self.list.clear()
        current_cat = None
        first = None
        for i, e in enumerate(self.entries):
            hay = f"{e.title} {e.category} {e.keywords} {e.body}".lower()
            if text and text not in hay:
                continue
            if e.category != current_cat:
                current_cat = e.category
                head = QListWidgetItem(e.category.upper())
                head.setFlags(Qt.ItemFlag.NoItemFlags)
                f = head.font()
                f.setBold(True)
                f.setPointSize(8)
                head.setFont(f)
                self.list.addItem(head)
            item = QListWidgetItem("   " + e.title)
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.list.addItem(item)
            if first is None:
                first = item
        if first:
            self.list.setCurrentItem(first)
        else:
            self.view.set_markdown("*Nothing found. Try a different word.*")

    def _show(self, item: QListWidgetItem | None, _prev=None):
        if item is None:
            return
        i = item.data(Qt.ItemDataRole.UserRole)
        if i is None:
            return
        e = self.entries[i]
        self.view.set_markdown(f"# {e.title}\n\n{e.body}")
