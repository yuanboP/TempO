import unittest

from maltings import board
from maltings.stations import couch_turns, kiln_draw, steep_bays

from tests.common import sample_book


class StationTests(unittest.TestCase):
    def setUp(self):
        board.reset()

    def test_steep_bays_order_and_fields(self):
        book = sample_book()
        rows = steep_bays(["east", "west"], book)
        self.assertEqual([r["bay"] for r in rows], ["east", "west"])
        for row in rows:
            self.assertEqual(row["mark"], "HF-19")
            self.assertEqual(row["wet_hours"], 48)
            self.assertEqual(row["air_rests"], (8, 10))
            self.assertEqual(row["slate_hand"], rows[0]["slate_hand"])

    def test_steep_bays_empty(self):
        self.assertEqual(steep_bays([], sample_book()), [])

    def test_couch_turns(self):
        rows = couch_turns([("north", 3), ("south", 6)], sample_book())
        self.assertEqual(rows[0]["alley"], "north")
        self.assertEqual(rows[1]["hour"], 6)
        self.assertEqual(rows[0]["floor_days"], 5)
        self.assertEqual(rows[0]["slate_hand"], rows[1]["slate_hand"])

    def test_kiln_draw(self):
        curve = ((12, 50), (8, 65), (6, 80))
        rows = kiln_draw(["upper", "lower"], sample_book(kiln_curve=curve))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["drawer"], "upper")
        self.assertEqual(rows[1]["kiln_curve"], curve)
        self.assertEqual(rows[0]["slate_hand"], rows[1]["slate_hand"])

    def test_stations_share_hand_for_same_book(self):
        book = sample_book()
        steep = steep_bays(["a"], book)
        kiln = kiln_draw(["b"], book)
        self.assertEqual(steep[0]["slate_hand"], kiln[0]["slate_hand"])


if __name__ == "__main__":
    unittest.main()
