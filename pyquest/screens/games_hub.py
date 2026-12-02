"""Pick a game and the topics it draws from."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QGridLayout, QStackedWidget, QVBoxLayout, QWidget

from ..appctx import ctx
from ..games.bug_hunt import BugHuntGame
from ..games.parsons import ParsonsGame
from ..games.predict_output import PredictGame
from ..games.speed_challenge import SpeedGame
from ..widgets.common import button, card, hrow, label

GAMES = [
    ("predict", "🔮", "Predict the Output",
     "Read a snippet and pick what it prints before the 20-second timer runs out. "
     "Build a streak for bonus points.", "predict", PredictGame),
    ("bugs", "🐛", "Bug Hunt",
     "Each program has one bug. Find it, fix it, and make the checks go green. "
     "Faster fixes score more.", "bugs", BugHuntGame),
    ("parsons", "🧩", "Code Puzzles",
     "The lines of a working program have been shuffled. Put them back in order "
     "and get the indentation right.", "parsons", ParsonsGame),
    ("speed", "⚡", "Speed Challenge",
     "Three small coding tasks, five minutes, hidden tests. How fast can you go?",
     "speed", SpeedGame),
]


class GamesScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("Page")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        lay.addWidget(self.stack)

        hub = QWidget()
        hub.setObjectName("Page")
        hl = QVBoxLayout(hub)
        hl.setContentsMargins(32, 28, 32, 28)
        hl.setSpacing(16)
        hl.addWidget(label("Games", "H1"))
        hl.addWidget(label("Practise what you've learned. Games only use topics from units you've "
                           "unlocked, so finish more lessons to unlock more rounds.", "Muted"))
        self.topic = QComboBox()
        self.topic.setMinimumWidth(320)
        self.topic.currentIndexChanged.connect(self.refresh)
        hl.addLayout(hrow(label("Topics:", wrap=False), self.topic, None))

        grid = QGridLayout()
        grid.setSpacing(16)
        self.cards = {}
        self.games = {}
        for i, (key, icon, title, desc, bank, cls) in enumerate(GAMES):
            frame, fl = card("CardHover", margins=20)
            fl.addWidget(label(icon, "Big", wrap=False))
            fl.addWidget(label(title, "H2"))
            fl.addWidget(label(desc, "Muted"))
            best = label("", wrap=False)
            avail = label("", "Muted", wrap=False)
            play = button("Play  →", "Primary", lambda _=False, k=key: self.play(k))
            fl.addStretch(1)
            fl.addLayout(hrow(best, None, avail))
            fl.addLayout(hrow(play, None))
            grid.addWidget(frame, i // 2, i % 2)
            self.cards[key] = (best, avail, play)
            game = cls()
            game.exit_game.connect(self.back_to_hub)
            self.games[key] = game
        hl.addLayout(grid)
        hl.addStretch(1)
        self.stack.addWidget(hub)
        for g in self.games.values():
            self.stack.addWidget(g)
        ctx().progress_changed.connect(self._refresh_topics)
        self._refresh_topics()

    def _refresh_topics(self):
        c = ctx()
        current = self.topic.currentData()
        self.topic.blockSignals(True)
        self.topic.clear()
        self.topic.addItem("Everything I've unlocked", "all:0")
        for u in c.library.units:
            if c.unit_unlocked(u.number):
                self.topic.addItem(f"Only Unit {u.number}: {u.title}", f"only:{u.number}")
        idx = self.topic.findData(current) if current and current.startswith("only") else 0
        self.topic.setCurrentIndex(max(0, idx))
        self.topic.blockSignals(False)
        self.refresh()

    def _pool(self, bank: str) -> list:
        items = getattr(ctx().library, bank)
        mode, n = (self.topic.currentData() or "all:0").split(":")
        n = int(n)
        if mode == "only":
            return [i for i in items if i.unit == n]
        unlocked = ctx().unlocked_units()
        return [i for i in items if i.unit in unlocked]

    def refresh(self):
        p = ctx().progress
        for key, icon, title, desc, bank, cls in GAMES:
            best, avail, play = self.cards[key]
            pool = self._pool(bank)
            best.setText(f"🏆 Best: {p.best_score(key)}")
            avail.setText(f"{len(pool)} rounds available")
            play.setEnabled(bool(pool))
            play.setToolTip("" if pool else "Finish more lessons to unlock rounds for this game.")

    def play(self, key: str):
        bank = next(g[4] for g in GAMES if g[0] == key)
        pool = self._pool(bank)
        if not pool:
            return
        game = self.games[key]
        self.stack.setCurrentWidget(game)
        game.start(pool)

    def back_to_hub(self):
        self.refresh()
        self.stack.setCurrentIndex(0)
