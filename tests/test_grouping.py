import unittest
from pathlib import Path

from downloads_organizer.grouping import clean_title, group_files, safe_folder_name, title_key


class TestTitle(unittest.TestCase):
    def test_removes_noise(self):
        self.assertEqual(clean_title("Annual report (1).pdf"), "Annual report")
        self.assertEqual(clean_title("Annual report - Copy.pdf"), "Annual report")
        self.assertEqual(clean_title("annual_report_v2.docx"), "annual report")
        self.assertEqual(clean_title("invoice_2024-03-01.pdf"), "invoice")
        self.assertEqual(clean_title("archive.tar.gz"), "archive")

    def test_key_without_accents(self):
        self.assertEqual(title_key("Été Photos.JPG"), "ete photos")

    def test_safe_folder_name(self):
        self.assertEqual(safe_folder_name("a:b*c?"), "a b c")
        self.assertEqual(safe_folder_name("..."), "Misc")


class TestGroupFiles(unittest.TestCase):
    def test_groups(self):
        names = ["Annual report.pdf", "Annual report (1).pdf", "annual_report_v2.docx",
                 "invoice_2024-03-01.pdf", "Invoice 2024-05-01.pdf", "notes.txt", "a.txt"]
        groups = group_files([Path(n) for n in names], 0.8)
        self.assertEqual({g.lower() for g in groups}, {"annual report", "invoice"})
        self.assertEqual(len(groups["Annual report"]), 3)

    def test_single_file_not_grouped(self):
        self.assertEqual(group_files([Path("unique.pdf")], 0.8), {})


if __name__ == "__main__":
    unittest.main()
