"""Folder analysis: builds the action plan without changing anything."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path

from .config import (IGNORED_EXTENSIONS, IGNORED_NAMES, INSTALLER_DAYS, INSTALLER_EXTENSIONS,
                     SIMILARITY, SMALL_FILES_DIR)
from .duplicates import find_duplicates, find_duplicates_in_tree
from .grouping import group_files

# Why something is deleted
LARGE_FILE = "large file"
INSTALLER = "installer"
LARGE_FOLDER = "large folder"
DUPLICATE = "duplicate"


@dataclass
class Action:
    kind: str                 # "move" | "delete"
    source: Path
    size: int
    last_used: float
    destination: Path | None = None
    group: str = ""
    reason: str = ""          # for deletions: LARGE_FILE, INSTALLER, LARGE_FOLDER or DUPLICATE
    duplicate_of: str = ""    # for DUPLICATE: name of the identical item that is kept


@dataclass
class Plan:
    folder: Path
    actions: list[Action] = field(default_factory=list)
    skipped: int = 0

    @property
    def to_move(self) -> list[Action]:
        return [a for a in self.actions if a.kind == "move"]

    @property
    def to_delete(self) -> list[Action]:
        return [a for a in self.actions if a.kind == "delete"]

    def by_group(self) -> list[tuple[str, list[Action]]]:
        """Files to move, by group; named groups first, ungrouped last."""
        groups: dict[str, list[Action]] = {}
        for a in self.to_move:
            groups.setdefault(a.group, []).append(a)
        return sorted(groups.items(), key=lambda x: (x[0] == "", x[0].lower()))


def last_used(st: os.stat_result) -> float:
    """Last access (atime) or modification (mtime), whichever is more recent."""
    return max(st.st_atime, st.st_mtime)


def is_installer(f: Path) -> bool:
    return f.suffix.lower() in INSTALLER_EXTENSIONS


def folder_stats(d: Path) -> tuple[int, float]:
    """Total size of a folder and the last time anything inside it was used.

    Folders only count by modification date: listing them (as this scan does)
    updates their access date.
    """
    total = 0
    latest = d.stat().st_mtime
    for root, dirs, files in os.walk(d):  # does not follow symlinks
        for name in dirs:
            try:
                latest = max(latest, os.lstat(os.path.join(root, name)).st_mtime)
            except OSError:
                pass
        for name in files:
            try:
                st = os.lstat(os.path.join(root, name))
            except OSError:
                continue
            total += st.st_size
            latest = max(latest, last_used(st))
    return total, latest


def _should_skip(p: Path) -> bool:
    return (p.name.startswith(".") or p.name.lower() in IGNORED_NAMES
            or p.suffix.lower() in IGNORED_EXTENSIONS)


def analyze(folder: Path, small_mb: float, large_mb: float, days: int,
            similarity: float = SIMILARITY, installer_days: int = INSTALLER_DAYS,
            remove_duplicates: bool = True) -> Plan:
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")
    plan = Plan(folder)

    small, large = small_mb * 1024 ** 2, large_mb * 1024 ** 2
    now = time.time()
    cutoff = now - days * 86400
    installer_cutoff = now - installer_days * 86400
    small_files: dict[Path, os.stat_result] = {}

    entries = []
    for p in folder.iterdir():
        try:
            if p.is_symlink() or _should_skip(p) or not (p.is_dir() or p.is_file()):
                plan.skipped += 1
                continue
        except OSError:
            plan.skipped += 1
            continue
        entries.append(p)

    # Identical "(1)", "(2)"… copies go to the trash whatever their size or age
    duplicates = find_duplicates(entries) if remove_duplicates else {}

    for p in entries:
        try:
            if p.is_dir():
                size, used = folder_stats(p)
                if p in duplicates:
                    plan.actions.append(Action("delete", p, size, used, reason=DUPLICATE,
                                               duplicate_of=duplicates[p].name))
                elif size > large and used < cutoff:
                    plan.actions.append(Action("delete", p, size, used, reason=LARGE_FOLDER))
                continue

            st = p.stat()
        except OSError:
            plan.skipped += 1
            continue

        used = last_used(st)
        if p in duplicates:
            plan.actions.append(Action("delete", p, st.st_size, used, reason=DUPLICATE,
                                       duplicate_of=duplicates[p].name))
        elif st.st_size < small:
            small_files[p] = st
        elif is_installer(p) and used < installer_cutoff:
            plan.actions.append(Action("delete", p, st.st_size, used, reason=INSTALLER))
        elif st.st_size > large and used < cutoff:
            plan.actions.append(Action("delete", p, st.st_size, used, reason=LARGE_FILE))

    # Identical copies already sitting in "Small files" (and its subfolders)
    if remove_duplicates:
        for copy, kept in sorted(find_duplicates_in_tree(folder / SMALL_FILES_DIR).items()):
            try:
                if copy.is_dir():
                    size, used = folder_stats(copy)
                else:
                    st = copy.stat()
                    size, used = st.st_size, last_used(st)
            except OSError:
                plan.skipped += 1
                continue
            plan.actions.append(Action("delete", copy, size, used, reason=DUPLICATE,
                                       duplicate_of=kept.name))

    group_of = {f: name
                for name, files in group_files(list(small_files), similarity).items()
                for f in files}
    base = folder / SMALL_FILES_DIR
    for f in sorted(small_files, key=lambda p: p.name.lower()):
        g = group_of.get(f, "")
        st = small_files[f]
        plan.actions.append(Action("move", f, st.st_size, last_used(st),
                                   (base / g if g else base) / f.name, g))
    plan.actions.sort(key=lambda a: (a.kind, a.reason, a.source.name.lower()))
    return plan
