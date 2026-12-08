import unittest

from inletvac.roster import Catalog


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.catalog = Catalog.sample()

    def test_sample_size_and_wards(self):
        self.assertEqual(len(self.catalog), 24)
        self.assertEqual(self.catalog.wards(), ["north", "south", "east"])
        self.assertEqual(len(self.catalog.by_ward("north")), 8)
        self.assertEqual(len(self.catalog.by_ward("south")), 8)
        self.assertEqual(len(self.catalog.by_ward("east")), 8)

    def test_get_and_missing(self):
        inlet = self.catalog.get("N-001")
        self.assertEqual(inlet.ward, "north")
        with self.assertRaises(KeyError):
            self.catalog.get("Z-999")

    def test_by_ward_empty(self):
        self.assertEqual(self.catalog.by_ward("west"), [])


if __name__ == "__main__":
    unittest.main()
