import unittest

from oast.pockets import stitch_label


class StitchTests(unittest.TestCase):
    def test_stitch_label_fields(self):
        lab = stitch_label("L1", "Fuggle", "4-5.5%", "earthy, mild", "lower")
        self.assertEqual(
            lab,
            {
                "lot_id": "L1",
                "variety": "Fuggle",
                "alpha": "4-5.5%",
                "oils": "earthy, mild",
                "floor": "lower",
            },
        )


if __name__ == "__main__":
    unittest.main()
