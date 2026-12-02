"""Runner, grader, error explanations and progress store."""

from pyquest.errors import explain
from pyquest.grader import CheckSpec, grade, normalize_output
from pyquest.progress import Progress, xp_for_level
from pyquest.runner import run_blocking


def test_runs_and_captures_output():
    r = run_blocking('print("hi")\nprint(1 + 1)')
    assert r.ok and normalize_output(r.stdout) == "hi\n2"


def test_stdin_feeds_input():
    r = run_blocking('n = input("N? ")\nprint(n * 2)', stdin="ab\n")
    assert normalize_output(r.stdout) == "N? abab"


def test_timeout_kills_infinite_loop():
    r = run_blocking("while True:\n    pass", timeout=1)
    assert r.timed_out and not r.ok


def test_output_is_capped():
    r = run_blocking("while True:\n    print('x' * 1000)", timeout=10, max_output=20_000)
    assert r.truncated and len(r.stdout) <= 30_000


def test_traceback_only_shows_learner_lines():
    r = run_blocking("def f():\n    return 1 / 0\nf()")
    assert "harness" not in r.stderr and 'File "main.py", line 2' in r.stderr
    assert r.stderr.strip().endswith("ZeroDivisionError: division by zero")


def test_unicode_output():
    r = run_blocking('print("héllo 🐍")')
    assert "héllo 🐍" in r.stdout


def test_grade_expected_output_and_tests():
    spec = CheckSpec.from_dict({"expected_output": "5", "tests": [{"code": "assert add(1, 1) == 2",
                                                                   "label": "add"}]})
    good = grade("def add(a, b):\n    return a + b\nprint(add(2, 3))", spec)
    assert good.passed
    bad = grade("def add(a, b):\n    return a * b\nprint(add(2, 3))", spec)
    assert not bad.passed
    assert [i.passed for i in bad.items] == [True, False, False]


def test_grade_reports_errors_and_timeouts():
    spec = CheckSpec.from_dict({"expected_output": "x"})
    r = grade("print(undefined_name)", spec)
    assert not r.passed and "NameError" in r.error
    r = grade("while True:\n    pass", spec, timeout=1)
    assert r.timed_out and not r.passed


def test_grade_must_use_ignores_comments():
    spec = CheckSpec.from_dict({"must_use": [{"text": "for ", "why": "uses for"}]})
    assert not grade("# for loop here\nprint(1)", spec).passed
    assert grade("for i in range(1):\n    print(i)", spec).passed


def test_grade_inputs_are_echoed_like_a_terminal():
    spec = CheckSpec.from_dict({"inputs": ["Ana"], "expected_output": "Name? Ana\nHi Ana"})
    assert grade('n = input("Name? ")\nprint("Hi", n)', spec).passed


def test_project_files_can_be_imported():
    files = {"helpers.py": "def double(n):\n    return n * 2\n"}
    r = run_blocking("from helpers import double\nprint(double(4))", files=files)
    assert r.ok and normalize_output(r.stdout) == "8"


def test_error_in_another_file_names_that_file():
    files = {"helpers.py": "def boom():\n    return 1 / 0\n"}
    r = run_blocking("import helpers\nhelpers.boom()", files=files)
    assert 'File "main.py", line 2' in r.stderr and 'File "helpers.py", line 2' in r.stderr
    assert "harness" not in r.stderr and "pyquest_" not in r.stderr
    assert explain(r.stderr).line == 2
    r = run_blocking("import helpers", files={"helpers.py": "x = (\n"})
    assert 'File "helpers.py", line 1' in r.stderr and "pyquest_" not in r.stderr


def test_learner_can_edit_a_file_that_is_not_main():
    spec = CheckSpec.from_dict({"files": {"main.py": "import shop\nprint(shop.price())"},
                                "edit": "shop.py", "expected_output": "5"})
    assert grade("def price():\n    return 5", spec).passed
    assert not grade("def price():\n    return 4", spec).passed
    r = grade("def price():\n    return nope", spec)
    assert 'File "shop.py", line 2' in r.error and explain(r.error, "shop.py").line == 2


