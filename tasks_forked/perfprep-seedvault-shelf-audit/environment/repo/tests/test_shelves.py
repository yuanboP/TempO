import unittest

from vaultgrid import shelves

from tests.fixtures import build_policy


class ShelfPlanTests(unittest.TestCase):
    def setUp(self):
        self.policy = build_policy()
        self.plan = shelves.ShelfPlan.from_policy(self.policy)

    def test_plan_length(self):
        self.assertEqual(len(self.plan), 6)

    def test_assign_claimed(self):
        placement = self.plan.assign("ZEA-2014-KE-0031")
        self.assertEqual(placement.vault, "V-COLD-2")
        self.assertEqual(placement.rule, "east-africa-maize")

    def test_assign_unclaimed(self):
        self.assertIsNone(self.plan.assign("ZEA-2014-PE-0031"))

    def test_shelf_is_stable(self):
        first = self.plan.assign("HOR-2013-MX-0007")
        second = self.plan.assign("HOR-2013-MX-0007")
        self.assertEqual(first.shelf, second.shelf)
        self.assertLess(first.shelf, 200)

    def test_specific_rule_wins(self):
        rules = self.plan.ordered_rules()
        labels = [rule.label for rule in rules]
        self.assertLess(labels.index("anatolian-wheat"), labels.index("barley-any"))

    def test_matcher_lookup(self):
        matcher = self.plan.matcher_for("barley-any")
        self.assertTrue(matcher.matches("HOR-2011-ET-0003"))
        self.assertIsNone(self.plan.matcher_for("nope"))

    def test_fallback_vault(self):
        document = self.policy.as_dict()
        document["fallback_vault"] = "V-QUARANTINE"
        from vaultgrid import policy as policy_mod

        policy = policy_mod.Policy.from_mapping(document)
        plan = shelves.ShelfPlan.from_policy(policy)
        placement = plan.assign("ZEA-2014-PE-0031")
        self.assertEqual(placement.vault, "V-QUARANTINE")
        self.assertEqual(placement.rule, "fallback")

    def test_placement_equality(self):
        left = shelves.Placement("A-1", "V", "r", 3)
        right = shelves.Placement("A-1", "V", "r", 3)
        self.assertEqual(left, right)


if __name__ == "__main__":
    unittest.main()
