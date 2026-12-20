"""Applying a plan and undoing the last run."""
from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path
from typing import Callable

from .analysis import Plan
from .config import LOG_FILE, SMALL_FILES_DIR
from .system import move_to_trash
from .utils import free_path

Log = Callable[[str], None]


def apply(plan: Plan, permanent: bool = False, log: Log = print) -> dict:
    """Run the plan. Moves are recorded in a log file so they can be undone."""
    record = {"date": dt.datetime.now().isoformat(timespec="seconds"), "moves": []}
    result = {"moved": 0, "deleted": 0, "bytes_freed": 0, "errors": 0}

    for a in plan.actions:
        try:
            if not a.source.exists():
                continue
            if a.kind == "move":
                a.destination.parent.mkdir(parents=True, exist_ok=True)
                dest = free_path(a.destination)
                shutil.move(str(a.source), str(dest))
                record["moves"].append([str(a.source), str(dest)])
                result["moved"] += 1
            else:
                if permanent:
                    if a.source.is_dir():
                        shutil.rmtree(a.source)
                    else:
                        a.source.unlink()
                    where = "permanently deleted"
                else:
                    where = move_to_trash(a.source, plan.folder)
                result["deleted"] += 1
                result["bytes_freed"] += a.size
                log(f"  {a.source.name}: {where}")
        except Exception as e:  # keep going with the other files
            result["errors"] += 1
            log(f"  ERROR {a.source.name}: {e}")

    if record["moves"]:
        (plan.folder / LOG_FILE).write_text(
            json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


def undo(folder: Path, log: Log = print) -> int:
    """Put the files from the last run back in place (deleted files are not restored)."""
    folder = Path(folder).expanduser().resolve()
    log_path = folder / LOG_FILE
    if not log_path.exists():
        log("Nothing to undo.")
        return 0
    record = json.loads(log_path.read_text(encoding="utf-8"))
    n = 0
    for src, dest in reversed(record["moves"]):
        src, dest = Path(src), Path(dest)
        if dest.exists():
            try:
                shutil.move(str(dest), str(free_path(src)))
                n += 1
            except OSError as e:
                log(f"  ERROR {dest.name}: {e}")
    _remove_empty_dirs(folder / SMALL_FILES_DIR)
    log_path.unlink()
    log(f"{n} file(s) put back in place.")
    return n


def _remove_empty_dirs(base: Path) -> None:
    if not base.is_dir():
        return
    for d in sorted(base.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    if not any(base.iterdir()):
        base.rmdir()
