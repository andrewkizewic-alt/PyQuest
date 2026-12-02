"""Create a PyQuest icon and a Desktop / Start Menu shortcut (Windows).

Run once:  python make_shortcut.py
"""

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def make_ico() -> Path:
    """Draw the app icon for Windows (.ico) and Mac (.icns)."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)  # noqa: F841 (needed for painting)
    sys.path.insert(0, str(HERE))
    from pyquest.logo import save_icns, save_ico
    ico = HERE / "pyquest.ico"
    save_ico(ico)
    save_icns(HERE / "pyquest.icns")
    return ico


def pythonw() -> str:
    exe = Path(sys.executable)
    w = exe.with_name("pythonw.exe")
    return str(w if w.exists() else exe)


EXE = HERE / "dist" / "PyQuest" / "PyQuest.exe"


def make_link(target_dir: Path, ico: Path) -> Path:
    """Point the shortcut at the built PyQuest.exe if it exists, otherwise at Python."""
    link = target_dir / "PyQuest.lnk"
    if EXE.exists():
        target, arguments, workdir, icon = str(EXE), "", str(EXE.parent), str(EXE)
    else:
        target, arguments, workdir, icon = pythonw(), "-m pyquest", str(HERE), str(ico)
    ps = (
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:PQ_LINK);"
        "$s.TargetPath = $env:PQ_TARGET;"
        "$s.Arguments = $env:PQ_ARGS;"
        "$s.WorkingDirectory = $env:PQ_DIR;"
        "$s.IconLocation = $env:PQ_ICO;"
        "$s.Description = 'PyQuest: learn Python';"
        "$s.Save()"
    )
    env = dict(os.environ, PQ_LINK=str(link), PQ_TARGET=target, PQ_ARGS=arguments,
               PQ_DIR=workdir, PQ_ICO=icon)
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, env=env)
    return link


def main() -> None:
    if "--icon-only" in sys.argv:
        print("Icon:", make_ico())
        return
    if sys.platform != "win32":
        print("Shortcuts are only created on Windows. Start the app with:  python -m pyquest")
        return
    ico = make_ico()
    print("Icon:", ico)
    desktop = Path(os.environ["USERPROFILE"]) / "Desktop"
    onedrive_desktop = Path(os.environ.get("OneDrive", "")) / "Desktop"
    if not desktop.exists() and onedrive_desktop.exists():
        desktop = onedrive_desktop
    start_menu = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    for folder in (desktop, start_menu):
        if folder.exists():
            print("Shortcut:", make_link(folder, ico))


if __name__ == "__main__":
    main()
