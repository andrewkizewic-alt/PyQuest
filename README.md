# 🐍 PyQuest

A desktop app for learning Python from scratch: lessons, a live code editor, and games.

## Install it

Get the newest version from the [Releases page](https://github.com/andrewkizewic-alt/PyQuest/releases):

- **Windows:** `PyQuest-Setup.exe`
- **Mac (M1 or newer):** `PyQuest-Mac-AppleSilicon.pkg`

You don't need to install Python.

## Run it from the code

- Double-click **`run.bat`**, or the **PyQuest** shortcut on your Desktop / Start Menu
- On a Mac, double-click **`run.command`**. It needs Python 3.11 or newer from python.org, and sets itself up the first time. See **MAC.md** for the Mac app
- Or from a terminal in this folder: `python -m pyquest`

First time on a new PC: `pip install -r requirements.txt`, then `python make_shortcut.py` to create the shortcuts.

## The .exe

`dist\PyQuest\PyQuest.exe` runs without Python installed. Keep the whole `dist\PyQuest` folder together (the exe needs its `_internal` folder); to share it, zip that folder.

Rebuild after changing code or lessons:

```
python -m pip install -r requirements-build.txt
python build_exe.py
python make_shortcut.py
```

The exe runs your programs by launching itself in a hidden "harness" mode, so it doesn't need a separate Python. Only standard-library modules listed in `build_exe.py` can be imported by programs you write inside the app.

## What's inside

| Section | What it does |
|---|---|
| 🏠 Home | Where you're up to, level/XP, streak, and a daily warm-up question |
| 📚 Learn | 19 units, 88 lessons. Each lesson: **Learn → Try it → Quiz → Challenge** |
| 🧪 Playground | Free-form editor with examples and saved snippets |
| 🎮 Games | Predict the Output, Bug Hunt, Code Puzzles, Speed Challenge |
| 🏆 Progress | Stats, per-unit progress, high scores, badges |
| 📖 Cheat sheet | Searchable syntax reference and glossary |

Keyboard: **Ctrl+Enter** run · **Tab / Shift+Tab** indent · **Ctrl+/** comment · **Ctrl+1…6** switch sections.

Units 16 to 18 are about reading and fixing code in VS Code. Unit 16 opens early, after Unit 4. Unit 19 is about windows, buttons and web pages.

## How it works

For a tour of the code and where to change things, see **HOW_IT_WORKS.md**.

- Your code runs in a **separate Python process** with a time limit (so an infinite loop can't freeze the app; programs that open a window run until you close it). `input()` works live: a box appears under the output.
- Errors get a **plain-English explanation** and a button that jumps to the line.
- Progress is saved in `%APPDATA%\PyQuest\progress.db` (on a Mac, `~/Library/Application Support/PyQuest`). Files your programs create go in the `sandbox` folder next to it.

## Adding your own lessons

Lessons are plain TOML files in `content/units/`. Game rounds are in `content/games/`. Copy an existing lesson, edit it, and run the tests to make sure the solution passes and the starter fails:

```
python -m pytest -q
```

## Project layout

```
pyquest/          app code
  harness.py      runs learner code in a child process
  runner.py       starts that process (timeouts, output limits)
  grader.py       checks code against an exercise
  errors.py       beginner-friendly error explanations
  progress.py     SQLite save data (XP, streaks, badges…)
  screens/        Home, Learn, Playground, Games, Progress, Cheat sheet
  games/          the four games
  widgets/        code editor, output console, lesson renderer…
content/          lessons, game rounds, cheat sheet (TOML)
tools/            checks for the finished app, screenshots
tests/            content validation + UI smoke tests
```
