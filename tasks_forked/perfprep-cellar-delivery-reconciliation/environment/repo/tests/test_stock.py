import unittest

from cellar.records import Bottle
from cellar.stock import (
    distinct_lots,
    is_racked,
    locate,
    merge_shipment,
    missing_from,
    positions_for,
)


SHELF = [
    Bottle("Ardenne", "Clos du Vent", 2016, 750, "A1", 4),
    Bottle("Belmont", "Cuvee Rouge", 2018, 750, "B2", 11),
]


class StockTests(unittest.TestCase):
    def test_distinct_lots(self):
        rows = SHELF + [Bottle("domaine ardenne", "clos du vent", 2016)]
        self.assertEqual(distinct_lots(rows), SHELF)

    def test_merge_shipment_skips_known_bottles(self):
        newcomer = Bottle("Sauveterre", "Le Pichet", 2020)
        shipment = [Bottle("ARDENNE", "Clos du Vent", 2016), newcomer]
        self.assertEqual(merge_shipment(SHELF, shipment), SHELF + [newcomer])

    def test_missing_from(self):
        wishlist = [Bottle("Belmont", "Cuvee Rouge", 2018),
                    Bottle("Belmont", "Cuvee Rouge", 2019)]
        self.assertEqual(missing_from(SHELF, wishlist), [wishlist[1]])

    def test_positions_for(self):
        wanted = [Bottle("Belmont", "Cuvee Rouge", 2018),
                  Bottle("Sauveterre", "Le Pichet", 2020)]
        self.assertEqual(positions_for(SHELF, wanted),
                         [(wanted[0], "B2-11"), (wanted[1], None)])

    def test_single_bottle_lookups(self):
        probe = Bottle("Ardenne", "Clos-du-Vent", 2016)
        self.assertEqual(locate(SHELF, probe), "A1-04")
        self.assertTrue(is_racked(SHELF, probe))
        self.assertIsNone(locate([], probe))


if __name__ == "__main__":
    unittest.main()
