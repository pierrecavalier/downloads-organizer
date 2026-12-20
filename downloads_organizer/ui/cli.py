"""Console mode."""
from __future__ import annotations

import argparse

from ..analysis import analyze
from ..config import SMALL_FILES_DIR
from ..operations import apply, undo
from ..utils import human_date, human_size


def run(args: argparse.Namespace) -> None:
    if args.undo:
        undo(args.folder)
        return

    plan = analyze(args.folder, args.small, args.large, args.days, args.similarity,
                   installer_days=args.installer_days,
                   remove_duplicates=not args.keep_duplicates)
    print(f"Folder: {plan.folder}\n")

    print(f"== {len(plan.to_move)} small file(s) to move into \"{SMALL_FILES_DIR}\"")
    for group, actions in plan.by_group():
        print(f"  [{group or 'ungrouped'}]")
        for a in actions:
            print(f"     {a.source.name}  ({human_size(a.size)})")

    total = sum(a.size for a in plan.to_delete)
    print(f"\n== {len(plan.to_delete)} unused item(s) to delete ({human_size(total)})")
    print(f"   (identical numbered copies, installers unused for {args.installer_days} days, "
          f"large files and folders unused for {args.days} days)")
    for a in plan.to_delete:
        detail = f"same as \"{a.duplicate_of}\"" if a.duplicate_of else f"last used {human_date(a.last_used)}"
        print(f"     [{a.reason}] {a.source.relative_to(plan.folder)}  ({human_size(a.size)}, {detail})")

    if not args.apply:
        print("\nPreview only. Run again with --apply to make the changes.")
        return
    result = apply(plan, permanent=args.permanent)
    print(f"\nDone: {result['moved']} moved, {result['deleted']} deleted "
          f"({human_size(result['bytes_freed'])} freed), {result['errors']} error(s).")
