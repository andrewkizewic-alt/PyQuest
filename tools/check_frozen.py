"""Check a finished PyQuest app: run every lesson and game solution through it.

    python tools/check_frozen.py dist/PyQuest/PyQuest.exe
    python tools/check_frozen.py dist/PyQuest.app/Contents/MacOS/PyQuest

Add --quick to only check that it opens and runs programs.
"""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # lessons contain emoji
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pyquest import runner  # noqa: E402
from pyquest.content import load_library  # noqa: E402
from pyquest.grader import grade  # noqa: E402

TIMEOUT = 30
problems: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if not ok:
        problems.append(f"{name}: {detail}"[:400])
        print("PROBLEM", problems[-1], flush=True)


def check_programs() -> None:
    run = runner.run_blocking
    r = run('n = input("Name? ")\nprint("Hi", n, "🐍é")', stdin="Ana\n", timeout=TIMEOUT)
    check("input and emoji", "Hi Ana 🐍é" in r.stdout, r.stdout + r.stderr)
    r = run("import helpers\nhelpers.f()", files={"helpers.py": "def f():\n    return 1 / 0\n"},
            timeout=TIMEOUT)
    check("errors", 'File "helpers.py", line 2' in r.stderr and "harness" not in r.stderr, r.stderr)
    check("time limit", run("while True: pass", timeout=3).timed_out)
    from build_exe import LEARNER_MODULES
    r = run("\n".join(f"import {m}" for m in LEARNER_MODULES), timeout=TIMEOUT)
    check("built-in modules", r.ok, r.stderr)


def check_solutions() -> int:
    lib = load_library()
    work = [(x.id, x.exercise.solution, x.exercise.check) for x in lib.all_lessons()]
    work += [(b.title, b.fix, b.check) for b in lib.bugs]
    work += [(p.title, p.solution, p.check) for p in lib.parsons]
    work += [(s.title, s.solution, s.check) for s in lib.speed]
    for name, code, spec in work:
        result = grade(code, spec, TIMEOUT)
        check(name, result.passed, str([(i.label, i.message) for i in result.items if not i.passed]))
    for lesson in lib.all_lessons():
        if lesson.example and lesson.unit_id == "buttons_screens":
            r = runner.run_blocking(lesson.example, files=lesson.example_files,
                                    edit=lesson.example_edit, timeout=TIMEOUT)
            check(f"{lesson.id} example", r.ok, r.stderr)
    return len(work)


def check_starts(app: str) -> None:
    """The app itself must open and keep running."""
    env = dict(os.environ, PYQUEST_DATA=tempfile.mkdtemp())
    proc = subprocess.Popen([app], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        out, _ = proc.communicate(timeout=15)
        check("app starts", False, f"it stopped with code {proc.returncode}: {out.decode(errors='replace')}")
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
        check("app starts", b"Traceback" not in out, out.decode(errors="replace"))
    check("app loaded", (Path(env["PYQUEST_DATA"]) / "progress.db").exists(), "no save file was made")


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--quick"]
    if len(args) != 1:
        print(__doc__)
        return 2
    app = str(Path(args[0]).resolve())
    runner.harness_command = lambda mode="run": [app, runner.HARNESS_FLAG, mode]
    started = time.time()
    check_starts(app)
    check_programs()
    count = 0 if "--quick" in sys.argv else check_solutions()
    print(f"Checked {count} solutions in {time.time() - started:.0f} seconds. "
          f"Problems: {len(problems) or 'none'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
