"""Build PyQuest.exe (on Windows) or PyQuest.app (on a Mac) with PyInstaller.

    python -m pip install -r requirements-build.txt
    python build_exe.py

Windows makes dist/PyQuest/PyQuest.exe (keep the whole dist/PyQuest folder together).
A Mac makes dist/PyQuest.app. To sign it, put the certificate's name in PYQUEST_SIGN_IDENTITY.
"""

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Standard-library modules learners may import in their own programs. The exe only
# contains modules it was told about, so list everything the lessons (and curious
# learners) are likely to use.
LEARNER_MODULES = [
    "math", "random", "datetime", "json", "dataclasses", "collections", "itertools",
    "functools", "statistics", "string", "re", "time", "os", "pathlib", "csv", "decimal",
    "fractions", "copy", "enum", "typing", "textwrap", "heapq", "bisect", "calendar",
    "operator", "pprint", "uuid", "hashlib", "secrets", "sqlite3", "zoneinfo", "unicodedata",
    "abc", "contextlib", "io", "tokenize", "traceback", "timeit", "shutil", "glob",
    "argparse", "logging", "asyncio", "configparser", "tomllib", "subprocess", "urllib.request", "html.parser",
]


def check_code() -> None:
    """Stop before building if any file has a typo Python can't read."""
    for path in [HERE / "launcher.py", *(HERE / "pyquest").rglob("*.py")]:
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except SyntaxError as e:
            sys.exit(f"Not built. Fix this first:\n  {path}, line {e.lineno}: {e.msg}")


def main() -> None:
    check_code()
    icon = HERE / ("pyquest.icns" if sys.platform == "darwin" else "pyquest.ico")
    if not icon.exists():
        subprocess.run([sys.executable, str(HERE / "make_shortcut.py"), "--icon-only"], check=True)
    sep = ";" if sys.platform == "win32" else ":"
    args = [
        sys.executable, "-m", "PyInstaller", str(HERE / "launcher.py"),
        "--name", "PyQuest",
        "--windowed",
        "--onedir",
        "--noconfirm",
        "--clean",
        "--icon", str(icon),
        "--add-data", f"{HERE / 'content'}{sep}content",
        "--distpath", str(HERE / "dist"),
        "--workpath", str(HERE / "build"),
        "--specpath", str(HERE / "build"),
    ]
    if sys.platform == "darwin":
        args += ["--osx-bundle-identifier", "io.github.andrewkizewic-alt.pyquest"]
        identity = os.environ.get("PYQUEST_SIGN_IDENTITY")
        if identity:
            args += ["--codesign-identity", identity,
                     "--osx-entitlements-file", str(HERE / "packaging" / "entitlements.plist")]
    for mod in LEARNER_MODULES:
        args += ["--hidden-import", mod]
    subprocess.run(args, check=True, cwd=HERE)
    made = "PyQuest.app" if sys.platform == "darwin" else Path("PyQuest") / "PyQuest.exe"
    print("\nBuilt:", HERE / "dist" / made)


if __name__ == "__main__":
    main()
