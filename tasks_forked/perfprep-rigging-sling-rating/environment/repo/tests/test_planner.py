import unittest

from riggingplan import Bar, Pick, check_leg, plan, walk, yard_stock

from fixtures import sample_rig, wide_rig


class PlanShapeTest(unittest.TestCase):
    def setUp(self):
        self.rig = sample_rig()
        self.plan = plan(self.rig, yard_stock())

    def test_one_entry_per_point(self):
        self.assertEqual(len(self.plan), len(list(walk(self.rig))))

    def test_entries_are_in_walk_order(self):
        self.assertEqual(
            [e.tag for e in self.plan.entries], [n.tag for n in walk(self.rig)]
        )

    def test_depths_follow_the_tree(self):
        self.assertEqual([e.depth for e in self.plan.entries], [0, 1, 2, 2, 1])

    def test_entry_load_is_the_suspended_load(self):
        self.assertEqual(self.plan.by_tag("B0").load_kg, 1900.0)
        self.assertEqual(self.plan.by_tag("B1").load_kg, 640.0)
        self.assertEqual(self.plan.by_tag("P3").load_kg, 1200.0)

    def test_picks_get_a_sling_for_their_own_mass(self):
        self.assertEqual(self.plan.by_tag("P1").sling_code, "SL-050")
        self.assertEqual(self.plan.by_tag("P2").sling_code, "SL-050")
        self.assertEqual(self.plan.by_tag("P3").sling_code, "SL-200")

    def test_uneven_bar_is_flagged(self):
        self.assertEqual(self.plan.by_tag("B0").flags, ("unbalanced",))
        self.assertEqual(self.plan.by_tag("B1").flags, ())
        self.assertEqual(len(self.plan.flagged()), 1)


class WideRigTest(unittest.TestCase):
    def test_every_point_is_planned(self):
        rig = wide_rig()
        result = plan(rig, yard_stock())
        self.assertEqual(len(result), 40)
        self.assertEqual(result.by_tag("B0").load_kg, 27 * 120.0 + 13 * 40.0)

    def test_no_point_is_flagged(self):
        result = plan(wide_rig(), yard_stock())
        self.assertEqual(result.flagged(), ())


class LimitsTest(unittest.TestCase):
    def test_lone_leg_audit_needs_no_plan(self):
        twins = Bar("B1", 40.0, [Pick("P1", 300.0), Pick("P2", 300.0)])
        self.assertEqual(check_leg(twins), ())

    def test_overloaded_bar_is_flagged(self):
        bar = Bar("BX", 100.0, [Pick("PX", 9500.0)])
        self.assertEqual(check_leg(bar), ("over-capacity",))


if __name__ == "__main__":
    unittest.main()
