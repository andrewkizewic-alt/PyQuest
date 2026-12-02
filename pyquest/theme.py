"""Colors, fonts and the app-wide stylesheet."""

from PySide6.QtGui import QFont, QFontDatabase


class C:
    BG = "#1a1b26"
    PANEL = "#222436"
    PANEL_2 = "#2a2e45"
    SIDEBAR = "#16161e"
    BORDER = "#3b4261"
    TEXT = "#c8d3f5"
    MUTED = "#7f88b0"
    ACCENT = "#7aa2f7"
    ACCENT_DARK = "#3d59a1"
    GREEN = "#9ece6a"
    RED = "#f7768e"
    YELLOW = "#e0af68"
    ORANGE = "#ff9e64"
    PURPLE = "#bb9af7"
    CYAN = "#7dcfff"
    TEAL = "#73daca"
    EDITOR_BG = "#1f2335"
    LINE_HL = "#292e42"


def code_font(size: int = 12) -> QFont:
    families = set(QFontDatabase.families())
    for name in ("Cascadia Code", "Cascadia Mono", "JetBrains Mono", "Consolas", "SF Mono", "Menlo",
                 "Courier New"):
        if name in families:
            f = QFont(name, size)
            break
    else:
        f = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        f.setPointSize(size)
    f.setStyleHint(QFont.StyleHint.Monospace)
    return f


def ui_font() -> QFont:
    """Default font for everything except code (set on the QApplication)."""
    families = set(QFontDatabase.families())
    name = next((n for n in ("Segoe UI", "Helvetica Neue", "Inter", "Arial") if n in families), "")
    f = QFont(name) if name else QFont()
    f.setPointSizeF(10.5)
    return f


def code_family() -> str:
    return code_font().family()


