import unittest

from assaykit.bench import Bench, BenchClosed, measure_sample
from assaykit.samples import Sample


class BenchTests(unittest.TestCase):
    def test_measure_returns_reading_for_sample_id(self):
        with Bench.open("serum-basic") as bench:
            reading = bench.measure(Sample("A1", 3.10))
        self.assertEqual(reading.sample_id, "A1")
        self.assertEqual(reading.flag, "ok")

    def test_signal_under_blank_is_low(self):
        with Bench.open("serum-basic") as bench:
            self.assertEqual(bench.measure(Sample("A2", 0.0)).flag, "low")

    def test_signal_over_curve_is_saturated(self):
        with Bench.open("serum-basic") as bench:
            self.assertEqual(bench.measure(Sample("A3", 5000.0)).flag, "saturated")

    def test_high_alert_flag(self):
        with Bench.open("serum-basic") as bench:
            reading = bench.measure(Sample("A4", 45.0))
        self.assertEqual(reading.flag, "high")

    def test_closed_bench_refuses_readings(self):
        bench = Bench.open("serum-basic")
        bench.close()
        with self.assertRaises(BenchClosed):
            bench.measure(Sample("A5", 1.0))

    def test_mapping_records_are_accepted(self):
        with Bench.open("urine-basic") as bench:
            reading = bench.measure({"sample_id": "U1", "signal": 2.0})
        self.assertEqual(reading.sample_id, "U1")

    def test_measure_sample_matches_bench(self):
        sample = Sample("A6", 7.5)
        with Bench.open("serum-basic") as bench:
            expected = bench.measure(sample)
        self.assertEqual(measure_sample(sample, "serum-basic"), expected)


if __name__ == "__main__":
    unittest.main()
