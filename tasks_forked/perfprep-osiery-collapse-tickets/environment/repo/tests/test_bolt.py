import unittest

from osiery.bolt import BoltBook
from osiery.brake import flex_of
from osiery.rods import Withy


def W(bed, year=2022, length=120, girth=12, colour="buff", stool="a"):
    return Withy(bed, year, length, girth, colour, stool)


class BoltBookTests(unittest.TestCase):
    def test_flex_matches_brake_for_each_mark(self):
        rods = [W("nalder", stool="1"), W("nalder", stool="2"), W("wytham")]
        book = BoltBook(rods)
        for rod in rods:
            self.assertEqual(book.flex(rod), flex_of(rod))

    def test_marks_are_bed_and_year(self):
        rods = [W("nalder", 2021), W("nalder", 2022), W("nalder", 2022)]
        book = BoltBook(rods)
        self.assertEqual(book.marks(), {("nalder", 2021), ("nalder", 2022)})

    def test_unknown_mark_raises(self):
        book = BoltBook([W("nalder")])
        with self.assertRaises(KeyError):
            book.flex(W("wytham"))


if __name__ == "__main__":
    unittest.main()
