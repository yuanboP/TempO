import unittest

from oasting.pockets import make_floor_ticket, parse_ticket, parse_ticket_line, pocket_index


TICKET = """
# grower Amos, east floor
K1 | Fuggle | 18.0 | 0.79
K2 | Fuggle | 17.5 | 0.80
K3 | Goldings | 16.0 | 0.78
"""


class PocketTests(unittest.TestCase):
    def test_parse_ticket_line(self):
        p = parse_ticket_line("K9 | Target | 21 | 0.82")
        self.assertEqual(p.label, "K9")
        self.assertEqual(p.variety, "Target")
        self.assertEqual(p.green_kg, 21.0)

    def test_parse_ticket_skips_comments(self):
        pockets = parse_ticket(TICKET)
        self.assertEqual(len(pockets), 3)
        self.assertEqual(pockets[2].variety, "Goldings")

    def test_duplicate_labels_rejected(self):
        pockets = parse_ticket("A | Saaz | 10 | 0.7\nA | Saaz | 11 | 0.7")
        with self.assertRaises(ValueError):
            pocket_index(pockets)

    def test_make_floor_ticket(self):
        pockets = parse_ticket(TICKET)
        ticket = make_floor_ticket("east", "Amos", pockets)
        self.assertEqual(ticket.floor_id, "east")
        self.assertEqual(len(ticket.pockets), 3)

    def test_empty_ticket_rejected(self):
        with self.assertRaises(ValueError):
            make_floor_ticket("east", "Amos", [])


if __name__ == "__main__":
    unittest.main()
