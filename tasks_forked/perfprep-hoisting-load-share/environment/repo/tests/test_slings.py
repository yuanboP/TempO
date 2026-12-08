import unittest

from liftplan.crates import Crate
from liftplan.plan import LiftPlan
from liftplan.rollup import build_rollup
from liftplan.slings import sling_for, sling_schedule, sling_tally

from tests.fixtures import sample_assembly


class SlingForTest(unittest.TestCase):
    def test_light_crate_gets_webbing(self):
        rollup = build_rollup(Crate("light", tare_kg=100.0))
        self.assertEqual(sling_for(rollup, "light"), "webbing-round")

    def test_steps_up_with_load(self):
        rollup = build_rollup(Crate("mid", tare_kg=1500.0))
        self.assertEqual(sling_for(rollup, "mid"), "chain-2t")

    def test_beyond_the_table(self):
        rollup = build_rollup(Crate("monster", tare_kg=90000.0))
        self.assertEqual(sling_for(rollup, "monster"), "spreader-bar")

    def test_uses_rolled_not_net(self):
        root = Crate("outer", tare_kg=10.0)
        root.stow(Crate("inner", tare_kg=3000.0))
        rollup = build_rollup(root)
        self.assertEqual(sling_for(rollup, "outer"), "chain-8t")


class SlingScheduleTest(unittest.TestCase):
    def test_covers_every_crate(self):
        plan = LiftPlan(sample_assembly())
        schedule = sling_schedule(plan)
        self.assertEqual(sorted(schedule),
                         ["motor-box", "skid-a", "spares", "tool-tray"])

    def test_tally(self):
        plan = LiftPlan(sample_assembly())
        self.assertEqual(sling_tally(plan), {"webbing-round": 4})


if __name__ == "__main__":
    unittest.main()
