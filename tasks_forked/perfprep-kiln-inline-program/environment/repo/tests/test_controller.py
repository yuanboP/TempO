import unittest

from kilnworks import report
from kilnworks.controller import KilnController
from kilnworks.library import ProgramLibrary, UnknownProgram, default_library
from kilnworks.plans import Plan


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.shelf = default_library()
        self.kiln = KilnController(self.shelf)

    def test_plan_is_a_plan(self):
        plan = self.kiln.plan("glaze-6")
        self.assertIsInstance(plan, Plan)
        self.assertAlmostEqual(plan.peak_c, 1222.0)
        self.assertAlmostEqual(plan.hold_minutes, 20.0)

    def test_plan_is_stable(self):
        self.assertEqual(self.kiln.plan("glaze-6"), self.kiln.plan("glaze-6"))

    def test_duration_matches_curve(self):
        name = "bisque-04"
        self.assertAlmostEqual(
            self.kiln.duration_minutes(name), self.kiln.curve_points(name)[-1][0], 3
        )

    def test_step_count(self):
        self.assertEqual(self.kiln.step_count("glaze-6"), 4)
        self.assertEqual(self.kiln.step_count("anneal-thick"), 11)

    def test_schedule_order(self):
        plans = self.kiln.schedule(["glaze-6", "bisque-04"])
        self.assertEqual(len(plans), 2)
        self.assertGreater(plans[0].peak_c, plans[1].peak_c)

    def test_warmest(self):
        self.assertEqual(self.kiln.warmest(self.shelf.names()), "glaze-6")

    def test_compare(self):
        delta = self.kiln.compare("bisque-04", "glaze-6")
        self.assertAlmostEqual(delta["peak_delta_c"], 159.0)
        self.assertIn("minutes_delta", delta)

    def test_shelf_hours(self):
        hours = self.kiln.shelf_hours("glass")
        self.assertAlmostEqual(hours, self.kiln.duration_minutes("anneal-thick") / 60.0, 3)

    def test_forget_keeps_results(self):
        before = self.kiln.plan("glaze-6")
        self.kiln.forget()
        self.assertEqual(before, self.kiln.plan("glaze-6"))

    def test_unknown_name(self):
        with self.assertRaises(UnknownProgram):
            self.kiln.plan("missing")

    def test_energy_is_positive(self):
        self.assertGreater(self.kiln.plan("glaze-6").energy_kwh, 0.0)

    def test_late_registration_is_visible(self):
        self.shelf.register("quick", "ramp 200 200")
        self.assertAlmostEqual(self.kiln.peak_for("quick"), 200.0)

    def test_report_sheet(self):
        sheet = report.sheet(self.kiln.plan("glaze-6"))
        self.assertIn("peak 1222.0C", sheet)
        self.assertEqual(len(sheet.splitlines()), 5)

    def test_run_sheet(self):
        text = report.run_sheet(self.kiln.schedule(["glaze-6", "bisque-04"]))
        self.assertIn("\n\n", text)

    def test_empty_library(self):
        kiln = KilnController(ProgramLibrary())
        self.assertEqual(kiln.schedule([]), [])


if __name__ == "__main__":
    unittest.main()
