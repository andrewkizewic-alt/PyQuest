"""The Learn screen: units, lessons, and the four steps of each lesson."""

from __future__ import annotations

import random

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QButtonGroup, QFrame, QMessageBox, QScrollArea, QSplitter,
                               QStackedWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from ..appctx import ctx
from ..content import Lesson, Unit
from ..errors import explain
from ..grader import CheckResult, grade
from ..platform_text import localize
from ..theme import C, ui_font
from ..widgets.code_editor import CodeEditor
from ..widgets.common import CheckList, button, card, hrow, label
from ..widgets.markdown_view import MarkdownView
from ..widgets.output_panel import OutputPanel
from ..widgets.project_files import ProjectFiles
from ..widgets.quiz import QuizWidget
from ..widgets.worker import run_in_background

QUIZ_XP = 5


def scroll_wrap(widget: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setWidget(widget)
    return area


def show_in_browser(files: ProjectFiles, output: OutputPanel) -> None:
    path = files.open_in_browser()
    output.stop()
    output.clear()
    output.append("Opening your page in your web browser.\n\n"
                  f"Nothing happened? Open your browser, press {localize('Ctrl+O')}, and pick:\n{path}\n")


# --------------------------------------------------------------------------------------
class TryItStep(QWidget):
    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(10)
        self.note = label()
        lay.addWidget(self.note)
        self.run_btn = button("▶  Run", "Primary", self.run, localize("Run (Ctrl+Enter)"))
        reset = button("↺ Reset", on_click=self.reset, tip="Put the original example back")
        self.browser_btn = button("🌐  Open in browser", "Primary", lambda: show_in_browser(self.files, self.output),
                                  "See this page in your web browser")
        lay.addLayout(hrow(self.browser_btn, self.run_btn, reset, None))
        split = QSplitter(Qt.Orientation.Vertical)
        self.editor = CodeEditor(font_size=ctx().font_size)
        self.editor.run_requested.connect(self.run)
        self.output = OutputPanel()
        self.output.goto_line.connect(self.editor.mark_error_line)
        self.output.running_changed.connect(lambda r: self.run_btn.setEnabled(not r))
        self.files = ProjectFiles(self.editor)
        split.addWidget(self.files)
        split.addWidget(self.output)
        split.setSizes([300, 220])
        lay.addWidget(split, 1)
        ctx().font_size_changed.connect(self.editor.set_font_size)
        self.code = ""
        self.example_files: dict[str, str] = {}
        self.example_edit = "main.py"

    def load(self, lesson: Lesson):
        self.code = lesson.example
        self.example_files = lesson.example_files
        self.example_edit = lesson.example_edit
        self.files.load(self.example_files, self.example_edit)
        self.browser_btn.setVisible(self.files.is_web_page())
        self.note.setText("🧪  " + (lesson.example_note or
                                    "Run this example, then change something and run it again. "
                                    "Experimenting is the fastest way to learn!"))
        self.reset()

    def reset(self):
        self.output.stop()
        self.editor.set_code(self.code)
        self.output.clear()

    def run(self):
        if not self.output.is_running():
            self.output.run_code(self.editor.code(), self.example_files, self.example_edit)


# --------------------------------------------------------------------------------------
class QuizStep(QWidget):
    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 8, 0, 0)
        frame, lay = card(margins=20)
        lay.addWidget(label("🔮  Predict first! Think about the answer before you click.", "Muted"))
        self.quiz = QuizWidget(ctx().font_size)
        self.quiz.answered.connect(self._answered)
        lay.addWidget(self.quiz)
        self.retry = button("Try again", on_click=self._retry)
        self.retry.hide()
        lay.addLayout(hrow(self.retry, None))
        outer.addWidget(frame)
        outer.addStretch(1)
        self.lesson: Lesson | None = None

    def load(self, lesson: Lesson):
        self.lesson = lesson
        q = lesson.quiz
        if q:
            choices = list(q.choices)      # the right answer is listed first in the files
            random.shuffle(choices)
            self.quiz.set_question(q.question, choices, choices.index(q.choices[q.answer]),
                                   q.code, q.explain)
        self.retry.hide()

    def _retry(self):
        self.load(self.lesson)

    def _answered(self, correct: bool):
        if correct and self.lesson and ctx().progress.complete_quiz(self.lesson.id):
            ctx().award_xp(QUIZ_XP, f"quiz:{self.lesson.id}", "Quiz")
        self.retry.setVisible(not correct)


