"""Main window: sidebar navigation, screens, toasts and settings."""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QDialog, QDoubleSpinBox,
                               QFormLayout, QHBoxLayout, QMainWindow, QMessageBox, QProgressBar,
                               QSpinBox, QStackedWidget, QVBoxLayout, QWidget)

from . import __version__, appctx
from .content import library
from .logo import icon_pixmap, snake_pixmap
from .progress import Progress, level_title
from .theme import C, stylesheet, ui_font
from .widgets.common import Toast, button, hrow, label


def make_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(icon_pixmap(size))
    return icon


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(420)
        c = appctx.ctx()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.addWidget(label("Settings", "H2"))
        form = QFormLayout()
        form.setSpacing(12)
        self.font_size = QSpinBox()
        self.font_size.setRange(9, 24)
        self.font_size.setValue(c.font_size)
        form.addRow("Code font size", self.font_size)
        self.timeout = QDoubleSpinBox()
        self.timeout.setRange(1, 60)
        self.timeout.setSuffix(" s")
        self.timeout.setValue(c.timeout)
        form.addRow("Program time limit", self.timeout)
        self.unlock = QCheckBox("Unlock all units (skip ahead)")
        self.unlock.setChecked(c.unlock_all)
        form.addRow("", self.unlock)
        lay.addLayout(form)
        lay.addSpacing(10)
        reset = button("Reset all progress…", "Danger", self._reset)
        lay.addLayout(hrow(reset, None))
        lay.addSpacing(10)
        lay.addLayout(hrow(None, button("Cancel", on_click=self.reject),
                           button("Save", "Primary", self._save)))

    def _save(self):
        c = appctx.ctx()
        c.progress.set_setting("timeout", self.timeout.value())
        c.progress.set_setting("unlock_all", "1" if self.unlock.isChecked() else "0")
        if self.font_size.value() != c.font_size:
            c.set_font_size(self.font_size.value())
        c.progress_changed.emit()
        self.accept()

    def _reset(self):
        ans = QMessageBox.warning(
            self, "Reset progress?",
            "This permanently deletes your finished lessons, XP, badges, streaks, high scores and "
            "lesson drafts. Saved playground snippets and settings are kept.\n\nThis can't be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if ans == QMessageBox.StandardButton.Yes:
            c = appctx.ctx()
            c.progress.reset()
            c.progress_changed.emit()
            c.toast.emit("Progress reset. Fresh start!", "info")
            self.accept()


class MainWindow(QMainWindow):
    NAV = [("home", "🏠  Home"), ("learn", "📚  Learn"), ("playground", "🧪  Playground"),
           ("games", "🎮  Games"), ("progress", "🏆  Progress"), ("cheatsheet", "📖  Cheat sheet")]

    def __init__(self):
        super().__init__()
        from .screens.cheatsheet import CheatSheetScreen
        from .screens.games_hub import GamesScreen
        from .screens.home import HomeScreen
        from .screens.learn import LearnScreen
        from .screens.playground import PlaygroundScreen
        from .screens.progress_screen import ProgressScreen

        self.setWindowTitle("PyQuest: Learn Python")
        self.setWindowIcon(make_icon())
        self.resize(1360, 860)
        self.setMinimumSize(1050, 680)
        c = appctx.ctx()
        c.toast.connect(self.show_toast)

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # sidebar
        side = QWidget()
        side.setObjectName("Sidebar")
        side.setFixedWidth(220)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(12, 18, 12, 16)
        sl.setSpacing(4)
        snake = label("", wrap=False)
        snake.setPixmap(snake_pixmap(40, self.devicePixelRatioF()))
        snake.setFixedSize(44, 40)
        sl.addLayout(hrow(snake, label("PyQuest", "Logo", wrap=False), None, spacing=4))
        sl.addSpacing(14)
        self.nav_group = QButtonGroup(self)
        self.nav_buttons = {}
        for key, text in self.NAV:
            b = button(text, "NavButton", lambda _=False, k=key: self.go(k))
            b.setCheckable(True)
            self.nav_group.addButton(b)
            self.nav_buttons[key] = b
            sl.addWidget(b)
        sl.addStretch(1)

        self.level_lbl = label("", wrap=False)
        self.level_lbl.setStyleSheet("font-weight: 700;")
        self.xp_bar = QProgressBar()
        self.xp_bar.setFixedHeight(8)
        self.xp_lbl = label("", "Muted", wrap=False)
        self.streak_lbl = label("", wrap=False)
        for w in (self.level_lbl, self.xp_bar, self.xp_lbl, self.streak_lbl):
            sl.addWidget(w)
        sl.addSpacing(8)
        sl.addWidget(button("⚙  Settings", "NavButton", self.open_settings))
        root.addWidget(side)

        # screens
        self.stack = QStackedWidget()
        self.screens = {
            "home": HomeScreen(),
            "learn": LearnScreen(),
            "playground": PlaygroundScreen(),
            "games": GamesScreen(),
            "progress": ProgressScreen(),
            "cheatsheet": CheatSheetScreen(),
        }
        for w in self.screens.values():
            self.stack.addWidget(w)
        root.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        home = self.screens["home"]
        home.continue_clicked.connect(self.continue_learning)
        home.go_games.connect(lambda: self.go("games"))
        home.go_playground.connect(lambda: self.go("playground"))

        for i, (key, _) in enumerate(self.NAV, 1):
            QShortcut(QKeySequence(f"Ctrl+{i}"), self, activated=lambda k=key: self.go(k))

        c.progress_changed.connect(self.refresh_sidebar)
        self.refresh_sidebar()
        self.toasts: list[Toast] = []
        self.go("home")

    def go(self, key: str):
        self.stack.setCurrentWidget(self.screens[key])
        self.nav_buttons[key].setChecked(True)
        if key == "progress":
            self.screens["progress"].refresh()

    def continue_learning(self):
        self.go("learn")
        self.screens["learn"].continue_learning()

    def refresh_sidebar(self):
        p = appctx.ctx().progress
        info = p.level_info()
        self.level_lbl.setText(f"⭐ Level {info.level} · {level_title(info.level)}")
        self.xp_bar.setMaximum(info.level_size)
        self.xp_bar.setValue(info.into_level)
        self.xp_lbl.setText(f"{info.into_level} / {info.level_size} XP")
        s = p.streak()
        self.streak_lbl.setText(f"🔥 {s}-day streak" if s else "🔥 Start a streak today!")

    def open_settings(self):
        SettingsDialog(self).exec()

    def show_toast(self, text: str, kind: str):
        self.toasts = [t for t in self.toasts if t.isVisible()]
        toast = Toast(self, text, kind, index=len(self.toasts))
        self.toasts.append(toast)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        for t in getattr(self, "toasts", []):
            try:
                t.reposition()
            except RuntimeError:
                pass


def build_app(argv=None) -> tuple[QApplication, MainWindow]:
    if sys.platform == "darwin":
        # Text sizes are set in points. A Mac draws those smaller than Windows does, so ask
        # for the same size on both. This must happen before the app starts.
        os.environ.setdefault("QT_FONT_DPI", "96")
        # Without this, the line above enlarges the whole window, not only the text.
        os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "0")
    app = QApplication.instance() or QApplication(argv or sys.argv)
    app.setApplicationName("PyQuest")
    app.setApplicationVersion(__version__)
    app.setStyle("Fusion")
    app.setFont(ui_font())
    if sys.platform == "darwin":
        # A Mac gives each kind of widget its own, larger font. Use ours everywhere.
        for kind in ("QLabel", "QPushButton", "QCheckBox", "QRadioButton", "QToolButton",
                     "QAbstractItemView", "QListView", "QHeaderView", "QMenu", "QMessageBox",
                     "QTipLabel"):
            app.setFont(ui_font(), kind)
    app.setStyleSheet(stylesheet())
    app.setWindowIcon(make_icon())
    appctx.init(Progress(), library())
    window = MainWindow()
    return app, window


def main() -> int:
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PyQuest.LearnPython")
        except (AttributeError, OSError):
            pass
    app, window = build_app()
    window.show()
    return app.exec()
