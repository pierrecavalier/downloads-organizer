#!/usr/bin/env python3
"""Launcher: double-click on Windows (no console window), or `python3 launch.pyw` on Linux."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from downloads_organizer.__main__ import main  # noqa: E402

main()
