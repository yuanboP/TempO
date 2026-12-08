import unittest

from orchard import hydraulics, plan as plan_mod

from .fixtures import small_block


class BuildPlanTests(unittest.TestCase):
    def setUp(self):
        self.root = small_block()
        self.plan = plan_mod.build_plan(self.root, 20.0)

    def test_plan_mirrors_the_topology(self):
        self.assertEqual(
            [segment.node.key for segment in plan_mod.segments(self.plan)],
            [node.key for node in self.root.walk()],
        )

    def test_every_segment_has_at_least_one_pulse(self):
        for segment in plan_mod.segments(self.plan):
            self.assertGreaterEqual(segment.stages, 1)

    def test_stage_counts_match_staging_module(self):
        draws = hydraulics.survey(self.root)
        for segment in plan_mod.segments(self.plan):
            from orchard import staging

            self.assertEqual(
                segment.stages, staging.stages_for(segment.node, draws, 20.0)
            )

    def test_staged_keys_are_the_split_ones(self):
        expected = [
            segment.node.key
            for segment in plan_mod.segments(self.plan)
            if segment.stages > 1
        ]
        self.assertEqual(plan_mod.staged_keys(self.plan), expected)

    def test_pulse_total_adds_up(self):
        self.assertEqual(
            plan_mod.pulse_total(self.plan),
            sum(segment.stages for segment in plan_mod.segments(self.plan)),
        )


if __name__ == "__main__":
    unittest.main()
