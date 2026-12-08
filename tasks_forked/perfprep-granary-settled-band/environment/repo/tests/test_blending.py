import unittest

from granary.blending import allocate, unmatched
from granary.envelope import forget
from granary.lots import Lot
from granary.spec import spec_from_rows


ROWS = [("feed", 50.0, 58.0), ("mill", 62.0, 68.0)]


class BlendingTests(unittest.TestCase):
    def setUp(self):
        forget()
        self.spec = spec_from_rows("winter", 3, ROWS)

    def test_allocation_splits_on_capacity(self):
        lots = [Lot("L%d" % i, 63.0, 10.0, 6000.0) for i in range(5)]
        plan = allocate(self.spec, lots, bin_capacity_kg=12000.0)
        self.assertEqual(len(plan), 3)
        self.assertEqual(plan[0][0], "mill")

    def test_unmatched_lots_are_listed(self):
        lots = [Lot("A", 63.0, 10.0, 100.0), Lot("B", 60.0, 10.0, 100.0)]
        self.assertEqual(unmatched(self.spec, lots), ("B",))
        self.assertEqual(allocate(self.spec, lots), [("mill", ("A",))])


if __name__ == "__main__":
    unittest.main()
