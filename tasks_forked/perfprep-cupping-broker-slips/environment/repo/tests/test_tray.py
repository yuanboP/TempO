import unittest

from tea_room.lot import LeafLot
from tea_room.tray import SeatError, lay_tray, seat_lot


def _lot(n=0, cups=3):
    return LeafLot(
        lot_id="INV-{0:04d}".format(n),
        garden="Castleton",
        grade="BOP",
        flush=2,
        cups_needed=cups,
        dry_code=40 + n,
        twist=8 + n,
        tip=12 + n,
    )


class TrayTests(unittest.TestCase):
    def test_lay_width(self):
        tray = lay_tray(6)
        self.assertEqual(tray.width, 6)
        self.assertEqual(len(tray.bowls), 6)
        self.assertIsNone(tray.seated)

    def test_seat_and_marks(self):
        tray = lay_tray(5)
        lot = _lot(3)
        seat_lot(tray, lot)
        self.assertIs(tray.seated, lot)
        self.assertEqual(tray.liquor_mark(), tray.bowls[0]["liquor"])
        self.assertEqual(tray.infusion_mark(), tray.bowls[0]["infusion"])
        self.assertEqual(tray.leaf_mark(), tray.bowls[0]["leaf"])

    def test_reseating_replaces(self):
        tray = lay_tray(5)
        first = _lot(1)
        second = _lot(2)
        seat_lot(tray, first)
        mark = tray.liquor_mark()
        seat_lot(tray, second)
        self.assertIs(tray.seated, second)
        self.assertNotEqual(tray.liquor_mark(), mark)
        self.assertEqual(tray.bowls[0]["lot_id"], second.lot_id)

    def test_unseated_marks_raise(self):
        tray = lay_tray(4)
        with self.assertRaises(RuntimeError):
            tray.liquor_mark()

    def test_too_many_cups(self):
        tray = lay_tray(3)
        with self.assertRaises(SeatError):
            seat_lot(tray, _lot(9, cups=8))

    def test_clear(self):
        tray = lay_tray(4)
        seat_lot(tray, _lot(0))
        tray.clear()
        self.assertIsNone(tray.seated)
        self.assertEqual(tray.bowls[0], {})


if __name__ == "__main__":
    unittest.main()
