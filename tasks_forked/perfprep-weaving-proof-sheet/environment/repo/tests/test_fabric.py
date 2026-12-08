import unittest

from loomworks.drafts import Draft, straight_twill
from loomworks.fabric import (
    cloth_colors,
    drawdown,
    pick_face,
    pick_shed,
    warp_coverage,
)


PLAIN = Draft("plain weave", 2, (0, 1, 0, 1), ((0,), (1,)), (0, 1))


class DrawdownTests(unittest.TestCase):
    def test_row_count_follows_repeats(self):
        self.assertEqual(len(drawdown(PLAIN, repeats=3)), 6)

    def test_rows_match_single_picks(self):
        rows = drawdown(PLAIN, repeats=2)
        self.assertEqual(rows[0], pick_face(PLAIN, 0))
        self.assertEqual(rows[3], pick_face(PLAIN, 1))

    def test_twill_diagonal(self):
        draft = straight_twill(shafts=4, ends=8, picks=4)
        rows = drawdown(draft)
        self.assertEqual(rows[0][:4], (True, True, False, False))
        self.assertEqual(rows[1][:4], (False, True, True, False))


class ColorTests(unittest.TestCase):
    def test_colors_pick_warp_where_up(self):
        rows = cloth_colors(PLAIN, ["ecru"], ["indigo"], repeats=1)
        self.assertEqual(rows[0], ("ecru", "indigo", "ecru", "indigo"))

    def test_weft_advances_across_repeats(self):
        rows = cloth_colors(PLAIN, ["ecru"], ["indigo", "madder"], repeats=2)
        self.assertEqual(rows[0][1], "indigo")
        self.assertEqual(rows[1][0], "madder")


class CoverageTests(unittest.TestCase):
    def test_plain_weave_is_half(self):
        self.assertAlmostEqual(warp_coverage(PLAIN), 0.5)

    def test_single_pick_shed(self):
        self.assertEqual(pick_shed(PLAIN, 1), frozenset({1}))


if __name__ == "__main__":
    unittest.main()
