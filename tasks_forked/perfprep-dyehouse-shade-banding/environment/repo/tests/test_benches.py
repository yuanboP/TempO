import unittest

from dyehouse import benches
from dyehouse.spectra import Bench

from .helpers import curve


class RackTests(unittest.TestCase):

    def test_normalise(self):
        self.assertEqual(benches.normalise(" d65 "), "D65")
        with self.assertRaises(KeyError):
            benches.normalise("moonlight")

    def test_bench_for_is_configured(self):
        bench = benches.bench_for("tl84")
        self.assertIsInstance(bench, Bench)
        self.assertEqual(bench.illuminant, "TL84")

    def test_leased_bench_reads_the_same(self):
        with benches.leased("D50") as first:
            one = first.lab(curve(3))
        with benches.leased("D50") as second:
            two = second.lab(curve(3))
        self.assertEqual(one, two)
        self.assertIn("D50", benches.racked())


if __name__ == "__main__":
    unittest.main()
