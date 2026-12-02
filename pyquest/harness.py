"""Runs learner code inside a separate Python process.

This file is executed as a script by ``runner.py`` and must only use the
standard library (it never imports ``pyquest``). It has two modes:

``run``    Execute ``main.py`` normally. ``input()`` is replaced so the app
           can tell when the program is waiting for the user to type.
``grade``  Execute ``main.py`` with output captured, then run the checks in
           ``spec.json`` against the program's variables. A JSON report is
           written to the real stdout after RESULT_MARK.
"""

import builtins
import contextlib
import io
import json
import os
import sys
import traceback

FILENAME = "main.py"
INPUT_MARK = "\x1e<input>\x1e"
RESULT_MARK = "\x1e<result>\x1e"
OUTPUT_LIMIT = 100_000


def _project_name(filename):
    """"helpers.py" for a file in the learner's folder, or None for anything else."""
    if filename == FILENAME:
        return FILENAME
    folder = os.path.abspath(os.getcwd())
    full = os.path.abspath(filename)
    if full.startswith(folder + os.sep) and os.path.isfile(full):
        return os.path.relpath(full, folder).replace(os.sep, "/")
    return None


def format_exc(exc):
    """Format a traceback that only shows the learner's own files."""
    frames = []
    for f in traceback.extract_tb(exc.__traceback__):
        name = _project_name(f.filename)
        if name:
            frames.append(traceback.FrameSummary(name, f.lineno, f.name, line=f.line))
    if isinstance(exc, SyntaxError) and exc.filename:
        exc.filename = _project_name(exc.filename) or exc.filename
    parts = []
    if frames:
        parts.append("Traceback (most recent call last):\n")
        parts.extend(traceback.format_list(frames))
    parts.extend(traceback.format_exception_only(type(exc), exc))
    return "".join(parts)


def read_source():
    with open(FILENAME, encoding="utf-8") as f:
        return f.read()


def _bring_mac_windows_forward():
    """A Mac opens a second program's window behind the first one. Ask for the front."""
    try:
        from PySide6 import QtWidgets
    except ImportError:
        return
    app_class = QtWidgets.QApplication
    original = app_class.exec

    def exec_in_front(*args):
        for widget in app_class.topLevelWidgets():
            if widget.isVisible():
                widget.raise_()
                widget.activateWindow()
        return original()

    app_class.exec = exec_in_front


def prepare_windows(hidden):
    """Get ready for programs that open windows. Returns a list that collects errors
    from button clicks, which Qt reports instead of raising.

    With ``hidden`` (checking, or automated tests) nothing appears on screen, and the
    program's event loop ends straight away instead of waiting for someone to close it.
    """
    click_errors = []

    def report(exc_type, exc, tb):
        exc.__traceback__ = tb
        text = format_exc(exc)
        click_errors.append(text)
        sys.stderr.write(text)
        sys.stderr.flush()

    uses_qt = False
    for name in os.listdir("."):   # only this folder: older lesson files sit in subfolders
        if name.endswith(".py"):
            with open(name, encoding="utf-8", errors="replace") as f:
                uses_qt = uses_qt or "PySide6" in f.read()
    if not uses_qt:
        return click_errors
    sys.excepthook = report
    os.environ["QT_FORCE_STDERR_LOGGING"] = "1"   # so Qt's own messages reach the output box
    if hidden:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    elif sys.platform == "darwin" and os.environ.get("QT_QPA_PLATFORM") != "offscreen":
        _bring_mac_windows_forward()
    try:
        from PySide6 import QtCore, QtWidgets
    except ImportError:
        return click_errors

    def on_qt_message(kind, context, message):
        if not (context.category or "").startswith("qt."):
            sys.stderr.write(message + "\n")
            sys.stderr.flush()
        if kind == QtCore.QtMsgType.QtFatalMsg:
            os._exit(1)     # otherwise the computer says the program "quit unexpectedly"

    QtCore.qInstallMessageHandler(on_qt_message)
    if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
        QtCore.QCoreApplication.exec = lambda *a: 0
        QtWidgets.QApplication.exec = lambda *a: 0
        QtWidgets.QDialog.exec = lambda *a: 1
        box = QtWidgets.QMessageBox
        for name in ("information", "warning", "critical", "about"):
            setattr(box, name, staticmethod(lambda *a, **k: box.StandardButton.Ok))
        box.question = staticmethod(lambda *a, **k: box.StandardButton.Yes)
    return click_errors


