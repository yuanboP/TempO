import unittest

from dyehouse import journal
from dyehouse.calibration import bench_probe, trim_drift
from dyehouse.recipes import from_card


class CalibrationTest(unittest.TestCase):
    def setUp(self):
        journal.clear()

    def test_probe_reads_the_shade(self):
        self.assertEqual(len(bench_probe("rust")), len(from_card("rust").weights))

    def test_probe_does_not_journal(self):
        bench_probe("moss")
        self.assertEqual(journal.LOT_JOURNAL, [])

    def test_drift_is_not_zero(self):
        self.assertNotEqual(trim_drift("slate"), 0.0)


if __name__ == "__main__":
    unittest.main()
