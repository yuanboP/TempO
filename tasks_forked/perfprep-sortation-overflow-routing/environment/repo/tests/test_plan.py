import unittest

from sortation import shifts
from sortation.lanes import Lane
from sortation.plan import Plan, PlanError, OverflowRule


class PlanTest(unittest.TestCase):
    def test_from_config(self):
        plan = Plan.from_config(shifts.MORNING)
        self.assertEqual([lane.id for lane in plan.lanes],
                         ["L1", "L2", "L3", "L4", "L5", "L6"])
        self.assertEqual(len(plan.overflow), 7)
        self.assertEqual(plan.lane("L3").capacity, 25)
        self.assertIsNone(plan.lane("nope"))

    def test_open_lanes_skips_closed(self):
        plan = Plan.from_config(shifts.MORNING)
        self.assertNotIn("L6", [lane.id for lane in plan.open_lanes()])

    def test_duplicate_lane_id(self):
        with self.assertRaises(PlanError):
            Plan([Lane("L1", "NW/**", 3), Lane("L1", "NE/**", 3)])

    def test_overflow_must_name_known_lane(self):
        with self.assertRaises(PlanError):
            Plan([Lane("L1", "NW/**", 3)], [OverflowRule("**", "L9")])

    def test_explain(self):
        plan = Plan.from_config(shifts.MORNING)
        found = plan.explain("NW/12/BULK")
        self.assertEqual(found["lanes"], ["L1"])
        self.assertEqual(found["overflow"], ["L2", "L5", "L5"])


if __name__ == "__main__":
    unittest.main()
