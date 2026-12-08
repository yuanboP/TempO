import unittest

from assaylab.bench import Bench
from assaylab.config import LabConfig, MethodLimits
from assaylab.panels import method_coverage, replicate_study, run_panel, screen_series
from assaylab.samples import Sample, group_by_method


class PanelTest(unittest.TestCase):
    def setUp(self):
        self.config = LabConfig(
            limits={"uv": MethodLimits(0.0, 0.5), "ir": MethodLimits(0.0, 1.2)}
        )
        self.bench = Bench(self.config)
        self.samples = [
            Sample("P1", "uv", 0.10),
            Sample("P2", "ir", 0.20),
            Sample("P3", "uv", 0.90, 2.0),
        ]

    def test_run_panel_preserves_order(self):
        readings = run_panel(self.bench, self.samples)
        self.assertEqual([r.sample_id for r in readings], ["P1", "P2", "P3"])

    def test_screen_series_flags_out_of_window(self):
        flagged = screen_series(self.bench, self.samples)
        self.assertEqual([r.sample_id for r in flagged], ["P3"])

    def test_replicate_study_is_stable(self):
        study = replicate_study(self.bench, self.samples[0], 4)
        self.assertEqual(study["min"], study["max"])
        self.assertEqual(study["sample_id"], "P1")

    def test_method_coverage_counts_members(self):
        self.assertEqual(method_coverage(self.bench, self.samples), {"ir": 1, "uv": 2})

    def test_group_by_method_keeps_arrival_order(self):
        buckets = group_by_method(self.samples)
        self.assertEqual([s.sample_id for s in buckets["uv"]], ["P1", "P3"])


if __name__ == "__main__":
    unittest.main()
