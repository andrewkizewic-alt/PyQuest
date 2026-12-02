"""Every lesson and game round must actually work.

- Lesson solutions pass their checks; starters don't.
- Predict-the-output answers match what the code really prints.
- Bug Hunt code fails before the fix and passes after.
- Parsons and Speed solutions pass.
"""

import pytest

from pyquest.content import load_library
from pyquest.errors import parse_error
from pyquest.grader import grade, normalize_output
from pyquest.runner import run_blocking

LIB = load_library()
LESSONS = [l for l in LIB.all_lessons()]
EXERCISES = [l for l in LESSONS if l.exercise]


def test_units_load_in_order():
    numbers = [u.number for u in LIB.units]
    assert numbers == sorted(numbers)
    assert len(set(numbers)) == len(numbers)


def test_mac_wording():
    """Nothing Windows-only is left in the lesson text a Mac shows."""
    import tomllib

    from pyquest.paths import CONTENT_DIR
    from pyquest.platform_text import localize

    assert localize("Press Ctrl+Shift+F, Ctrl+`, Ctrl+G or Ctrl+Shift+G", mac=True) == \
        "Press Cmd+Shift+F, Control+`, Control+G or Control+Shift+G"
    assert localize(".venv\\Scripts\\python -m pip", mac=True) == ".venv/bin/python -m pip"
    assert localize("python -m venv .venv", mac=True) == "python3 -m venv .venv"
    assert localize("⟦run.bat|run.command⟧", mac=False) == "run.bat"
    assert localize("Ctrl+S", mac=False) == "Ctrl+S"

    def words(value, key=""):
        if isinstance(value, dict):
            for k, v in value.items():
                yield from words(v, k)
        elif isinstance(value, list):
            for v in value:
                yield from words(v, key)
        elif isinstance(value, str) and key in ("body", "prompt", "hints", "question", "choices",
                                                "explain", "example_note", "description", "title"):
            yield value

    for path in CONTENT_DIR.rglob("*.toml"):
        for text in words(tomllib.loads(path.read_text(encoding="utf-8"))):
            mac, win = localize(text, mac=True), localize(text, mac=False)
            for bad in ("Ctrl+", "Scripts\\python", "run.bat", "Alt+", "⟦", "⟧"):
                assert bad not in mac, (path.name, bad, mac[:200])
            assert "⟦" not in win and "⟧" not in win


def test_ids_unique():
    ids = [l.id for l in LESSONS]
    assert len(ids) == len(set(ids)), "duplicate lesson ids"


@pytest.mark.parametrize("lesson", LESSONS, ids=lambda l: l.id)
def test_lesson_shape(lesson):
    assert lesson.body.strip()
    assert lesson.exercise is not None, "every lesson needs a challenge"
    if lesson.quiz:
        q = lesson.quiz
        assert 0 <= q.answer < len(q.choices)
        assert len(set(q.choices)) == len(q.choices), "duplicate quiz choices"


@pytest.mark.parametrize("lesson", EXERCISES, ids=lambda l: l.id)
def test_solution_passes(lesson):
    ex = lesson.exercise
    assert not ex.check.is_empty(), "exercise has no checks"
    result = grade(ex.solution, ex.check, timeout=10)
    assert result.passed, [(i.label, i.message) for i in result.items if not i.passed] + [result.output, result.error]


@pytest.mark.parametrize("lesson", EXERCISES, ids=lambda l: l.id)
def test_starter_fails(lesson):
    ex = lesson.exercise
    result = grade(ex.starter, ex.check, timeout=10)
    assert not result.passed, "starter code already passes. The challenge would be free"


@pytest.mark.parametrize("lesson", [l for l in LESSONS if l.example], ids=lambda l: l.id)
def test_example_runs(lesson):
    # Try a few typical sets of typed answers. Running out of answers (EOFError) is fine:
    # a person would just keep typing.
    for stdin in ("7\n3\n4\n5\n6\n2\ndone\nquit\n", "Sam\n7\n3\n4\n5\ndone\nquit\n",
                  "Sam\nPizza\n7\ndone\nquit\n", "admin\npython123\n"):
        r = run_blocking(lesson.example, stdin=stdin, timeout=10, files=lesson.example_files,
                         edit=lesson.example_edit)
        assert not r.timed_out
        if r.returncode == 0 or "EOFError" in r.stderr:
            break
    # some examples deliberately show an error; those must say so in the note.
    if r.returncode != 0 and "EOFError" not in r.stderr:
        assert "error" in (lesson.example_note + lesson.body).lower(), r.stderr


@pytest.mark.parametrize("lesson", [l for l in EXERCISES if l.exercise.files], ids=lambda l: l.id)
def test_project_lessons_are_complete(lesson):
    ex = lesson.exercise
    assert ex.edit == "main.py" or "main.py" in ex.files, "main.py is what runs"
    assert ex.edit not in ex.files, "the file being edited comes from the starter"


def test_unlock_after_points_at_an_earlier_unit():
    for u in LIB.units:
        assert u.unlock_after < u.number


def _check_predict_output(code: str, expected: str):
    r = run_blocking(code, timeout=10)
    if expected.startswith("Error:"):
        err = parse_error(r.stderr)
        assert err is not None, f"expected an error, got output {r.stdout!r}"
        assert err[0] == expected.split(":", 1)[1].strip(), r.stderr
    else:
        assert r.returncode == 0, r.stderr
        assert normalize_output(r.stdout) == normalize_output(expected)


@pytest.mark.parametrize("lesson", [l for l in LESSONS if l.quiz and l.quiz.code and
                                    "Traceback" not in l.quiz.code and
                                    l.quiz.question.lower().startswith(("what does", "what is the output"))],
                         ids=lambda l: l.id)
def test_quiz_output_questions_are_correct(lesson):
    q = lesson.quiz
    _check_predict_output(q.code, q.choices[q.answer])


@pytest.mark.parametrize("item", LIB.predict, ids=lambda i: i.code.strip().splitlines()[0][:40])
def test_predict_items(item):
    assert item.output not in item.wrong
    assert len(item.wrong) >= 3
    assert len(set(item.wrong)) == len(item.wrong)
    _check_predict_output(item.code, item.output)


@pytest.mark.parametrize("item", LIB.bugs, ids=lambda i: i.title)
def test_bug_items(item):
    assert not grade(item.code, item.check, timeout=10).passed, "buggy code passes"
    fixed = grade(item.fix, item.check, timeout=10)
    assert fixed.passed, [(i.label, i.message) for i in fixed.items if not i.passed]


@pytest.mark.parametrize("item", LIB.parsons, ids=lambda i: i.title)
def test_parsons_items(item):
    assert len(item.lines()) >= 3
    result = grade(item.solution, item.check, timeout=10)
    assert result.passed, [(i.label, i.message) for i in result.items if not i.passed]
    # a flat (all unindented) answer must not pass when the solution has indentation
    if any(indent for _, indent in item.lines()):
        flat = "\n".join(text for text, _ in item.lines())
        assert not grade(flat, item.check, timeout=10).passed


@pytest.mark.parametrize("item", LIB.speed, ids=lambda i: i.title)
def test_speed_items(item):
    assert grade(item.solution, item.check, timeout=10).passed
    assert not grade(item.starter, item.check, timeout=10).passed


@pytest.mark.parametrize("bank", ["predict", "bugs", "parsons", "speed"])
def test_every_bank_has_early_content(bank):
    items = getattr(LIB, bank)
    if items:
        assert min(i.unit for i in items) <= 2, f"{bank} has nothing for beginners"
