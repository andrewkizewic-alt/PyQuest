"""Run learner code live with QProcess so output streams and input() works."""

from __future__ import annotations

import codecs
import shutil
import sys
from dataclasses import dataclass

from PySide6.QtCore import QObject, QProcess, QTimer, Signal

from ..paths import sandbox_dir
from ..runner import INPUT_MARK, MAX_OUTPUT, harness_command, opens_window, write_program


@dataclass
class RunOutcome:
    stdout: str
    stderr: str
    exit_code: int | None
    timed_out: bool = False
    too_much_output: bool = False
    stopped: bool = False

    @property
    def ok(self) -> bool:
        return self.exit_code == 0 and not (self.timed_out or self.too_much_output or self.stopped)


class CodeRun(QObject):
    output = Signal(str, bool)          # text, is_error
    waiting_for_input = Signal()
    finished = Signal(object)           # RunOutcome

    TICK_MS = 100

    def __init__(self, parent=None):
        super().__init__(parent)
        self.proc: QProcess | None = None
        self.timer = QTimer(self)
        self.timer.setInterval(self.TICK_MS)
        self.timer.timeout.connect(self._tick)
        self._reset()

    def _reset(self):
        self._out_dec = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self._err_dec = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self._pending = ""
        self._stdout: list[str] = []
        self._stderr: list[str] = []
        self._size = 0
        self._elapsed = 0.0
        self._waiting = False
        self._timed_out = False
        self._too_much = False
        self._stopped = False
        self.has_window = False

    def is_running(self) -> bool:
        return self.proc is not None and self.proc.state() != QProcess.ProcessState.NotRunning

    def start(self, code: str, timeout: float = 5.0, files: dict[str, str] | None = None,
              edit: str = "main.py") -> None:
        if self.is_running():
            self.stop()
        self._reset()
        self.timeout = timeout
        folder = sandbox_dir()
        if files:   # multi-file lessons get their own folder so they can't overwrite your files
            folder = folder / "_lesson_project"
            shutil.rmtree(folder, ignore_errors=True)   # no files left from another lesson
            folder.mkdir(exist_ok=True)
        write_program(folder, code, files, edit)
        self.has_window = opens_window(code, files)
        cmd = harness_command("run")
        self.proc = QProcess(self)
        self.proc.setWorkingDirectory(str(folder))
        self.proc.readyReadStandardOutput.connect(self._read_out)
        self.proc.readyReadStandardError.connect(self._read_err)
        self.proc.finished.connect(self._on_finished)
        self.proc.errorOccurred.connect(self._on_error)
        if self.has_window:
            self.proc.started.connect(self._allow_to_front)
        self.proc.start(cmd[0], cmd[1:])
        self.timer.start()

    def _allow_to_front(self):
        """Windows only lets the front app choose who comes next, so pass our turn on."""
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.user32.AllowSetForegroundWindow(self.proc.processId())
            except (AttributeError, OSError):
                pass

    def send_input(self, text: str) -> None:
        if not self.is_running():
            return
        self._waiting = False
        self.proc.write((text + "\n").encode("utf-8"))

    def stop(self) -> None:
        if self.is_running():
            self._stopped = True
            self.proc.kill()

    # --- internals -----------------------------------------------------------------
    def _tick(self):
        if self._waiting:
            return  # waiting for the learner to type doesn't count against the time limit
        if self.has_window:
            return  # a window stays open until you close it (or click Stop)
        self._elapsed += self.TICK_MS / 1000
        if self._elapsed > self.timeout and self.is_running():
            self._timed_out = True
            self.proc.kill()

    def _count(self, text: str) -> bool:
        self._size += len(text)
        if self._size > MAX_OUTPUT and not self._too_much:
            self._too_much = True
            self.proc.kill()
            return False
        return not self._too_much

    def _read_out(self):
        text = self._out_dec.decode(bytes(self.proc.readAllStandardOutput().data()))
        text = self._pending + text.replace("\r\n", "\n")
        self._pending = ""
        while INPUT_MARK in text:
            before, text = text.split(INPUT_MARK, 1)
            self._emit_out(before)
            self._waiting = True
            self.waiting_for_input.emit()
        # hold back a possibly-partial marker at the end
        cut = text.rfind("\x1e")
        if cut != -1 and len(text) - cut < len(INPUT_MARK):
            self._pending = text[cut:]
            text = text[:cut]
        self._emit_out(text)

    def _emit_out(self, text: str):
        if text and self._count(text):
            self._stdout.append(text)
            self.output.emit(text, False)

    def _read_err(self):
        text = self._err_dec.decode(bytes(self.proc.readAllStandardError().data()))
        text = text.replace("\r\n", "\n")
        if text and self._count(text):
            self._stderr.append(text)
            self.output.emit(text, True)

    def _on_error(self, err):
        if err == QProcess.ProcessError.FailedToStart:
            msg = "Couldn't start Python. Is Python installed correctly?\n"
            self._stderr.append(msg)
            self.output.emit(msg, True)
            self.timer.stop()
            self.finished.emit(RunOutcome("", msg, None))

    def _on_finished(self, exit_code, _status):
        self.timer.stop()
        self._read_out()
        self._read_err()
        if self._pending:
            self._emit_out(self._pending)
            self._pending = ""
        outcome = RunOutcome("".join(self._stdout), "".join(self._stderr),
                             None if (self._timed_out or self._stopped or self._too_much) else exit_code,
                             timed_out=self._timed_out, too_much_output=self._too_much,
                             stopped=self._stopped)
        self.finished.emit(outcome)
