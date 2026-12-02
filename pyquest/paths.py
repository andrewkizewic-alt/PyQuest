"""Where PyQuest keeps its files."""

import os
import sys
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = PACKAGE_DIR.parent
if getattr(sys, "frozen", False):  # packaged .exe: data files sit in the bundle folder
    CONTENT_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "content"
else:
    CONTENT_DIR = PROJECT_DIR / "content"
HARNESS = PACKAGE_DIR / "harness.py"


def data_dir() -> Path:
    """Per-user folder for progress and the code sandbox."""
    override = os.environ.get("PYQUEST_DATA")
    if override:
        base = Path(override)
    elif os.environ.get("APPDATA"):
        base = Path(os.environ["APPDATA"]) / "PyQuest"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "PyQuest"
    else:
        base = Path.home() / ".pyquest"
    base.mkdir(parents=True, exist_ok=True)
    return base


def sandbox_dir() -> Path:
    """Folder your programs run in, so files they create stick around between runs."""
    d = data_dir() / "sandbox"
    d.mkdir(parents=True, exist_ok=True)
    return d
