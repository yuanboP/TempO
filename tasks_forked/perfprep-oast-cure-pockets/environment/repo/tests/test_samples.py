import unittest

from oasting.samples import compare_controls, dry_sample
from oasting.types import Pocket


class SampleTests(unittest.TestCase):
    def test_dry_sample_matches_variety_target(self):
        pocket = Pocket("LAB-1", "Hallertau", 1.5, 0.76)
        reading = dry_sample(pocket, "sample-1")
        self.assertEqual(reading.label, "LAB-1")
        self.assertEqual(reading.moisture, 0.09)

    def test_compare_controls_returns_pair(self):
        a = Pocket("C1", "Cascade", 1.2, 0.80)
        b = Pocket("C2", "Cascade", 1.1, 0.79)
        left, right = compare_controls(a, b, "sample-2")
        self.assertEqual(left.variety, "Cascade")
        self.assertEqual(right.variety, "Cascade")
        self.assertEqual(left.moisture, right.moisture)


if __name__ == "__main__":
    unittest.main()
