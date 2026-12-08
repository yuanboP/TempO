import unittest

from crozeloft.croze import Croze, brand_legend, croze_from_parts


class CrozeTests(unittest.TestCase):
    def test_legend_joins_mill_and_wheel(self):
        croze = Croze(mill="alder", bites=(0, 8, 1, 9))
        self.assertEqual(brand_legend(croze), "alder/orik")

    def test_from_parts_matches_constructor(self):
        a = croze_from_parts("elm", [4, 2])
        b = Croze(mill="elm", bites=(4, 2))
        self.assertEqual(a, b)
        self.assertEqual(brand_legend(a), "elm/au")

    def test_rejects_empty_mill(self):
        with self.assertRaises(ValueError):
            Croze(mill="", bites=(1,))

    def test_rejects_empty_bites(self):
        with self.assertRaises(ValueError):
            Croze(mill="oak", bites=())

    def test_frozen(self):
        croze = Croze(mill="oak", bites=(1, 2))
        with self.assertRaises(Exception):
            croze.mill = "elm"


if __name__ == "__main__":
    unittest.main()