# --------------------------------------------------------------------------------------
class ChallengeStep(QWidget):
    completed = Signal()
    next_lesson = Signal()

    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        split = QSplitter(Qt.Orientation.Horizontal)

        # left: instructions, hints, results
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 12, 0)
        ll.setSpacing(10)
        ll.addWidget(label("🎯  Your challenge", "H3"))
        self.prompt = MarkdownView(auto_height=True, base_pt=11)
        ll.addWidget(self.prompt)
        self.hint_box = QVBoxLayout()
        self.hint_box.setSpacing(6)
        ll.addLayout(self.hint_box)
        self.results_title = label("Checks", "H3")
        ll.addWidget(self.results_title)
        self.checks = CheckList()
        ll.addWidget(self.checks)
        self.success, sl = card("OkCard", margins=14)
        self.success_text = label("")
        sl.addWidget(self.success_text)
        self.next_btn = button("Next lesson  →", "Success", lambda: self.next_lesson.emit())
        sl.addLayout(hrow(self.next_btn, None))
        self.success.hide()
        ll.addWidget(self.success)
        ll.addStretch(1)
        left_area = scroll_wrap(left)
        left_area.setMinimumWidth(260)
        split.addWidget(left_area)

        # right: editor + output
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(12, 0, 0, 0)
        rl.setSpacing(8)
        self.run_btn = button("▶  Run", on_click=self.run, tip=localize("Run your code (Ctrl+Enter)"))
        self.check_btn = button("✔  Check my answer", "Primary", self.check)
        self.hint_btn = button("💡 Hint", on_click=self.show_hint)
        self.solution_btn = button("Show solution", on_click=self.show_solution)
        reset_btn = button("↺", on_click=self.reset, tip="Reset to the starter code")
        rl.addLayout(hrow(self.check_btn, self.run_btn, self.hint_btn, None))
        self.browser_btn = button("🌐  Open in browser", on_click=lambda: show_in_browser(self.files, self.output),
                                  tip="See this page in your web browser")
        rl.addLayout(hrow(self.browser_btn, None, self.solution_btn, reset_btn))
        vsplit = QSplitter(Qt.Orientation.Vertical)
        self.editor = CodeEditor(font_size=ctx().font_size)
        self.editor.run_requested.connect(self.run)
        self.output = OutputPanel()
        self.output.goto_line.connect(self.editor.mark_error_line)
        self.files = ProjectFiles(self.editor)
        vsplit.addWidget(self.files)
        vsplit.addWidget(self.output)
        vsplit.setSizes([320, 200])
        rl.addWidget(vsplit, 1)
        split.addWidget(right)
        left.setMinimumWidth(240)
        split.setChildrenCollapsible(False)
        split.setSizes([420, 580])
        lay.addWidget(split, 1)

        ctx().font_size_changed.connect(self.editor.set_font_size)
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(700)
        self._save_timer.timeout.connect(self._save_draft)
        self.editor.textChanged.connect(self._save_timer.start)
        self.lesson: Lesson | None = None
        self.used_solution = False
        self.hints_shown = 0

    def load(self, lesson: Lesson):
        self.lesson = lesson
        ex = lesson.exercise
        self.prompt.set_markdown(ex.prompt)
        self.files.load(ex.files, ex.edit)
        self.browser_btn.setVisible(self.files.is_web_page())
        self.output.stop()
        draft = ctx().progress.draft(f"lesson:{lesson.id}")
        self.editor.blockSignals(True)
        self.editor.set_code(draft if draft is not None else ex.starter)
        self.editor.blockSignals(False)
        self.output.clear()
        self.used_solution = False
        self.hints_shown = 0
        while self.hint_box.count():
            w = self.hint_box.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.hint_btn.setEnabled(bool(ex.hints))
        self.hint_btn.setText(f"💡 Hint ({len(ex.hints)})" if ex.hints else "💡 Hint")
        self.success.hide()
        if ctx().progress.is_done(lesson.id):
            self.checks.show_message("✓ You've already completed this challenge. Feel free to "
                                     "practise it again!", C.GREEN)
        else:
            self.checks.show_message("Write your code, then click ✔ Check my answer.")

    def _save_draft(self):
        if self.lesson:
            ctx().progress.save_draft(f"lesson:{self.lesson.id}", self.editor.code())

    def reset(self):
        if self.lesson:
            self.editor.set_code(self.lesson.exercise.starter)

    def run(self):
        if not self.output.is_running():
            ex = self.lesson.exercise
            self.output.run_code(self.editor.code(), ex.files, ex.edit)

    def show_hint(self):
        hints = self.lesson.exercise.hints
        if self.hints_shown >= len(hints):
            return
        frame, fl = card("InfoCard", margins=10)
        fl.addWidget(label(f"💡 Hint {self.hints_shown + 1}: {hints[self.hints_shown]}"))
        self.hint_box.addWidget(frame)
        self.hints_shown += 1
        left = len(hints) - self.hints_shown
        self.hint_btn.setText(f"💡 Hint ({left})")
        self.hint_btn.setEnabled(left > 0)

    def show_solution(self):
        if not ctx().progress.is_done(self.lesson.id):
            ok = QMessageBox.question(
                self, "Show the solution?",
                "Seeing the solution is fine, but you'll learn more by trying first (try a hint!).\n\n"
                "If you use the solution you'll get half XP for this challenge. Show it anyway?")
            if ok != QMessageBox.StandardButton.Yes:
                return
            self.used_solution = True
        self.editor.set_code(self.lesson.exercise.solution)

    def check(self):
        self.check_btn.setEnabled(False)
        self.check_btn.setText("Checking…")
        self.checks.show_message("Running your code against the checks…")
        code = self.editor.code()
        spec = self.lesson.exercise.check
        timeout = ctx().timeout
        run_in_background(lambda: grade(code, spec, timeout), self._checked)

    def _checked(self, result):
        self.check_btn.setEnabled(True)
        self.check_btn.setText("✔  Check my answer")
        if isinstance(result, Exception):
            self.checks.show_message(f"Something went wrong while checking: {result}", C.RED)
            return
        result: CheckResult
        self.checks.show_result(result)
        if result.output or result.error:
            self.output.clear()
            self.output.append(result.output)
            if result.error:
                self.output.append(result.error, True)
                e = explain(result.error, self.lesson.exercise.edit)
                if e:
                    self.output.show_error(e)
        if result.passed:
            self._passed()
        else:
            ctx().progress.touch_today()

    def _passed(self):
        lesson = self.lesson
        first = ctx().progress.complete_lesson(lesson.id, self.used_solution)
        if first:
            xp = lesson.exercise.xp // (2 if self.used_solution else 1)
            ctx().award_xp(xp, f"lesson:{lesson.id}", "Challenge complete!")
            self.success_text.setText("🎉  <b>Brilliant, you solved it!</b> Lesson complete.")
        else:
            self.success_text.setText("🎉  <b>Solved again!</b> Nice practice.")
        self.success_text.setTextFormat(Qt.TextFormat.RichText)
        has_next = ctx().library.next_lesson(lesson.id) is not None
        self.next_btn.setVisible(has_next)
        self.success.show()
        self.completed.emit()


