import unittest

from osiery.rods import Withy
from osiery.skeins import skein_yield, split_count, usable_length


class SkeinTests(unittest.TestCase):
    def test_split_count_by_girth(self):
        self.assertEqual(split_count(Withy("n", 2022, 100, 6, "buff", "a")), 1)
        self.assertEqual(split_count(Withy("n", 2022, 100, 10, "buff", "a")), 2)
        self.assertEqual(split_count(Withy("n", 2022, 100, 18, "buff", "a")), 3)
        self.assertEqual(split_count(Withy("n", 2022, 100, 24, "buff", "a")), 4)

    def test_usable_length_brown_wastes_more(self):
        buff = Withy("n", 2022, 100, 10, "buff", "a")
        brown = Withy("n", 2022, 100, 10, "brown", "a")
        self.assertEqual(usable_length(buff), 96)
        self.assertEqual(usable_length(brown), 94)

    def test_skein_yield(self):
        rods = [
            Withy("n", 2022, 100, 10, "buff", "a"),
            Withy("n", 2022, 50, 6, "brown", "b"),
        ]
        self.assertEqual(skein_yield(rods), 2 * 96 + 1 * 44)


if __name__ == "__main__":
    unittest.main()
