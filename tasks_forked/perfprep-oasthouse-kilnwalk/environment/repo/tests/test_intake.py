import unittest

from oast.cards import Station
from oast.floor import Bay
from oast.intake import take_in
from oast.samples import ASH_MEAD, GOLDEN_MILE


class IntakeTests(unittest.TestCase):
    def test_spread_open_hair(self):
        intake = take_in(ASH_MEAD)
        laid = intake.spread(Bay(floor=1, span=16, door="east"))
        self.assertEqual(laid["lot"], "ash-mead-4")
        self.assertEqual(laid["floor"], 1)
        self.assertEqual(laid["hair"], "open-weave")
        self.assertEqual(laid["depth"], 16)
        self.assertEqual(laid["cure"], "pale")

    def test_spread_rejects_unknown_floor(self):
        intake = take_in(ASH_MEAD)
        with self.assertRaises(ValueError):
            intake.spread(Bay(floor=9, span=8, door="west"))

    def test_draught_moves_from_close_to_booked(self):
        intake = take_in(GOLDEN_MILE)
        early = intake.draught_at(2)
        late = intake.draught_at(10)
        self.assertEqual(early["cowl_point"], "close")
        self.assertEqual(late["cowl_point"], "open")
        self.assertGreater(late["bias"], early["bias"])
        self.assertEqual(early["sulphur"], "on")

    def test_wetter_lot_opens_a_notch(self):
        dry = take_in(ASH_MEAD).draught_at(6)
        wet = take_in(GOLDEN_MILE).draught_at(6)
        self.assertGreater(wet["bias"], dry["bias"])

    def test_pocket_tally_pale_sheds_more(self):
        pale = take_in(ASH_MEAD).pocket_tally()
        deep = take_in(GOLDEN_MILE).pocket_tally()
        self.assertEqual(pale["pocket"], 84)
        self.assertEqual(deep["pocket"], 90)
        self.assertGreater(pale["leftover"] / pale["pocket"], deep["leftover"] / deep["pocket"])

    def test_card_at_one_station(self):
        intake = take_in(ASH_MEAD)
        card = intake.card_at(Station(floor=2, hour=9, cowl_point="mid"))
        self.assertEqual(card.lot, "ash-mead-4")
        self.assertEqual(card.variety, "fuggle")
        self.assertEqual(card.floor, 2)
        self.assertEqual(card.hour, 9)
        self.assertEqual(card.moisture_in, 78)
        self.assertEqual(card.cure, "pale")
        self.assertTrue(card.finishing)
        mid = intake.card_at(Station(floor=1, hour=3, cowl_point="close"))
        self.assertFalse(mid.finishing)


if __name__ == "__main__":
    unittest.main()