# --------------------------------------------------------------------------------------
class LessonPage(QWidget):
    next_lesson = Signal()
    prev_lesson = Signal()

    STEPS = ["📖 Learn", "🧪 Try it", "🔮 Quiz", "🎯 Challenge"]

    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 18, 24, 18)
        lay.setSpacing(6)
        self.crumb = label("", "Muted")
        self.title = label("", "H1", wrap=False)
        self.done_lbl = label("✓ Completed", wrap=False)
        self.done_lbl.setStyleSheet(f"color: {C.GREEN}; font-weight: 700;")
        lay.addWidget(self.crumb)
        lay.addLayout(hrow(self.title, None, self.done_lbl))

        self.group = QButtonGroup(self)
        self.tabs = []
        tab_row = hrow()
        for i, name in enumerate(self.STEPS):
            b = button(name, "StepTab")
            b.setCheckable(True)
            self.group.addButton(b, i)
            self.tabs.append(b)
            tab_row.addWidget(b)
        tab_row.addStretch(1)
        self.group.idClicked.connect(self.go_step)
        lay.addLayout(tab_row)

        self.stack = QStackedWidget()
        self.reading = MarkdownView()
        self.try_it = TryItStep()
        self.quiz = QuizStep()
        self.challenge = ChallengeStep()
        self.challenge.next_lesson.connect(self.next_lesson)
        for w in (self.reading, self.try_it, scroll_wrap(self.quiz), self.challenge):
            self.stack.addWidget(w)
        lay.addWidget(self.stack, 1)

        self.back_btn = button("←  Back", on_click=self._back)
        self.next_btn = button("Next  →", "Primary", self._next)
        lay.addLayout(hrow(self.back_btn, None, self.next_btn))
        self.lesson: Lesson | None = None
        ctx().progress_changed.connect(self._refresh_done)

    def load(self, unit: Unit, lesson: Lesson):
        self.lesson = lesson
        idx = unit.lessons.index(lesson) + 1
        self.crumb.setText(f"{unit.icon}  Unit {unit.number}: {unit.title}  ·  Lesson {idx} of "
                           f"{len(unit.lessons)}")
        self.title.setText(lesson.title)
        self.reading.set_markdown(lesson.body)
        self.reading.verticalScrollBar().setValue(0)
        self.try_it.load(lesson)
        self.tabs[1].setVisible(bool(lesson.example))
        self.tabs[2].setVisible(lesson.quiz is not None)
        if lesson.quiz:
            self.quiz.load(lesson)
        self.tabs[3].setVisible(lesson.exercise is not None)
        if lesson.exercise:
            self.challenge.load(lesson)
        self._refresh_done()
        self.go_step(0)

    def _refresh_done(self):
        if self.lesson:
            self.done_lbl.setVisible(ctx().progress.is_done(self.lesson.id))

    def _visible_steps(self) -> list[int]:
        return [i for i, t in enumerate(self.tabs) if not t.isHidden()]

    def go_step(self, i: int):
        self.stack.setCurrentIndex(i)
        self.tabs[i].setChecked(True)
        steps = self._visible_steps()
        pos = steps.index(i) if i in steps else 0
        last = pos == len(steps) - 1
        self.next_btn.setText("Next lesson  →" if last else "Next  →")
        self.back_btn.setEnabled(pos > 0 or ctx().library.all_lessons()[0].id != self.lesson.id)

    def _next(self):
        steps = self._visible_steps()
        pos = steps.index(self.stack.currentIndex())
        if pos + 1 < len(steps):
            self.go_step(steps[pos + 1])
        else:
            self.next_lesson.emit()

    def _back(self):
        steps = self._visible_steps()
        pos = steps.index(self.stack.currentIndex())
        if pos > 0:
            self.go_step(steps[pos - 1])
        else:
            self.prev_lesson.emit()


