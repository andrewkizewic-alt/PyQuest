"""Turn the finished app into an installer people can double-click.

    python build_exe.py
    python tools/make_installer.py [NAME]

Windows makes dist/PyQuest-Setup.exe (needs Inno Setup 6).
A Mac makes dist/NAME.pkg. To sign it, put the Developer ID Installer certificate's name
in PYQUEST_INSTALLER_IDENTITY.
"""

from __future__ import annotations

import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DIST = HERE / "dist"
sys.path.insert(0, str(HERE))

from pyquest import __version__  # noqa: E402

PACKAGE_ID = "io.github.andrewkizewic-alt.pyquest.pkg"


def windows() -> Path:
    if not (DIST / "PyQuest" / "PyQuest.exe").exists():
        sys.exit("Build the app first: python build_exe.py")
    places = [shutil.which("iscc"), r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
              r"C:\Program Files\Inno Setup 6\ISCC.exe",
              os.path.expandvars(r"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe")]
    iscc = next((p for p in places if p and Path(p).exists()), None)
    if iscc is None:
        sys.exit("Inno Setup 6 isn't installed. Get it from https://jrsoftware.org/isdl.php")
    subprocess.run([iscc, "/Qp", f"/DAppVersion={__version__}", str(HERE / "packaging" / "windows.iss")],
                   check=True)
    return DIST / "PyQuest-Setup.exe"


def mac(name: str) -> Path:
    app = DIST / "PyQuest.app"
    if not app.exists():
        sys.exit("Build the app first: python build_exe.py")
    out = DIST / f"{name}.pkg"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "root"
        root.mkdir()
        # ditto keeps the links and signature inside the app intact
        subprocess.run(["ditto", str(app), str(root / "PyQuest.app")], check=True)
        parts = Path(tmp) / "parts.plist"
        # Always install to Applications, even if another copy is somewhere else.
        parts.write_bytes(plistlib.dumps([{
            "RootRelativeBundlePath": "PyQuest.app",
            "BundleIsRelocatable": False,
            "BundleIsVersionChecked": False,
            "BundleHasStrictIdentifier": True,
            "BundleOverwriteAction": "upgrade",
        }]))
        piece = Path(tmp) / "PyQuest.pkg"
        subprocess.run(["pkgbuild", "--root", str(root), "--component-plist", str(parts),
                        "--install-location", "/Applications", "--identifier", PACKAGE_ID,
                        "--version", __version__, str(piece)], check=True)
        command = ["productbuild", "--package", str(piece)]
        identity = os.environ.get("PYQUEST_INSTALLER_IDENTITY")
        if identity:
            command += ["--sign", identity, "--timestamp"]
        subprocess.run([*command, str(out)], check=True)
    return out


def main() -> None:
    made = mac(sys.argv[1] if len(sys.argv) > 1 else "PyQuest-Mac") if sys.platform == "darwin" else windows()
    print("Made:", made, f"({made.stat().st_size / 1_000_000:.0f} MB)")


if __name__ == "__main__":
    main()
