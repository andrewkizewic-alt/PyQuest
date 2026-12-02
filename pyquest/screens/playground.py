"""Free-form code playground with saved snippets."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QInputDialog, QMessageBox, QSplitter, QVBoxLayout,
                               QWidget)

from ..appctx import ctx
from ..paths import sandbox_dir
from ..platform_text import localize
from ..widgets.code_editor import CodeEditor
from ..widgets.common import button, hrow, label
from ..widgets.output_panel import OutputPanel

STARTER = localize('''# Welcome to the Playground! Try anything here.
# Press Ctrl+Enter (or click Run) to run your code.

name = input("What's your name? ")
print(f"Nice to meet you, {name}!")

for i in range(1, 4):
    print("Counting:", i)
''')

EXAMPLES = {
    "Hello, input()": STARTER,
    "Number guessing game": '''import random

secret = random.randint(1, 20)
tries = 0
print("I'm thinking of a number from 1 to 20.")

while True:
    guess = int(input("Your guess: "))
    tries += 1
    if guess < secret:
        print("Too low!")
    elif guess > secret:
        print("Too high!")
    else:
        print(f"You got it in {tries} tries! 🎉")
        break
''',
    "Times table": '''n = int(input("Which times table? "))
for i in range(1, 13):
    print(f"{i:>2} x {n} = {i * n}")
''',
    "Word counter": '''text = input("Type a sentence: ")
counts = {}
for word in text.lower().split():
    counts[word] = counts.get(word, 0) + 1

for word, count in sorted(counts.items(), key=lambda pair: -pair[1]):
    print(word, count)
''',
    "Shopping list (classes)": '''class ShoppingList:
    def __init__(self):
        self.items = []

    def add(self, item):
        self.items.append(item)
        print(f"Added {item}")

    def show(self):
        for i, item in enumerate(self.items, start=1):
            print(f"{i}. {item}")


groceries = ShoppingList()
groceries.add("eggs")
groceries.add("bread")
groceries.show()
''',
}


class PlaygroundScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("Page")
        c = ctx()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(12)

        lay.addWidget(label("Playground", "H1"))
        lay.addWidget(label("Your sandbox. Experiment freely: nothing here is graded. Files your "
                            "programs create are kept in the sandbox folder.", "Muted"))

        self.snippets = QComboBox()
        self.snippets.setMinimumWidth(220)
        self.snippets.activated.connect(self._load_selected)
        self.run_btn = button("▶  Run", "Primary", self._run, localize("Run your code (Ctrl+Enter)"))
        lay.addLayout(hrow(self.run_btn, button("New", on_click=self._new),
                           button("Save…", on_click=self._save),
                           button("Delete", on_click=self._delete),
                           label("Open:", wrap=False), self.snippets, None,
                           button("📂 Sandbox folder", on_click=self._open_sandbox,
                                  tip="Open the folder your programs run in")))

        split = QSplitter(Qt.Orientation.Vertical)
        self.editor = CodeEditor(font_size=c.font_size)
        self.editor.run_requested.connect(self._run)
        self.editor.set_code(c.progress.draft("playground") or STARTER)
        self.editor.textChanged.connect(
            lambda: c.progress.save_draft("playground", self.editor.code()))
        self.output = OutputPanel()
        self.output.goto_line.connect(self.editor.mark_error_line)
        self.output.running_changed.connect(lambda r: self.run_btn.setEnabled(not r))
        split.addWidget(self.editor)
        split.addWidget(self.output)
        split.setSizes([420, 260])
        lay.addWidget(split, 1)
        c.font_size_changed.connect(self.editor.set_font_size)
        self._refresh_snippets()

    def _refresh_snippets(self):
        self.snippets.clear()
        self.snippets.addItem("— choose —")
        for name in EXAMPLES:
            self.snippets.addItem(f"📘 {name}", ("example", name))
        for name in ctx().progress.snippets():
            self.snippets.addItem(f"💾 {name}", ("saved", name))

    def _load_selected(self, index: int):
        data = self.snippets.itemData(index)
        if not data:
            return
        kind, name = data
        code = EXAMPLES[name] if kind == "example" else ctx().progress.snippet(name)
        if code is not None:
            self.editor.set_code(code)
            self.output.clear()
        self.snippets.setCurrentIndex(0)

    def _run(self):
        if not self.output.is_running():
            self.output.run_code(self.editor.code())

    def _new(self):
        self.editor.set_code("")
        self.output.clear()
        self.editor.setFocus()

    def _save(self):
        name, ok = QInputDialog.getText(self, "Save snippet", "Name for this snippet:")
        if ok and name.strip():
            ctx().progress.save_snippet(name.strip(), self.editor.code())
            ctx().toast.emit(f"💾 Saved \"{name.strip()}\"", "info")
            self._refresh_snippets()

    def _delete(self):
        saved = ctx().progress.snippets()
        if not saved:
            QMessageBox.information(self, "Delete snippet", "You have no saved snippets yet.")
            return
        name, ok = QInputDialog.getItem(self, "Delete snippet", "Which snippet?", saved, 0, False)
        if ok and name:
            ctx().progress.delete_snippet(name)
            self._refresh_snippets()

    def _open_sandbox(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(sandbox_dir())))
