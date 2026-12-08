import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cooperage.lots import StaveLot


class StaveLotTests(unittest.TestCase):
    def test_fields_and_tag_equality(self):
        a = StaveLot("A1", "white oak", 12.0, 22.0, 40, True)
        b = StaveLot("A1", "red oak", 9.0, 18.0, 10, False)
        c = StaveLot("B2", "white oak", 12.0, 22.0, 40, True)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(a.species, "white oak")
        self.assertTrue(a.rived)
        self.assertFalse(b.rived)

    def test_moisture_is_float_and_hours_int(self):
        lot = StaveLot("K", "elm", "11.5", "20", "8", True)
        self.assertEqual(lot.moisture, 11.5)
        self.assertEqual(lot.thickness_mm, 20.0)
        self.assertEqual(lot.kiln_hours, 8)


if __name__ == "__main__":
    unittest.main()
