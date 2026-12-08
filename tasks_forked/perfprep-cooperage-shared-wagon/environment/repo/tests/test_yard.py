import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cooperage.assay import assay_croze
from cooperage.book import CrozeBook
from cooperage.lots import StaveLot
from cooperage.yard import (
    accept_swap,
    distinct_on_wagon,
    find_mate,
    leftover_after,
    missing_from,
)


def lot(tag, species="white oak", moisture=12.0, thickness=22.0, hours=40, rived=True):
    return StaveLot(tag, species, moisture, thickness, hours, rived)


class CrozeBookTests(unittest.TestCase):
    def test_empty_until_marked(self):
        book = CrozeBook()
        self.assertTrue(book.empty())
        book.mark(lot("a"))
        self.assertFalse(book.empty())
        self.assertTrue(book.knows(lot("twin")))
        self.assertFalse(book.knows(lot("other", species="elm")))


class DistinctTests(unittest.TestCase):
    def test_keeps_first_of_each_cut_in_order(self):
        a = lot("a", moisture=12.0)
        b = lot("b", moisture=12.0)
        c = lot("c", species="elm")
        d = lot("d", species="elm")
        e = lot("e", moisture=18.0)
        got = distinct_on_wagon([a, b, c, d, e])
        self.assertEqual([x.tag for x in got], ["a", "c", "e"])

    def test_empty_wagon(self):
        self.assertEqual(distinct_on_wagon([]), [])


class LeftoverTests(unittest.TestCase):
    def test_drops_yard_lots_whose_cut_was_pulled(self):
        yard = [
            lot("y1", moisture=12.0),
            lot("y2", species="elm"),
            lot("y3", moisture=12.0),
            lot("y4", moisture=18.0),
        ]
        pulled = [lot("p", moisture=12.0)]
        got = leftover_after(yard, pulled)
        self.assertEqual([x.tag for x in got], ["y2", "y4"])

    def test_untouched_when_pulled_is_empty(self):
        yard = [lot("a"), lot("b", species="elm")]
        self.assertEqual(leftover_after(yard, []), yard)


class MissingTests(unittest.TestCase):
    def test_wanted_lots_with_no_yard_cut(self):
        yard = [lot("y", moisture=12.0)]
        wanted = [
            lot("w1", moisture=12.0),
            lot("w2", species="elm"),
            lot("w3", moisture=18.0),
        ]
        got = missing_from(wanted, yard)
        self.assertEqual([x.tag for x in got], ["w2", "w3"])


class MateAndSwapTests(unittest.TestCase):
    def test_find_mate_returns_first_matching_wagon_lot(self):
        needle = lot("n", species="elm")
        wagon = [
            lot("a", moisture=12.0),
            lot("b", species="elm"),
            lot("c", species="elm"),
        ]
        mate = find_mate(needle, wagon)
        self.assertIsNotNone(mate)
        self.assertEqual(mate.tag, "b")

    def test_find_mate_none_when_wagon_has_no_cut(self):
        self.assertIsNone(find_mate(lot("n", species="elm"), [lot("a")]))

    def test_accept_swap_follows_the_cut(self):
        self.assertTrue(accept_swap(lot("h"), lot("o")))
        self.assertFalse(accept_swap(lot("h"), lot("o", species="elm")))

    def test_existing_helpers_do_not_mutate_inputs(self):
        yard = [lot("a"), lot("b", species="elm")]
        pulled = [lot("p")]
        snapshot = [x.tag for x in yard]
        leftover_after(yard, pulled)
        distinct_on_wagon(yard)
        missing_from(pulled, yard)
        find_mate(yard[0], yard)
        self.assertEqual([x.tag for x in yard], snapshot)


class AssayStabilityTests(unittest.TestCase):
    def test_book_and_direct_assay_agree(self):
        a = lot("a", moisture=11.0, thickness=21.0, hours=16)
        b = lot("b", moisture=11.0, thickness=21.0, hours=16)
        book = CrozeBook()
        book.mark(a)
        self.assertTrue(book.knows(b))
        self.assertEqual(assay_croze(a), assay_croze(b))


if __name__ == "__main__":
    unittest.main()
