import unittest

from glasshouse import schedules
from glasshouse.controller import Controller
from glasshouse.estate import build_registry
from glasshouse.readings import dampest, summarise


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.controller = Controller(build_registry())

    def tearDown(self):
        self.controller.shutdown()

    def test_run_cycle_skips_dormant(self):
        results = schedules.run_cycle(self.controller, "north-range")
        self.assertEqual(len(results), 30)
        self.assertTrue(all(r.position == 100 for r in results))

    def test_run_cycle_on_sleeping_bed(self):
        self.assertEqual(schedules.run_cycle(self.controller, "cold-frame"), [])

    def test_flush_bed_includes_dormant(self):
        shut = schedules.flush_bed(self.controller, "north-range")
        self.assertEqual(len(shut), 33)

    def test_stagger(self):
        opened = schedules.stagger(self.controller, ["z001", "z002"], 20)
        self.assertEqual(opened, ["z001", "z002"])

    def test_summaries(self):
        results = schedules.run_cycle(self.controller, "south-house")
        self.assertIn("zones", summarise(results))
        self.assertIsNotNone(dampest(results))
        self.assertIsNone(dampest([]))


if __name__ == "__main__":
    unittest.main()
