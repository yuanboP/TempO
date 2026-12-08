import unittest

from oasting.types import FloorTicket, Pocket, Reading


class TypesTests(unittest.TestCase):
    def test_pocket_frozen(self):
        p = Pocket(label="K1", variety="Fuggle", green_kg=18.0, moisture=0.79)
        with self.assertRaises(Exception):
            p.label = "K2"

    def test_reading_fields(self):
        r = Reading(label="K1", variety="Fuggle", moisture=0.10, dry_kg=16.2)
        self.assertEqual(r.variety, "Fuggle")
        self.assertEqual(r.dry_kg, 16.2)

    def test_floor_ticket_holds_pockets(self):
        p = Pocket(label="K1", variety="Goldings", green_kg=12.0, moisture=0.8)
        ticket = FloorTicket(floor_id="east", grower="Amos", pockets=(p,))
        self.assertEqual(ticket.grower, "Amos")
        self.assertEqual(len(ticket.pockets), 1)


if __name__ == "__main__":
    unittest.main()
