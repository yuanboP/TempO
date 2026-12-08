import unittest

from dyehouse.archive import UnknownShade
from dyehouse.cards import LotCard
from dyehouse.intake import CardRejected, vet_card
from dyehouse.shed import open_shed

from tests.fixtures import CARDS, RECIPES


class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.shed = open_shed(RECIPES, CARDS)

    def test_vet_returns_bath(self):
        self.assertEqual(vet_card(self.shed, LotCard("L7", "VT-10", 3.0, "wed")), 60)

    def test_rejects_boiling_shade(self):
        with self.assertRaises(CardRejected):
            vet_card(self.shed, LotCard("L7", "VT-40", 3.0, "wed"))

    def test_rejects_bad_weight(self):
        with self.assertRaises(CardRejected):
            vet_card(self.shed, LotCard("L7", "VT-10", 0.0, "wed"))

    def test_rejects_unknown_shade(self):
        with self.assertRaises(UnknownShade):
            vet_card(self.shed, LotCard("L7", "ZZ-99", 3.0, "wed"))

    def test_accept_puts_card_on_books(self):
        self.shed.accept(LotCard("L7", "VT-10", 3.0, "wed"))
        self.assertEqual([c.lot for c in self.shed.cards_on("wed")], ["L7"])


if __name__ == "__main__":
    unittest.main()