# --------------------------------------------------------------------------------------
class UnitPage(QWidget):
    open_lesson = Signal(str)

    def __init__(self):
        super().__init__()
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(32, 28, 32, 28)
        self.lay.setSpacing(12)
        self.icon = label("", "Big")
        self.title = label("", "H1")
        self.desc = label("")
        self.desc.setStyleSheet("font-size: 12pt;")
        self.lock = label("")
        self.lock.setStyleSheet(f"color: {C.YELLOW};")
        self.list_box = QVBoxLayout()
        self.list_box.setSpacing(8)
        for w in (self.icon, self.title, self.desc, self.lock):
            self.lay.addWidget(w)
        self.lay.addLayout(self.list_box)
        self.lay.addStretch(1)

    def load(self, unit: Unit):
        c = ctx()
        self.icon.setText(unit.icon)
        self.title.setText(f"Unit {unit.number}: {unit.title}")
        self.desc.setText(unit.description)
        unlocked = c.unit_unlocked(unit.number)
        self.lock.setText("" if unlocked else
                          f"🔒  Finish Unit {c.unlock_requirement(unit.number)} to unlock this unit "
                          "(or turn on “Unlock all units” in Settings).")
        self.lock.setVisible(not unlocked)
        while self.list_box.count():
            w = self.list_box.takeAt(0).widget()
            if w:
                w.deleteLater()
        done = c.progress.done_lessons()
        for i, lesson in enumerate(unit.lessons, 1):
            mark = "✅" if lesson.id in done else ("○" if unlocked else "🔒")
            b = button(f"{mark}   {i}.  {lesson.title}", "Choice")
            b.setStyleSheet(f"font-family: '{ui_font().family()}'; font-size: 11pt;")
            b.setEnabled(unlocked)
            b.clicked.connect(lambda _=False, lid=lesson.id: self.open_lesson.emit(lid))
            self.list_box.addWidget(b)


