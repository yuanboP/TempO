import unittest

from barrelhouse.audit import rack_counts, ullage_totals
from barrelhouse.blending import blend_candidates
from barrelhouse.probe import cask_report, cask_state
from barrelhouse.racking import racking_order
from tests.fixtures import DAY, build_registry


class FloorToolsTest(unittest.TestCase):
    def setUp(self):
        self.registry = build_registry()

    def test_racking_order_is_worst_first(self):
        self.assertEqual(racking_order(self.registry, DAY), ["B-01", "A-03"])

    def test_blend_candidates_are_sorted(self):
        self.assertEqual(blend_candidates(self.registry, DAY, "north"), ["A-01", "A-02"])
        self.assertEqual(blend_candidates(self.registry, DAY, "south"), ["B-02", "B-03"])

    def test_ullage_totals(self):
        self.assertEqual(ullage_totals(self.registry), {"north": 22, "south": 25})

    def test_rack_counts(self):
        self.assertEqual(rack_counts(self.registry), {"north": 3, "south": 3})

    def test_cask_state(self):
        self.assertEqual(cask_state(self.registry, "B-01", DAY), "urgent")

    def test_cask_report(self):
        self.assertEqual(
            cask_report(self.registry, "A-03", DAY),
            {"code": "A-03", "rack": "north", "state": "due", "ullage_mm": 13},
        )


if __name__ == "__main__":
    unittest.main()
