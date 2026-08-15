import unittest

from quarry import planner
from quarry.store import TableStore


class JoinCandidatesTest(unittest.TestCase):
    def setUp(self):
        self.store = TableStore()
        self.store.load("orders", ["order_id", "customer_id", "sku"], [(1, 10, "a")])
        self.store.load("customers", ["customer_id", "city"], [(10, "oslo")])
        self.store.load("items", ["sku", "price"], [("a", 3)])

    def test_shared_columns(self):
        found = planner.join_candidates(self.store, ["orders", "customers", "items"])
        self.assertEqual(found, [
            ("orders", "customer_id", "customers", "customer_id"),
            ("orders", "sku", "items", "sku"),
        ])

    def test_no_shared_columns(self):
        self.assertEqual(planner.join_candidates(self.store, ["customers", "items"]), [])

    def test_unknown_table(self):
        with self.assertRaises(KeyError):
            planner.join_candidates(self.store, ["orders", "ghost"])


if __name__ == "__main__":
    unittest.main()
