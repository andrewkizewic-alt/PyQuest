# How PyQuest works

A short tour of the code, so you can change things yourself.

Open the whole folder in VS Code (**File → Open Folder…**). Make a copy of the folder first, so you can always go back.

## See your changes

1. Edit a file and save it.
2. Double-click `run.bat` (on a Mac, `run.command`). This runs your new code.
3. Happy with it? Rebuild the `.exe` by typing `python build_exe.py` in the terminal.

The PyQuest **shortcut opens the `.exe`**, which is a finished copy. Your edits won't show up there until step 3.

## Which file does what

| File or folder | What it does |
|---|---|
| `launcher.py` | Where the `.exe` starts |
| `pyquest/app.py` | Makes the window and the menu on the left |
| `pyquest/screens/` | One file for each screen |
| `pyquest/games/` | One file for each game |
| `pyquest/widgets/` | Reusable parts: the code editor, output box, quiz |
| `pyquest/theme.py` | Colors and fonts |
| `pyquest/progress.py` | Saves XP, finished lessons and streaks |
| `pyquest/badges.py` | The badges and how to earn them |
| `pyquest/errors.py` | The friendly error explanations |
| `content/` | Lessons, game rounds and the cheat sheet, as text |
| `pyquest/platform_text.py` | Swaps Windows keys for Mac keys in the lessons |
| `tests/` | Checks that everything still works |

## I want to change…

| This | Look here |
|---|---|
| A color | `pyquest/theme.py`, for example `ACCENT = "#7aa2f7"` |
| The Predict timer | `pyquest/games/predict_output.py`, `SECONDS = 20` |
| How many rounds in a game | `ROUNDS` near the top of that game's file |
| The cost of a Bug Hunt hint | `pyquest/games/bug_hunt.py`, `HINT_COST = 50` |
| XP for a quiz | `pyquest/screens/learn.py`, `QUIZ_XP = 5` |
| XP needed for each level | `pyquest/progress.py`, `xp_for_level` |
| Level names | `pyquest/progress.py`, `LEVEL_TITLES` |
| A lesson's words or challenge | `content/units/` |
| An error explanation | `pyquest/errors.py` |
| Any words on a button | Ctrl+Shift+F for those words |

## What happens when you click ✔ Check my answer

1. `screens/learn.py`: the `check` function takes the code you typed.
2. `grader.py`: the `grade` function decides whether it passes.
3. `runner.py`: starts a **second, separate Python** to run it. If your code gets stuck, only that one is stopped.
4. `harness.py`: runs *inside* the second Python. It runs your code, then the checks.
5. `screens/learn.py`: the `_checked` function shows the result.
6. `progress.py`: saves that you finished, and adds XP.

### Watch it happen

You need Microsoft's **Python** extension. VS Code offers to install it when you open this folder.

1. Open `pyquest/screens/learn.py` and find `def check` in `ChallengeStep`.
2. Put a breakpoint (F9) on its first line. Put another in `_checked`.
3. Click the **Run and Debug** icon on the left, choose **PyQuest** at the top, and press F5.
4. In the app, click ✔ Check my answer. VS Code pauses at your breakpoint.

Breakpoints in `harness.py` won't pause, because it runs in the separate Python.

## Change a lesson

Lessons are in `content/units/`. Each one looks like this:

```toml
[[lessons]]
id = "u1_hello"                # never change this: your progress is saved under it
title = "Hello, World!"
body = '''
The lesson text goes here.
'''
```

After changing a lesson, run `python -m pytest -q`. It checks that every solution still works.

**Adding** a lesson to a unit you've finished makes that unit unfinished again, which locks the next one. Put new lessons in the last unit, or in a new unit file.
