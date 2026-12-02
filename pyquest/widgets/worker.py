"""Run slow work (like grading) off the UI thread."""

from __future__ import annotations

import threading

from PySide6.QtCore import QObject, Signal


class _Relay(QObject):
    done = Signal(object)


_active: set[_Relay] = set()


def run_in_background(fn, on_done) -> None:
    """Call ``fn()`` in a thread, then ``on_done(result)`` back on the UI thread."""
    relay = _Relay()
    _active.add(relay)

    def finish(result):
        _active.discard(relay)
        on_done(result)

    relay.done.connect(finish)

    def work():
        try:
            result = fn()
        except Exception as e:  # noqa: BLE001 - surface any failure to the UI
            result = e
        relay.done.emit(result)

    threading.Thread(target=work, daemon=True).start()
