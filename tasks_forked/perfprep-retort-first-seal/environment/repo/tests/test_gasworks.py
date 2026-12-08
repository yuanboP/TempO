import unittest

from gasworks.alike import listed_with, seals_agree
from gasworks.book import SealBook
from gasworks.retort import draw_if_new, leftover_twins
from gasworks.seal import charge_seal
from gasworks.yard import (
    already_filed,
    file_charge,
    hits_ban,
    hold_twins,
    open_book,
    return_unknown,
)
from tests.fixtures import make_charge


class SealTests(unittest.TestCase):
    def test_same_fields_same_seal(self):
        left = make_charge(seam="Yard", heat=4)
        right = make_charge(seam="Yard", heat=4)
        self.assertEqual(charge_seal(left), charge_seal(right))
        self.assertTrue(seals_agree(left, right))

    def test_heat_changes_seal(self):
        left = make_charge(heat=4)
        right = make_charge(heat=5)
        self.assertFalse(seals_agree(left, right))

    def test_seam_changes_seal(self):
        left = make_charge(seam="Deep")
        right = make_charge(seam="Shallow")
        self.assertFalse(seals_agree(left, right))

    def test_bed_liquor_changes_seal(self):
        from gasworks.charge import Bed

        left = make_charge(beds=[Bed("oxide-1", "lime", 8)])
        right = make_charge(beds=[Bed("oxide-1", "ammonia", 8)])
        self.assertFalse(seals_agree(left, right))


class BookTests(unittest.TestCase):
    def test_empty_holds_nothing(self):
        book = SealBook()
        self.assertFalse(book.holds(make_charge()))
        self.assertEqual(len(book), 0)

    def test_record_then_holds_same_seal(self):
        book = SealBook()
        book.record(make_charge(seam="PitA", heat=1))
        self.assertTrue(book.holds(make_charge(seam="PitA", heat=1)))
        self.assertFalse(book.holds(make_charge(seam="PitA", heat=2)))
        self.assertEqual(len(book), 1)

    def test_wipe(self):
        book = SealBook()
        book.record(make_charge())
        book.wipe()
        self.assertFalse(book.holds(make_charge()))


class YardTests(unittest.TestCase):
    def test_file_and_already_filed(self):
        book = open_book()
        charge = make_charge(seam="West", heat=9)
        file_charge(book, charge)
        self.assertTrue(already_filed(book, make_charge(seam="West", heat=9)))
        self.assertFalse(already_filed(book, make_charge(seam="East", heat=9)))

    def test_hold_twins_and_return_unknown(self):
        book = open_book()
        file_charge(book, make_charge(seam="A", heat=1))
        file_charge(book, make_charge(seam="B", heat=1))
        train = [
            make_charge(seam="A", heat=1),
            make_charge(seam="C", heat=1),
            make_charge(seam="B", heat=1),
        ]
        twins = hold_twins(book, train)
        unknown = return_unknown(book, train)
        self.assertEqual([c.coal.seam for c in twins], ["A", "B"])
        self.assertEqual([c.coal.seam for c in unknown], ["C"])

    def test_hits_ban_on_short_list(self):
        banned = [make_charge(seam="Sour", heat=2), make_charge(seam="Wet", heat=2)]
        self.assertTrue(hits_ban(make_charge(seam="Sour", heat=2), banned))
        self.assertFalse(hits_ban(make_charge(seam="Sweet", heat=2), banned))

    def test_listed_with_uses_alike(self):
        pile = [make_charge(seam="X", heat=1)]
        self.assertTrue(listed_with(pile, make_charge(seam="X", heat=1), seals_agree))
        self.assertFalse(listed_with(pile, make_charge(seam="Y", heat=1), seals_agree))


class RetortTests(unittest.TestCase):
    def test_draw_if_new(self):
        book = SealBook()
        first = draw_if_new(book, make_charge(seam="K", heat=3))
        second = draw_if_new(book, make_charge(seam="K", heat=3))
        third = draw_if_new(book, make_charge(seam="L", heat=3))
        self.assertIsNotNone(first)
        self.assertIsNone(second)
        self.assertIsNotNone(third)

    def test_leftover_twins(self):
        book = SealBook()
        book.record(make_charge(seam="M", heat=1))
        train = [make_charge(seam="M", heat=1), make_charge(seam="N", heat=1)]
        self.assertEqual(len(leftover_twins(book, train)), 1)


if __name__ == "__main__":
    unittest.main()
