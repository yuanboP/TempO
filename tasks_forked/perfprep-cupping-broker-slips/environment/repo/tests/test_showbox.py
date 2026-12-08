import unittest

from tea_room.flight import lift_flight
from tea_room.lot import LeafLot
from tea_room.room import TastingRoom
from tea_room.showbox import ShowCabinet, file_type_sample
from tea_room.slips import BrokerSlip, slip_from_flight
from tea_room.tray import SeatError


def _lot(n=0, cups=4):
    return LeafLot(
        lot_id="TYP-{0:04d}".format(n),
        garden="Margaret's Hope",
        grade="SFTGFOP1",
        flush=1,
        cups_needed=cups,
        dry_code=55,
        twist=14,
        tip=22,
    )


class ShowboxTests(unittest.TestCase):
    def test_file_one_sample(self):
        cabinet = ShowCabinet()
        lot = _lot(1)
        flight = file_type_sample(lot, cabinet)
        self.assertIn(lot.lot_id, cabinet)
        self.assertEqual(cabinet[lot.lot_id].garden, "Margaret's Hope")
        self.assertEqual(flight.lot_id, lot.lot_id)
        self.assertEqual(flight.flush, 1)

    def test_lift_without_room_matches_with_room(self):
        lot = _lot(2, cups=3)
        room = TastingRoom(width=8)
        a = lift_flight(lot)
        b = lift_flight(lot, room)
        self.assertEqual(a, b)

    def test_lift_with_room_rejects_wide_lot(self):
        lot = _lot(3, cups=12)
        room = TastingRoom(width=5)
        with self.assertRaises(SeatError):
            lift_flight(lot, room)

    def test_slip_from_flight(self):
        flight = lift_flight(_lot(4))
        slip = slip_from_flight(flight)
        self.assertIsInstance(slip, BrokerSlip)
        self.assertEqual(slip.lot_id, flight.lot_id)
        self.assertEqual(slip.liquor, flight.liquor)
        self.assertEqual(slip.leaf, flight.leaf)

    def test_slip_rejects_other_types(self):
        with self.assertRaises(TypeError):
            slip_from_flight("not-a-flight")


if __name__ == "__main__":
    unittest.main()