def stylesheet() -> str:
    """App stylesheet. Call only after QApplication exists (it looks up fonts)."""
    return f"""
* {{
    color: {C.TEXT};
}}
QMainWindow, QWidget#Page, QStackedWidget, QScrollArea, QScrollArea > QWidget > QWidget {{
    background: {C.BG};
}}
QWidget#Sidebar {{ background: {C.SIDEBAR}; }}
QLabel#Logo {{ font-size: 20pt; font-weight: 800; color: {C.ACCENT}; padding: 6px 4px; }}
QPushButton#NavButton {{
    background: transparent; border: none; border-radius: 8px;
    text-align: left; padding: 10px 14px; font-size: 11pt; color: {C.MUTED};
}}
QPushButton#NavButton:hover {{ background: {C.PANEL}; color: {C.TEXT}; }}
QPushButton#NavButton:checked {{ background: {C.PANEL_2}; color: {C.TEXT}; font-weight: 600; }}

QLabel#H1 {{ font-size: 20pt; font-weight: 700; }}
QLabel#H2 {{ font-size: 14pt; font-weight: 700; }}
QLabel#H3 {{ font-size: 11.5pt; font-weight: 700; }}
QLabel#Muted {{ color: {C.MUTED}; }}
QLabel#Big {{ font-size: 26pt; font-weight: 800; }}

QFrame#Card {{
    background: {C.PANEL}; border: 1px solid {C.BORDER}; border-radius: 12px;
}}
QFrame#CardHover {{
    background: {C.PANEL}; border: 1px solid {C.BORDER}; border-radius: 12px;
}}
QFrame#CardHover:hover {{ border: 1px solid {C.ACCENT}; }}

QPushButton {{
    background: {C.PANEL_2}; border: 1px solid {C.BORDER}; border-radius: 8px;
    padding: 7px 14px;
}}
QPushButton:hover {{ border-color: {C.ACCENT}; }}
QPushButton:pressed {{ background: {C.BORDER}; }}
QPushButton:disabled {{ color: {C.MUTED}; background: {C.PANEL}; border-color: {C.PANEL_2}; }}
QPushButton#Primary {{
    background: {C.ACCENT}; color: #11131f; border: none; font-weight: 700;
}}
QPushButton#Primary:hover {{ background: #96b6ff; }}
QPushButton#Primary:disabled {{ background: {C.ACCENT_DARK}; color: {C.MUTED}; }}
QPushButton#Success {{ background: {C.GREEN}; color: #11131f; border: none; font-weight: 700; }}
QPushButton#Success:hover {{ background: #b5e38a; }}
QPushButton#Danger {{ background: transparent; color: {C.RED}; border: 1px solid {C.RED}; }}
QPushButton#Choice {{
    text-align: left; padding: 10px 14px; font-family: "{code_family()}"; font-size: 11pt;
    background: {C.PANEL}; border: 2px solid {C.BORDER}; border-radius: 10px;
}}
QPushButton#Choice:hover {{ border-color: {C.ACCENT}; }}
QPushButton#Choice[state="right"] {{ border-color: {C.GREEN}; background: #1f3326; }}
QPushButton#Choice[state="wrong"] {{ border-color: {C.RED}; background: #3a1f2a; }}

QPushButton#StepTab {{
    background: transparent; border: none; border-bottom: 3px solid transparent;
    border-radius: 0; padding: 8px 14px; color: {C.MUTED}; font-weight: 600;
}}
QPushButton#StepTab:checked {{ color: {C.TEXT}; border-bottom: 3px solid {C.ACCENT}; }}
QPushButton#StepTab:hover {{ color: {C.TEXT}; }}

QLineEdit, QSpinBox, QComboBox, QDoubleSpinBox {{
    background: {C.EDITOR_BG}; border: 1px solid {C.BORDER}; border-radius: 6px; padding: 6px 8px;
}}
QLineEdit:focus, QComboBox:focus {{ border-color: {C.ACCENT}; }}
QComboBox QAbstractItemView {{ background: {C.PANEL}; selection-background-color: {C.PANEL_2}; }}

QPlainTextEdit, QTextEdit, QTextBrowser {{
    background: {C.EDITOR_BG}; border: 1px solid {C.BORDER}; border-radius: 8px;
    selection-background-color: {C.ACCENT_DARK};
}}
QTextBrowser#Reading {{ background: transparent; border: none; }}

QTreeWidget, QListWidget {{
    background: {C.PANEL}; border: 1px solid {C.BORDER}; border-radius: 10px; padding: 6px;
    outline: none;
}}
QTreeWidget::item, QListWidget::item {{ padding: 6px 4px; border-radius: 6px; }}
QTreeWidget::item:selected, QListWidget::item:selected {{ background: {C.PANEL_2}; color: {C.TEXT}; }}
QTreeWidget {{ show-decoration-selected: 0; selection-background-color: transparent; }}
QTreeWidget::item:hover, QListWidget::item:hover {{ background: {C.LINE_HL}; }}

QProgressBar {{
    background: {C.PANEL_2}; border: none; border-radius: 5px; height: 10px; text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{ background: {C.ACCENT}; border-radius: 5px; }}
QProgressBar#Green::chunk {{ background: {C.GREEN}; }}
QProgressBar#Timer::chunk {{ background: {C.YELLOW}; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {C.BORDER}; border-radius: 4px; min-height: 30px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {C.BORDER}; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

QSplitter::handle {{ background: {C.BG}; }}
QToolTip {{ background: {C.PANEL_2}; color: {C.TEXT}; border: 1px solid {C.BORDER}; padding: 4px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; }}
QDialog {{ background: {C.BG}; }}
QMessageBox {{ background: {C.BG}; }}
QLabel#Toast {{
    background: {C.PANEL_2}; border: 1px solid {C.ACCENT}; border-radius: 10px;
    padding: 10px 16px; font-weight: 600;
}}
QFrame#ErrorCard {{
    background: #2d1f2b; border: 1px solid {C.RED}; border-radius: 10px;
}}
QFrame#OkCard {{
    background: #1f2d24; border: 1px solid {C.GREEN}; border-radius: 10px;
}}
QFrame#InfoCard {{
    background: #1f2540; border: 1px solid {C.ACCENT_DARK}; border-radius: 10px;
}}
"""
