import unittest

from warproom.pieces import Piece
from warproom.reports import format_plan_table, warp_totals, widest
from warproom.runs import plan_run


PIECES = [
    Piece("P-301", "delacroix-8", (1, 2, 3, 4), (1, 2, 3), 300, 2, 1200),
    Piece("P-302", "delacroix-8", (5, 6), (1, 2), 250, 2, 800),
    Piece("P-303", "hollander-12", (1, 2, 5), (1, 4), 400, 2, 2000),
]


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.plans = plan_run(PIECES)

    def test_table_header(self):
        table = format_plan_table(self.plans)
        self.assertTrue(table.startswith("PIECE"))
        self.assertEqual(len(table.splitlines()), 4)

    def test_warp_totals(self):
        self.assertEqual(
            warp_totals(self.plans), {"delacroix-8": 1100, "hollander-12": 800}
        )

    def test_widest(self):
        self.assertEqual(
            [plan.piece_id for plan in widest(self.plans, limit=2)],
            ["P-303", "P-301"],
        )


if __name__ == "__main__":
    unittest.main()
