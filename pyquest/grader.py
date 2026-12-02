"""Check learner code against an exercise's requirements."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .runner import DEFAULT_TIMEOUT, run_grade


@dataclass
class TestCase:
    code: str
    label: str = ""


@dataclass
class MustUse:
    text: str
    why: str = ""
    regex: bool = False


@dataclass
class CheckSpec:
    """What a correct answer must do. Shared by lessons and games."""
    expected_output: str | None = None
    tests: list[TestCase] = field(default_factory=list)
    inputs: list[str] = field(default_factory=list)
    must_use: list[MustUse] = field(default_factory=list)
    files: dict[str, str] = field(default_factory=dict)   # other files in the project
    edit: str = "main.py"                                 # the file the learner changes

    @classmethod
    def from_dict(cls, d: dict) -> "CheckSpec":
        tests = [TestCase(t["code"], t.get("label", "")) for t in d.get("tests", [])]
        must = [MustUse(m["text"], m.get("why", ""), m.get("regex", False))
                for m in d.get("must_use", [])]
        exp = d.get("expected_output")
        return cls(expected_output=exp, tests=tests,
                   inputs=[str(i) for i in d.get("inputs", [])], must_use=must,
                   files=dict(d.get("files", {})), edit=d.get("edit", "main.py"))

    def is_empty(self) -> bool:
        return self.expected_output is None and not self.tests and not self.must_use


@dataclass
class CheckItem:
    label: str
    passed: bool
    message: str = ""


@dataclass
class CheckResult:
    passed: bool
    items: list[CheckItem]
    output: str = ""
    error: str | None = None
    timed_out: bool = False

    @property
    def passed_count(self) -> int:
        return sum(1 for i in self.items if i.passed)


def normalize_output(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def describe_difference(expected: str, got: str) -> str:
    exp_lines = expected.split("\n")
    got_lines = got.split("\n")
    for i in range(max(len(exp_lines), len(got_lines))):
        e = exp_lines[i] if i < len(exp_lines) else None
        g = got_lines[i] if i < len(got_lines) else None
        if e != g:
            if g is None:
                return f"Line {i + 1}: expected {e!r} but your output ended early."
            if e is None:
                return f"Line {i + 1}: your output has an extra line {g!r}."
            return f"Line {i + 1}: expected {e!r} but got {g!r}."
    return "Outputs differ."


def strip_comments(code: str) -> str:
    """Remove comments so a must_use requirement can't be met by a comment."""
    import io
    import tokenize
    try:
        tokens = [t for t in tokenize.generate_tokens(io.StringIO(code).readline)
                  if t.type != tokenize.COMMENT]
        return tokenize.untokenize(tokens)
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return re.sub(r"#.*", "", code)


def grade(code: str, spec: CheckSpec, timeout: float = DEFAULT_TIMEOUT) -> CheckResult:
    items: list[CheckItem] = []
    source = strip_comments(code) if spec.edit.endswith(".py") else code
    for m in spec.must_use:
        found = re.search(m.text, source) if m.regex else (m.text in source)
        items.append(CheckItem(m.why or f"Uses {m.text}", bool(found),
                               "" if found else f"Your code should use {m.text!r}."))

    raw_spec = {"inputs": spec.inputs,
                "tests": [{"code": t.code, "label": t.label} for t in spec.tests]}
    result, report = run_grade(code, raw_spec, timeout=timeout, files=spec.files, edit=spec.edit)

    if result.timed_out:
        items.append(CheckItem("Program finishes", False,
                               f"Your program ran longer than {timeout:g} seconds. "
                               "Is there an infinite loop?"))
        return CheckResult(False, items, timed_out=True)
    if report is None:
        msg = result.stderr.strip() or "The checker couldn't read your program's results."
        items.append(CheckItem("Program runs", False, msg))
        return CheckResult(False, items, output=result.stdout, error=result.stderr or msg)

    output = report.get("output", "")
    error = report.get("error")
    if error:
        last = error.strip().splitlines()[-1] if error.strip() else "Error"
        items.append(CheckItem("Program runs without errors", False, last))
        return CheckResult(False, items, output=output, error=error)
    items.append(CheckItem("Program runs without errors", True))

    if spec.expected_output is not None:
        exp = normalize_output(spec.expected_output)
        got = normalize_output(output)
        ok = exp == got
        items.append(CheckItem("Output matches exactly", ok,
                               "" if ok else describe_difference(exp, got)))

    for r in report.get("results", []):
        items.append(CheckItem(r["label"], r["passed"], r.get("message", "")))

    return CheckResult(all(i.passed for i in items), items, output=output)
