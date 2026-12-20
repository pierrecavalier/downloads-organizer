"""Grouping files whose titles look alike."""
from __future__ import annotations

import difflib
import os
import re
import unicodedata
from pathlib import Path

# Noise removed from a file name to keep its "title" (English and French variants)
_NOISE_PATTERNS = [
    r"\(\d+\)", r"\[\d+\]",                         # (1) [2]
    r"\b(?:copy|copie|copia|kopie)\b(?:\s*\d+)?",   # - Copy, copie 2
    r"\bv(?:er(?:sion)?)?\s*\d+(?:[.\-]\d+)*\b",    # v2, v1.3, version 4
    r"\b(?:final|finale|def|definitif|draft|brouillon|new|nouveau)\b",
    r"\b\d{4}[-_. ]?\d{2}[-_. ]?\d{2}(?:[-_ t]?\d{2}[-_. ]?\d{2}(?:[-_. ]?\d{2})?)?\b",  # dates
    r"\b\d+\b",                                     # standalone numbers
]


def clean_title(name: str) -> str:
    """Readable title without extension or noise (copies, versions, dates...)."""
    stem = name
    while True:  # strip every extension (archive.tar.gz)
        s, ext = os.path.splitext(stem)
        if not ext or len(ext) > 6 or " " in ext:
            break
        stem = s
    t = re.sub(r"[_.]+", " ", stem)
    for pattern in _NOISE_PATTERNS:
        t = re.sub(pattern, " ", t, flags=re.IGNORECASE)
    return re.sub(r"[\s\-–—]+", " ", t).strip(" -_.")


def title_key(name: str) -> str:
    """Comparison key: lowercase title without accents or punctuation."""
    t = unicodedata.normalize("NFKD", clean_title(name))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9 ]+", " ", t).strip()


def safe_folder_name(title: str) -> str:
    """Folder name accepted by both Windows and Linux."""
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", title).strip(" .")
    t = re.sub(r"\s+", " ", t)[:60].strip(" .")
    return t or "Misc"


def group_files(files: list[Path], similarity: float) -> dict[str, list[Path]]:
    """Return {group_name: [files]} for groups of at least 2 files."""
    groups: list[dict] = []  # [{"key": str, "files": [...]}, ...]
    for f in sorted(files, key=lambda p: p.name.lower()):
        key = title_key(f.name)
        if len(key.replace(" ", "")) < 3:
            continue  # title too short to group reliably
        best, score = None, 0.0
        for g in groups:
            s = difflib.SequenceMatcher(None, key, g["key"]).ratio()
            if s > score:
                best, score = g, s
        if best is not None and score >= similarity:
            best["files"].append(f)
        else:
            groups.append({"key": key, "files": [f]})

    result: dict[str, list[Path]] = {}
    for g in groups:
        if len(g["files"]) < 2:
            continue
        # the shortest title in the group names the folder
        titles = sorted((clean_title(f.name) for f in g["files"]), key=len)
        name = base = safe_folder_name(titles[0])
        i = 2
        while name in result:
            name, i = f"{base} {i}", i + 1
        result[name] = g["files"]
    return result
