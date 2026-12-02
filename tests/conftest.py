"""Keep every window hidden while the tests run."""

import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"
