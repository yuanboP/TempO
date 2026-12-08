import unittest

from stratum import correlate

from tests.fixtures import IRONSTONE, LIMESTONE, SANDSTONE, SHALE, section


class CorrelateTests(unittest.TestCase):
    def setUp(self):
        self.left = section("BH-1", [SANDSTONE, LIMESTONE, SHALE])
        self.right = section("BH-2", [LIMESTONE, SHALE, IRONSTONE])

    def test_pairs_are_shared_units(self):
        pairs = correlate.align_sections(self.left, self.right)
        self.assertEqual(
            [(a.core_id, b.core_id) for a, b in pairs],
            [("BH-1-01", "BH-2-00"), ("BH-1-02", "BH-2-01")],
        )

    def test_each_core_used_once(self):
        left = section("BH-1", [LIMESTONE, LIMESTONE])
        right = section("BH-2", [LIMESTONE])
        pairs = correlate.align_sections(left, right)
        self.assertEqual(len(pairs), 1)

    def test_unmatched(self):
        left_over = correlate.unmatched(self.left, self.right)
        self.assertEqual([c.core_id for c in left_over], ["BH-1-00"])

    def test_no_overlap(self):
        left = section("BH-1", [SANDSTONE])
        right = section("BH-2", [IRONSTONE])
        self.assertEqual(correlate.align_sections(left, right), [])


if __name__ == "__main__":
    unittest.main()
