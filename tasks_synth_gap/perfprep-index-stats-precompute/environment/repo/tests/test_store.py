import unittest

from quarry.store import TableStore


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.store = TableStore()
        self.store.load("pets", ["pet_id", "species"], [(1, "cat"), (2, "dog"), (3, "cat")])

    def test_rows(self):
        self.assertEqual(self.store.rows("pets"), [(1, "cat"), (2, "dog"), (3, "cat")])

    def test_column(self):
        self.assertEqual(self.store.column("pets", "species"), ["cat", "dog", "cat"])

    def test_unknown_table(self):
        with self.assertRaises(KeyError):
            self.store.rows("plants")

    def test_unknown_column(self):
        with self.assertRaises(KeyError):
            self.store.column("pets", "age")

    def test_ragged_row_rejected(self):
        with self.assertRaises(ValueError):
            self.store.load("bad", ["a", "b"], [(1,)])

    def test_reload_replaces(self):
        self.store.load("pets", ["pet_id"], [(9,)])
        self.assertEqual(self.store.rows("pets"), [(9,)])

    def test_tables_in_load_order(self):
        self.store.load("owners", ["owner_id"], [(1,)])
        self.assertEqual(self.store.tables(), ["pets", "owners"])


if __name__ == "__main__":
    unittest.main()
