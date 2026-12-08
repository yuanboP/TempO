import unittest

from sail_loft.catalog import STOCK, stock_chest
from sail_loft.errors import PlanMissing


class PlanChestTests(unittest.TestCase):
    def test_stock_names(self):
        chest = stock_chest()
        self.assertEqual(set(chest.names()), set(STOCK))

    def test_fetch_round_trip(self):
        chest = stock_chest()
        self.assertEqual(chest.fetch("jib"), STOCK["jib"])

    def test_missing_plan(self):
        chest = stock_chest()
        with self.assertRaises(PlanMissing):
            chest.fetch("mizzen")

    def test_put_and_has(self):
        chest = stock_chest()
        chest.put("trysail", "LUFF 6\nLEECH 5.5\nFOOT 2.4\n")
        self.assertTrue(chest.has("trysail"))
        self.assertIn("trysail", chest.names())
        self.assertIn("LUFF 6", chest.fetch("trysail"))
