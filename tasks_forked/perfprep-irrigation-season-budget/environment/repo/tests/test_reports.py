import unittest

from dripline import controller, plans, reports, validation
from dripline.source import ScheduleSource

TEXT = """
zone north-lawn
  every mon,wed,fri at 06:00 for 25m
  every sat at 19:30 for 40m soak 4
zone hedge-row
  every tue,thu at 05:45 for 15m
zone orchard
  every mon at 06:10 for 30m
"""


class ReportTests(unittest.TestCase):
    def setUp(self):
        plans.clear_plans()
        self.source = ScheduleSource("spring", TEXT, revision=3)

    def test_valve_summary(self):
        self.assertEqual(
            reports.valve_summary(self.source),
            {"north-lawn": 115, "hedge-row": 30, "orchard": 30},
        )

    def test_pulse_counts(self):
        self.assertEqual(
            reports.pulse_counts(self.source),
            {"north-lawn": 7, "hedge-row": 2, "orchard": 1},
        )

    def test_busiest_day(self):
        self.assertEqual(reports.busiest_day(self.source), "mon")

    def test_litres_on(self):
        self.assertEqual(reports.litres_on(self.source, "tue"), round(15 * 2.25, 2))

    def test_day_sheet(self):
        self.assertEqual(
            reports.day_sheet(self.source, "mon"),
            ["06:00  north-lawn  25m", "06:10  orchard  30m"],
        )

    def test_plan_is_reused_across_reports(self):
        reports.valve_summary(self.source)
        reports.busiest_day(self.source)
        self.assertEqual(plans.cached_keys(), [("spring", 3)])

    def test_new_revision_gets_its_own_plan(self):
        reports.valve_summary(self.source)
        reports.valve_summary(ScheduleSource("spring", TEXT, revision=4))
        self.assertEqual(len(plans.cached_keys()), 2)


class ControllerTests(unittest.TestCase):
    def setUp(self):
        plans.clear_plans()
        self.source = ScheduleSource("spring", TEXT)

    def test_run_order(self):
        self.assertEqual(controller.run_order(self.source, "mon"), ["north-lawn", "orchard"])

    def test_open_at(self):
        self.assertEqual(controller.open_at(self.source, "mon", 6 * 60 + 15), ["north-lawn", "orchard"])

    def test_overlaps(self):
        self.assertEqual(controller.overlaps(self.source, "mon"), [("north-lawn", "orchard")])

    def test_over_pressure_is_empty(self):
        self.assertEqual(controller.over_pressure(self.source, "mon"), [])


class ValidationTests(unittest.TestCase):
    def test_audit_clean(self):
        self.assertEqual(validation.audit(ScheduleSource("spring", TEXT)), [])

    def test_audit_flags_midnight_wrap(self):
        bad = ScheduleSource("late", "zone x\n  every mon at 23:50 for 30m\n")
        self.assertEqual(len(validation.audit(bad)), 1)

    def test_unknown_zone(self):
        source = ScheduleSource("spring", TEXT)
        self.assertEqual(validation.check_zone_known(source, "orchard"), [])
        self.assertEqual(len(validation.check_zone_known(source, "roof")), 1)


if __name__ == "__main__":
    unittest.main()
