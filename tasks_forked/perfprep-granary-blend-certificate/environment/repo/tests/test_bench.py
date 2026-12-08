import unittest

from granary.bench import UnknownProfile, open_bench, read_sample, resolve
from granary.samples import synthetic_lot


class BenchRoomTests(unittest.TestCase):
    def setUp(self):
        self.lot = synthetic_lot("T", 4)

    def test_resolve_unknown(self):
        with self.assertRaises(UnknownProfile):
            resolve("starch")

    def test_open_bench_shuts(self):
        with open_bench("moisture") as bench:
            self.assertFalse(bench.is_shut)
        self.assertTrue(bench.is_shut)

    def test_read_sample_matches_bench(self):
        sample = self.lot.samples[2]
        with open_bench("oil") as bench:
            direct = bench.read(sample)
        self.assertEqual(read_sample("oil", sample), direct)


if __name__ == "__main__":
    unittest.main()
