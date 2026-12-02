"""Turn Python error messages into beginner-friendly explanations."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .platform_text import localize


@dataclass
class Explanation:
    error_type: str
    message: str
    title: str
    explanation: str
    tip: str
    line: int | None = None


# (error type, regex on the message or None, title, explanation, tip)
_RULES: list[tuple[str, str | None, str, str, str]] = [
    ("SyntaxError", r"unterminated string literal|EOL while scanning",
     "A string is missing its closing quote",
     "You started some text with a quote mark but never closed it, so Python thinks the "
     "text goes on forever.",
     'Every opening quote needs a matching closing quote: "like this" or \'like this\'.'),
    ("SyntaxError", r"unterminated triple-quoted",
     "A triple-quoted string never ends",
     'You opened a string with """ or \'\'\' but never closed it.',
     "Add the matching three quotes at the end of the text."),
    ("SyntaxError", r"expected ':'",
     "Missing a colon",
     "Lines that start a block (if, elif, else, for, while, def, class, try, except, with) "
     "must end with a colon.",
     "Add : at the end of the line, e.g.  if x > 3:"),
    ("SyntaxError", r"was never closed",
     "A bracket was opened but never closed",
     "You have an opening ( [ or { without its partner.",
     "Count your brackets. Each ( needs a ), each [ needs a ], each { needs a }."),
    ("SyntaxError", r"unmatched|closing parenthesis",
     "An extra or mismatched closing bracket",
     "There's a closing bracket that doesn't match an opening one.",
     "Check that brackets pair up correctly, e.g. ( with ) and [ with ]."),
    ("SyntaxError", r"invalid syntax\. Maybe you meant '==' or ':=' instead of '='",
     "Used = where == was needed",
     "A single = means 'store a value'. To compare two values, use ==.",
     "Write  if x == 5:  rather than  if x = 5:"),
    ("SyntaxError", r"cannot assign to|cannot be assigned",
     "Can't assign to that",
     "The left side of = must be a variable name (or item), not a value or expression.",
     "Put the variable name on the left:  total = 5 + 3  (not  5 + 3 = total)."),
    ("SyntaxError", r"invalid decimal literal|invalid syntax",
     "Python couldn't understand this line",
     "Something in the line doesn't follow Python's grammar. Common causes: a missing "
     "comma, quote, bracket or operator, or a variable name that starts with a digit.",
     "Look closely at the marked spot (^) and the character just before it."),
    ("SyntaxError", r"'return' outside function",
     "return used outside a function",
     "return only makes sense inside a function made with def.",
     "Check your indentation: is the return line inside the def block?"),
    ("SyntaxError", r"Missing parentheses in call to 'print'",
     "print needs brackets",
     "In Python 3, print is a function, so it needs parentheses.",
     'Write  print("hello")  rather than  print "hello"'),
    ("SyntaxError", None,
     "Syntax error",
     "Python couldn't read your code because something is written the wrong way.",
     "Check the marked line for typos, missing brackets, quotes or colons."),
    ("IndentationError", r"expected an indented block",
     "Expected an indented block",
     "After a line ending in a colon, the next lines must be indented (pushed right) to "
     "show they belong to it.",
     "Indent the lines inside the block by 4 spaces (press Tab)."),
    ("IndentationError", r"unexpected indent",
     "Unexpected indent",
     "This line is pushed to the right, but nothing above it starts a block.",
     "Remove the extra spaces at the start of the line."),
    ("IndentationError", r"unindent does not match",
     "Indentation doesn't line up",
     "This line's indentation doesn't match any block above it.",
     "Make lines in the same block start at exactly the same column (use 4 spaces per level)."),
    ("IndentationError", None,
     "Indentation problem",
     "Python uses indentation (spaces at the start of lines) to group code.",
     "Use 4 spaces per level, and line up lines that belong together."),
    ("TabError", None,
     "Mixed tabs and spaces",
     "Your indentation mixes Tab characters and spaces, which confuses Python.",
     "Re-indent the block using spaces only."),
    ("NameError", r"name '(\w+)' is not defined",
     "Python doesn't know the name '{0}'",
     "You used '{0}', but Python hasn't seen it created yet. It might be a typo, a variable "
     "used before it was assigned, or text that's missing its quotes.",
     "Check spelling and capitals (Python is case-sensitive). If it should be text, put "
     "quotes around it."),
    ("UnboundLocalError", None,
     "Variable used before it got a value",
     "Inside a function, you read a variable before assigning it. Because the function "
     "assigns to it somewhere, Python treats it as a local variable.",
     "Give it a value first inside the function, or pass it in as a parameter."),
    ("TypeError", r"can only concatenate str \(not \"(\w+)\"\) to str",
     "Can't join text and a {0}",
     "You tried to + a string with a {0}. Python won't guess whether you want maths or text.",
     'Convert first with str(...), or use an f-string:  f"Age: {{age}}"'),
    ("TypeError", r"unsupported operand type\(s\) for (.+?): '(\w+)' and '(\w+)'",
     "Can't use {0} on a {1} and a {2}",
     "The operator {0} doesn't work between those two types of value.",
     "Check the types. Numbers from input() are text, so convert with int() or float()."),
    ("TypeError", r"'(\w+)' object is not callable",
     "A {0} isn't a function",
     "You put brackets () after something that isn't a function, so Python tried to call it.",
     "Did you reuse a function's name (like 'list' or 'str') as a variable? Or forget an operator?"),
    ("TypeError", r"missing (\d+) required positional argument",
     "Function call is missing arguments",
     "The function needs more values than you gave it.",
     "Compare the def line's parameters with how you call it."),
    ("TypeError", r"takes (\d+) positional arguments? but (\d+) (?:was|were) given",
     "Too many arguments",
     "You passed more values than the function accepts. Methods count 'self' too.",
     "Check the def line. If it's a method in a class, did you forget 'self'?"),
    ("TypeError", r"'(\w+)' object is not subscriptable",
     "Can't use [ ] on a {0}",
     "Square brackets look things up inside lists, strings and dicts, but a {0} doesn't "
     "support that.",
     "Check what the variable actually holds. print(type(x)) is your friend."),
    ("TypeError", r"'(\w+)' object is not iterable",
     "Can't loop over a {0}",
     "for loops need something with items in it (a list, string, range...), not a {0}.",
     "To repeat n times, use  for i in range(n):"),
    ("TypeError", r"'(\w+)' object does not support item assignment",
     "A {0} can't be changed",
     "{0} values are immutable, meaning they can't be changed in place.",
     "Build a new value instead, or use a list if you need to change items."),
    ("TypeError", None,
     "Wrong type of value",
     "An operation got a value of a type it doesn't work with.",
     "Use print(type(x)) to check what kind of value each variable holds."),
    ("ValueError", r"invalid literal for int\(\) with base 10: '(.*)'",
     "'{0}' isn't a whole number",
     "int() can only convert text that looks like a whole number, like '42'.",
     "Make sure the input is a number. For decimals, use float() instead."),
    ("ValueError", r"could not convert string to float",
     "That text isn't a number",
     "float() couldn't turn the text into a number.",
     "Check the input for letters, spaces or commas."),
    ("ValueError", r"too many values to unpack|not enough values to unpack",
     "Unpacking count mismatch",
     "The number of variables on the left doesn't match the number of items on the right.",
     "a, b = [1, 2] works. a, b = [1, 2, 3] doesn't."),
    ("ValueError", None,
     "Right type, wrong value",
     "The function got the right kind of value, but it can't use that particular value.",
     "Read the message after 'ValueError:' for the details."),
    ("ZeroDivisionError", None,
     "Division by zero",
     "You can't divide a number by zero. Maths doesn't allow it, and neither does Python.",
     "Check the value you divide by, e.g.  if count != 0:  before dividing."),
    ("IndexError", None,
     "Index out of range",
     "You asked for a position that doesn't exist. Positions start at 0, so a list of 3 "
     "items has positions 0, 1 and 2.",
     "Use len(...) to check the size. The last item is at  my_list[-1]."),
    ("KeyError", r"(.+)",
     "Key {0} isn't in the dictionary",
     "You looked up a key that the dictionary doesn't have.",
     "Use  my_dict.get(key)  to get None instead of an error, or check with  if key in my_dict:"),
    ("AttributeError", r"'(\w+)' object has no attribute '(\w+)'",
     "A {0} has no '{1}'",
     "You used .{1} on a {0}, but that type doesn't have it.",
     "Check spelling, and check the type with print(type(x)). Use dir(x) to list what exists."),
    ("AttributeError", None,
     "Attribute not found",
     "You used .something on a value that doesn't have it.",
     "Check the spelling and the type of the value."),
    ("EOFError", None,
     "Ran out of input",
     "Your program called input(), but no more input was available.",
     "In a lesson check, the program may be asking for input more times than expected."),
    ("RecursionError", None,
     "Infinite recursion",
     "A function kept calling itself and never stopped.",
     "Make sure the recursive function has a base case that returns without calling itself."),
    ("FileNotFoundError", None,
     "File not found",
     "Python couldn't find the file you tried to open.",
     "Check the file name. Use mode 'w' to create a new file."),
    ("ModuleNotFoundError", r"No module named '(\w+)'",
     "No module named '{0}'",
     "Python couldn't find a module called '{0}'. It's either misspelled or not installed.",
     "Inside PyQuest you can use Python's built-in modules (math, random, json...). On your "
     "own computer, a missing package usually needs: python -m pip install <name>"),
    ("ImportError", None,
     "Import failed",
     "Python found the module, but not the name you asked for.",
     "Check the spelling of what you import."),
    ("AssertionError", None,
     "An assert failed",
     "An assert statement checks that something is True. This one was False.",
     "Print the values involved to see what they actually are."),
    ("KeyboardInterrupt", None,
     "Program stopped",
     "The program was interrupted.",
     ""),
    ("RuntimeError", r"Too much output",
     "Too much output",
     "Your program printed a huge amount of text, which usually means an infinite loop.",
     "Make sure your loop's condition eventually becomes False."),
]