def test_scripts_see_clean_argv_and_stdlib_is_not_shadowed():
    r = run_blocking("import sys, argparse\nargparse.ArgumentParser().parse_args()\nprint(sys.argv)")
    assert r.ok and normalize_output(r.stdout) == "['main.py']"
    r = run_blocking("import random\nprint(hasattr(random, 'randint'))", files={"random.py": "x = 1"})
    assert normalize_output(r.stdout) == "True"


WINDOW = """
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QVBoxLayout, QWidget
app = QApplication([])
win = QWidget()
lay = QVBoxLayout(win)
lbl = QLabel("0")
btn = QPushButton("Go")
btn.clicked.connect(lambda: CLICK)
lay.addWidget(lbl)
lay.addWidget(btn)
win.show()
app.exec()
"""


def test_window_programs_can_be_checked():
    spec = CheckSpec.from_dict({"tests": [{"code": "btn.click()\nassert lbl.text() == '1'", "label": "c"}]})
    assert grade(WINDOW.replace("CLICK", "lbl.setText('1')"), spec).passed
    bad = grade(WINDOW.replace("CLICK", "oops()"), spec)
    assert not bad.passed
    assert "NameError" in next(i for i in bad.items if i.label == "c").message


def test_window_programs_are_recognised():
    from pyquest.runner import opens_window
    assert opens_window(WINDOW) and opens_window("import app", {"app.py": "import tkinter as tk"})
    assert not opens_window("print('PySide6')")


def test_missing_qapplication_is_explained():
    r = run_blocking("from PySide6.QtWidgets import QLabel\nQLabel('x')")
    assert explain(r.stderr) and "app" in explain(r.stderr).title.lower(), r.stderr
    assert r.returncode == 1, "it should stop tidily, not crash"


def test_must_use_keeps_css_colors():
    spec = CheckSpec.from_dict({"edit": "style.css", "files": {"main.py": "print(1)"},
                                "must_use": [{"text": "#7aa2f7"}]})
    assert grade("p { color: #7aa2f7; }", spec).passed


def test_highlighting_by_language():
    from pyquest.widgets.highlighter import classify, language_of
    kinds = {k for _, _, k in classify("color: #7aa2f7;", "css")}
    assert "comment" not in kinds and "number" in kinds
    assert language_of("a/app.js") == "js" and language_of("notes.txt") == "text"
    assert {k for _, _, k in classify('<p class="x">Hi</p>', "html")} >= {"keyword", "string"}
    assert not list(classify("if x: # hi", "text"))


def test_explanations():
    cases = {
        "NameError: name 'pritn' is not defined": "pritn",
        'TypeError: can only concatenate str (not "int") to str': "int",
        "ValueError: invalid literal for int() with base 10: 'abc'": "abc",
        "IndentationError: expected an indented block after 'if' statement on line 1": "indented",
        "SyntaxError: '(' was never closed": "bracket",
    }
    for err, word in cases.items():
        e = explain(f'  File "main.py", line 3\n{err}')
        assert e is not None and e.line == 3
        assert word.lower() in (e.title + e.explanation).lower(), (err, e)


def test_progress_store(tmp_path):
    p = Progress(tmp_path / "p.db")
    assert p.level_info().level == 1
    assert p.complete_lesson("a") is True
    assert p.complete_lesson("a") is False
    p.add_xp(xp_for_level(3), "test")
    assert p.level_info().level == 3
    assert p.streak() == 1
    assert p.record_score("g", 10) and not p.record_score("g", 5) and p.best_score("g") == 10
    assert p.award_badge("b") and not p.award_badge("b")
    p.save_draft("k", "code")
    assert p.draft("k") == "code"
    p.reset()
    assert p.xp() == 0 and not p.done_lessons() and not p.badges()
