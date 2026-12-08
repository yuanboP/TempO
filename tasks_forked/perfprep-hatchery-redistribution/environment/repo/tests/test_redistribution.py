import unittest

from alevin.redistribution import (
    Move,
    RedistributionPlan,
    books_touched,
    entry_for_move,
    plan_redistribution,
    plan_summary,
)

from .support import build_facility


class PlanTest(unittest.TestCase):
    def test_plan_moves_stock_away_from_full_tanks(self):
        facility = build_facility(per_hall=4, capacity=600)
        plan = plan_redistribution(facility, target_fill=0.5)
        self.assertTrue(len(plan) > 0)
        for move in plan:
            self.assertTrue(move.count > 0)
            self.assertNotEqual(move.source, move.destination)

    def test_volume_and_touched(self):
        plan = RedistributionPlan(
            [Move("north-24", "N-01", "S-01", 20), Move("north-24", "N-02", "S-01", 5)]
        )
        self.assertEqual(plan.volume(), 25)
        self.assertEqual(plan.touched(), ["N-01", "S-01", "N-02"])

    def test_summary_is_per_hall(self):
        facility = build_facility()
        plan = RedistributionPlan(
            [Move("north-24", "N-01", "S-01", 20), Move("north-24", "N-02", "W-01", 5)]
        )
        self.assertEqual(plan_summary(facility, plan), {"south": 20, "weir": 5})

    def test_books_touched(self):
        facility = build_facility()
        plan = RedistributionPlan(
            [Move("north-24", "N-01", "S-01", 20), Move("north-24", "N-02", "W-01", 5)]
        )
        self.assertEqual(books_touched(facility, plan), ["BK-SOUTH", "BK-WEIR"])

    def test_entry_for_move(self):
        facility = build_facility()
        entry = entry_for_move(
            facility, Move("north-24", "N-01", "W-02", 12), "rhona"
        )
        self.assertEqual(entry.book, "BK-WEIR")
        self.assertEqual(entry.count, 12)
        self.assertEqual(entry.operator, "rhona")


if __name__ == "__main__":
    unittest.main()
