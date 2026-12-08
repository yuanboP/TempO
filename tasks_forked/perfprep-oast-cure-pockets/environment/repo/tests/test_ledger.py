import unittest

from oasting.kiln import bound_floors, unbind
from oasting.ledger import post_ticket, tally_dry_kg
from oasting.pockets import make_floor_ticket, parse_ticket


class LedgerTests(unittest.TestCase):
    def setUp(self):
        for floor_id in list(bound_floors()):
            unbind(floor_id)

    def test_post_ticket_rows(self):
        pockets = parse_ticket("P1 | Fuggle | 18 | 0.80\nP2 | Goldings | 16 | 0.79")
        ticket = make_floor_ticket("west", "Bridger", pockets)
        rows = post_ticket(ticket)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["grower"], "Bridger")
        self.assertEqual(rows[0]["label"], "P1")
        self.assertEqual(tally_dry_kg(rows), round(rows[0]["dry_kg"] + rows[1]["dry_kg"], 3))

    def test_rejects_plain_list(self):
        with self.assertRaises(TypeError):
            post_ticket([])


if __name__ == "__main__":
    unittest.main()
