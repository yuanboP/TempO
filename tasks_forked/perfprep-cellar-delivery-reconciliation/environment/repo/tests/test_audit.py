import unittest

from cellar.audit import crowded_keys, discrepancies, unracked
from cellar.records import Bottle


SHELF = [
    Bottle("Ardenne", "Clos du Vent", 2016, 750, "A1", 4),
    Bottle("Domaine Ardenne", "clos-du-vent", 2016, 750, "D4", 9),
    Bottle("Belmont", "Cuvee Rouge", 2018, 750, "B2", 11),
    Bottle("Sauveterre", "Le Pichet", 2020),
]


class AuditTests(unittest.TestCase):
    def test_discrepancies(self):
        counted = [Bottle("Belmont", "Cuvee Rouge", 2018),
                   Bottle("Belmont", "Cuvee Rouge", 2018, 1500)]
        self.assertEqual(discrepancies(SHELF, counted), [counted[1]])

    def test_crowded_keys(self):
        crowded = crowded_keys(SHELF)
        self.assertEqual(len(crowded), 1)
        self.assertEqual(crowded[0][1], 2)
        self.assertEqual(crowded[0][0][0], "ardenne clos du vent")

    def test_unracked(self):
        self.assertEqual(unracked(SHELF), [SHELF[3]])


if __name__ == "__main__":
    unittest.main()
