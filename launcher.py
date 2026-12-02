"""Entry point for the packaged PyQuest.exe.

The same exe has two jobs:
- normally it opens the app
- with --pyquest-harness it runs a learner's program (so no separate Python is needed)
"""

import sys

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--pyquest-harness":
        from pyquest import harness  # keep this path light: no Qt import
        harness.main(sys.argv[2] if len(sys.argv) > 2 else "run")
    else:
        from pyquest.app import main
        sys.exit(main())
