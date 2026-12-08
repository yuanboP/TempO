import unittest

from maltings.binning import house_bin
from maltings.booth import Booth
from maltings.clerk import book_marks, reprint_folio
from maltings.couch import turn_heap
from maltings.hearth import Hearth
from maltings.hold import lift_hold, place_hold
from maltings.kiln import load_pass
from maltings.shift import close_shift, open_shift
from maltings.steep import start_steep
from maltings.types import FloorError, Lot


def lot(mark, **kw):
    fields = dict(
        mark=mark,
        grade="pale",
        moisture=4.5,
        season="keel",
        quarters=8,
        kiln_pass=0,
        held=False,
        stage="raw",
    )
    fields.update(kw)
    return Lot(**fields)


class FloorTests(unittest.TestCase):
    def setUp(self):
        self.hearth = Hearth()
        self.booth = Booth(self.hearth)
        self.hearth.inscribe(lot("A1"))
        self.hearth.inscribe(lot("B2", grade="amber", moisture=5.0, quarters=12))
        self.hearth.inscribe(lot("C3", season="lamb", kiln_pass=2, stage="kiln"))
        open_shift(self.booth)

    def test_hang_posts_every_inscribed_mark(self):
        slate = self.booth.slate()
        self.assertEqual(sorted(slate.marks()), ["A1", "B2", "C3"])
        self.assertEqual(slate.by_mark("A1").grade, "pale")
        self.assertEqual(slate.by_mark("B2").quarters, 12)

    def test_start_steep_moves_raw_lot(self):
        updated = start_steep(self.booth, "A1", 48)
        self.assertEqual(updated.stage, "steep")
        self.assertEqual(self.booth.slate().by_mark("A1").stage, "steep")

    def test_start_steep_rejects_unknown_and_held_and_wrong_stage(self):
        with self.assertRaises(FloorError):
            start_steep(self.booth, "Z9", 48)
        place_hold(self.booth, "A1")
        with self.assertRaises(FloorError):
            start_steep(self.booth, "A1", 48)
        lift_hold(self.booth, "A1")
        start_steep(self.booth, "A1", 48)
        with self.assertRaises(FloorError):
            start_steep(self.booth, "A1", 48)
        with self.assertRaises(FloorError):
            start_steep(self.booth, "B2", 0)

    def test_turn_heap_from_steep_then_again(self):
        start_steep(self.booth, "A1", 40)
        first = turn_heap(self.booth, "A1")
        self.assertEqual(first.stage, "couch")
        again = turn_heap(self.booth, "A1")
        self.assertEqual(again.stage, "couch")

    def test_turn_heap_rejects_raw_and_held(self):
        with self.assertRaises(FloorError):
            turn_heap(self.booth, "A1")
        start_steep(self.booth, "B2", 24)
        place_hold(self.booth, "B2")
        with self.assertRaises(FloorError):
            turn_heap(self.booth, "B2")

    def test_kiln_pass_and_bin(self):
        start_steep(self.booth, "A1", 36)
        turn_heap(self.booth, "A1")
        fired = load_pass(self.booth, "A1", 1)
        self.assertEqual(fired.stage, "kiln")
        self.assertEqual(fired.kiln_pass, 1)
        second = load_pass(self.booth, "A1", 2)
        self.assertEqual(second.kiln_pass, 2)
        housed = house_bin(self.booth, "A1")
        self.assertEqual(housed.stage, "bin")
        self.assertEqual(self.booth.slate().by_mark("A1").stage, "bin")

    def test_kiln_rejects_raw_and_bad_pass(self):
        with self.assertRaises(FloorError):
            load_pass(self.booth, "A1", 1)
        with self.assertRaises(FloorError):
            load_pass(self.booth, "C3", 0)
        with self.assertRaises(FloorError):
            house_bin(self.booth, "A1")

    def test_hold_round_trip(self):
        held = place_hold(self.booth, "C3")
        self.assertTrue(held.held)
        with self.assertRaises(FloorError):
            place_hold(self.booth, "C3")
        free = lift_hold(self.booth, "C3")
        self.assertFalse(free.held)
        with self.assertRaises(FloorError):
            lift_hold(self.booth, "C3")

    def test_accept_adds_to_slate_and_hearth(self):
        extra = lot("D4", grade="porter", moisture=3.8, season="michaelmas")
        self.booth.accept(extra)
        self.assertEqual(self.booth.slate().by_mark("D4").grade, "porter")
        self.assertIn("D4", self.hearth.marks())

    def test_close_shift_clears_slate_not_hearth(self):
        close_shift(self.booth)
        self.assertEqual(self.booth.slate().posted(), [])
        self.assertEqual(sorted(self.hearth.marks()), ["A1", "B2", "C3"])

    def test_clerk_reprint_matches_inscribed_page(self):
        page = reprint_folio(self.booth, "B2")
        self.assertEqual(page.grade, "amber")
        self.assertEqual(page.quarters, 12)
        self.assertEqual(sorted(book_marks(self.booth)), ["A1", "B2", "C3"])

    def test_sibling_lookups_use_the_hanging_slate(self):
        slate = self.booth.slate()
        self.assertIs(self.booth.slate(), slate)
        self.assertEqual(slate.by_mark("C3").kiln_pass, 2)
        start_steep(self.booth, "A1", 12)
        self.assertEqual(slate.by_mark("A1").stage, "steep")


if __name__ == "__main__":
    unittest.main()
