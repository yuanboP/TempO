import unittest

from granary.envelope import forget
from granary.lots import Lot
from granary.report import grade_mix, coverage_ratio, dry_mix, format_mix
from granary.spec import spec_from_rows


ROWS = [("feed", 50.0, 58.0), ("mill", 62.0, 68.0)]


class ReportTests(unittest.TestCase):
    def setUp(self):
        forget()
        self.spec = spec_from_rows("winter", 3, ROWS)
        self.lots = [
            Lot("A", 63.0, 10.0, 1000.0),
            Lot("B", 51.0, 10.0, 500.0),
            Lot("C", 60.0, 10.0, 250.0),
        ]

    def test_grade_mix_groups_by_label(self):
        mix = grade_mix(self.spec, self.lots)
        self.assertEqual(mix["mill"], 1000.0)
        self.assertEqual(mix["feed"], 500.0)
        self.assertEqual(mix[None], 250.0)

    def test_dry_mix_is_lighter(self):
        self.assertLess(dry_mix(self.spec, self.lots)["mill"], 1000.0)

    def test_coverage_ignores_the_gap(self):
        ratio = coverage_ratio(self.spec)
        self.assertGreater(ratio, 0.5)
        self.assertLess(ratio, 1.0)

    def test_format_mix_puts_unmatched_last(self):
        text = format_mix(grade_mix(self.spec, self.lots))
        self.assertTrue(text.strip().splitlines()[-1].startswith("unmatched"))


if __name__ == "__main__":
    unittest.main()
