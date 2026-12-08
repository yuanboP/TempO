import unittest

from oast.bales import KG_PER_POCKET, cut_tickets, pockets_for_weight
from oast.models import Lot


class BaleTests(unittest.TestCase):
    def test_pocket_count_rounds(self):
        self.assertEqual(pockets_for_weight(76.0), 1)
        self.assertEqual(pockets_for_weight(10.0), 1)
        self.assertEqual(pockets_for_weight(150.0), 2)
        self.assertEqual(pockets_for_weight(0), 0)

    def test_tickets_use_common_name_and_skip_unknown(self):
        lots = [
            Lot("A", "FUG", 80.0),
            Lot("B", "NOPE", 80.0),
            Lot("C", "CSC", 150.0),
        ]
        tickets = cut_tickets(lots)
        self.assertEqual(len(tickets), 2)
        self.assertEqual(tickets[0].lot_id, "A")
        self.assertEqual(tickets[0].variety, "Fuggle")
        self.assertEqual(tickets[0].pocket_count, 1)
        self.assertEqual(tickets[1].lot_id, "C")
        self.assertEqual(tickets[1].variety, "Cascade")
        self.assertEqual(tickets[1].pocket_count, 2)
        self.assertEqual(tickets[1].green_kg, 150.0)

    def test_constant_matches_traditional_pocket(self):
        self.assertGreater(KG_PER_POCKET, 70)
        self.assertLess(KG_PER_POCKET, 80)


if __name__ == "__main__":
    unittest.main()
