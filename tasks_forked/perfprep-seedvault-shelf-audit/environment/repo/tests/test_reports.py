import unittest

from vaultgrid import reports, shelves

from tests.fixtures import accession_run, build_policy


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.policy = build_policy()
        self.plan = shelves.ShelfPlan.from_policy(self.policy)
        self.codes = accession_run(40)

    def test_occupancy_table_sorted(self):
        table = reports.occupancy_table(self.plan, self.codes)
        self.assertEqual(list(table), sorted(table))
        self.assertTrue(all(count > 0 for count in table.values()))

    def test_rule_usage_covers_every_rule(self):
        usage = reports.rule_usage(self.plan, self.codes)
        self.assertEqual(len(usage), 6)

    def test_unplaced_listing_preserves_order(self):
        unplaced = reports.unplaced_listing(self.plan, self.codes)
        self.assertTrue(unplaced)
        self.assertEqual(unplaced, [c for c in self.codes if c in set(unplaced)])

    def test_shelf_collisions_shape(self):
        collisions = reports.shelf_collisions(self.plan, self.codes)
        for members in collisions.values():
            self.assertGreater(len(members), 1)

    def test_policy_summary(self):
        summary = reports.policy_summary(self.policy)
        self.assertEqual(summary["policy"], "svalbard-2029")
        self.assertEqual(len(summary["rules"]), 6)
        self.assertIsNone(summary["fallback_vault"])

    def test_counts_agree(self):
        table = reports.occupancy_table(self.plan, self.codes)
        unplaced = reports.unplaced_listing(self.plan, self.codes)
        self.assertEqual(sum(table.values()) + len(unplaced), len(self.codes))


if __name__ == "__main__":
    unittest.main()
