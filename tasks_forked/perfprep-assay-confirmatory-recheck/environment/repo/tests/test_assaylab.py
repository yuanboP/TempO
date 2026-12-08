"""Tests for assaylab."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from assaylab import bands, curves, fixtures, grading, intake, matrix, reports, standards


class StandardsTest(unittest.TestCase):
    def test_bench_ids(self):
        self.assertEqual(standards.bench_ids(), ["bench-a", "bench-b", "bench-c"])

    def test_points_cover_every_level(self):
        points = standards.raw_points("bench-a")
        self.assertEqual(len(points), 4 * len(standards.levels()))

    def test_unknown_bench(self):
        with self.assertRaises(standards.UnknownBench):
            standards.raw_points("bench-z")


class CurveTest(unittest.TestCase):
    def test_round_trip(self):
        compiled = curves.compile_curves("bench-a")
        for analyte, curve in compiled.items():
            self.assertAlmostEqual(curve.concentration(curve.signal(12.0)), 12.0, places=6)

    def test_floor(self):
        curve = curves.Curve("alt", 4.0, 5.0)
        self.assertEqual(curve.concentration(-100.0), 0.0)

    def test_table(self):
        table = curves.curve_table(curves.compile_curves("bench-b"))
        self.assertEqual([row["analyte"] for row in table], bands.banded_analytes())


class BandTest(unittest.TestCase):
    def test_placement(self):
        self.assertEqual(bands.band_for("alt", 5.0), "low")
        self.assertEqual(bands.band_for("alt", 30.0), "normal")
        self.assertEqual(bands.band_for("alt", 90.0), "high")

    def test_unbanded(self):
        self.assertEqual(bands.band_for("mystery", 1.0), bands.UNBANDED)


class GradingTest(unittest.TestCase):
    def setUp(self):
        self.samples = fixtures.demo_run()

    def test_run_matches_sample_by_sample(self):
        run = grading.grade_run(self.samples, "bench-a")
        one_by_one = [grading.grade_sample(s, "bench-a") for s in self.samples]
        self.assertEqual(run, one_by_one)

    def test_dilution_scales(self):
        plain = grading.grade_sample(self.samples[0], "bench-a")
        doubled = grading.grade_sample(self.samples[0], "bench-a", 2.0)
        for analyte, value in plain["values"].items():
            self.assertAlmostEqual(doubled["values"][analyte], value * 2.0, places=5)

    def test_grade_with_is_the_same(self):
        compiled = curves.compile_curves("bench-a")
        self.assertEqual(
            grading.grade_with(self.samples[2], compiled, 5.0),
            grading.grade_sample(self.samples[2], "bench-a", 5.0),
        )


class MatrixTest(unittest.TestCase):
    def test_factors(self):
        self.assertEqual(matrix.confirm_factor("urine"), 5.0)
        self.assertEqual(matrix.confirm_factor("saline"), 1.0)
        self.assertEqual(matrix.confirm_factor("nonesuch"), 1.0)


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.samples = fixtures.demo_run()

    def test_summary_counts(self):
        summary = reports.run_summary(self.samples, "bench-a")
        self.assertEqual(sorted(summary), bands.banded_analytes())
        for rows in summary.values():
            self.assertEqual(sum(rows.values()), len(self.samples))

    def test_rollup_ids(self):
        rollup = reports.band_rollup(self.samples, "bench-a")
        self.assertEqual(sorted(rollup), sorted(reports.BAND_ORDER))

    def test_recovery_audit(self):
        rows = reports.recovery_audit(self.samples, "bench-a")
        self.assertEqual([r["sample_id"] for r in rows], [s["sample_id"] for s in self.samples])
        for row in rows:
            self.assertGreaterEqual(row["recovery"], 0.0)

    def test_worklist_is_a_subset(self):
        ids = set(s["sample_id"] for s in self.samples)
        self.assertTrue(set(reports.worklist(self.samples, "bench-a")) <= ids)


class IntakeTest(unittest.TestCase):
    def test_bench_check(self):
        sample = fixtures.demo_run(1)[0]
        checked = intake.bench_check(sample, "bench-a")
        self.assertEqual(checked["sample_id"], sample["sample_id"])
        self.assertTrue(intake.accept(sample))

    def test_reject_empty(self):
        self.assertFalse(intake.accept({"sample_id": "", "readings": {}}))


if __name__ == "__main__":
    unittest.main()
