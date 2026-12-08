import unittest

from granary.instruments import Bench, BenchNotReady
from granary.profiles import PROFILES
from granary.samples import synthetic_lot


class BenchTests(unittest.TestCase):
    def setUp(self):
        self.lot = synthetic_lot("T", 3)

    def test_read_before_trim_raises(self):
        bench = Bench(PROFILES["moisture"])
        with self.assertRaises(BenchNotReady):
            bench.read(self.lot.samples[0])

    def test_read_after_shut_raises(self):
        bench = Bench(PROFILES["moisture"])
        bench.calibrate()
        bench.shut()
        with self.assertRaises(BenchNotReady):
            bench.read(self.lot.samples[0])

    def test_trim_is_repeatable(self):
        first = Bench(PROFILES["ash"]).calibrate()
        second = Bench(PROFILES["ash"]).calibrate()
        self.assertEqual(first, second)

    def test_read_counts_reads(self):
        bench = Bench(PROFILES["protein"])
        bench.calibrate()
        for sample in self.lot.samples:
            bench.read(sample)
        self.assertEqual(bench.reads, 3)


if __name__ == "__main__":
    unittest.main()
