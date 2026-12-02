"""The code editor, plus tabs to look at the other files in a multi-file lesson."""

from __future__ import annotations

import shutil

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QStackedWidget, QVBoxLayout, QWidget

from ..appctx import ctx
from ..paths import sandbox_dir
from ..runner import write_program
from .code_editor import CodeEditor
from .common import button, label
from .highlighter import language_of


class ProjectFiles(QWidget):
    """Shows ``editor`` as usual. If the lesson has more files, adds a tab for each one.

    Only the editor's own file can be changed. The other files are read-only.
    """

    def __init__(self, editor: CodeEditor):
        super().__init__()
        self.editor = editor
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.bar = QWidget()
        self.bar_lay = QHBoxLayout(self.bar)
        self.bar_lay.setContentsMargins(0, 0, 0, 0)
        self.bar_lay.setSpacing(2)
        lay.addWidget(self.bar)
        self.viewer = CodeEditor(read_only=True, font_size=ctx().font_size)
        ctx().font_size_changed.connect(self.viewer.set_font_size)
        self.stack = QStackedWidget()
        self.stack.addWidget(editor)
        self.stack.addWidget(self.viewer)
        lay.addWidget(self.stack, 1)
        self.group: QButtonGroup | None = None
        self.tabs: dict[str, object] = {}
        self.files: dict[str, str] = {}
        self.edit = "main.py"
        self.load({})

    def load(self, files: dict[str, str], edit: str = "main.py") -> None:
        self.files = {name: text for name, text in files.items() if name != edit}
        self.edit = edit
        self.editor.set_language(language_of(edit))
        while self.bar_lay.count():
            w = self.bar_lay.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()
        self.tabs = {}
        self.group = QButtonGroup(self)
        for name in [edit, *self.files]:
            b = button(f"✏️ {name}" if name == edit else f"📄 {name}", "StepTab")
            b.setToolTip("This is the file you change" if name == edit else "Read-only: have a look")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, n=name: self.show_file(n))
            self.group.addButton(b)
            self.bar_lay.addWidget(b)
            self.tabs[name] = b
        self.bar_lay.addStretch(1)
        if self.files:
            self.bar_lay.addWidget(label("📄 = read-only", "Muted", wrap=False))
        self.bar.setVisible(bool(self.files))
        self.show_file(edit)

    def is_web_page(self) -> bool:
        return any(name.endswith(".html") for name in [self.edit, *self.files])

    def open_in_browser(self) -> str:
        """Save the page where a browser can read it, open it, and return where it is."""
        folder = sandbox_dir() / "_lesson_page"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True, exist_ok=True)
        write_program(folder, self.editor.code(), self.files, self.edit)
        page = next(n for n in [self.edit, *self.files] if n.endswith(".html"))
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder / page)))
        return str(folder / page)

    def show_file(self, name: str) -> None:
        self.tabs[name].setChecked(True)
        if name == self.edit:
            self.stack.setCurrentWidget(self.editor)
        else:
            self.viewer.set_language(language_of(name))
            self.viewer.set_code(self.files[name].strip("\n"))
            self.stack.setCurrentWidget(self.viewer)
