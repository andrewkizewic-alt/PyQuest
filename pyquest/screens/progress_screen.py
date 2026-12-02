"""Progress: level, stats, unit completion and badges."""

from __future__ import annotations

from PySide6.QtWidgets import QGridLayout, QProgressBar, QVBoxLayout, QWidget

from ..appctx import ctx
from ..badges import all_badges
from ..progress import level_title
from ..theme import C
from ..widgets.common import card, hrow, label
from .learn import scroll_wrap


class ProgressScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("Page")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.inner = QWidget()
        self.inner.setObjectName("Page")
        outer.addWidget(scroll_wrap(self.inner))
        self.lay = QVBoxLayout(self.inner)
        self.lay.setContentsMargins(32, 28, 32, 28)
        self.lay.setSpacing(16)
        ctx().progress_changed.connect(lambda: self.isVisible() and self.refresh())
        self.refresh()

    def _clear(self):
        def wipe(layout):
            while layout.count():
                item = layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
                elif item.layout():
                    wipe(item.layout())
        wipe(self.lay)

    def refresh(self):
        self._clear()
        c = ctx()
        p = c.progress
        lay = self.lay
        lay.addWidget(label("Your progress", "H1"))

        info = p.level_info()
        top, tl = card(margins=20)
        tl.addWidget(label(f"⭐  Level {info.level}: {level_title(info.level)}", "H2"))
        bar = QProgressBar()
        bar.setMaximum(info.level_size)
        bar.setValue(info.into_level)
        tl.addWidget(bar)
        tl.addWidget(label(f"{info.xp} XP total · {info.level_size - info.into_level} XP to level "
                           f"{info.level + 1} · {p.xp_today()} XP today", "Muted"))
        lay.addWidget(top)

        stats = [("🔥", "Day streak", p.streak()), ("📅", "Days practised", p.active_days()),
                 ("▶️", "Programs run", p.stat("runs")), ("🧯", "Errors met", p.stat("errors")),
                 ("🐛", "Bugs fixed", p.stat("bugs_fixed")), ("🧩", "Puzzles solved", p.stat("parsons_solved")),
                 ("⚡", "Speed solves", p.stat("speed_solved")),
                 ("🔮", "Best predict streak", p.stat("best_predict_streak"))]
        grid = QGridLayout()
        grid.setSpacing(12)
        for i, (icon, name, value) in enumerate(stats):
            f, fl = card(margins=14, spacing=2)
            fl.addWidget(label(f"{icon}  {name}", "Muted"))
            v = label(str(value), "H2")
            fl.addWidget(v)
            grid.addWidget(f, i // 4, i % 4)
        lay.addLayout(grid)

        scores = [("🔮 Predict the Output", "predict"), ("🐛 Bug Hunt", "bugs"),
                  ("🧩 Code Puzzles", "parsons"), ("⚡ Speed Challenge", "speed")]
        sc, sl = card(margins=16)
        sl.addWidget(label("High scores", "H3"))
        row = hrow(spacing=24)
        for name, key in scores:
            row.addWidget(label(f"{name}: <b>{p.best_score(key)}</b>", rich=True, wrap=False))
        row.addStretch(1)
        sl.addLayout(row)
        lay.addWidget(sc)

        uc, ul = card(margins=16)
        ul.addWidget(label("Units", "H3"))
        done = p.done_lessons()
        ug = QGridLayout()
        ug.setHorizontalSpacing(16)
        ug.setVerticalSpacing(6)
        for r, unit in enumerate(c.library.units):
            n = sum(1 for l in unit.lessons if l.id in done)
            ug.addWidget(label(f"{unit.icon}  {unit.number}. {unit.title}", wrap=False), r, 0)
            b = QProgressBar()
            b.setObjectName("Green" if n == len(unit.lessons) else "")
            b.setMaximum(len(unit.lessons))
            b.setValue(n)
            b.setFixedHeight(10)
            ug.addWidget(b, r, 1)
            ug.addWidget(label(f"{n}/{len(unit.lessons)}", "Muted", wrap=False), r, 2)
        ug.setColumnStretch(1, 1)
        ul.addLayout(ug)
        lay.addWidget(uc)

        bc, bl = card(margins=16)
        earned = p.badges()
        badges = all_badges(c.library)
        bl.addWidget(label(f"Badges ({len(earned)}/{len(badges)})", "H3"))
        bg = QGridLayout()
        bg.setSpacing(10)
        for i, badge in enumerate(badges):
            has = badge.id in earned
            f, fl = card(margins=10, spacing=2)
            if not has:
                f.setStyleSheet(f"QFrame#Card {{ background: {C.BG}; }}")
            icon = label(badge.icon if has else "🔒", wrap=False)
            icon.setStyleSheet("font-size: 20pt;")
            name = label(f"<b>{badge.name}</b>", rich=True)
            if not has:
                name.setStyleSheet(f"color: {C.MUTED};")
            desc = label(badge.description, "Muted")
            desc.setStyleSheet("font-size: 9pt;")
            fl.addLayout(hrow(icon, name, None))
            fl.addWidget(desc)
            bg.addWidget(f, i // 4, i % 4)
        for col in range(4):
            bg.setColumnStretch(col, 1)
        bl.addLayout(bg)
        lay.addWidget(bc)
        lay.addStretch(1)
