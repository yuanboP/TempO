import unittest

from quarry import scan
from quarry.store import TableStore


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.store = TableStore()
        self.store.load("readings", ["sensor", "value"],
                        [("a", 3), ("b", 7), ("a", 3), ("c", 5)])

    def test_distinct_count(self):
        self.assertEqual(scan.distinct_count(self.store, "readings", "sensor"), 3)

    def test_value_range(self):
        self.assertEqual(scan.value_range(self.store, "readings", "value"), (3, 7))

    def test_value_range_empty(self):
        self.store.load("empty", ["x"], [])
        self.assertIsNone(scan.value_range(self.store, "empty", "x"))

    def test_frequency(self):
        self.assertEqual(scan.frequency(self.store, "readings", "sensor", "a"), 2)

    def test_unknown_column(self):
        with self.assertRaises(KeyError):
            scan.distinct_count(self.store, "readings", "ghost")


if __name__ == "__main__":
    unittest.main()
