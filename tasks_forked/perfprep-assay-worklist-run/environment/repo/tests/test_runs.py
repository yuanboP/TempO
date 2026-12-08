import unittest

from assaykit.runs import run_batch, run_replicates, screen_controls
from assaykit.samples import Sample

TRAY = [
    Sample("T1", 0.42),
    Sample("T2", 3.10),
    Sample("T3", 0.00),
    Sample("T4", 9000.0),
]


class RunTests(unittest.TestCase):
    def test_batch_keeps_tray_order(self):
        readings = run_batch(TRAY, "serum-basic")
        self.assertEqual([r.sample_id for r in readings], ["T1", "T2", "T3", "T4"])

    def test_replicates_agree(self):
        readings = run_replicates(Sample("R1", 5.0), "serum-basic", 4)
        self.assertEqual(len(readings), 4)
        self.assertEqual(len(set(readings)), 1)

    def test_replicates_reject_zero(self):
        with self.assertRaises(ValueError):
            run_replicates(Sample("R1", 5.0), "serum-basic", 0)

    def test_screen_controls_reports_only_flagged(self):
        flagged = screen_controls(TRAY, "serum-basic")
        self.assertEqual([r.sample_id for r in flagged], ["T3", "T4"])


if __name__ == "__main__":
    unittest.main()
