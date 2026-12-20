import tempfile
import unittest
from pathlib import Path

from downloads_organizer.analysis import analyze
from downloads_organizer.duplicates import find_duplicates, split_copy_number


class TestSplitCopyNumber(unittest.TestCase):
    def test_names(self):
        self.assertEqual(split_copy_number("report (2).pdf"), ("report.pdf", 2))
        self.assertEqual(split_copy_number("report.pdf"), ("report.pdf", 0))
        self.assertEqual(split_copy_number("Nextcloud-4.0.6-x86_64(1).AppImage"),
                         ("Nextcloud-4.0.6-x86_64.AppImage", 1))
        self.assertEqual(split_copy_number("arXiv (3).tar.gz"), ("arXiv.tar.gz", 3))
        self.assertEqual(split_copy_number("package (4)"), ("package", 4))
        self.assertEqual(split_copy_number("(2)"), ("(2)", 0))


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


class TestFindDuplicates(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.d = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def items(self):
        return list(self.d.iterdir())

    def test_identical_files(self):
        a = write(self.d / "a.txt", "same")
        a1 = write(self.d / "a (1).txt", "same")
        write(self.d / "b.txt", "one")
        write(self.d / "b (1).txt", "two")          # same name, different content
        self.assertEqual(find_duplicates(self.items()), {a1: a})

    def test_same_size_different_bytes(self):
        write(self.d / "c.bin", "aaaa")
        write(self.d / "c (2).bin", "bbbb")
        self.assertEqual(find_duplicates(self.items()), {})

    def test_without_original_keeps_lowest_number(self):
        x2 = write(self.d / "x (2).zip", "z")
        x3 = write(self.d / "x (3).zip", "z")
        self.assertEqual(find_duplicates(self.items()), {x3: x2})

    def test_folders(self):
        for name in ("pkg", "pkg (2)", "pkg (3)"):
            write(self.d / name / "sub" / "f.txt", "content")
        write(self.d / "pkg (3)" / "extra.txt", "more")   # pkg (3) differs
        dups = find_duplicates(self.items())
        self.assertEqual({k.name: v.name for k, v in dups.items()}, {"pkg (2)": "pkg"})

    def test_folders_same_files_different_bytes(self):
        write(self.d / "p" / "f.txt", "aaaa")
        write(self.d / "p (1)" / "f.txt", "bbbb")
        self.assertEqual(find_duplicates(self.items()), {})

    def test_inside_small_files(self):
        from downloads_organizer.config import SMALL_FILES_DIR
        sf = self.d / SMALL_FILES_DIR
        write(sf / "notes.txt", "n")
        write(sf / "notes (1).txt", "n")                 # identical, at the root of Small files
        write(sf / "Paper" / "paper.pdf", "p")
        write(sf / "Paper" / "paper (2).pdf", "p")       # identical, in a group subfolder
        write(sf / "Paper" / "paper (3).pdf", "other")   # different version: kept
        write(sf / "Other" / "paper (1).pdf", "p")       # other folder: not compared
        plan = analyze(self.d, small_mb=1, large_mb=2, days=30)
        self.assertEqual(
            sorted((str(a.source.relative_to(sf)), a.duplicate_of) for a in plan.to_delete),
            [("Paper/paper (2).pdf", "paper.pdf"), ("notes (1).txt", "notes.txt")])
        self.assertEqual(plan.to_move, [])                # nothing inside Small files is moved again

    def test_analyze_marks_duplicates(self):
        write(self.d / "doc.pdf", "x")
        write(self.d / "doc (1).pdf", "x")
        plan = analyze(self.d, small_mb=1, large_mb=2, days=30)
        self.assertEqual([(a.source.name, a.duplicate_of) for a in plan.to_delete],
                         [("doc (1).pdf", "doc.pdf")])
        self.assertEqual([a.source.name for a in plan.to_move], ["doc.pdf"])
        off = analyze(self.d, small_mb=1, large_mb=2, days=30, remove_duplicates=False)
        self.assertEqual(off.to_delete, [])


if __name__ == "__main__":
    unittest.main()
