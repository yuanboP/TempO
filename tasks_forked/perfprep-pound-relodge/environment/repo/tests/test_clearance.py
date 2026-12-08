import unittest

from waledock.clearance import (
    reduce_hold,
    relodge_against_circular,
    score_against_circular,
    score_craft,
)
from waledock.binding import bind_circular
from waledock.fixtures import hold_for, sample_craft, week_circular
from waledock.types import EmptyHold, UnknownPound


class ScoreTests(unittest.TestCase):
    def test_clears_when_draft_under_sill_and_beam_fits(self):
        book = bind_circular(week_circular())
        craft = sample_craft("a", draft=7.00, beam=3.4, pound_id="upper")
        score = score_craft(craft, book)
        self.assertTrue(score.clears)
        self.assertAlmostEqual(score.headroom, 0.30, places=6)
        self.assertAlmostEqual(score.sill_margin, score.headroom, places=6)
        self.assertEqual(score.sill_water, book.post("upper").water)

    def test_refuses_deep_draft(self):
        book = bind_circular(week_circular())
        craft = sample_craft("b", draft=7.30, beam=3.4, pound_id="upper")
        score = score_craft(craft, book)
        self.assertFalse(score.clears)
        self.assertAlmostEqual(score.headroom, 0.00, places=6)

    def test_refuses_wide_beam(self):
        book = bind_circular(week_circular())
        craft = sample_craft("c", draft=4.00, beam=4.50, pound_id="upper")
        score = score_craft(craft, book)
        self.assertFalse(score.clears)
        self.assertGreater(score.headroom, 0.0)

    def test_unknown_pound_on_craft(self):
        book = bind_circular(week_circular())
        craft = sample_craft("d", draft=4.00, pound_id="weir")
        with self.assertRaises(UnknownPound):
            score_craft(craft, book)

    def test_score_against_circular_matches_bound_book(self):
        circ = week_circular()
        craft = sample_craft("e", draft=5.50, pound_id="lower")
        direct = score_against_circular(craft, circ)
        via_book = score_craft(craft, bind_circular(circ))
        self.assertEqual(direct, via_book)


class HoldTests(unittest.TestCase):
    def test_reduce_subtracts_relief(self):
        craft = sample_craft("f", draft=8.20)
        hold = hold_for(craft, "h1", (0.40, 0.35))
        reduced = reduce_hold(hold)
        self.assertAlmostEqual(reduced.draft, 7.45, places=6)
        self.assertEqual(reduced.beam, craft.beam)
        self.assertEqual(reduced.id, craft.id)

    def test_reduce_clamps_at_zero(self):
        craft = sample_craft("g", draft=0.50)
        hold = hold_for(craft, "h2", (0.80,))
        self.assertAlmostEqual(reduce_hold(hold).draft, 0.0, places=6)

    def test_empty_hold(self):
        craft = sample_craft("h", draft=6.00)
        with self.assertRaises(EmptyHold):
            reduce_hold(hold_for(craft, "h3", ()))

    def test_relodge_against_circular(self):
        circ = week_circular()
        craft = sample_craft("i", draft=8.00, pound_id="upper")
        hold = hold_for(craft, "h4", (1.00,))
        ticket = relodge_against_circular(hold, circ)
        self.assertEqual(ticket.hold_id, "h4")
        self.assertEqual(ticket.craft_id, "i")
        self.assertTrue(ticket.clears)
        self.assertAlmostEqual(ticket.draft, 7.00, places=6)
        self.assertAlmostEqual(ticket.headroom, 0.30, places=6)


if __name__ == "__main__":
    unittest.main()
