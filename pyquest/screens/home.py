"""Home dashboard: where you're up to, stats, and a daily warm-up."""

from __future__ import annotations

import datetime as dt
import random

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QProgressBar, QVBoxLayout, QWidget

from ..appctx import ctx
from ..progress import level_title
from ..platform_text import localize
from ..theme import C
from ..widgets.common import button, card, hrow, label
from ..widgets.quiz import QuizWidget
from .learn import scroll_wrap

WARMUP_XP = 10


def stat_card(icon: str, title: str):
    frame, lay = card(margins=16, spacing=4)
    lay.addWidget(label(f"{icon}  {title}", "Muted"))
    value = label("", "Big")
    sub = label("", "Muted")
    lay.addWidget(value)
    lay.addWidget(sub)
    return frame, value, sub


class HomeScreen(QWidget):
    continue_clicked = Signal()
    go_games = Signal()
    go_playground = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("Page")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        inner = QWidget()
        inner.setObjectName("Page")
        outer.addWidget(scroll_wrap(inner))
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(32, 28, 32, 28)
        lay.setSpacing(18)

        self.greeting = label("", "H1")
        lay.addWidget(self.greeting)
        lay.addWidget(label("Learn Python one small step at a time. Read, experiment, then prove it "
                            "with a challenge. Games help it stick.", "Muted"))

        # continue card
        cont, cl = card(margins=20)
        cont.setStyleSheet(f"QFrame#Card {{ border: 1px solid {C.ACCENT_DARK}; }}")
        self.next_title = label("", "H2")
        self.next_sub = label("", "Muted")
        self.unit_bar = QProgressBar()
        self.unit_bar.setFixedHeight(10)
        self.continue_btn = button("Continue learning  →", "Primary",
                                   lambda: self.continue_clicked.emit())
        cl.addWidget(label("UP NEXT", "Muted"))
        cl.addWidget(self.next_title)
        cl.addWidget(self.next_sub)
        cl.addWidget(self.unit_bar)
        cl.addLayout(hrow(self.continue_btn, None))
        lay.addWidget(cont)

        # stats
        grid = QGridLayout()
        grid.setSpacing(14)
        lvl, self.level_val, self.level_sub = stat_card("⭐", "Level")
        self.level_bar = QProgressBar()
        self.level_bar.setFixedHeight(8)
        lvl.layout().addWidget(self.level_bar)
        streak, self.streak_val, self.streak_sub = stat_card("🔥", "Day streak")
        lessons, self.lessons_val, self.lessons_sub = stat_card("📚", "Lessons done")
        badges, self.badges_val, self.badges_sub = stat_card("🏆", "Badges")
        for i, w in enumerate((lvl, streak, lessons, badges)):
            grid.addWidget(w, 0, i)
            grid.setColumnStretch(i, 1)
        lay.addLayout(grid)

        # warm-up + quick links
        row = hrow(spacing=14)
        warm, wl = card(margins=20)
        wl.addWidget(label("☀️  Daily warm-up: what does this print?", "H3"))
        self.warm_note = label("", "Muted")
        wl.addWidget(self.warm_note)
        self.quiz = QuizWidget(ctx().font_size)
        self.quiz.answered.connect(self._warmup_answered)
        wl.addWidget(self.quiz)
        row.addWidget(warm, 3)

        links, ll = card(margins=20)
        ll.addWidget(label("Quick start", "H3"))
        ll.addWidget(button("🎮  Play a game", on_click=lambda: self.go_games.emit()))
        ll.addWidget(button("🧪  Open the playground", on_click=lambda: self.go_playground.emit()))
        ll.addWidget(label("", "Muted"))
        ll.addWidget(label("<b>Tips</b>", rich=True))
        ll.addWidget(label(localize("• Press <b>Ctrl+Enter</b> to run code.<br>"
                           "• <b>Tab</b> indents, <b>Shift+Tab</b> un-indents.<br>"
                           "• <b>Ctrl+/</b> comments lines out.<br>"
                           "• Errors are normal! Read the explanation under the output."),
                           rich=True))
        ll.addStretch(1)
        row.addWidget(links, 2)
        lay.addLayout(row)
        lay.addStretch(1)

        ctx().progress_changed.connect(self.refresh)
        self._setup_warmup()
        self.refresh()

    def _today_key(self) -> str:
        return f"warmup_{dt.date.today().isoformat()}"

    def _setup_warmup(self):
        c = ctx()
        unlocked = c.unlocked_units()
        pool = [p for p in c.library.predict if p.unit in unlocked] or c.library.predict
        if not pool:
            self.quiz.hide()
            return
        rng = random.Random(dt.date.today().toordinal())
        item = rng.choice(pool)
        choices = [item.output] + item.wrong[:3]
        rng.shuffle(choices)
        self.quiz.set_question("", choices, choices.index(item.output), item.code, item.explain)
        done = c.progress.setting(self._today_key()) == "1"
        self.warm_note.setText("Already done today ✓. Come back tomorrow for a new one."
                               if done else f"Get it right for +{WARMUP_XP} XP. A new one appears every day.")

    def _warmup_answered(self, correct: bool):
        c = ctx()
        key = self._today_key()
        if c.progress.setting(key) != "1":
            c.progress.set_setting(key, "1")
            if correct:
                c.award_xp(WARMUP_XP, "warmup", "Daily warm-up")
            else:
                c.progress.touch_today()
                c.progress_changed.emit()

    def refresh(self):
        c = ctx()
        p = c.progress
        hour = dt.datetime.now().hour
        part = "morning" if hour < 12 else ("afternoon" if hour < 18 else "evening")
        self.greeting.setText(f"Good {part}! 👋")

        done = p.done_lessons()
        lessons = c.library.all_lessons()
        nxt = next((l for l in lessons if l.id not in done), None)
        if nxt:
            unit = c.library.unit_of(nxt.id)
            n = sum(1 for l in unit.lessons if l.id in done)
            self.next_title.setText(f"{unit.icon}  {nxt.title}")
            self.next_sub.setText(f"Unit {unit.number}: {unit.title}  ·  {n} of "
                                  f"{len(unit.lessons)} lessons done")
            self.unit_bar.setMaximum(len(unit.lessons))
            self.unit_bar.setValue(n)
            self.continue_btn.setText("Start learning  →" if not done else "Continue learning  →")
        else:
            self.next_title.setText("🎓  You've finished every lesson!")
            self.next_sub.setText("Keep your skills sharp with the games and the playground.")
            self.unit_bar.setMaximum(1)
            self.unit_bar.setValue(1)

        info = p.level_info()
        self.level_val.setText(str(info.level))
        self.level_sub.setText(f"{level_title(info.level)} · {info.into_level}/{info.level_size} XP")
        self.level_bar.setMaximum(info.level_size)
        self.level_bar.setValue(info.into_level)
        s = p.streak()
        self.streak_val.setText(str(s))
        self.streak_sub.setText("Practise today to keep it going!" if s else "Do anything today to start one")
        self.lessons_val.setText(f"{len(done)}")
        self.lessons_sub.setText(f"of {len(lessons)} lessons")
        from ..badges import all_badges
        self.badges_val.setText(str(len(p.badges())))
        self.badges_sub.setText(f"of {len(all_badges(c.library))} to earn")
