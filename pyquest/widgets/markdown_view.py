"""Render lesson text (a small subset of Markdown) with highlighted code blocks."""

from __future__ import annotations

import html
import re

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSizePolicy, QTextBrowser

from ..theme import C, code_family
from .highlighter import OTHER_LANGUAGES, highlight_html


def _inline(text: str) -> str:
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            code = html.escape(part[1:-1])
            out.append(f'<code style="font-family:\'{code_family()}\'; background-color:{C.PANEL_2};'
                       f' color:{C.YELLOW};">&nbsp;{code}&nbsp;</code>')
        else:
            s = html.escape(part)
            s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
            s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
            out.append(s)
    return "".join(out)


def code_block_html(code: str, font_pt: float = 11, lang: str = "python") -> str:
    body = highlight_html(code.rstrip("\n"), lang)
    return (f'<table width="100%" border="0" cellspacing="0" cellpadding="12" '
            f'style="background-color:{C.EDITOR_BG}; margin-top:6px; margin-bottom:10px;">'
            f'<tr><td><pre style="font-family:\'{code_family()}\'; font-size:{font_pt}pt; '
            f'margin:0; white-space:pre-wrap;">{body}</pre></td></tr></table>')


def _callout(text: str) -> str:
    return (f'<table width="100%" border="0" cellspacing="0" cellpadding="10" '
            f'style="background-color:#1f2540; margin-top:6px; margin-bottom:10px;">'
            f'<tr><td>{_inline(text)}</td></tr></table>')


def markdown_to_html(md: str, base_pt: float = 11.5) -> str:
    lines = md.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    para: list[str] = []
    list_items: list[str] = []
    list_tag = ""
    i = 0

    def flush_para():
        nonlocal para
        if para:
            out.append(f'<p style="margin-top:4px; margin-bottom:10px; line-height:140%;">'
                       f'{_inline(" ".join(para))}</p>')
            para = []

    def flush_list():
        nonlocal list_items, list_tag
        if list_items:
            items = "".join(f'<li style="margin-bottom:4px;">{_inline(t)}</li>' for t in list_items)
            out.append(f"<{list_tag} style='margin-top:2px; margin-bottom:10px;'>{items}</{list_tag}>")
            list_items, list_tag = [], ""

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            flush_para(); flush_list()
            fence = stripped[3:].strip().lower()
            lang = fence if fence in OTHER_LANGUAGES else "python"
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            out.append(code_block_html("\n".join(code_lines), base_pt - 0.5, lang))
            i += 1
            continue
        m = re.match(r"^(#{1,3})\s+(.*)", stripped)
        if m:
            flush_para(); flush_list()
            level = len(m.group(1))
            size = {1: base_pt + 7, 2: base_pt + 4, 3: base_pt + 1.5}[level]
            color = C.TEXT if level < 3 else C.ACCENT
            out.append(f'<p style="font-size:{size}pt; font-weight:700; color:{color}; '
                       f'margin-top:12px; margin-bottom:6px;">{_inline(m.group(2))}</p>')
        elif stripped.startswith(">"):
            flush_para(); flush_list()
            quote = [stripped.lstrip("> ").rstrip()]
            while i + 1 < len(lines) and lines[i + 1].strip().startswith(">"):
                i += 1
                quote.append(lines[i].strip().lstrip(">").strip())
            out.append(_callout(" ".join(quote)))
        elif re.match(r"^[-*]\s+", stripped):
            flush_para()
            if list_tag != "ul":
                flush_list()
            list_tag = "ul"
            list_items.append(re.sub(r"^[-*]\s+", "", stripped))
        elif re.match(r"^\d+\.\s+", stripped):
            flush_para()
            if list_tag != "ol":
                flush_list()
            list_tag = "ol"
            list_items.append(re.sub(r"^\d+\.\s+", "", stripped))
        elif not stripped:
            flush_para(); flush_list()
        else:
            if list_items and line.startswith("  "):
                list_items[-1] += " " + stripped
            else:
                flush_list()
                para.append(stripped)
        i += 1
    flush_para(); flush_list()
    return (f'<div style="font-size:{base_pt}pt; color:{C.TEXT};">' + "".join(out) + "</div>")


class MarkdownView(QTextBrowser):
    """Shows Markdown. With auto_height it grows to fit instead of scrolling."""

    def __init__(self, md: str = "", auto_height: bool = False, base_pt: float = 11.5):
        super().__init__()
        self.setObjectName("Reading")
        self.auto_height = auto_height
        self.base_pt = base_pt
        self.setOpenExternalLinks(True)
        if auto_height:
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.document().documentLayout().documentSizeChanged.connect(self._fit)
        self.set_markdown(md)

    def set_markdown(self, md: str) -> None:
        self.setHtml(markdown_to_html(md, self.base_pt))
        self._fit()

    def _fit(self, *_):
        if self.auto_height:
            self.document().setTextWidth(self.viewport().width())
            self.setFixedHeight(int(self.document().size().height()) + 8)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit()
