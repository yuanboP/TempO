import unittest

from dyehouse.api import immerse_bolt, overdye_bolt, sample_swatch
from dyehouse.cloth import Bolt
from dyehouse.house import Dyehouse, common_yard
from dyehouse.recipes import COCHINEAL, INDIGO, MADDER
from dyehouse.shades import of as shade_of
from dyehouse.wince import run_over_wince, run_wince


class HouseTests(unittest.TestCase):
    def test_tickets_record_the_work(self):
        house = Dyehouse("mill-end")
        house.immerse(Bolt("silk", 4), COCHINEAL, 20)
        house.sample(COCHINEAL, "silk")
        self.assertEqual(len(house.book), 2)
        self.assertEqual(len(house.book.by_kind("immerse")), 1)
        self.assertEqual(len(house.book.by_kind("sample")), 1)

    def test_sign_labels_the_floor(self):
        house = Dyehouse("brook")
        self.assertEqual(house.sign, "brook")
        self.assertEqual(house.floor.bay, "brook")

    def test_common_yard_is_the_same_house(self):
        self.assertIs(common_yard(), common_yard())


class ApiTests(unittest.TestCase):
    def test_module_immerse(self):
        dyed = immerse_bolt(Bolt("linen", 3), INDIGO, 12)
        self.assertEqual(dyed.shade, shade_of(INDIGO, "linen"))

    def test_module_overdye(self):
        dyed = overdye_bolt(Bolt("cotton", 2), INDIGO, 8)
        self.assertEqual(dyed.fibre, "cotton")

    def test_module_sample(self):
        card = sample_swatch(MADDER, "wool")
        self.assertEqual(card.shade, shade_of(MADDER, "wool"))


class WinceTests(unittest.TestCase):
    def test_wince_walks_the_bolt(self):
        house = Dyehouse("wince-bay")
        dyed = run_wince(house.floor, Bolt("wool", 7), MADDER, 3)
        self.assertEqual(dyed.minutes, 24)
        self.assertEqual(dyed.shade, shade_of(MADDER, "wool"))

    def test_over_wince(self):
        house = Dyehouse("wince-bay")
        dyed = run_over_wince(house.floor, Bolt("wool", 7), MADDER, 2)
        self.assertEqual(dyed.minutes, 16)

    def test_wince_rejects_zero_passes(self):
        house = Dyehouse("wince-bay")
        with self.assertRaises(ValueError):
            run_wince(house.floor, Bolt("wool", 1), MADDER, 0)


if __name__ == "__main__":
    unittest.main()
