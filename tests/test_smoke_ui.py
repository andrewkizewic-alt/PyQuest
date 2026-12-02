"""Build the whole UI offscreen and click through the main paths."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402


@pytest.fixture(scope="module")
def window(tmp_path_factory):
    os.environ["PYQUEST_DATA"] = str(tmp_path_factory.mktemp("data"))
    from pyquest.app import build_app
    app, win = build_app(["pyquest"])
    win.show()
    app.processEvents()
    yield app, win
    win.close()


def test_every_screen_opens(window):
    app, win = window
    for key, _ in win.NAV:
        win.go(key)
        app.processEvents()
        assert win.stack.currentWidget() is win.screens[key]


def test_every_lesson_loads(window):
    app, win = window
    from pyquest.appctx import ctx
    ctx().progress.set_setting("unlock_all", "1")
    learn = win.screens["learn"]
    for lesson in ctx().library.all_lessons():
        learn.open_lesson(lesson.id)
        app.processEvents()
        assert learn.lesson_page.lesson is lesson
        for step in range(4):
            if not learn.lesson_page.tabs[step].isHidden():
                learn.lesson_page.go_step(step)
                app.processEvents()


def test_quiz_answers_are_shuffled(window):
    app, win = window
    from pyquest.appctx import ctx
    page = win.screens["learn"].lesson_page
    lesson = ctx().library.all_lessons()[0]
    win.screens["learn"].open_lesson(lesson.id)
    right = lesson.quiz.choices[lesson.quiz.answer]
    spots = set()
    for _ in range(40):
        page.quiz.load(lesson)
        q = page.quiz.quiz
        assert q.buttons[q.answer].text() == right
        spots.add(q.answer)
    assert len(spots) > 1, "the right answer should not always be in the same place"


def test_vscode_unit_unlocks_early(window):
    """Unit 16 opens after Unit 4, and doesn't drag locked units' games along with it."""
    app, win = window
    from pyquest.appctx import ctx
    c = ctx()
    c.progress.set_setting("unlock_all", "0")
    try:
        assert not c.unit_unlocked(16)
        for u in c.library.units[:4]:
            for lesson in u.lessons:
                c.progress.complete_lesson(lesson.id)
        assert c.unlocked_units() == {1, 2, 3, 4, 5, 16}
        games = win.screens["games"]
        games._refresh_topics()
        assert {i.unit for i in games._pool("predict")} <= {1, 2, 3, 4, 5, 16}
    finally:
        c.progress.reset()
        c.progress.set_setting("unlock_all", "1")


def test_project_lesson_shows_its_files_and_runs(window):
    """A multi-file lesson shows every file, keeps helpers read-only, and really runs."""
    import time
    app, win = window
    from pyquest.appctx import ctx
    lesson = next(l for l in ctx().library.all_lessons() if l.exercise.files)
    win.screens["learn"].open_lesson(lesson.id)
    ch = win.screens["learn"].lesson_page.challenge
    assert set(ch.files.tabs) == {lesson.exercise.edit, *lesson.exercise.files}
    other = next(iter(lesson.exercise.files))
    ch.files.show_file(other)
    assert ch.files.viewer.isReadOnly() and ch.files.viewer.code().strip()
    ch.files.show_file(lesson.exercise.edit)
    done = []
    ch.output.finished.connect(done.append)
    ch.editor.set_code(lesson.exercise.solution)
    ch.run()
    end = time.monotonic() + 10
    while not done and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.02)
    assert done and done[0].ok, done and done[0].stderr
    from pyquest.paths import sandbox_dir
    folder = sandbox_dir() / "_lesson_project"
    (folder / "leftover.py").write_text("x = 1")
    done.clear()
    ch.run()
    end = time.monotonic() + 10
    while not done and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.02)
    assert done and done[0].ok and not (folder / "leftover.py").exists()


def test_web_page_lessons_open_in_the_browser(window, monkeypatch):
    app, win = window
    from pyquest.widgets import project_files
    opened = []
    monkeypatch.setattr(project_files.QDesktopServices, "openUrl", lambda u: opened.append(u.toLocalFile()))
    learn = win.screens["learn"]
    learn.open_lesson("u19_js")
    ch = learn.lesson_page.challenge
    assert not ch.browser_btn.isHidden()
    ch.editor.set_code("let x = 1;")
    ch.browser_btn.click()
    folder = os.path.dirname(opened[0])
    assert sorted(os.listdir(folder)) == ["app.js", "index.html", "main.py"]
    assert "let x = 1;" in open(os.path.join(folder, "app.js"), encoding="utf-8").read()
    assert "index.html" in ch.output.console.toPlainText()
    learn.open_lesson("u19_buttons")
    assert ch.browser_btn.isHidden()


def test_every_game_starts(window):
    app, win = window
    games = win.screens["games"]
    from pyquest.screens.games_hub import GAMES
    for key, *_ in GAMES:
        if games.cards[key][2].isEnabled():
            games.play(key)
            app.processEvents()
            games.games[key]._quit()
            app.processEvents()


def test_games_play_through(window):
    """Solve every round of each game and reach the summary screen."""
    app, win = window
    from pyquest.appctx import ctx
    from pyquest.grader import grade
    c = ctx()
    games = win.screens["games"].games

    predict = games["predict"]
    predict.start(c.library.predict)
    for _ in range(len(predict.items)):
        predict.quiz.pick(predict.quiz.answer)
        predict._next()
    assert predict.pages.currentIndex() == 1 and predict.score > 0

    bugs = games["bugs"]
    bugs.start(c.library.bugs)
    for _ in range(len(bugs.items)):
        bugs.editor.set_code(bugs.item.fix)
        bugs._checked(grade(bugs.item.fix, bugs.item.check))
        assert bugs.solved
        bugs._next()
    assert bugs.pages.currentIndex() == 1 and bugs.fixed == len(bugs.items)

    parsons = games["parsons"]
    parsons.start(c.library.parsons)
    for _ in range(len(parsons.items)):
        parsons.lines.clear()
        for text, indent in parsons.item.lines():
            parsons.lines.add_line(text, indent)
        parsons._checked(grade(parsons.lines.code(), parsons.item.check))
        assert parsons.solved
        parsons._next()
    assert parsons.pages.currentIndex() == 1 and parsons.solved_count == len(parsons.items)

    speed = games["speed"]
    speed.start(c.library.speed)
    for _ in range(len(speed.items)):
        speed._graded(grade(speed.item.solution, speed.item.check))
    assert speed.pages.currentIndex() == 1 and speed.solved == len(speed.items)
    app.processEvents()

    assert c.progress.best_score("bugs") > 0
    assert "first_bug" in c.progress.badges()
    assert "speed_perfect" in c.progress.badges()


def test_lesson_completion_awards_xp(window):
    app, win = window
    from pyquest.appctx import ctx
    c = ctx()
    lesson = c.library.all_lessons()[0]
    before = c.progress.xp()
    page = win.screens["learn"]
    page.open_lesson(lesson.id)
    page.lesson_page.challenge.editor.set_code(lesson.exercise.solution)
    page.lesson_page.challenge.used_solution = False
    from pyquest.grader import grade
    page.lesson_page.challenge._checked(grade(lesson.exercise.solution, lesson.exercise.check))
    app.processEvents()
    assert c.progress.is_done(lesson.id)
    assert c.progress.xp() > before
    assert "first_lesson" in c.progress.badges()
