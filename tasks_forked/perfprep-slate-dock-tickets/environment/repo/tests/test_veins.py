import unittest

from slateyard.veins import VEINS, royalty_pence_per_square, vein_by_name


class TestVeins(unittest.TestCase):
    def test_known_vein(self):
        spec = vein_by_name("Old Vein")
        self.assertIsNotNone(spec)
        self.assertEqual(spec.colour, "blue-grey")

    def test_unknown_vein(self):
        self.assertIsNone(vein_by_name("Moon Vein"))

    def test_royalty_known_and_fallback(self):
        self.assertEqual(royalty_pence_per_square("Silver Grey"), 6)
        self.assertEqual(royalty_pence_per_square("Moon Vein"), 1)

    def test_catalogue_size(self):
        self.assertGreaterEqual(len(VEINS), 4)


if __name__ == "__main__":
    unittest.main()
