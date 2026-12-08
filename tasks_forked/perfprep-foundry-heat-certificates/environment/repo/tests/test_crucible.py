import unittest

from crucible import SampleBench, Spectrometer, SpecBook, heat_from_ids
from crucible.bench import UnknownSample
from crucible.blending import mean_composition, plan_blend
from crucible.certificates import Certificate, CertificateRow, render, row_for
from crucible.grading import grade_heat
from crucible.recalibrate import drift_against_reference, drift_is_acceptable
from crucible.specs import deviations, within_spec, worst_deviation

GRADES = {
    "A36": {"C": (0.10, 0.30), "Mn": (0.60, 1.20), "Si": (0.10, 0.40)},
    "316L": {"C": (0.00, 0.03), "Cr": (16.0, 18.0), "Ni": (10.0, 14.0)},
}


def build_bench():
    bench = SampleBench()
    bench.seat("B-001", {"C": 0.20, "Mn": 0.90, "Si": 0.25, "Cr": 0.1, "Ni": 0.1})
    bench.seat("B-002", {"C": 0.45, "Mn": 0.90, "Si": 0.25, "Cr": 0.1, "Ni": 0.1})
    bench.seat("B-003", {"C": 0.15, "Mn": 0.30, "Si": 0.25, "Cr": 0.1, "Ni": 0.1})
    bench.seat("REF-1", {"C": 0.20, "Mn": 1.00, "Si": 0.20, "Cr": 0.0, "Ni": 0.0})
    return bench


class SpecTests(unittest.TestCase):
    def test_inside_window_is_zero(self):
        devs = deviations({"C": 0.20, "Mn": 0.90, "Si": 0.25}, GRADES["A36"])
        self.assertEqual(devs, {"C": 0.0, "Mn": 0.0, "Si": 0.0})
        self.assertTrue(within_spec(devs))

    def test_outside_window_is_signed(self):
        devs = deviations({"C": 0.45, "Mn": 0.30, "Si": 0.25}, GRADES["A36"])
        self.assertEqual(devs["C"], 0.15)
        self.assertEqual(devs["Mn"], -0.3)
        self.assertFalse(within_spec(devs))
        self.assertAlmostEqual(worst_deviation(devs), 0.3)


class SpectrometerTests(unittest.TestCase):
    def test_read_many_orders_and_dedupes(self):
        spectro = Spectrometer(build_bench())
        readings = spectro.read_many(["B-002", "B-001", "B-002"])
        self.assertEqual(sorted(readings), ["B-001", "B-002"])
        self.assertAlmostEqual(readings["B-002"]["C"], 0.45)

    def test_read_many_empty(self):
        self.assertEqual(Spectrometer(build_bench()).read_many([]), {})

    def test_unknown_sample(self):
        spectro = Spectrometer(build_bench())
        with self.assertRaises(UnknownSample):
            spectro.read_many(["B-001", "NOPE"])
        with self.assertRaises(UnknownSample):
            spectro.read_one("NOPE")

    def test_read_one(self):
        spectro = Spectrometer(build_bench())
        self.assertAlmostEqual(spectro.read_one("B-001")["Mn"], 0.90)


class GradingTests(unittest.TestCase):
    def test_grade_heat_lists_failures(self):
        spectro = Spectrometer(build_bench())
        heat = heat_from_ids("H-77", "A36", ["B-001", "B-002", "B-003"])
        result = grade_heat(SpecBook(GRADES), spectro, heat)
        self.assertEqual(result.sampled, 3)
        self.assertEqual(result.failures, ("B-002", "B-003"))
        self.assertFalse(result.clean)

    def test_clean_heat(self):
        spectro = Spectrometer(build_bench())
        heat = heat_from_ids("H-78", "A36", ["B-001"])
        self.assertTrue(grade_heat(SpecBook(GRADES), spectro, heat).clean)


class BlendingTests(unittest.TestCase):
    def test_mean_composition(self):
        spectro = Spectrometer(build_bench())
        mean = mean_composition(spectro, ["B-001", "B-003"])
        self.assertAlmostEqual(mean["C"], 0.175)
        self.assertAlmostEqual(mean["Mn"], 0.6)

    def test_plan_blend_adds_up_to_low_limit(self):
        spectro = Spectrometer(build_bench())
        heat = heat_from_ids("H-79", "A36", ["B-001", "B-003"])
        plan = plan_blend(SpecBook(GRADES), spectro, heat, "A36")
        self.assertEqual(plan.target_grade, "A36")
        self.assertAlmostEqual(plan.additions["Mn"], 0.0)
        self.assertAlmostEqual(plan.additions["C"], 0.0)


class RecalibrateTests(unittest.TestCase):
    def test_drift(self):
        spectro = Spectrometer(build_bench())
        drift = drift_against_reference(spectro, "REF-1", {"C": 0.20, "Mn": 1.00})
        self.assertEqual(drift, {"C": 0.0, "Mn": 0.0})
        self.assertTrue(drift_is_acceptable(drift))


class CertificateTests(unittest.TestCase):
    def test_row_and_render(self):
        heat = heat_from_ids("H-80", "A36", ["B-001", "B-002"])
        spectro = Spectrometer(build_bench())
        spec = SpecBook(GRADES).for_grade("A36")
        readings = spectro.read_many(heat.sample_ids())
        rows = tuple(row_for(s, readings[s.sample_id], spec) for s in heat.samples)
        cert = Certificate("H-80", "A36", rows)
        self.assertFalse(cert.accepted)
        self.assertEqual(len(cert.failing_rows()), 1)
        text = render(cert)
        self.assertIn("CERT H-80 grade=A36", text)
        self.assertIn("B-002 pos=1 out-of-spec worst=0.1500", text)
        self.assertTrue(text.endswith("REJECTED"))

    def test_row_type(self):
        row = CertificateRow("B-001", 0, {"C": 0.0}, "in-spec")
        self.assertEqual(row.position, 0)


if __name__ == "__main__":
    unittest.main()
