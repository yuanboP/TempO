import unittest

from quarry import check
from quarry.store import TableStore


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.store = TableStore()
        self.store.load("readings", ["sensor", "value"],
                        [("a", 3), ("b", 7), ("a", 3), ("c", 5)])

    def test_verify_unique(self):
        self.assertFalse(check.verify_unique(self.store, "readings", "sensor"))
        self.store.load("ids", ["n"], [(1,), (2,), (3,)])
        self.assertTrue(check.verify_unique(self.store, "ids", "n"))

    def test_verify_within(self):
        self.assertTrue(check.verify_within(self.store, "readings", "value", 0, 10))
        self.assertFalse(check.verify_within(self.store, "readings", "value", 4, 10))

    def test_verify_within_empty(self):
        self.store.load("empty", ["x"], [])
        self.assertTrue(check.verify_within(self.store, "empty", "x", 0, 1))


if __name__ == "__main__":
    unittest.main()
