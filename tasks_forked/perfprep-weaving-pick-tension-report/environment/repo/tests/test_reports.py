import unittest

from loomworks.registry import DraftRegistry
from loomworks.reports import run_summary, shaft_load_report
from loomworks.samples import sample_drafts, sample_run


class TestReports(unittest.TestCase):
    def setUp(self):
        self.registry = DraftRegistry(sample_drafts())
        self.run = sample_run(64)

    def test_run_summary_shape(self):
        rows = run_summary(self.run, self.registry)
        self.assertEqual([r["draft_id"] for r in rows], self.run.draft_ids())
        self.assertEqual(sum(r["picks"] for r in rows), 64)
        for row in rows:
            self.assertTrue(row["steps_used"])
            self.assertGreaterEqual(row["worst_float"], 1)

    def test_shaft_load_report(self):
        rows = shaft_load_report(self.run, self.registry)
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertGreater(row["lifted_ends"], 0)
            self.assertIn(row["grade"], {"firm", "supple", "slack", "unstable"})


if __name__ == "__main__":
    unittest.main()