TIMEOUT_EXPLANATION = Explanation(
    "Timeout", "", "Your program took too long",
    "It kept running past the time limit, which usually means an infinite loop: a while "
    "loop whose condition never becomes False.",
    "Check that something inside the loop changes the condition (e.g. count += 1).")

_LAST_LINE = re.compile(r"^(?:\w+\.)*(\w+(?:Error|Exception|Interrupt|Exit|Warning)?)(?::\s?(.*))?$")


def parse_error(stderr: str, edit: str = "main.py") -> tuple[str, str, int | None] | None:
    """Return (type, message, line) from a traceback, or None. ``line`` is in the file ``edit``."""
    text = stderr.strip()
    if not text:
        return None
    lines = text.splitlines()
    err_type, message = None, ""
    for line in reversed(lines):
        m = _LAST_LINE.match(line.strip())
        if m and (m.group(1).endswith(("Error", "Exception", "Interrupt")) or m.group(1) in
                  {"StopIteration"}):
            err_type, message = m.group(1), (m.group(2) or "")
            break
    if err_type is None:
        return None
    nums = re.findall(rf'File "{re.escape(edit)}", line (\d+)', text)
    line_no = int(nums[-1]) if nums else None
    return err_type, message, line_no


NO_APP_EXPLANATION = Explanation(
    "Qt", "", "The app wasn't made first",
    "You made a window, button or label before making the QApplication. Qt needs the app first.",
    "Put app = QApplication([]) above the code that makes your window.")


def explain(stderr: str, edit: str = "main.py") -> Explanation | None:
    if "Must construct a QApplication" in stderr or "Must construct a QGuiApplication" in stderr:
        return NO_APP_EXPLANATION
    parsed = parse_error(stderr, edit)
    if parsed is None:
        return None
    err_type, message, line_no = parsed
    for rule_type, pattern, title, expl, tip in _RULES:
        if rule_type != err_type:
            continue
        groups: tuple = ()
        if pattern is not None:
            m = re.search(pattern, message)
            if not m:
                continue
            groups = m.groups()
        if groups:
            try:
                title, expl, tip = (s.format(*groups) for s in (title, expl, tip))
            except (IndexError, KeyError, ValueError):
                pass
        else:
            tip = tip.replace("{{", "{").replace("}}", "}")
        tip = localize(tip)
        return Explanation(err_type, message, title, expl, tip, line_no)
    return Explanation(err_type, message, err_type,
                       "Python stopped because of this error.",
                       "Read the last line of the error message. It usually says what went wrong.",
                       line_no)
