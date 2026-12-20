"""Finding identical numbered copies: "report (1).pdf", "package (2)"…

Two items are only called duplicates when their content is exactly the same
(same bytes for files; same files with the same bytes for folders).
"""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

# "name (2).tar.gz" -> name="name", n="2", ext=".tar.gz"
_NUMBERED = re.compile(r"^(?P<name>.*?)\s*\((?P<n>\d+)\)(?P<ext>(?:\.[A-Za-z0-9]{1,12})*)$")


def split_copy_number(name: str) -> tuple[str, int]:
    """'report (2).pdf' -> ('report.pdf', 2); 'report.pdf' -> ('report.pdf', 0)."""
    m = _NUMBERED.match(name)
    if not m or not m.group("name"):
        return name, 0
    return m.group("name") + m.group("ext"), int(m.group("n"))


def _file_hash(path: str, h=None) -> bytes:
    h = h or hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.digest()


def _tree(d: Path) -> list[tuple[str, str, int]]:
    """Sorted (relative path, type, size) of everything inside a folder."""
    entries = []
    for root, dirs, files in os.walk(d):
        for name in dirs + files:
            full = os.path.join(root, name)
            rel = os.path.relpath(full, d)
            st = os.lstat(full)
            if os.path.islink(full):
                entries.append((rel, "link", 0))
            elif name in dirs:
                entries.append((rel, "dir", 0))
            else:
                entries.append((rel, "file", st.st_size))
    return sorted(entries)


def quick_signature(p: Path):
    """Cheap comparison first: size for a file, file list and sizes for a folder."""
    if p.is_dir():
        return ("dir", tuple(_tree(p)))
    return ("file", p.stat().st_size)


def content_hash(p: Path) -> bytes:
    """Exact fingerprint of the content."""
    if not p.is_dir():
        return _file_hash(str(p))
    h = hashlib.sha256()
    for rel, kind, _ in _tree(p):
        h.update(f"{kind}:{rel}\0".encode("utf-8", "surrogateescape"))
        full = p / rel
        if kind == "file":
            h.update(_file_hash(str(full)))
        elif kind == "link":
            h.update(os.readlink(full).encode("utf-8", "surrogateescape"))
    return h.digest()


def _clusters(items: list[Path], key) -> list[list[Path]]:
    """Split `items` into lists sharing the same key (order kept, errors dropped)."""
    groups: dict = {}
    for p in items:
        try:
            groups.setdefault(key(p), []).append(p)
        except OSError:
            continue
    return [g for g in groups.values() if len(g) > 1]


def find_duplicates_in_tree(root: Path) -> dict[Path, Path]:
    """Like `find_duplicates`, in `root` and in every subfolder below it.

    Copies are only compared with items of the same folder. A folder that is
    itself a duplicate is not searched (it goes to the trash as a whole).
    """
    result: dict[Path, Path] = {}
    if not root.is_dir():
        return result
    pending = [root]
    while pending:
        d = pending.pop()
        try:
            children = [c for c in d.iterdir() if not c.is_symlink() and not c.name.startswith(".")]
        except OSError:
            continue
        dups = find_duplicates(children)
        result.update(dups)
        pending.extend(c for c in children if c.is_dir() and c not in dups)
    return result


def find_duplicates(items: list[Path]) -> dict[Path, Path]:
    """Return {copy_to_remove: copy_kept} for identical numbered copies.

    Within a set of identical items, the one without a number is kept,
    otherwise the one with the lowest number.
    """
    by_name: dict[tuple[bool, str], list[Path]] = {}
    for p in items:
        base, _ = split_copy_number(p.name)
        by_name.setdefault((p.is_dir(), base.lower()), []).append(p)

    result: dict[Path, Path] = {}
    for group in by_name.values():
        if len(group) < 2 or all(split_copy_number(p.name)[1] == 0 for p in group):
            continue
        group.sort(key=lambda p: (split_copy_number(p.name)[1], p.name))
        for same_shape in _clusters(group, quick_signature):
            for identical in _clusters(same_shape, content_hash):
                keeper, *copies = identical
                for c in copies:
                    result[c] = keeper
    return result
