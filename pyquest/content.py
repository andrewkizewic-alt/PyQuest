"""Load lessons, game banks and the cheat sheet from TOML files."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .grader import CheckSpec
from .paths import CONTENT_DIR
from .platform_text import localize as t


@dataclass
class Quiz:
    question: str
    choices: list[str]
    answer: int
    explain: str = ""
    code: str = ""


@dataclass
class Exercise:
    prompt: str
    check: CheckSpec
    starter: str = ""
    solution: str = ""
    hints: list[str] = field(default_factory=list)
    xp: int = 20

    @property
    def files(self) -> dict[str, str]:
        return self.check.files

    @property
    def edit(self) -> str:
        return self.check.edit


@dataclass
class Lesson:
    id: str
    title: str
    body: str
    unit_id: str
    example: str = ""
    example_note: str = ""
    example_files: dict[str, str] = field(default_factory=dict)
    example_edit: str = "main.py"
    quiz: Quiz | None = None
    exercise: Exercise | None = None


@dataclass
class Unit:
    id: str
    number: int
    title: str
    description: str
    icon: str
    lessons: list[Lesson]
    unlock_after: int = 0    # finish this unit to unlock; 0 means "the unit before"


@dataclass
class PredictItem:
    unit: int
    code: str
    output: str
    wrong: list[str]
    explain: str = ""


@dataclass
class BugItem:
    unit: int
    title: str
    goal: str
    code: str
    fix: str
    hint: str
    check: CheckSpec


@dataclass
class ParsonsItem:
    unit: int
    title: str
    goal: str
    solution: str
    check: CheckSpec

    def lines(self) -> list[tuple[str, int]]:
        """(text, indent level) for each non-blank line of the solution."""
        out = []
        for raw in self.solution.rstrip().split("\n"):
            if not raw.strip():
                continue
            spaces = len(raw) - len(raw.lstrip(" "))
            out.append((raw.strip(), spaces // 4))
        return out


@dataclass
class SpeedItem:
    unit: int
    title: str
    prompt: str
    starter: str
    solution: str
    check: CheckSpec


@dataclass
class CheatEntry:
    title: str
    category: str
    body: str
    keywords: str = ""


@dataclass
class Library:
    units: list[Unit]
    predict: list[PredictItem]
    bugs: list[BugItem]
    parsons: list[ParsonsItem]
    speed: list[SpeedItem]
    cheatsheet: list[CheatEntry]

    def all_lessons(self) -> list[Lesson]:
        return [lesson for u in self.units for lesson in u.lessons]

    def unit(self, unit_id: str) -> Unit:
        return next(u for u in self.units if u.id == unit_id)

    def lesson(self, lesson_id: str) -> Lesson | None:
        return next((l for l in self.all_lessons() if l.id == lesson_id), None)

    def unit_of(self, lesson_id: str) -> Unit:
        return next(u for u in self.units if any(l.id == lesson_id for l in u.lessons))

    def next_lesson(self, lesson_id: str) -> Lesson | None:
        lessons = self.all_lessons()
        for i, l in enumerate(lessons):
            if l.id == lesson_id and i + 1 < len(lessons):
                return lessons[i + 1]
        return None


def _check(d: dict) -> CheckSpec:
    return CheckSpec.from_dict(d)


def _load_unit(path: Path) -> Unit:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    lessons = []
    for ld in data.get("lessons", []):
        quiz = None
        if "quiz" in ld:
            q = ld["quiz"]
            quiz = Quiz(t(q["question"]), [t(c) for c in q["choices"]], q["answer"],
                        t(q.get("explain", "")), q.get("code", ""))
        exercise = None
        if "exercise" in ld:
            e = ld["exercise"]
            exercise = Exercise(prompt=t(e["prompt"]), check=_check(e), starter=e.get("starter", ""),
                                solution=e.get("solution", ""), hints=[t(h) for h in e.get("hints", [])],
                                xp=e.get("xp", 20))
        lessons.append(Lesson(id=ld["id"], title=ld["title"], body=t(ld["body"]),
                              unit_id=data["id"], example=ld.get("example", ""),
                              example_note=t(ld.get("example_note", "")),
                              example_files=dict(ld.get("example_files", {})),
                              example_edit=ld.get("example_edit", "main.py"),
                              quiz=quiz, exercise=exercise))
    return Unit(id=data["id"], number=data["number"], title=data["title"],
                description=t(data.get("description", "")), icon=data.get("icon", "📘"),
                lessons=lessons, unlock_after=data.get("unlock_after", 0))


def _items(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return tomllib.loads(path.read_text(encoding="utf-8")).get("items", [])


def load_library(content_dir: Path = CONTENT_DIR) -> Library:
    units = sorted((_load_unit(p) for p in (content_dir / "units").glob("*.toml")),
                   key=lambda u: u.number)
    g = content_dir / "games"
    predict = [PredictItem(d["unit"], d["code"], d["output"], d["wrong"], d.get("explain", ""))
               for d in _items(g / "predict.toml")]
    bugs = [BugItem(d["unit"], d["title"], d["goal"], d["code"], d["fix"], d.get("hint", ""),
                    _check(d)) for d in _items(g / "bugs.toml")]
    parsons = [ParsonsItem(d["unit"], d["title"], d["goal"], d["solution"], _check(d))
               for d in _items(g / "parsons.toml")]
    speed = [SpeedItem(d["unit"], d["title"], d["prompt"], d.get("starter", ""), d["solution"],
                       _check(d)) for d in _items(g / "speed.toml")]
    cheat = []
    cpath = content_dir / "cheatsheet.toml"
    if cpath.exists():
        for d in tomllib.loads(cpath.read_text(encoding="utf-8")).get("entries", []):
            cheat.append(CheatEntry(t(d["title"]), d["category"], t(d["body"]), d.get("keywords", "")))
    return Library(units, predict, bugs, parsons, speed, cheat)


@lru_cache(maxsize=1)
def library() -> Library:
    return load_library()
