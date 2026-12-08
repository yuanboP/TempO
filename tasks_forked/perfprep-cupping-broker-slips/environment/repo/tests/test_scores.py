import unittest

from tea_room.lot import LeafLot
from tea_room.room import TastingRoom
from tea_room.scores import score_infusion, score_leaf, score_liquor
from tea_room.tray import seat_lot


def _lot(n=0, garden="Kenilworth", cups=3):
    return LeafLot(
        lot_id="BRK-{0:04d}".format(n),
        garden=garden,
        grade=("OP", "BOP", "Fngs")[n % 3],
        flush=1 + (n % 3),
        cups_needed=cups,
        dry_code=18 + n * 4,
        twist=6 + n,
        tip=9 + n * 2,
    )


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.room = TastingRoom(width=10, broker="desk-a")

    def test_scores_match_seated_tray(self):
        lot = _lot(4)
        liquor = score_liquor(self.room, lot)
        infusion = score_infusion(self.room, lot)
        leaf = score_leaf(self.room, lot)
        seat_lot(self.room.tray, lot)
        self.assertEqual(liquor, self.room.tray.liquor_mark())
        self.assertEqual(infusion, self.room.tray.infusion_mark())
        self.assertEqual(leaf, self.room.tray.leaf_mark())

    def test_repeatable(self):
        lot = _lot(7)
        self.assertEqual(score_liquor(self.room, lot), score_liquor(self.room, lot))
        self.assertEqual(score_leaf(self.room, lot), score_leaf(self.room, lot))

    def test_distinct_lots_differ(self):
        a = _lot(1)
        b = _lot(8)
        self.assertNotEqual(score_liquor(self.room, a), score_liquor(self.room, b))

    def test_room_width_is_respected(self):
        from tea_room.tray import SeatError

        tight = TastingRoom(width=2)
        with self.assertRaises(SeatError):
            score_liquor(tight, _lot(0, cups=5))


if __name__ == "__main__":
    unittest.main()
