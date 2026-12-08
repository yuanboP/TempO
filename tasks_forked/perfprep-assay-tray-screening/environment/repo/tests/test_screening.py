import unittest

from assaylab.api import describe_sample, measure_one
from assaylab.samples import Sample, parse_sample
from assaylab.screening import DEFAULT_THRESHOLD, ScreenReport, screen_one


class ScreeningTests(unittest.TestCase):
    def test_screen_one_flags_high_signal(self):
        result = screen_one(Sample("A1", "protein", 20.0))
        self.assertTrue(result.flagged)

    def test_screen_one_clears_low_signal(self):
        result = screen_one(Sample("A2", "salt", 1.0))
        self.assertFalse(result.flagged)

    def test_threshold_is_inclusive(self):
        sample = Sample("A3", "lipid", 5.0)
        value = measure_one(sample).value
        self.assertTrue(screen_one(sample, value).flagged)

    def test_default_threshold_is_used(self):
        sample = Sample("A4", "lipid", 8.0)
        self.assertEqual(
            screen_one(sample).flagged,
            screen_one(sample, DEFAULT_THRESHOLD).flagged,
        )

    def test_report_partitions_results(self):
        low = screen_one(Sample("A5", "salt", 1.0))
        high = screen_one(Sample("A6", "protein", 20.0))
        report = ScreenReport((low, high))
        self.assertEqual(report.total, 2)
        self.assertEqual(report.flagged, (high,))
        self.assertEqual(report.clear, (low,))

    def test_describe_sample(self):
        text = describe_sample(parse_sample("A7, lipid, 4.0"))
        self.assertTrue(text.startswith("A7/lipid -> "))


if __name__ == "__main__":
    unittest.main()
