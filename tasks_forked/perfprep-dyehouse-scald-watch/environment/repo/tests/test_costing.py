import unittest

from dyehouse import costing
from dyehouse.archive import UnknownShade
from dyehouse.cards import LotCard
from dyehouse.shed import open_shed

from tests.fixtures import CARDS, RECIPES


class CostingTest(unittest.TestCase):
    def setUp(self):
        self.shed = open_shed(RECIPES, CARDS)

    def test_dye_demand(self):
        demand = costing.dye_demand(self.shed, self.shed.cards_on("mon"))
        self.assertEqual(demand, {"madder": 24.0, "indigo": 12.0, "salt": 160.0})

    def test_heaviest_dye(self):
        self.assertEqual(costing.heaviest_dye(self.shed, self.shed.all_cards()), "salt")
        self.assertIsNone(costing.heaviest_dye(self.shed, []))

    def test_kilos_by_shade(self):
        self.assertEqual(
            costing.kilos_by_shade(self.shed, self.shed.all_cards()),
            {"VT-20": 12.0, "VT-10": 8.0, "VT-30": 4.0},
        )

    def test_unknown_shade(self):
        with self.assertRaises(UnknownShade):
            costing.dye_demand(self.shed, [LotCard("L9", "ZZ-99", 1.0, "mon")])


if __name__ == "__main__":
    unittest.main()
