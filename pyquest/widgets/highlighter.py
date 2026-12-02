"""Python syntax highlighting for the editor and for HTML lesson text."""

from __future__ import annotations

import builtins
import html
import keyword
import re

from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat

from ..theme import C

KEYWORDS = set(keyword.kwlist) | {"match", "case"}
CONSTANTS = {"True", "False", "None"}
BUILTINS = {n for n in dir(builtins) if not n.startswith("_")} - CONSTANTS

COLORS = {
    "keyword": C.PURPLE,
    "constant": C.ORANGE,
    "builtin": C.CYAN,
    "string": C.GREEN,
    "number": C.ORANGE,
    "comment": C.MUTED,
    "defname": C.ACCENT,
    "self": C.RED,
    "decorator": C.YELLOW,
    "op": C.TEAL,
}

# Order matters: earlier patterns win where they overlap.
TOKEN_RE = re.compile(
    r"""(?P<comment>\#[^\n]*)
      | (?P<string>[rbfuRBFU]{0,2}(?:\"\"\"[\s\S]*?(?:\"\"\"|$)|'''[\s\S]*?(?:'''|$)
                    |"(?:[^"\\\n]|\\.)*"?|'(?:[^'\\\n]|\\.)*'?))
      | (?P<decorator>@\w+(?:\.\w+)*)
      | (?P<number>\b(?:0[xob][0-9a-fA-F_]+|\d[\d_]*\.?\d*(?:e[+-]?\d+)?j?)\b)
      | (?P<word>\b[A-Za-z_]\w*\b)
      | (?P<op>[+\-*/%=<>!&|^~]+)
    """, re.VERBOSE)


_STRING = r"""(?P<string>"(?:[^"\\\n]|\\.)*"?|'(?:[^'\\\n]|\\.)*'?)"""
OTHER_LANGUAGES = {
    "html": re.compile(r"""(?P<comment><!--.*?(?:-->|$))
                         | (?P<keyword></?[A-Za-z][\w-]*|/?>|<!\w+)
                         | (?P<decorator>[\w-]+(?==))
                         | (?P<string>"[^"\n]*"?)""", re.VERBOSE),
    "css": re.compile(r"""(?P<comment>/\*.*?(?:\*/|$))
                        | (?P<string>"[^"\n]*"?)
                        | (?P<number>\#[0-9a-fA-F]{3,8}\b|\b\d[\d.]*(?:px|pt|em|rem|%)?)
                        | (?P<builtin>[\w-]+(?=\s*:))
                        | (?P<keyword>[.\#]?[A-Za-z][\w-]*(?=\s*[{,]))""", re.VERBOSE),
    "js": re.compile(r"""(?P<comment>//[^\n]*|/\*.*?(?:\*/|$))
                       | (?P<string>`[^`\n]*`?|"(?:[^"\\\n]|\\.)*"?|'(?:[^'\\\n]|\\.)*'?)
                       | (?P<number>\b\d[\d.]*\b)
                       | (?P<constant>\b(?:true|false|null|undefined)\b)
                       | (?P<keyword>\b(?:let|const|var|function|return|if|else|for|of|in|while|new)\b)
                       | (?P<builtin>\b(?:document|console|window|alert)\b)
                       | (?P<op>[+\-*/%=<>!&|]+)""", re.VERBOSE),
    "json": re.compile(_STRING + r"""|(?P<constant>\b(?:true|false|null)\b)|(?P<number>\b\d[\d.]*\b)"""),
    "text": re.compile(r"(?!)"),
}


def language_of(filename: str) -> str:
    """The language to color a file as, from its ending."""
    ext = filename.rsplit(".", 1)[-1].lower()
    return {"py": "python", "html": "html", "css": "css", "js": "js",
            "json": "json"}.get(ext, "text")


def classify(text: str, lang: str = "python"):
    """Yield (start, end, kind) tokens for a chunk of code."""
    if lang in OTHER_LANGUAGES:
        for m in OTHER_LANGUAGES[lang].finditer(text):
            yield m.start(), m.end(), m.lastgroup
        return
    prev_word = None
    for m in TOKEN_RE.finditer(text):
        kind = m.lastgroup
        if kind == "word":
            w = m.group()
            if prev_word in ("def", "class"):
                kind = "defname"
            elif w in CONSTANTS:
                kind = "constant"
            elif w in KEYWORDS:
                kind = "keyword"
            elif w in ("self", "cls"):
                kind = "self"
            elif w in BUILTINS:
                kind = "builtin"
            else:
                kind = None
            prev_word = w
        else:
            prev_word = None
        if kind:
            yield m.start(), m.end(), kind


def highlight_html(code: str, lang: str = "python") -> str:
    """Return HTML with <span> colors for the given code."""
    out, pos = [], 0
    for start, end, kind in classify(code, lang):
        out.append(html.escape(code[pos:start]))
        style = f"color:{COLORS[kind]}"
        if kind == "comment":
            style += ";font-style:italic"
        if kind in ("keyword", "defname"):
            style += ";font-weight:600"
        out.append(f'<span style="{style}">{html.escape(code[start:end])}</span>')
        pos = end
    out.append(html.escape(code[pos:]))
    return "".join(out)


class PythonHighlighter(QSyntaxHighlighter):
    """Line-by-line highlighter. Triple-quoted strings use block state."""

    def __init__(self, document):
        super().__init__(document)
        self.language = "python"
        self.formats = {}
        for kind, color in COLORS.items():
            f = QTextCharFormat()
            f.setForeground(QColor(color))
            if kind == "comment":
                f.setFontItalic(True)
            if kind in ("keyword", "defname"):
                f.setFontWeight(QFont.Weight.DemiBold)
            self.formats[kind] = f
        self.triple = re.compile(r"\"\"\"|'''")

    def highlightBlock(self, text: str) -> None:
        if self.language != "python":
            self.setCurrentBlockState(0)
            for s, e, kind in classify(text, self.language):
                self.setFormat(s, e - s, self.formats[kind])
            return
        start_offset = 0
        prev = self.previousBlockState()
        self.setCurrentBlockState(0)
        # continue a multi-line string from the previous block
        if prev in (1, 2):
            delim = '"""' if prev == 1 else "'''"
            end = text.find(delim)
            if end == -1:
                self.setFormat(0, len(text), self.formats["string"])
                self.setCurrentBlockState(prev)
                return
            self.setFormat(0, end + 3, self.formats["string"])
            start_offset = end + 3
        rest = text[start_offset:]
        for s, e, kind in classify(rest):
            self.setFormat(start_offset + s, e - s, self.formats[kind])
            if kind == "string":
                tok = rest[s:e].lstrip("rbfuRBFU")
                for delim, state in (('"""', 1), ("'''", 2)):
                    if tok.startswith(delim) and (len(tok) < 6 or not tok.endswith(delim)):
                        self.setCurrentBlockState(state)
