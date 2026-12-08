import unittest

from cellar.model import Bottle
from cellar.racks import duplicate_slots, occupancy, rack_breakdown, shelf_of
from fixtures import SAMPLE


class RackTests(unittest.TestCase):
    def test_shelf_levels(self):
        self.assertEqual(shelf_of(SAMPLE[0]), 0)
        self.assertEqual(shelf_of(SAMPLE[5]), 1)

    def test_occupancy_counts_per_rack(self):
        self.assertEqual(occupancy(SAMPLE), {"A": 3, "B": 3, "C": 1})

    def test_rack_breakdown_uses_canonical_labels(self):
        breakdown = rack_breakdown(SAMPLE)
        self.assertEqual(
            breakdown["A"],
            {"Cotes Du Rhone / Gigondas": 2, "Burgundy / Saint Aubin": 1},
        )

    def test_duplicate_slots(self):
        doubled = SAMPLE + [Bottle("t99", "A", 1, "Loire", "Chinon", 2021)]
        self.assertEqual(duplicate_slots(doubled), {"A01": ["t01", "t99"]})


if __name__ == "__main__":
    unittest.main()
