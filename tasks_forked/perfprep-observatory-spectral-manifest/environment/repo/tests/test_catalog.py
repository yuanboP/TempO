import unittest

from observatory import registry
from observatory.catalog import Catalog


class CatalogTests(unittest.TestCase):
    def test_resolve_batch_returns_every_requested_row(self):
        catalog = Catalog()
        records = catalog.resolve_batch(["HD 10000", "HD 10007"])
        self.assertEqual(sorted(records), ["HD 10000", "HD 10007"])
        self.assertEqual(records["HD 10000"]["designation"], "HD 10000")

    def test_repeated_designations_collapse(self):
        catalog = Catalog()
        records = catalog.resolve_batch(["HD 10014", "HD 10014"])
        self.assertEqual(list(records), ["HD 10014"])
        self.assertEqual(catalog.known(), ["HD 10014"])

    def test_lookup_returns_a_single_row(self):
        catalog = Catalog()
        record = catalog.lookup("HD 10021")
        self.assertEqual(record["designation"], "HD 10021")

    def test_unknown_designation_raises(self):
        catalog = Catalog()
        with self.assertRaises(registry.UnknownDesignation):
            catalog.resolve_batch(["HD 3"])


if __name__ == "__main__":
    unittest.main()
