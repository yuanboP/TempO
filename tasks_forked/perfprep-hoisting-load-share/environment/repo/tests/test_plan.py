import unittest

from liftplan.crates import Crate
from liftplan.plan import LiftPlan

from tests.fixtures import sample_assembly


class LiftPlanTest(unittest.TestCase):
    def setUp(self):
        self.plan = LiftPlan(sample_assembly(), rig_capacity_kg=800.0)

    def test_gross(self):
        self.assertEqual(self.plan.gross_kg(), 500.0)

    def test_headroom(self):
        self.assertEqual(self.plan.headroom_kg(), 300.0)
        self.assertFalse(self.plan.over_capacity())

    def test_over_capacity(self):
        tight = LiftPlan(sample_assembly(), rig_capacity_kg=200.0)
        self.assertTrue(tight.over_capacity())

    def test_crates_are_pre_order(self):
        self.assertEqual([c.tag for c in self.plan.crates()],
                         ["skid-a", "motor-box", "spares", "tool-tray"])

    def test_deepest(self):
        self.assertEqual(self.plan.deepest(), 2)

    def test_rollup_is_stable(self):
        self.assertIs(self.plan.rollup, self.plan.rollup)

    def test_single_crate_plan(self):
        plan = LiftPlan(Crate("solo", tare_kg=12.0))
        self.assertEqual(plan.gross_kg(), 12.0)
        self.assertEqual(plan.deepest(), 0)


if __name__ == "__main__":
    unittest.main()
