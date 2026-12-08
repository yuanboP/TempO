import unittest

from rangebook.build import make_book
from rangebook.clerk import brand_in_book
from rangebook.marks import BrandSpec, EarMark


def _book():
    return make_book(
        "Willow",
        [
            BrandSpec(
                "XBAR",
                "bar-over-X",
                "LH",
                (EarMark("L", "crop"),),
                "Calder",
                "Open A",
            ),
            BrandSpec("T11", "tumbling-T", "RS", (), "Ibarra", "Two Pines"),
        ],
    )


class ClerkTests(unittest.TestCase):
    def test_finds_recorded_brand(self):
        rec = brand_in_book(_book(), "XBAR")
        self.assertEqual(rec["iron"], "bar-over-X")
        self.assertEqual(rec["owner"], "Calder")

    def test_missing_code_is_none(self):
        self.assertIsNone(brand_in_book(_book(), "NONE"))

    def test_does_not_bind_the_book(self):
        book = _book()
        brand_in_book(book, "T11")
        self.assertIsNone(book._seal)
        self.assertIsNone(book._roll)
