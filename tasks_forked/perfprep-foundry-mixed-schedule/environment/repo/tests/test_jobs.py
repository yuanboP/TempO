import unittest

from foundry import rework
from foundry.floor import Foundry
from foundry.jobs import cast_one, tap_temperature
from foundry.tickets import MouldTicket


class JobTests(unittest.TestCase):
    def test_cast_one_writes_into_the_shift_log(self):
        shop = Foundry("D2")
        casting = cast_one(shop, MouldTicket("cf8m", "R-1"))
        self.assertEqual(casting.serial, "D2-00001")
        self.assertEqual(casting.grade, "CF8M")
        self.assertEqual(shop.log, ["D2-00001"])

    def test_cast_one_matches_a_trial_pour(self):
        left = cast_one(Foundry(), MouldTicket("GX40", "R-2", 3))
        right = Foundry().pour_trial("GX40", "R-2", 3)
        self.assertEqual(left, right)

    def test_tap_temperature(self):
        self.assertGreater(tap_temperature("GX40"), tap_temperature("LM25"))

    def test_resalvage(self):
        shop = Foundry()
        casting = rework.resalvage(shop, "S-1", "B148")
        self.assertEqual(casting.mould_id, "S-1")
        self.assertTrue(rework.is_salvageable(casting))


if __name__ == "__main__":
    unittest.main()
