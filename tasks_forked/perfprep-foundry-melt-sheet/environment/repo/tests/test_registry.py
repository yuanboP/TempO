import unittest

from crucible import registry
from crucible.console import grade_lookup, vendor_index, known_vendors
from crucible.grades import UnknownGrade


class RegistryTest(unittest.TestCase):
    def test_book_is_sorted_and_complete(self):
        book = registry.fetch_grade_book("northforge")
        self.assertEqual(len(book), 12)
        self.assertEqual(book.codes()[0], "NF-207")
        self.assertEqual(book.entry("NF-402").family, "steel")
        self.assertEqual([e.code for e in book.family("light")],
                         ["NF-310", "NF-318"])

    def test_unknown_vendor(self):
        with self.assertRaises(registry.UnknownVendor):
            registry.fetch_grade_book("nowhere")

    def test_unknown_grade(self):
        book = registry.fetch_grade_book("caldera")
        with self.assertRaises(UnknownGrade):
            book.entry("CD-99")

    def test_describe(self):
        self.assertEqual(registry.describe("caldera", "CD-20"),
                         "CD-20 Caldera Aluminium 20 - liquidus 597C - light")

    def test_console(self):
        self.assertEqual(grade_lookup("caldera", "CD-31"),
                         "CD-31 Caldera Chrome 31 - liquidus 1481C - steel")
        self.assertTrue(vendor_index("caldera").startswith("caldera: CD-"))
        self.assertEqual(known_vendors(), ("caldera", "northforge"))


if __name__ == "__main__":
    unittest.main()
