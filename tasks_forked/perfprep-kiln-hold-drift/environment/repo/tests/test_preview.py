import unittest

from kilnplan.fixtures import stock_profile, stock_program
from kilnplan.preview import preview_rows, preview_totals
from kilnplan.response import compile_response


class PreviewTest(unittest.TestCase):
    def setUp(self):
        self.profile = stock_profile()
        self.program = stock_program(8)
        self.table = compile_response(self.profile)

    def test_settle_follows_the_shelf_lag(self):
        rows = preview_rows(self.profile, self.program)
        for row, segment in zip(rows, self.program.segments):
            expected = round(segment.hold_minutes * self.table.lag[segment.shelf], 3)
            self.assertEqual(row["settle"], expected)

    def test_totals_sum_the_rows(self):
        rows = preview_rows(self.profile, self.program)
        totals = preview_totals(self.profile, self.program)
        self.assertAlmostEqual(totals["settle"], round(sum(r["settle"] for r in rows), 3), 3)


if __name__ == "__main__":
    unittest.main()
