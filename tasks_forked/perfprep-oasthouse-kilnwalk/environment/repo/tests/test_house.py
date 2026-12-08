import unittest

from oast.desk import sketch_card
from oast.draught import set_draughts
from oast.floor import Bay, spread_floors
from oast.pocket import sew_pockets
from oast.cards import Station
from oast.samples import ASH_MEAD, GOLDEN_MILE
from oast.slip import read_fields


class FloorTests(unittest.TestCase):
    def test_spreads_each_bay(self):
        bays = [
            Bay(floor=1, span=12, door="east"),
            Bay(floor=2, span=8, door="west"),
        ]
        laid = spread_floors(ASH_MEAD, bays)
        self.assertEqual([row["floor"] for row in laid], [1, 2])
        self.assertEqual({row["lot"] for row in laid}, {"ash-mead-4"})


class DraughtTests(unittest.TestCase):
    def test_hours_in_order(self):
        settings = set_draughts(GOLDEN_MILE, [1, 5, 11])
        self.assertEqual([row["hour"] for row in settings], [1, 5, 11])
        self.assertEqual(settings[0]["cowl_point"], "close")
        self.assertEqual(settings[-1]["cowl_point"], "open")


class PocketTests(unittest.TestCase):
    def test_sew_keeps_booked_weight(self):
        tally = sew_pockets(ASH_MEAD)
        self.assertEqual(tally["lot"], "ash-mead-4")
        self.assertEqual(tally["pocket"], 84)
        self.assertIn("dew-picked", tally["notes"])


class DeskTests(unittest.TestCase):
    def test_window_sketch_for_one_stop(self):
        card = sketch_card(ASH_MEAD, Station(floor=2, hour=8, cowl_point="mid"))
        self.assertEqual(card.lot, "ash-mead-4")
        self.assertTrue(card.finishing)

    def test_read_fields_at_the_window(self):
        bag = read_fields(GOLDEN_MILE)
        self.assertEqual(bag["lot"], "golden-mile-11")
        self.assertEqual(bag["moisture_in"], 81)


if __name__ == "__main__":
    unittest.main()
