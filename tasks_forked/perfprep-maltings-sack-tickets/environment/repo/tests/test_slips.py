import unittest

from maltings import board
from maltings.slips import spout_check, tasting_tin

from tests.common import sample_book


class SlipTests(unittest.TestCase):
    def setUp(self):
        board.reset()

    def test_tasting_tin(self):
        slip = tasting_tin("T-04", sample_book(variety="halcyon", protein=10.4))
        self.assertEqual(slip["tin"], "T-04")
        self.assertEqual(slip["variety"], "halcyon")
        self.assertEqual(slip["protein"], 10.4)
        self.assertEqual(len(slip["slate_hand"]), 16)

    def test_spout_check(self):
        slip = spout_check("bagger-2", sample_book(mark="QR-7", wet_hours=52))
        self.assertEqual(slip["spout"], "bagger-2")
        self.assertEqual(slip["mark"], "QR-7")
        self.assertEqual(slip["wet_hours"], 52)


if __name__ == "__main__":
    unittest.main()
