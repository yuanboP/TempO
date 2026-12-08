import unittest

from foundry.alloys import (
    blend,
    composition_for,
    compositions_for,
    dominant_element,
    trace_excess,
)
from foundry.bench import AssayBench, BenchIdle

COUPONS = {
    "T-1": {"Fe": 97.0, "C": 0.30, "S": 0.021},
    "T-2": {"Fe": 96.0, "Mn": 0.80, "P": 0.061},
}


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.bench = AssayBench(COUPONS)

    def test_one_coupon(self):
        self.assertEqual(composition_for(self.bench, "T-1")["C"], 0.30)

    def test_unlogged_coupon(self):
        self.assertIsNone(composition_for(self.bench, "T-9"))

    def test_many_coupons(self):
        readings = compositions_for(self.bench, ["T-1", "T-2", "T-1"])
        self.assertEqual(sorted(readings), ["T-1", "T-2"])

    def test_no_coupons(self):
        self.assertEqual(compositions_for(self.bench, []), {})

    def test_blanks_dropped(self):
        self.assertEqual(sorted(compositions_for(self.bench, ["", "T-2"])), ["T-2"])

    def test_idle_bench_refuses(self):
        with self.assertRaises(BenchIdle):
            self.bench.run_batch([])


class ArithmeticTests(unittest.TestCase):
    def test_dominant(self):
        self.assertEqual(dominant_element(COUPONS["T-1"]), "Fe")

    def test_dominant_of_nothing(self):
        self.assertIsNone(dominant_element({}))

    def test_dominant_breaks_ties_alphabetically(self):
        self.assertEqual(dominant_element({"Zn": 1.0, "Al": 1.0}), "Al")

    def test_trace_excess(self):
        self.assertEqual(trace_excess(COUPONS["T-2"], {"P": 0.05, "S": 0.04}), ["P"])

    def test_trace_excess_ignores_unlimited_elements(self):
        self.assertEqual(trace_excess(COUPONS["T-1"], {}), [])

    def test_blend(self):
        mixed = blend([{"Fe": 90.0}, {"Fe": 100.0}], [1, 3])
        self.assertAlmostEqual(mixed["Fe"], 97.5)

    def test_blend_of_nothing(self):
        self.assertEqual(blend([]), {})

    def test_blend_rejects_mismatched_weights(self):
        with self.assertRaises(ValueError):
            blend([{"Fe": 1.0}], [1, 2])


if __name__ == "__main__":
    unittest.main()
