import unittest

from cellar.index import RackIndex, bottle_key, find_position, holds
from cellar.records import Bottle


SHELF = [
    Bottle("Ardenne", "Clos du Vent", 2016, 750, "A1", 4),
    Bottle("Belmont", "Cuvee Rouge", 2018, 750, "B2", 11),
    Bottle("Belmont", "Cuvee Rouge", 2018, 1500, "C1", 2),
    Bottle("Domaine Ardenne", "clos-du-vent", 2016, 750, "D4", 9),
]


class IndexTests(unittest.TestCase):
    def test_key_ignores_label_noise(self):
        self.assertEqual(bottle_key(SHELF[0]), bottle_key(SHELF[3]))

    def test_format_is_part_of_the_key(self):
        self.assertNotEqual(bottle_key(SHELF[1]), bottle_key(SHELF[2]))

    def test_index_groups_matches(self):
        index = RackIndex(SHELF)
        self.assertEqual(len(index), 3)
        self.assertEqual(len(index.matches(SHELF[0])), 2)

    def test_position_of_first_match(self):
        index = RackIndex(SHELF)
        probe = Bottle("ARDENNE", "Clos-du-Vent", 2016)
        self.assertEqual(index.position_of(probe), "A1-04")
        self.assertIn(probe, index)

    def test_absent_bottle(self):
        index = RackIndex(SHELF)
        probe = Bottle("Sauveterre", "Le Pichet", 2020)
        self.assertIsNone(index.position_of(probe))
        self.assertNotIn(probe, index)

    def test_one_shot_helpers(self):
        probe = Bottle("belmont", "cuvee rouge", 2018, 1500)
        self.assertEqual(find_position(SHELF, probe), "C1-02")
        self.assertTrue(holds(SHELF, probe))
        self.assertFalse(holds(SHELF, Bottle("Belmont", "Cuvee Rouge", 2017)))


if __name__ == "__main__":
    unittest.main()
