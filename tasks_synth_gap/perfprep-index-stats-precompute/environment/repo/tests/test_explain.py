import unittest

from quarry import explain
from quarry.store import TableStore


class ExplainTest(unittest.TestCase):
    def setUp(self):
        self.store = TableStore()
        self.store.load("pets", ["pet_id", "species"], [(1, "cat"), (2, "dog"), (3, "cat")])

    def test_describe(self):
        self.assertEqual(explain.describe(self.store, "pets"),
                         "pets (3 rows)\n"
                         "  pet_id           int      3\n"
                         "  species          text     2")

    def test_catalog(self):
        self.store.load("owners", ["owner_id"], [(7,)])
        rendered = explain.catalog(self.store)
        self.assertIn("pets (3 rows)", rendered)
        self.assertIn("owners (1 rows)", rendered)


if __name__ == "__main__":
    unittest.main()
