import unittest

from warproom.pieces import Piece
from warproom.runs import dressing_order, loom_load, plan_run, run_summary


PIECES = [
    Piece("P-201", "delacroix-8", (1, 2, 3, 4), (1, 2, 3), 300, 2, 1200),
    Piece("P-202", "hollander-12", (1, 2, 5, 9), (1, 4, 7), 400, 2, 2400),
    Piece("P-203", "vosges-4", (1, 2), (1, 2), 200, 2, 600),
]


class RunTests(unittest.TestCase):
    def test_plan_run_length(self):
        self.assertEqual(len(plan_run(PIECES)), 3)

    def test_run_summary(self):
        summary = run_summary(PIECES)
        self.assertEqual(summary["pieces"], 3)
        self.assertEqual(summary["warp_ends"], 1800)
        self.assertEqual(summary["reed_dents"], 900)
        self.assertEqual(summary["picks"], 4200)

    def test_dressing_order(self):
        self.assertEqual(dressing_order(PIECES), ["P-202", "P-201", "P-203"])

    def test_loom_load(self):
        self.assertEqual(
            loom_load(PIECES),
            {"delacroix-8": 1, "hollander-12": 1, "vosges-4": 1},
        )


if __name__ == "__main__":
    unittest.main()
