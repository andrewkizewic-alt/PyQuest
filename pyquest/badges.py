"""Achievement badges and the rules for earning them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .content import Library
from .progress import Progress


@dataclass
class Badge:
    id: str
    icon: str
    name: str
    description: str
    rule: Callable[[Progress, Library], bool]


def _unit_done(unit_id: str):
    def rule(p: Progress, lib: Library) -> bool:
        unit = lib.unit(unit_id)
        done = p.done_lessons()
        return bool(unit.lessons) and all(l.id in done for l in unit.lessons)
    return rule


def all_badges(lib: Library) -> list[Badge]:
    total = len(lib.all_lessons())
    general = [
        Badge("first_run", "▶️", "Hello, World!", "Run your first program.",
              lambda p, l: p.stat("runs") >= 1),
        Badge("first_lesson", "👣", "First Steps", "Finish your first lesson.",
              lambda p, l: len(p.done_lessons()) >= 1),
        Badge("lessons_10", "📗", "Getting the Hang of It", "Finish 10 lessons.",
              lambda p, l: len(p.done_lessons()) >= 10),
        Badge("lessons_30", "📚", "Dedicated Learner", "Finish 30 lessons.",
              lambda p, l: len(p.done_lessons()) >= 30),
        Badge("all_lessons", "🎓", "Python Graduate", "Finish every lesson.",
              lambda p, l: len(p.done_lessons()) >= total > 0),
        Badge("errors_10", "🧯", "Learning From Mistakes",
              "Hit 10 errors. Every programmer does, and that's how you learn!",
              lambda p, l: p.stat("errors") >= 10),
        Badge("first_bug", "🐛", "First Bug Squashed", "Fix a bug in Bug Hunt.",
              lambda p, l: p.stat("bugs_fixed") >= 1),
        Badge("bugs_10", "🪲", "Exterminator", "Fix 10 bugs in Bug Hunt.",
              lambda p, l: p.stat("bugs_fixed") >= 10),
        Badge("predict_streak_5", "🔮", "Mind Reader", "Get a 5-answer streak in Predict the Output.",
              lambda p, l: p.stat("best_predict_streak") >= 5),
        Badge("predict_streak_10", "🧠", "Human Interpreter",
              "Get a 10-answer streak in Predict the Output.",
              lambda p, l: p.stat("best_predict_streak") >= 10),
        Badge("parsons_5", "🧩", "Puzzle Master", "Solve 5 code puzzles.",
              lambda p, l: p.stat("parsons_solved") >= 5),
        Badge("speed_first", "⚡", "Quick Draw", "Solve a Speed Challenge.",
              lambda p, l: p.stat("speed_solved") >= 1),
        Badge("speed_perfect", "🌩️", "Lightning Fingers", "Solve all 3 in one Speed Challenge round.",
              lambda p, l: p.stat("speed_perfect") >= 1),
        Badge("streak_3", "🔥", "On a Roll", "Practise 3 days in a row.",
              lambda p, l: p.streak() >= 3),
        Badge("streak_7", "📅", "Week Warrior", "Practise 7 days in a row.",
              lambda p, l: p.streak() >= 7),
        Badge("level_5", "⭐", "Rising Star", "Reach level 5.",
              lambda p, l: p.level_info().level >= 5),
        Badge("level_10", "🌟", "Superstar", "Reach level 10.",
              lambda p, l: p.level_info().level >= 10),
    ]
    units = [Badge(f"unit_{u.id}", u.icon, f"{u.title} Complete",
                   f"Finish every lesson in Unit {u.number}: {u.title}.", _unit_done(u.id))
             for u in lib.units]
    return general + units


def check_new_badges(progress: Progress, lib: Library) -> list[Badge]:
    """Award any badges whose rule now passes. Returns the newly earned ones."""
    earned = progress.badges()
    new = []
    for badge in all_badges(lib):
        if badge.id not in earned and badge.rule(progress, lib):
            progress.award_badge(badge.id)
            new.append(badge)
    return new