def new_globals():
    return {"__name__": "__main__", "__builtins__": builtins, "__file__": FILENAME}


def run_mode():
    def pq_input(prompt=""):
        sys.stdout.write(str(prompt))
        sys.stdout.write(INPUT_MARK)
        sys.stdout.flush()
        line = sys.stdin.readline()
        if not line:
            raise EOFError("EOF when reading a line")
        return line.rstrip("\r\n")

    builtins.input = pq_input
    prepare_windows(hidden=False)
    src = read_source()
    try:
        exec(compile(src, FILENAME, "exec"), new_globals())
    except SystemExit as e:
        sys.stdout.flush()
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
        if e.code is not None and not isinstance(e.code, int):
            sys.stderr.write(str(e.code) + "\n")
        sys.exit(code)
    except BaseException as e:  # noqa: BLE001 - we report every learner error
        sys.stdout.flush()
        sys.stderr.write(format_exc(e))
        sys.stderr.flush()
        sys.exit(1)


class CappedIO(io.StringIO):
    def write(self, s):
        if self.tell() + len(s) > OUTPUT_LIMIT:
            raise RuntimeError("Too much output! Your program printed over 100,000 characters "
                               "(maybe an infinite loop?).")
        return super().write(s)


def grade_mode():
    real_stdout = sys.stdout
    with open("spec.json", encoding="utf-8") as f:
        spec = json.load(f)

    out = CappedIO()
    inputs = [str(v) for v in spec.get("inputs", [])]

    def pq_input(prompt=""):
        out.write(str(prompt))
        if not inputs:
            raise EOFError("Your program called input() more times than this check expected")
        value = inputs.pop(0)
        out.write(value + "\n")  # echo like a terminal would
        return value

    builtins.input = pq_input
    click_errors = prepare_windows(hidden=True)
    g = new_globals()
    error = None
    src = read_source()
    with contextlib.redirect_stdout(out):
        try:
            exec(compile(src, FILENAME, "exec"), g)
        except SystemExit:
            pass
        except BaseException as e:  # noqa: BLE001
            error = format_exc(e)

    results = []
    if error is None:
        g["__output__"] = out.getvalue()
        for test in spec.get("tests", []):
            label = test.get("label") or test["code"]
            click_errors.clear()
            try:
                with contextlib.redirect_stdout(CappedIO()):
                    exec(compile(test["code"], "<check>", "exec"), g)
                results.append({"label": label, "passed": True, "message": ""})
            except AssertionError as e:
                message = str(e)
                if click_errors:
                    message = (message.rstrip(".") + ". " if message else "") + \
                        "Your code stopped with: " + click_errors[-1].strip().split("\n")[-1]
                results.append({"label": label, "passed": False, "message": message.strip()})
            except BaseException as e:  # noqa: BLE001
                results.append({"label": label, "passed": False,
                                "message": f"{type(e).__name__}: {e}"})

    report = {"output": out.getvalue(), "error": error, "results": results}
    real_stdout.write(RESULT_MARK + json.dumps(report))
    real_stdout.flush()


def _setup_frozen_stdio():
    """In the packaged .exe there are no -u / -X utf8 flags, so set the same up by hand."""
    for name, fd, mode in (("stdin", 0, "r"), ("stdout", 1, "w"), ("stderr", 2, "w")):
        stream = getattr(sys, name)
        if stream is None:  # windowed builds may start without std streams
            try:
                stream = open(fd, mode, encoding="utf-8", errors="replace", closefd=False)
            except OSError:
                stream = open(os.devnull, mode)
            setattr(sys, name, stream)
            setattr(sys, f"__{name}__", stream)
        else:
            stream.reconfigure(encoding="utf-8", errors="replace")
        if mode == "w":
            stream.reconfigure(line_buffering=True, write_through=True)


def main(mode="run"):
    if getattr(sys, "frozen", False):
        _setup_frozen_stdio()
    sys.setrecursionlimit(2000)
    sys.argv = [FILENAME]               # so argparse sees a normal script, not the harness
    sys.dont_write_bytecode = True      # never reuse a stale copy of a helper file
    # Let "import helpers" find files next to main.py. Added last so a file called
    # random.py left in the sandbox can't break the real random module.
    sys.path.append(os.getcwd())
    if mode == "grade":
        grade_mode()
    else:
        run_mode()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "run")
