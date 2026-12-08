import unittest

from oast.house import OastHouse


class HouseTests(unittest.TestCase):
    def setUp(self):
        self.house = OastHouse("Test Oast")

    def test_name(self):
        self.assertEqual(self.house.name, "Test Oast")

    def test_intake_through_kiln_and_bales(self):
        lots = self.house.intake(
            [
                {"lot_id": "K1", "variety": "Fuggle", "green_kg": 80, "garden": "Wye"},
                {"lot_id": "K2", "variety": "Chinook", "green_kg": 160},
            ]
        )
        charges = self.house.fire_kiln(lots)
        self.assertEqual([c.floor for c in charges], ["lower", "upper"])
        tickets = self.house.press_pockets(lots)
        self.assertEqual([t.variety for t in tickets], ["Fuggle", "Chinook"])
        slate = self.house.slate(lots)
        self.assertEqual(slate.lot_count, 2)

    def test_card_lookup(self):
        card = self.house.card("SAZ")
        self.assertEqual(card.name, "Saaz")
        self.assertIsNone(self.house.card("NOPE"))


if __name__ == "__main__":
    unittest.main()
