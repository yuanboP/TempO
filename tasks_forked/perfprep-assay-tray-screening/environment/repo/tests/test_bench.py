import unittest

from assaylab.bench import Bench
from assaylab.samples import Sample


class BenchTests(unittest.TestCase):
    def test_measure_returns_reading(self):
        bench = Bench()
        reading = bench.measure(Sample("A1", "protein", 5.0))
        self.assertEqual(reading.code, "A1")
        self.assertEqual(reading.family, "protein")
        self.assertGreater(reading.value, 0.0)

    def test_same_family_gives_same_channel(self):
        bench = Bench()
        first = bench.channel_for("salt")
        second = bench.channel_for("salt")
        self.assertIs(first, second)

    def test_families_tracks_what_was_touched(self):
        bench = Bench()
        bench.measure(Sample("A1", "protein", 5.0))
        bench.measure(Sample("A2", "lipid", 5.0))
        bench.measure(Sample("A3", "protein", 6.0))
        self.assertEqual(bench.families(), ["lipid", "protein"])

    def test_release_clears_the_bench(self):
        with Bench() as bench:
            bench.measure(Sample("A1", "sugar", 2.0))
            self.assertEqual(bench.families(), ["sugar"])
        self.assertEqual(bench.families(), [])


if __name__ == "__main__":
    unittest.main()
