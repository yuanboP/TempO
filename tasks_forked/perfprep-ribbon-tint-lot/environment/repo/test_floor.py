import unittest

from dyehouse.cloth import Bolt
from dyehouse.floor import DyeFloor
from dyehouse.recipes import INDIGO, MADDER, WELD
from dyehouse.shades import of as shade_of


class FloorTests(unittest.TestCase):
    def test_immerse_and_overdye(self):
        floor = DyeFloor("east")
        first = floor.immerse(Bolt("wool", 8), MADDER, 40)
        second = floor.overdye(Bolt("wool", 5), MADDER, 25)
        self.assertEqual(first.shade, shade_of(MADDER, "wool"))
        self.assertEqual(second.shade, first.shade)
        self.assertEqual(second.minutes, 25)

    def test_sample_matches_immerse(self):
        floor = DyeFloor("west")
        card = floor.sample(WELD, "silk")
        dyed = floor.immerse(Bolt("silk", 3), WELD, 30)
        self.assertEqual(card.shade, dyed.shade)

    def test_two_liquors_stay_apart(self):
        floor = DyeFloor("north")
        weld = floor.sample(WELD, "wool")
        indigo = floor.sample(INDIGO, "wool")
        self.assertNotEqual(weld.shade, indigo.shade)
        self.assertEqual(len(floor.standing()), 2)

    def test_minutes_must_be_positive(self):
        floor = DyeFloor("south")
        with self.assertRaises(ValueError):
            floor.immerse(Bolt("cotton", 4), INDIGO, 0)


if __name__ == "__main__":
    unittest.main()
