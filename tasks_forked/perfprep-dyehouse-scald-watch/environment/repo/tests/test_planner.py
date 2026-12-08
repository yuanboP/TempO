import unittest

from dyehouse import planner
from dyehouse.archive import UnknownShade
from dyehouse.cards import LotCard
from dyehouse.shed import open_shed

from tests.fixtures import CARDS, RECIPES


class PlannerTest(unittest.TestCase):
    def setUp(self):
        self.shed = open_shed(RECIPES, CARDS)

    def test_sequence_day_is_coolest_first(self):
        self.assertEqual(planner.sequence_day(self.shed, "mon"), ["L2", "L1"])

    def test_sequence_day_empty(self):
        self.assertEqual(planner.sequence_day(self.shed, "sun"), [])

    def test_machine_hours(self):
        self.assertEqual(planner.machine_hours(self.shed, "mon"), 1.25)

    def test_bath_spread(self):
        self.assertEqual(planner.bath_spread(self.shed, "mon"), (60, 85))
        self.assertIsNone(planner.bath_spread(self.shed, "sun"))

    def test_unknown_shade(self):
        shed = open_shed(RECIPES, CARDS + [LotCard("L9", "ZZ-99", 1.0, "mon")])
        with self.assertRaises(UnknownShade):
            planner.sequence_day(shed, "mon")


if __name__ == "__main__":
    unittest.main()