# --------------------------------------------------------------------------------------
class LearnScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("Page")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        split = QSplitter(Qt.Orientation.Horizontal)

        side = QWidget()
        sl = QVBoxLayout(side)
        sl.setContentsMargins(16, 20, 8, 16)
        side.setMinimumWidth(190)
        sl.addWidget(label("Lessons", "H2"))
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)
        self.tree.itemClicked.connect(self._clicked)
        sl.addWidget(self.tree, 1)
        split.addWidget(side)

        self.stack = QStackedWidget()
        self.unit_page = UnitPage()
        self.unit_page.open_lesson.connect(self.open_lesson)
        self.lesson_page = LessonPage()
        self.lesson_page.next_lesson.connect(self._next_lesson)
        self.lesson_page.prev_lesson.connect(self._prev_lesson)
        self.stack.addWidget(scroll_wrap(self.unit_page))
        self.stack.addWidget(self.lesson_page)
        split.addWidget(self.stack)
        split.setChildrenCollapsible(False)
        split.setSizes([290, 1000])
        split.setStretchFactor(1, 1)
        lay.addWidget(split)

        self.items: dict[str, QTreeWidgetItem] = {}
        self.current_unit: Unit | None = None
        ctx().progress_changed.connect(self.refresh_tree)
        self.refresh_tree()
        self.show_unit(ctx().library.units[0])

    def refresh_tree(self):
        c = ctx()
        done = c.progress.done_lessons()
        expanded = {self.tree.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole)
                    for i in range(self.tree.topLevelItemCount())
                    if self.tree.topLevelItem(i).isExpanded()}
        selected = self.tree.currentItem().data(0, Qt.ItemDataRole.UserRole) \
            if self.tree.currentItem() else None
        self.tree.clear()
        self.items.clear()
        for unit in c.library.units:
            unlocked = c.unit_unlocked(unit.number)
            n_done = sum(1 for l in unit.lessons if l.id in done)
            prefix = "✅" if n_done == len(unit.lessons) else ("🔒" if not unlocked else unit.icon)
            top = QTreeWidgetItem([f"{prefix}  {unit.number}. {unit.title}   ({n_done}/{len(unit.lessons)})"])
            top.setData(0, Qt.ItemDataRole.UserRole, f"unit|{unit.id}")
            if not unlocked:
                top.setForeground(0, Qt.GlobalColor.gray)
            self.tree.addTopLevelItem(top)
            self.items[unit.id] = top
            for lesson in unit.lessons:
                mark = "✓" if lesson.id in done else "•"
                child = QTreeWidgetItem([f"{mark}  {lesson.title}"])
                child.setData(0, Qt.ItemDataRole.UserRole, f"lesson|{lesson.id}")
                if lesson.id in done:
                    child.setForeground(0, Qt.GlobalColor.green)
                elif not unlocked:
                    child.setForeground(0, Qt.GlobalColor.gray)
                top.addChild(child)
                self.items[lesson.id] = child
            if f"unit|{unit.id}" in expanded:
                top.setExpanded(True)
        if not expanded:
            first = self.items[c.library.units[0].id]
            first.setExpanded(True)
        if selected and selected.split("|")[1] in self.items:
            self.tree.setCurrentItem(self.items[selected.split("|")[1]])

    def _clicked(self, item: QTreeWidgetItem):
        kind, ident = item.data(0, Qt.ItemDataRole.UserRole).split("|", 1)
        if kind == "unit":
            item.setExpanded(True)
            self.show_unit(ctx().library.unit(ident))
        else:
            self.open_lesson(ident)

    def show_unit(self, unit: Unit):
        self.current_unit = unit
        self.unit_page.load(unit)
        self.stack.setCurrentIndex(0)

    def open_lesson(self, lesson_id: str):
        c = ctx()
        unit = c.library.unit_of(lesson_id)
        if not c.unit_unlocked(unit.number):
            self.show_unit(unit)
            return
        lesson = c.library.lesson(lesson_id)
        self.lesson_page.load(unit, lesson)
        self.stack.setCurrentIndex(1)
        item = self.items.get(lesson_id)
        if item:
            item.parent().setExpanded(True)
            self.tree.setCurrentItem(item)

    def _next_lesson(self):
        lesson = self.lesson_page.lesson
        nxt = ctx().library.next_lesson(lesson.id)
        if nxt is None:
            ctx().toast.emit("🎓 That was the last lesson. Amazing work!", "level")
            return
        unit = ctx().library.unit_of(nxt.id)
        if not ctx().unit_unlocked(unit.number):
            self.show_unit(unit)
        else:
            self.open_lesson(nxt.id)

    def _prev_lesson(self):
        lessons = ctx().library.all_lessons()
        ids = [l.id for l in lessons]
        i = ids.index(self.lesson_page.lesson.id)
        if i > 0:
            self.open_lesson(ids[i - 1])

    def continue_learning(self):
        """Open the first lesson that isn't finished yet."""
        done = ctx().progress.done_lessons()
        for lesson in ctx().library.all_lessons():
            if lesson.id not in done:
                self.open_lesson(lesson.id)
                return
        self.show_unit(ctx().library.units[-1])
