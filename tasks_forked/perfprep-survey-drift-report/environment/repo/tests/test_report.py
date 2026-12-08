import unittest

from cartogram.audit import audited_weight, missing_tags, weight_audit
from cartogram.model import Parcel, Sheet
from cartogram.report import band_of, coverage_report, heaviest_in_band, overlap_report


SHEET = Sheet.of(
    "r1",
    [
        Parcel("PL-1", "arable", 40),
        Parcel("PL-2", "timber", 12),
        Parcel("PL-3", "arable", 8),
        Parcel("PL-4", "wetland", 55),
    ],
)


class ReportTest(unittest.TestCase):
    def test_coverage(self):
        self.assertEqual(
            coverage_report(SHEET, ["PL-1", "PL-3", "PL-2", "PL-9"]),
            {"arable": 48, "timber": 12},
        )

    def test_overlap(self):
        other = Sheet.of("r2", [Parcel("PL-2", "timber", 12), Parcel("PL-7", "fallow", 3)])
        self.assertEqual(overlap_report(SHEET, other), {"kept": ["PL-2"], "fresh": ["PL-7"]})

    def test_heaviest_in_band(self):
        self.assertEqual(heaviest_in_band(SHEET, "arable"), "PL-1")
        self.assertIsNone(heaviest_in_band(SHEET, "pasture"))

    def test_band_of(self):
        self.assertEqual(band_of(SHEET, "PL-4"), "wetland")
        self.assertIsNone(band_of(SHEET, "PL-8"))


class AuditTest(unittest.TestCase):
    def test_weight_audit(self):
        self.assertEqual(weight_audit(SHEET, {"PL-1": 40, "PL-2": 5, "PL-9": 1}), ["PL-2", "PL-9"])

    def test_missing_tags(self):
        self.assertEqual(missing_tags(SHEET, ["PL-1", "PL-6"]), ["PL-6"])

    def test_audited_weight(self):
        self.assertEqual(audited_weight(SHEET, ["PL-1", "PL-2", "PL-9"]), 52)


if __name__ == "__main__":
    unittest.main()
