import unittest

from sail_loft.catalog import stock_chest
from sail_loft.loft import Loft
from sail_loft.rules import CutRules
from sail_loft.wind import Wind


class CutSailTests(unittest.TestCase):
    def setUp(self):
        self.sail = Loft(stock_chest(), CutRules()).unfurl("main")

    def test_zero_reef_points_is_full(self):
        wind = Wind(8, "beam")
        self.assertEqual(self.sail.reef(wind, 0), self.sail.hoist(wind))

    def test_negative_reef_rejected(self):
        with self.assertRaises(ValueError):
            self.sail.reef(Wind(8, "beam"), -1)

    def test_wind_point_rejected(self):
        with self.assertRaises(ValueError):
            Wind(8, "abeam")
