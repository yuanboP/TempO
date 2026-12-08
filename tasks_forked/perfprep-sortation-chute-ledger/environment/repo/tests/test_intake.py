import unittest

from sortline import Parcel, intake
from tests.fixtures import CHAIN


class TestIntake(unittest.TestCase):
    def test_accept_returns_chute(self):
        parcel = Parcel("P1", "N-11", 500)
        self.assertTrue(intake.accept(parcel, CHAIN).startswith("NORTH-"))

    def test_unmatched_tag_is_rejected(self):
        with self.assertRaises(intake.Rejected):
            intake.accept(Parcel("P2", "ZZ9", 500), CHAIN)

    def test_heavy_oversize_is_rejected(self):
        with self.assertRaises(intake.Rejected):
            intake.accept(Parcel("P3", "N-11", 40000, oversize=True), CHAIN)

    def test_accept_all_splits(self):
        placed, rejected = intake.accept_all(
            [Parcel("P4", "S/22", 200), Parcel("P5", "ZZ9", 200)], CHAIN
        )
        self.assertEqual([pid for pid, _ in placed], ["P4"])
        self.assertEqual([pid for pid, _ in rejected], ["P5"])


if __name__ == "__main__":
    unittest.main()
