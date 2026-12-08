import unittest

from oast.floor import assemble_rail
from oast.marks import GrowerMark
from oast.ticket import bay_inventory, hold_notice, pocket_at_mark


def sample_floor():
    return assemble_rail(
        "east",
        [
            ("a", "Wye/2024/A1", "fuggle", 9.0, 1),
            ("b", "Fuggle Hall/2024/F2", "golding", 8.4, 2),
            ("c", "Kentish/2024/K3", "challenger", 10.1, 2),
        ],
    )


class TicketTests(unittest.TestCase):
    def test_hold_notice_returns_present_pockets_in_request_order(self):
        floor = sample_floor()
        held = hold_notice(
            floor,
            [
                GrowerMark("Kentish", 2024, "K3"),
                GrowerMark("Pilgrim", 2018, "ZZ"),
                GrowerMark("Wye", 2024, "A1"),
            ],
        )
        self.assertEqual([p.pocket_id for p in held], ["c", "a"])

    def test_bay_inventory_lists_marks_per_bay(self):
        floor = sample_floor()
        inv = bay_inventory(floor)
        self.assertEqual(set(inv[1]), {GrowerMark("Wye", 2024, "A1")})
        self.assertEqual(
            set(inv[2]),
            {GrowerMark("FuggleHall", 2024, "F2"), GrowerMark("Kentish", 2024, "K3")},
        )

    def test_pocket_at_mark_single_lookup(self):
        floor = sample_floor()
        pocket = pocket_at_mark(floor, GrowerMark("FuggleHall", 2024, "F2"))
        self.assertEqual(pocket.pocket_id, "b")
        self.assertIsNone(pocket_at_mark(floor, GrowerMark("Wye", 1999, "NO")))


if __name__ == "__main__":
    unittest.main()
