import unittest

from granary.bench import UnknownProfile, read_sample
from granary.panels import panel_series
from granary.profiles import PROFILES, within_band
from granary.reports import digest_lines, lot_digest, out_of_band, recheck_sample
from granary.samples import synthetic_lot


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.lot = synthetic_lot("T", 5)

    def test_recheck_sample(self):
        sample = self.lot.samples[1]
        self.assertEqual(
            recheck_sample(self.lot, sample.sample_id, "moisture"),
            read_sample("moisture", sample),
        )

    def test_recheck_unknown_profile(self):
        with self.assertRaises(UnknownProfile):
            recheck_sample(self.lot, self.lot.ids()[0], "starch")

    def test_out_of_band(self):
        profile = PROFILES["ash"]
        expected = [
            sample.sample_id
            for sample, value in zip(self.lot.samples, panel_series(self.lot, "ash"))
            if not within_band(profile, value)
        ]
        self.assertEqual(out_of_band(self.lot, "ash"), expected)

    def test_lot_digest(self):
        digest = lot_digest(self.lot, ["moisture", "oil"])
        self.assertEqual(list(digest.panels), ["moisture", "oil"])
        self.assertEqual(digest.panels["moisture"].count, 5)

    def test_digest_lines(self):
        lines = digest_lines(lot_digest(self.lot, ["protein"]))
        self.assertEqual(lines[0], "lot T")
        self.assertEqual(len(lines), 2)


if __name__ == "__main__":
    unittest.main()
