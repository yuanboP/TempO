
import unittest

from csvscan import Source
from csvscan.daily import totals
from csvscan.stats import column_max, column_min, column_sum, distinct_count, row_count

HEADER = ["name", "amount"]
ROWS = [["a", "1"], ["b", "5"], ["a", "3"]]


class TestStats(unittest.TestCase):
    def setUp(self):
        self.source = Source(HEADER, ROWS)

    def test_row_count(self):
        self.assertEqual(row_count(self.source), 3)

    def test_column_sum(self):
        self.assertEqual(column_sum(self.source, "amount"), 9.0)

    def test_column_max_min(self):
        self.assertEqual(column_max(self.source, "amount"), 5.0)
        self.assertEqual(column_min(self.source, "amount"), 1.0)

    def test_distinct(self):
        self.assertEqual(distinct_count(self.source, "name"), 2)


class TestDaily(unittest.TestCase):
    def test_totals(self):
        self.assertEqual(totals(Source(HEADER, ROWS), "amount"),
                         {"rows": 3, "total": 9.0})


if __name__ == "__main__":
    unittest.main()
