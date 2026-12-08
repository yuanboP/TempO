import unittest

from vaultgrid import policy as policy_mod

from tests.fixtures import POLICY_DOCUMENT, build_policy


class PolicyTests(unittest.TestCase):
    def test_from_mapping(self):
        policy = build_policy()
        self.assertEqual(policy.name, "svalbard-2029")
        self.assertEqual(len(policy.rules()), 6)

    def test_vaults_sorted(self):
        policy = build_policy()
        self.assertEqual(
            policy.vaults(),
            ["V-AMBIENT", "V-COLD-1", "V-COLD-2", "V-COLD-3", "V-DRY-1", "V-DRY-2"],
        )

    def test_duplicate_labels_rejected(self):
        document = {
            "name": "dupes",
            "rules": [
                {"label": "a", "pattern": "X-**", "vault": "V1", "capacity": 10},
                {"label": "a", "pattern": "Y-**", "vault": "V2", "capacity": 10},
            ],
        }
        with self.assertRaises(policy_mod.PolicyError):
            policy_mod.Policy.from_mapping(document)

    def test_capacity_must_be_positive(self):
        with self.assertRaises(policy_mod.PolicyError):
            policy_mod.Rule("a", "X-**", "V1", 0)

    def test_missing_rules_key(self):
        with self.assertRaises(policy_mod.PolicyError):
            policy_mod.Policy.from_mapping({"name": "x"})

    def test_round_trip(self):
        policy = build_policy()
        self.assertEqual(policy.as_dict()["rules"][0]["label"], "andean-potato")
        self.assertEqual(len(POLICY_DOCUMENT["rules"]), 6)


if __name__ == "__main__":
    unittest.main()
