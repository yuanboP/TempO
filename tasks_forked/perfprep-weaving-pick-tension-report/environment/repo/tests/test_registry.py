import unittest

from loomworks.registry import DraftRegistry, UnknownDraft
from loomworks.samples import sample_drafts


class TestRegistry(unittest.TestCase):
    def setUp(self):
        self.registry = DraftRegistry(sample_drafts())

    def test_lookup(self):
        self.assertEqual(len(self.registry), 4)
        self.assertIn("dr-huck", self.registry)
        self.assertEqual(self.registry.draft("dr-huck").name, "Huck lace")

    def test_unknown(self):
        with self.assertRaises(UnknownDraft):
            self.registry.draft("dr-nope")

    def test_plan_matches_draft(self):
        plan = self.registry.plan_for("dr-twill")
        self.assertEqual(plan, self.registry.draft("dr-twill").shed_plan())
        self.assertEqual(plan.step_count(), 16)

    def test_readding_replaces(self):
        drafts = sample_drafts()
        self.registry.add(drafts[0])
        self.assertEqual(len(self.registry), 4)


if __name__ == "__main__":
    unittest.main()
