#!/bin/bash
# Double-click to start PyQuest on a Mac. The first time, it sets itself up.
cd "$(dirname "$0")" || exit 1

if ! .venv/bin/python -c "import PySide6" 2>/dev/null; then
    if ! python3 -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>/dev/null; then
        echo "PyQuest needs Python 3.11 or newer. Get it from https://www.python.org/downloads/"
        read -r -p "Press Return to close."
        exit 1
    fi
    echo "Setting up PyQuest. This happens once and takes a minute..."
    python3 -m venv .venv && .venv/bin/python -m pip install -q -r requirements.txt || {
        echo "Setup didn't finish. Check your internet connection and try again."
        read -r -p "Press Return to close."
        exit 1
    }
fi
exec .venv/bin/python -m pyquest
