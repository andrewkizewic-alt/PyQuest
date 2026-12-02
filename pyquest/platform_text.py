"""Words that differ between Windows and Mac: keyboard shortcuts and terminal commands.

Lessons are written for Windows. On a Mac, ``localize`` swaps the keys and commands.
For wording that differs more, lessons use ⟦Windows words|Mac words⟧.
"""

from __future__ import annotations

import re
import sys

IS_MAC = sys.platform == "darwin"

# VS Code keeps the Control key for these on a Mac (or uses something else entirely).
_MAC_EXCEPTIONS = [
    ("Ctrl+Shift+G", "Control+Shift+G"),
    ("Ctrl+`", "Control+`"),
    ("Alt+←", "Control+-"),
]
_CHOICE = re.compile(r"⟦([^|⟧]*)\|([^⟧]*)⟧")
_PYTHON = re.compile(r"(?<![\w/\\.])python (?=-m |\w+\.py)")


def localize(text: str, mac: bool = IS_MAC) -> str:
    """Return lesson text with the right keys and commands for this computer."""
    text = _CHOICE.sub(lambda m: m.group(2 if mac else 1), text)
    if not mac:
        return text
    for windows, apple in _MAC_EXCEPTIONS:
        text = text.replace(windows, apple)
    text = re.sub(r"Ctrl\+G\b", "Control+G", text)
    text = text.replace("Ctrl+", "Cmd+")
    text = text.replace(".venv\\Scripts\\python", ".venv/bin/python")
    return _PYTHON.sub("python3 ", text)
