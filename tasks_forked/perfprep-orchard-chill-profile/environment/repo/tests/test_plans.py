import unittest

from grovekeep import fixtures
from grovekeep.plans import spray_plan, thinning_order
from grovekeep.pollination import pollen_groups, unpartnered
from grovekeep.registry import CatalogueLink
from grovekeep.session import GroveSession


def build(count=9):
    return GroveSession(CatalogueLink(fixtures.demo_store()), fixtures.demo_blocks(count))


class PlanTests(unittest.TestCase):
    def test_spray_plan_skips_uncatalogued_blocks(self):
        session = build()
        plan = spray_plan(session)
        self.assertEqual(len(plan), 8)
        self.assertNotIn("B007", [row["block"] for row in plan])

    def test_spray_plan_passes_follow_chill(self):
        session = build()
        rows = {row["block"]: row for row in spray_plan(session)}
        self.assertEqual(rows["B001"]["passes"], 3)
        self.assertEqual(rows["B002"]["passes"], 2)
        self.assertEqual(rows["B001"]["litres"], 3 * 6 * 4)

    def test_thinning_order_is_by_chill_descending(self):
        session = build()
        order = thinning_order(session)
        self.assertEqual(order[0], "B003")
        self.assertNotIn("B007", order)

    def test_pollen_groups(self):
        session = build()
        groups = pollen_groups(session)
        self.assertEqual(groups["C"], ["B003"])
        self.assertEqual(sorted(groups), ["A", "B", "C", "D"])
        self.assertIn("B003", unpartnered(session))


if __name__ == "__main__":
    unittest.main()
