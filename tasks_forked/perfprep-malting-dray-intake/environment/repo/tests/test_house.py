import unittest

from malting.barley import Bin, Lot, Piece
from malting.errors import LightSack, UnknownCistern, UnknownMaltster
from malting.house import MaltHouse
from tests.helpers import sack


def house():
    return MaltHouse(["east", "west"], ["Gurney", "Paget"])


class ConstructTests(unittest.TestCase):
    def test_needs_a_cistern(self):
        with self.assertRaises(ValueError):
            MaltHouse([], ["Gurney"])

    def test_held_is_empty_at_first(self):
        self.assertIsNone(house().held("a"))


class SampleTests(unittest.TestCase):
    def test_sample_is_held(self):
        h = house()
        s = sack("lab-4")
        slip = h.accept_sample(s, "east")
        self.assertEqual(slip.ticket, "lab-4")
        self.assertEqual(slip.cistern, "east")
        self.assertIs(h.held("lab-4"), s)
        self.assertEqual(len(h.clerk.steeps), 1)

    def test_two_samples_are_two_steeps(self):
        h = house()
        h.accept_sample(sack("a"), "east")
        h.accept_sample(sack("b"), "west")
        self.assertEqual(len(h.clerk.steeps), 2)
        self.assertEqual(h.clerk.steeps[0].cistern, "east")
        self.assertEqual(h.clerk.steeps[1].cistern, "west")

    def test_unknown_cistern(self):
        with self.assertRaises(UnknownCistern):
            house().accept_sample(sack("a"), "north")

    def test_unknown_maltster(self):
        with self.assertRaises(UnknownMaltster):
            house().accept_sample(sack("a", maltster="Fowler"), "east")

    def test_light_sack(self):
        with self.assertRaises(LightSack):
            house().accept_sample(sack("a", stones=0), "east")


class LotTests(unittest.TestCase):
    def test_lot_is_one_steep_in_order(self):
        h = house()
        sacks = (sack("l1"), sack("l2"), sack("l3"), sack("l4"))
        lot = Lot("spring", "Gurney", "INV-1", sacks)
        slips = h.fill_from_lot(lot, "west")
        self.assertEqual([s.ticket for s in slips], ["l1", "l2", "l3", "l4"])
        self.assertTrue(all(s.cistern == "west" for s in slips))
        self.assertEqual(len(h.clerk.steeps), 1)
        self.assertEqual(h.clerk.steeps[0].sacks, sacks)
        self.assertIs(h.held("l3"), sacks[2])

    def test_empty_lot_writes_nothing(self):
        h = house()
        slips = h.fill_from_lot(Lot("empty", "Gurney", "INV-0", ()), "east")
        self.assertEqual(slips, ())
        self.assertEqual(h.clerk.steeps, ())

    def test_bad_sack_leaves_book_clean(self):
        h = house()
        lot = Lot(
            "mixed",
            "Gurney",
            "INV-2",
            (sack("ok"), sack("bad", stones=-1)),
        )
        with self.assertRaises(LightSack):
            h.fill_from_lot(lot, "east")
        self.assertEqual(h.clerk.steeps, ())
        self.assertIsNone(h.held("ok"))

    def test_unknown_cistern(self):
        with self.assertRaises(UnknownCistern):
            house().fill_from_lot(Lot("x", "Gurney", "1", (sack("a"),)), "vat-9")


class BinTests(unittest.TestCase):
    def test_bin_is_one_steep(self):
        h = house()
        sacks = (sack("b1"), sack("b2"), sack("b3"))
        slips = h.fill_from_bin(Bin("B-4", sacks), "east")
        self.assertEqual([s.ticket for s in slips], ["b1", "b2", "b3"])
        self.assertEqual(len(h.clerk.steeps), 1)
        self.assertEqual(h.clerk.steeps[0].cistern, "east")

    def test_foreign_maltster_in_bin(self):
        h = house()
        with self.assertRaises(UnknownMaltster):
            h.fill_from_bin(Bin("B-4", (sack("b1", maltster="Fowler"),)), "east")
        self.assertEqual(h.clerk.steeps, ())


class PieceTests(unittest.TestCase):
    def test_piece_is_one_steep(self):
        h = house()
        sacks = (sack("p1", moisture=15.0), sack("p2", moisture=14.0))
        slips = h.fill_from_piece(Piece("floor-2", sacks), "west")
        self.assertEqual([s.ticket for s in slips], ["p1", "p2"])
        self.assertEqual(len(h.clerk.steeps), 1)
        self.assertIs(h.held("p2"), sacks[1])

    def test_empty_piece(self):
        h = house()
        self.assertEqual(h.fill_from_piece(Piece("floor-2", ()), "west"), ())
        self.assertEqual(h.clerk.steeps, ())


class MixedArrivalsTests(unittest.TestCase):
    def test_lot_then_sample_are_separate_steeps(self):
        h = house()
        h.fill_from_lot(Lot("s", "Gurney", "1", (sack("a"), sack("b"))), "east")
        h.accept_sample(sack("c"), "east")
        self.assertEqual(len(h.clerk.steeps), 2)
        self.assertEqual(len(h.clerk.steeps[0].sacks), 2)
        self.assertEqual(len(h.clerk.steeps[1].sacks), 1)


if __name__ == "__main__":
    unittest.main()
