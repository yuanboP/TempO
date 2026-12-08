import unittest

from granary.panels import panel_drift, panel_extremes, panel_series, panel_summary
from granary.profiles import PROFILES, band
from granary.samples import Lot, synthetic_lot


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.lot = synthetic_lot("T", 6)

    def test_series_length(self):
        self.assertEqual(len(panel_series(self.lot, "moisture")), 6)

    def test_summary_bounds(self):
        summary = panel_summary(self.lot, "protein")
        values = panel_series(self.lot, "protein")
        self.assertEqual(summary.low, min(values))
        self.assertEqual(summary.high, max(values))
        self.assertEqual(summary.band, band(PROFILES["protein"]))

    def test_summary_of_empty_lot(self):
        summary = panel_summary(Lot("E", ()), "ash")
        self.assertEqual(summary.count, 0)
        self.assertEqual(summary.failures, ())

    def test_extremes(self):
        values = panel_series(self.lot, "ash")
        pairs = sorted(zip(values, self.lot.ids()))
        self.assertEqual(panel_extremes(self.lot, "ash"), (pairs[0][1], pairs[-1][1]))

    def test_drift_length(self):
        self.assertEqual(len(panel_drift(self.lot, "oil")), 6)


if __name__ == "__main__":
    unittest.main()
