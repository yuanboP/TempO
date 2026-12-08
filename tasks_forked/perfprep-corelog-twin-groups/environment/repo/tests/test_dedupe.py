import unittest

from stratum import dedupe, report

from tests.fixtures import IRONSTONE, LIMESTONE, SANDSTONE, SHALE, core


class DedupeTests(unittest.TestCase):
    def setUp(self):
        self.tray = [
            core("A", SANDSTONE, depth=1.0),
            core("B", {k: v * 2 for k, v in SANDSTONE.items()}, depth=2.0),
            core("C", LIMESTONE, depth=3.0),
            core("D", SANDSTONE, depth=4.0),
            core("E", SHALE, depth=5.0),
        ]

    def test_distinct_keeps_first_of_each_profile(self):
        kept = [c.core_id for c in dedupe.distinct_cores(self.tray)]
        self.assertEqual(kept, ["A", "C", "E"])

    def test_drop_repeats_only_collapses_runs(self):
        kept = [c.core_id for c in dedupe.drop_repeats(self.tray)]
        self.assertEqual(kept, ["A", "C", "D", "E"])

    def test_empty_tray(self):
        self.assertEqual(dedupe.distinct_cores([]), [])
        self.assertEqual(dedupe.drop_repeats([]), [])

    def test_blank_cores(self):
        tray = self.tray + [core("F", {}, depth=6.0)]
        self.assertEqual([c.core_id for c in dedupe.blank_cores(tray)], ["F"])

    def test_ironstone_is_its_own_profile(self):
        tray = [core("A", SANDSTONE), core("B", IRONSTONE)]
        self.assertEqual(len(dedupe.distinct_cores(tray)), 2)

    def test_log_sheet_has_one_line_per_core(self):
        self.assertEqual(len(report.log_sheet(self.tray).splitlines()), 5)

    def test_describe_matches_log_sheet(self):
        for item in self.tray:
            self.assertEqual(report.describe(item), report.log_sheet([item]))

    def test_headline(self):
        self.assertEqual(report.headline(core("A", LIMESTONE)), "calcareous")
        self.assertEqual(report.headline(core("B", SANDSTONE)), "quartzose")


if __name__ == "__main__":
    unittest.main()
