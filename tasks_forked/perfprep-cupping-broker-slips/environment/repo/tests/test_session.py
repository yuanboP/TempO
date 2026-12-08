import unittest

from tea_room.lot import LeafLot
from tea_room.room import TastingRoom
from tea_room.scores import score_liquor
from tea_room.session import cup_a_break, garden_break_book


def _lot(n, garden):
    return LeafLot(
        lot_id="SES-{0:04d}".format(n),
        garden=garden,
        grade="BOP",
        flush=2,
        cups_needed=3,
        dry_code=22 + n * 5,
        twist=4 + n,
        tip=11 + n,
    )


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.room = TastingRoom(width=8)

    def test_cup_a_break_order_and_values(self):
        lots = [
            _lot(0, "Dambatenne"),
            _lot(1, "Castleton"),
            _lot(2, "Dambatenne"),
        ]
        rows = cup_a_break(self.room, lots)
        self.assertEqual([row[0] for row in rows], [lot.lot_id for lot in lots])
        for lot, row in zip(lots, rows):
            self.assertEqual(row[1], score_liquor(self.room, lot))

    def test_empty_break(self):
        self.assertEqual(cup_a_break(self.room, []), [])

    def test_garden_means(self):
        lots = [
            _lot(0, "Castleton"),
            _lot(1, "Castleton"),
            _lot(2, "Kenilworth"),
        ]
        book = garden_break_book(self.room, lots)
        self.assertEqual(set(book), {"Castleton", "Kenilworth"})
        c0 = score_liquor(self.room, lots[0])
        c1 = score_liquor(self.room, lots[1])
        self.assertEqual(book["Castleton"], (c0 + c1) // 2)
        self.assertEqual(book["Kenilworth"], score_liquor(self.room, lots[2]))


if __name__ == "__main__":
    unittest.main()
