"""Open PyQuest, save a picture of the main screens, and open a real practice window.

    python tools/screenshots.py shots
"""

import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PYQUEST_DATA"] = tempfile.mkdtemp()

from pyquest.app import build_app  # noqa: E402

out = Path(sys.argv[1] if len(sys.argv) > 1 else "shots")
out.mkdir(parents=True, exist_ok=True)
app, win = build_app(["pyquest"])
smallest = win.minimumSize()
win.setMinimumSize(1400, 880)    # GitHub's screens are small, and would shrink the window
win.resize(1400, 880)
win.show()
print("Size asked for 1400x880, got", win.width(), "x", win.height(), "| sidebar 220, got",
      win.findChild(type(win.centralWidget()), "Sidebar").width(), "| zoom", win.devicePixelRatioF())

from pyquest.appctx import ctx  # noqa: E402

ctx().progress.set_setting("unlock_all", "1")
learn = win.screens["learn"]


def wait(seconds: float) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.02)


def snap(name: str) -> None:
    wait(0.8)
    win.grab().save(str(out / f"{name}.png"))


for key, _ in win.NAV:
    win.go(key)
    snap(key)
win.go("learn")
for lesson_id, step in (("u1_hello", 0), ("u16_tour", 0), ("u18_job_bug", 3), ("u19_js", 1)):
    learn.open_lesson(lesson_id)
    learn.lesson_page.go_step(step)
    snap(f"{lesson_id}_{step}")

for game in ("predict", "bugs", "parsons", "speed"):
    win.go("games")
    win.screens["games"].play(game)
    snap(f"game_{game}")
    win.screens["games"].games[game]._quit()
win.setMinimumSize(smallest)
win.resize(smallest)     # the smallest the window goes
win.go("learn")
learn.open_lesson("u18_job_bug")
learn.lesson_page.go_step(3)
snap("smallest")
win.resize(1400, 880)

# a real window, through the Run button
learn.open_lesson("u19_buttons")
learn.lesson_page.go_step(1)
panel = learn.lesson_page.try_it.output
panel_done = []
panel.finished.connect(panel_done.append)
learn.lesson_page.try_it.run()
wait(8)
still_open = panel.is_running()
snap("window_running")
try:  # a picture of the whole screen shows whether the practice window is in front
    app.primaryScreen().grabWindow(0).save(str(out / "whole_screen.png"))
except Exception as e:  # noqa: BLE001 - this picture is a bonus
    print("No full-screen picture:", e)
panel.stop()
wait(1.5)
print("Practice window stayed open:", still_open, "| Stop worked:", not panel.is_running())
if not still_open:
    print(panel_done[-1].stderr if panel_done else "")
sys.stdout.flush()
os._exit(0 if still_open and not panel.is_running() else 1)
