import unittest

from kilnplan.fixtures import stock_profile, stock_program
from kilnplan.lookup import shelf_of
from kilnplan.report import hottest, summarize, total_hold
from kilnplan.schedule import build_schedule


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.profile = stock_profile()
        self.program = stock_program(12)
        self.schedule = build_schedule(self.profile, self.program)
        self.rows = summarize(self.schedule, self.profile)

    def test_one_row_per_segment(self):
        self.assertEqual(len(self.rows), 12)
        self.assertEqual([row["label"] for row in self.rows], self.program.labels())

    def test_rows_carry_the_shelf_mass(self):
        for row in self.rows:
            self.assertEqual(row["shelf_mass"], shelf_of(self.profile, row["shelf"]).mass)

    def test_total_hold_matches_the_program(self):
        expected = sum(segment.hold_minutes for segment in self.program.segments)
        self.assertAlmostEqual(total_hold(self.schedule), round(expected, 3), 3)

    def test_hottest_is_the_highest_peak(self):
        self.assertEqual(
            hottest(self.schedule).peak_c, max(step.peak_c for step in self.schedule)
        )


if __name__ == "__main__":
    unittest.main()
