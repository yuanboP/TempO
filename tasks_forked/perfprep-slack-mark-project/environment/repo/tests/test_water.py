import unittest

from tidegate.plan import roster
from tidegate.keep import raise_paddle
from tidegate.stock import pocket_creek, west_marsh
from tidegate.water import gauge_at, log_reading, reach_sum


class WaterTests(unittest.TestCase):
    def test_gauge_is_reach_plus_opening(self):
        yard = west_marsh()
        paddle = roster(yard)[0]
        base = gauge_at(yard, paddle)
        self.assertEqual(base, paddle.culvert.reach)
        raise_paddle(yard, paddle, 3)
        self.assertEqual(gauge_at(yard, paddle), paddle.culvert.reach + 3)

    def test_log_reading_names_the_culvert(self):
        yard = west_marsh()
        paddle = roster(yard)[4]
        row = log_reading(yard, paddle)
        self.assertEqual(row["culvert"], "south-barrel")
        self.assertEqual(row["reach"], paddle.culvert.reach)

    def test_reach_sum_counts_each_culvert_once(self):
        yard = west_marsh()
        self.assertEqual(reach_sum(yard), 4 + 6 + 5)

    def test_pocket_creek_reach(self):
        yard = pocket_creek()
        self.assertEqual(reach_sum(yard), 2)


if __name__ == "__main__":
    unittest.main()
