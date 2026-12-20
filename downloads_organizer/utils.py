"""Small helpers (display, paths)."""
from __future__ import annotations

import datetime as dt
from pathlib import Path


def human_size(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def human_date(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")


def free_path(p: Path) -> Path:
    """Return `p`, or `p (2)`, `p (3)`… if the name is already taken."""
    if not p.exists():
        return p
    i = 2
    while True:
        candidate = p.with_name(f"{p.stem} ({i}){p.suffix}")
        if not candidate.exists():
            return candidate
        i += 1
