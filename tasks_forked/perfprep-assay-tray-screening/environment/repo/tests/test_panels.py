import unittest

from assaylab.bench import Bench
from assaylab.panels import (
    compare_lots,
    families_touched,
    panel_summary,
    replicate_series,
    run_panel,
)
from assaylab.samples import Sample


TRAY = [
    Sample("A1", "lipid", 3.0),
    Sample("A2", "protein", 6.0),
    Sample("A3", "lipid", 9.0),
]


class PanelTests(unittest.TestCase):
    def test_run_panel_keeps_order(self):
        bench = Bench()
        readings = run_panel(bench, TRAY)
        self.assertEqual([r.code for r in readings], ["A1", "A2", "A3"])

    def test_summary_of_empty_panel(self):
        self.assertEqual(panel_summary([]), {"count": 0, "mean": 0.0, "peak": 0.0})

    def test_summary_values(self):
        bench = Bench()
        summary = panel_summary(run_panel(bench, TRAY))
        self.assertEqual(summary["count"], 3)
        self.assertGreaterEqual(summary["peak"], summary["mean"])

    def test_compare_lots(self):
        bench = Bench()
        out = compare_lots(bench, {"L2": TRAY[:2], "L1": TRAY})
        self.assertEqual(sorted(out), ["L1", "L2"])
        self.assertEqual(out["L1"]["count"], 3)
        self.assertEqual(families_touched(bench), ["lipid", "protein"])

    def test_replicate_series_scales_with_dilution(self):
        bench = Bench()
        series = replicate_series(bench, TRAY[0], [1.0, 2.0, 3.0])
        values = [reading.value for reading in series]
        self.assertEqual(values, sorted(values))


if __name__ == "__main__":
    unittest.main()
