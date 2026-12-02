"""Run learner code safely in a child Python process.

The UI uses ``harness_command`` with QProcess for interactive runs. Grading,
games and tests use the blocking ``run_blocking`` function.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path

from .paths import HARNESS

INPUT_MARK = "\x1e<input>\x1e"
RESULT_MARK = "\x1e<result>\x1e"
DEFAULT_TIMEOUT = 5.0
MAX_OUTPUT = 100_000

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


@dataclass
class RunResult:
    stdout: str
    stderr: str
    returncode: int | None
    timed_out: bool = False
    truncated: bool = False

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out


def python_executable() -> str:
    """The interpreter used for learner code (console python, not pythonw)."""
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe":
        candidate = exe.with_name("python.exe")
        if candidate.exists():
            return str(candidate)
    return str(exe)


HARNESS_FLAG = "--pyquest-harness"
_WINDOW_CODE = re.compile(r"^\s*(?:from|import)\s+(?:PySide6|PyQt\d|tkinter|turtle)\b", re.M)


def opens_window(code: str, files: dict[str, str] | None = None) -> bool:
    """True if this program uses a windows library, so it runs until you close it."""
    return any(_WINDOW_CODE.search(text) for text in [code, *(files or {}).values()])


def harness_command(mode: str = "run") -> list[str]:
    if getattr(sys, "frozen", False):
        # Packaged .exe: the app runs learner code by re-launching itself in harness mode.
        return [sys.executable, HARNESS_FLAG, mode]
    # -I isolated mode, -u unbuffered so output streams live, -X utf8 for emoji etc.
    return [python_executable(), "-I", "-u", "-X", "utf8", str(HARNESS), mode]


def write_program(folder: Path, code: str, files: dict[str, str] | None = None,
                  edit: str = "main.py") -> None:
    """Write the learner's file, plus any extra project files that go with it.

    ``edit`` is the file the learner is changing. ``main.py`` is always the one that runs.
    """
    for name, text in {**(files or {}), edit: code}.items():
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")


def run_blocking(code: str, *, stdin: str = "", timeout: float = DEFAULT_TIMEOUT,
                 mode: str = "run", spec: dict | None = None,
                 cwd: Path | None = None, max_output: int = MAX_OUTPUT,
                 files: dict[str, str] | None = None, edit: str = "main.py") -> RunResult:
    """Run ``code`` to completion (or until timeout) and collect its output."""
    own_dir = cwd is None
    folder = Path(tempfile.mkdtemp(prefix="pyquest_")) if own_dir else Path(cwd)
    try:
        write_program(folder, code, files, edit)
        if spec is not None:
            (folder / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
        proc = subprocess.Popen(
            harness_command(mode), cwd=folder,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=CREATE_NO_WINDOW,
        )
        out_chunks: list[bytes] = []
        err_chunks: list[bytes] = []
        state = {"total": 0, "truncated": False}
        lock = threading.Lock()
        # grade mode output is capped inside the harness; the JSON report can be big-ish
        cap = max_output * 3 if mode == "grade" else max_output

        def pump(stream, chunks):
            while True:
                data = stream.read1(4096) if hasattr(stream, "read1") else stream.read(4096)
                if not data:
                    break
                with lock:
                    if state["total"] < cap:
                        chunks.append(data)
                    state["total"] += len(data)
                    if state["total"] >= cap and not state["truncated"]:
                        state["truncated"] = True
                        try:
                            proc.kill()
                        except OSError:
                            pass

        threads = [threading.Thread(target=pump, args=(proc.stdout, out_chunks), daemon=True),
                   threading.Thread(target=pump, args=(proc.stderr, err_chunks), daemon=True)]
        for t in threads:
            t.start()
        try:
            if stdin:
                proc.stdin.write(stdin.encode("utf-8"))
            proc.stdin.close()
        except OSError:
            pass
        timed_out = False
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            proc.kill()
            proc.wait()
        for t in threads:
            t.join(timeout=2)
        stdout = b"".join(out_chunks).decode("utf-8", errors="replace")
        stderr = b"".join(err_chunks).decode("utf-8", errors="replace")
        if mode == "run":
            stdout = stdout.replace(INPUT_MARK, "")
        return RunResult(stdout, stderr, None if timed_out else proc.returncode,
                         timed_out=timed_out, truncated=state["truncated"])
    finally:
        if own_dir:
            shutil.rmtree(folder, ignore_errors=True)


def run_grade(code: str, spec: dict, timeout: float = DEFAULT_TIMEOUT,
              files: dict[str, str] | None = None,
              edit: str = "main.py") -> tuple[RunResult, dict | None]:
    """Run code in grade mode. Returns the raw result and the parsed report (or None)."""
    result = run_blocking(code, mode="grade", spec=spec, timeout=timeout,
                          files=files, edit=edit)
    report = None
    if RESULT_MARK in result.stdout:
        payload = result.stdout.rsplit(RESULT_MARK, 1)[1]
        try:
            report = json.loads(payload)
        except json.JSONDecodeError:
            report = None
    return result, report
