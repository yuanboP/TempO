import unittest

from rangebook.book import seal_of
from rangebook.build import make_book
from rangebook.district import (
    books_match,
    inspection_notice,
    lien_roll,
    register_book,
)
from rangebook.marks import BrandSpec, EarMark


def _book(district="Willow", position="LH"):
    return make_book(
        district,
        [
            BrandSpec(
                "XBAR",
                "bar-over-X",
                position,
                (EarMark("L", "crop"),),
                "Calder",
                "Open A",
            ),
            BrandSpec("T11", "tumbling-T", "RS", (), "Ibarra", "Two Pines"),
        ],
    )


class DistrictTests(unittest.TestCase):
    def test_register_indexes_by_seal(self):
        book = _book()
        cabinet = {}
        seal = register_book(cabinet, book)
        self.assertEqual(seal, seal_of(book))
        self.assertEqual(cabinet[seal], "Willow")

    def test_matching_rolls_compare_equal(self):
        self.assertTrue(books_match(_book(), _book()))
        self.assertFalse(books_match(_book(position="LH"), _book(position="RH")))

    def test_inspection_notice_carries_seal_and_count(self):
        book = _book()
        text = inspection_notice(book, "autumn")
        self.assertIn(book.district, text)
        self.assertIn("autumn", text)
        self.assertIn(seal_of(book), text)
        self.assertIn("MARKS 2", text)

    def test_lien_roll_lists_bound_marks(self):
        book = _book()
        text = lien_roll(book)
        self.assertTrue(text.startswith("DISTRICT Willow SEAL "))
        self.assertIn("XBAR IRON bar-over-X POS LH OWNER Calder", text)
        self.assertIn("T11 IRON tumbling-T POS RS OWNER Ibarra", text)
        self.assertEqual(set(book._roll), {"XBAR", "T11"})

    def test_repeat_register_keeps_same_seal(self):
        book = _book()
        cabinet = {}
        a = register_book(cabinet, book)
        b = register_book(cabinet, book)
        self.assertEqual(a, b)
        self.assertEqual(len(cabinet), 1)
