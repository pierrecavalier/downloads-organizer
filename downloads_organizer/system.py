"""OS-specific code: locating the Downloads folder and the trash."""
from __future__ import annotations

import datetime as dt
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from .config import FALLBACK_TRASH_DIR
from .utils import free_path

IS_WINDOWS = sys.platform.startswith("win")


def downloads_dir() -> Path:
    """Find the real Downloads folder, even if it was renamed or moved."""
    home = Path.home()
    if IS_WINDOWS:
        try:
            import winreg
            key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
                value, _ = winreg.QueryValueEx(k, "{374DE290-123F-4565-9164-39C4925E467B}")
                p = Path(os.path.expandvars(value))
                if p.is_dir():
                    return p
        except Exception:
            pass
    else:
        try:
            out = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True,
                                 text=True, timeout=3).stdout.strip()
            if out and Path(out).is_dir() and Path(out) != home:
                return Path(out)
        except Exception:
            pass
    # Localized names used by some systems
    for name in ("Downloads", "Téléchargements", "Telechargements"):
        if (home / name).is_dir():
            return home / name
    return home / "Downloads"


def move_to_trash(f: Path, folder: Path) -> str:
    """Send file or folder `f` to the trash. Return a description of what was done."""
    try:
        from send2trash import send2trash  # optional, recommended on Windows
        send2trash(str(f))
        return "trash"
    except ImportError:
        pass

    if sys.platform.startswith(("linux", "freebsd")):
        return _freedesktop_trash(f)

    # Windows / macOS without send2trash: quarantine folder to empty manually
    q = folder / FALLBACK_TRASH_DIR
    q.mkdir(exist_ok=True)
    shutil.move(str(f), str(free_path(q / f.name)))
    return f"moved to {FALLBACK_TRASH_DIR}"


def _freedesktop_trash(f: Path) -> str:
    """Standard Linux trash (GNOME, KDE, XFCE…)."""
    data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    trash = data / "Trash"
    (trash / "files").mkdir(parents=True, exist_ok=True)
    (trash / "info").mkdir(parents=True, exist_ok=True)
    name, i = f.name, 1
    while (trash / "files" / name).exists() or (trash / "info" / f"{name}.trashinfo").exists():
        name = f"{f.stem}.{i}{f.suffix}"
        i += 1
    info = ("[Trash Info]\n"
            f"Path={quote(str(f.resolve()))}\n"
            f"DeletionDate={dt.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')}\n")
    (trash / "info" / f"{name}.trashinfo").write_text(info, encoding="utf-8")
    shutil.move(str(f), str(trash / "files" / name))
    return "trash"
