import unittest

from rangebook.book import RangeBook, seal_of
from rangebook.build import make_book
from rangebook.compile import compile_roll
from rangebook.marks import BrandSpec, EarMark


def _specs():
    return [
        BrandSpec("XBAR", "bar-over-X", "LH", (EarMark("L", "crop"),), "Calder", "Open A"),
        BrandSpec("LAZY2", "lazy-2", "RR", (), "Moss", "Dry Creek"),
    ]


class RangeBookTests(unittest.TestCase):
    def test_requires_district_and_bytes(self):
        with self.assertRaises(ValueError):
            RangeBook("", b"")
        with self.assertRaises(TypeError):
            RangeBook("Willow", "not-bytes")

    def test_seal_matches_compile(self):
        book = make_book("Willow", _specs())
        expected, roll = compile_roll(book)
        self.assertEqual(seal_of(book), expected)
        self.assertEqual(book._roll, roll)

    def test_seal_is_stable_on_repeat(self):
        book = make_book("Willow", _specs())
        first = seal_of(book)
        book.blob = b"tampered"
        self.assertEqual(seal_of(book), first)

    def test_fresh_book_has_no_seal(self):
        book = make_book("Willow", _specs())
        self.assertIsNone(book._seal)
        self.assertIsNone(book._roll)
