import unittest

from waledock.desk import LockDesk
from waledock.fixtures import dry_circular, sample_craft, week_circular
from waledock.notices import board_lines, rank_waiting, refuse_reason
from waledock.types import Refused, UnknownCraft, UnknownPound


class DeskTests(unittest.TestCase):
    def test_assess_matches_sill_on_desk(self):
        desk = LockDesk(week_circular())
        craft = sample_craft("n1", draft=6.90, pound_id="upper")
        score = desk.assess(craft)
        self.assertTrue(score.clears)
        self.assertAlmostEqual(score.sill_water, desk.sill_for("upper"), places=6)
        self.assertAlmostEqual(desk.headroom_for(craft), score.headroom, places=6)

    def test_admit_records_and_refuses_deep(self):
        desk = LockDesk(week_circular())
        ok = sample_craft("n2", draft=5.00, pound_id="lower")
        deep = sample_craft("n3", draft=7.50, pound_id="upper")
        desk.admit(ok)
        self.assertIn("n2", desk.admitted_ids())
        with self.assertRaises(Refused):
            desk.admit(deep)
        self.assertNotIn("n3", desk.admitted_ids())

    def test_turn_away_lists_craft(self):
        desk = LockDesk(week_circular())
        craft = sample_craft("n4", draft=8.00)
        score = desk.turn_away(craft, reason="deep")
        self.assertFalse(score.clears)
        self.assertEqual(desk.away_ids(), ("n4",))
        self.assertEqual(desk.away_craft("n4").id, "n4")
        with self.assertRaises(UnknownCraft):
            desk.away_craft("missing")

    def test_write_passage_notes_ledger(self):
        desk = LockDesk(week_circular())
        craft = sample_craft("n5", draft=4.50, pound_id="sidearm")
        desk.write_passage(craft)
        last = desk.ledger.last_for("n5")
        self.assertIsNotNone(last)
        self.assertEqual(last.kind, "passage")
        self.assertTrue(last.clears)

    def test_chamber_fit(self):
        desk = LockDesk(week_circular())
        self.assertTrue(desk.chamber_fit(sample_craft("n6", draft=3.0, beam=4.25)))
        self.assertFalse(desk.chamber_fit(sample_craft("n7", draft=3.0, beam=4.26)))

    def test_dry_week_changes_assessments(self):
        wet = LockDesk(week_circular())
        dry = LockDesk(dry_circular())
        craft = sample_craft("n8", draft=6.50, pound_id="upper")
        self.assertTrue(wet.assess(craft).clears)
        self.assertFalse(dry.assess(craft).clears)

    def test_unknown_pound_surfaces(self):
        desk = LockDesk(week_circular())
        with self.assertRaises(UnknownPound):
            desk.assess(sample_craft("n9", draft=3.0, pound_id="weir"))


class NoticeTests(unittest.TestCase):
    def test_board_lists_pounds(self):
        desk = LockDesk(week_circular())
        lines = board_lines(desk.book)
        text = "\n".join(lines)
        self.assertIn("circ-w14", text)
        self.assertIn("upper", text)
        self.assertIn("lower", text)

    def test_refuse_reason_empty_when_clear(self):
        desk = LockDesk(week_circular())
        craft = sample_craft("p1", draft=4.0)
        self.assertEqual(refuse_reason(craft, desk.book), "")
        deep = sample_craft("p2", draft=9.0)
        reason = refuse_reason(deep, desk.book)
        self.assertIn("draft", reason)

    def test_rank_waiting_puts_clearing_first(self):
        desk = LockDesk(week_circular())
        crafts = [
            sample_craft("r1", draft=8.5),
            sample_craft("r2", draft=4.0),
            sample_craft("r3", draft=7.0),
        ]
        ranked = rank_waiting(crafts, desk.book)
        self.assertEqual([s.craft_id for s in ranked], ["r2", "r3", "r1"])


if __name__ == "__main__":
    unittest.main()
