import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from downloads_organizer.analysis import analyze
from downloads_organizer.config import LOG_FILE, SMALL_FILES_DIR

from downloads_organizer.operations import apply, undo

MB = 1024 ** 2
A_YEAR_AGO = time.time() - 365 * 86400


def sparse(path: Path, size: int, old: bool = False) -> Path:
    """Create a file of `size` bytes that takes no real disk space."""
    with open(path, "wb") as h:
        h.truncate(size)
    if old:
        os.utime(path, (A_YEAR_AGO, A_YEAR_AGO))
    return path


def make_folder(path: Path, size: int, old: bool) -> Path:
    path.mkdir()
    sparse(path / "data.bin", size, old)
    if old:
        os.utime(path, (A_YEAR_AGO, A_YEAR_AGO))
    return path


class TestOrganize(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dl = Path(self._tmp.name) / "dl"
        self.dl.mkdir()
        # different contents, so "(1)" is a real other version, not a duplicate
        for i, name in enumerate(("Report.pdf", "Report (1).pdf", "notes.txt", "movie.part")):
            (self.dl / name).write_text(f"version {i}")
        # thresholds used below: small < 1 MB, large > 2 MB
        self.old = sparse(self.dl / "old.iso", 3 * MB, old=True)
        self.recent = sparse(self.dl / "recent.iso", 3 * MB)
        self.old_installer = sparse(self.dl / "setup.deb", int(1.5 * MB), old=True)
        self.recent_installer = sparse(self.dl / "app.AppImage", int(1.5 * MB))
        self.medium = sparse(self.dl / "medium.zip", int(1.5 * MB), old=True)
        self.old_folder = make_folder(self.dl / "big folder", 3 * MB, old=True)
        self.recent_folder = make_folder(self.dl / "big recent folder", 3 * MB, old=False)
        self.small_folder = make_folder(self.dl / "small folder", MB // 2, old=True)
        make_folder(self.dl / SMALL_FILES_DIR, 3 * MB, old=True)  # the app's own folder

    def tearDown(self):
        self._tmp.cleanup()

    def plan(self):
        return analyze(self.dl, small_mb=1, large_mb=2, days=30, installer_days=30)

    def test_analyze_changes_nothing(self):
        before = sorted(os.listdir(self.dl))
        plan = self.plan()
        self.assertEqual(sorted(os.listdir(self.dl)), before)
        self.assertEqual(len(plan.to_move), 3)            # .part is skipped
        self.assertEqual([(a.reason, a.source.name) for a in plan.to_delete],
                         [("installer", "setup.deb"),
                          ("large file", "old.iso"),
                          ("large folder", "big folder")])

    def test_apply_then_undo(self):
        fake_trash = mock.patch(
            "downloads_organizer.operations.move_to_trash",
            side_effect=lambda f, d: (__import__("shutil").rmtree(f) if f.is_dir() else f.unlink()) or "trash")
        with fake_trash:
            result = apply(self.plan(), log=lambda m: None)
        self.assertEqual((result["moved"], result["deleted"], result["errors"]), (3, 3, 0))
        self.assertTrue((self.dl / SMALL_FILES_DIR / "Report" / "Report (1).pdf").exists())
        self.assertTrue((self.dl / SMALL_FILES_DIR / "notes.txt").exists())
        for gone in (self.old, self.old_installer, self.old_folder):
            self.assertFalse(gone.exists(), gone.name)
        for kept in (self.recent, self.recent_installer, self.medium,
                     self.recent_folder, self.small_folder):
            self.assertTrue(kept.exists(), kept.name)

        self.assertEqual(undo(self.dl, log=lambda m: None), 3)
        self.assertTrue((self.dl / "Report (1).pdf").exists())
        self.assertFalse((self.dl / LOG_FILE).exists())

    def test_permanent_delete_removes_folder(self):
        apply(self.plan(), permanent=True, log=lambda m: None)
        self.assertFalse(self.old_folder.exists())


if __name__ == "__main__":
    unittest.main()
