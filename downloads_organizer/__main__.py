"""Entry point: `python -m downloads_organizer` (window) or `... --cli` (console)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

if not __package__:
    # Run directly (`python downloads_organizer/__main__.py`, an editor's "Run" button):
    # make the package importable so relative imports work.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    import downloads_organizer  # noqa: F401
    __package__ = "downloads_organizer"

from . import __version__, config
from .system import downloads_dir


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="downloads-organizer", description="Tidy up the Downloads folder.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("--folder", type=Path, default=None, help="folder to organize (default: Downloads)")
    p.add_argument("--small", type=float, default=config.SMALL_THRESHOLD_MB, help="\"small\" threshold in MB")
    p.add_argument("--large", type=float, default=config.LARGE_THRESHOLD_MB, help="\"large\" threshold in MB")
    p.add_argument("--days", type=int, default=config.INACTIVE_DAYS,
                   help="days without use before deleting large files and folders")
    p.add_argument("--installer-days", type=int, default=config.INSTALLER_DAYS,
                   help="days without use before deleting installers (.deb, .exe, .AppImage…)")
    p.add_argument("--similarity", type=float, default=config.SIMILARITY, help="0..1, for grouping titles")
    p.add_argument("--keep-duplicates", action="store_true",
                   help="don't remove identical numbered copies such as \"file (1).pdf\" or \"folder (2)\"")
    p.add_argument("--cli", action="store_true", help="console mode instead of the window")
    p.add_argument("--apply", action="store_true", help="(console) actually make the changes")
    p.add_argument("--permanent", action="store_true", help="delete permanently instead of using the trash")
    p.add_argument("--undo", action="store_true", help="undo the last run")
    return p


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.small >= args.large:
        parser.error("--small must be lower than --large")
    if args.folder is None:
        args.folder = downloads_dir()

    if args.cli:
        from .ui import cli
        cli.run(args)
    else:
        from .ui import gui
        gui.run(args)


if __name__ == "__main__":
    main()
