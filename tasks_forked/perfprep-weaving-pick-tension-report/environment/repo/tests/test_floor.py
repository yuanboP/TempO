import unittest

from loomworks.preview import draft_preview
from loomworks.registry import DraftRegistry
from loomworks.samples import sample_drafts, sample_run
from loomworks.scheduler import beat_order, run_grade, shuttle_changes
from loomworks.warping import beam_load, sett_check


class TestFloor(unittest.TestCase):
    def setUp(self):
        self.drafts = sample_drafts()
        self.registry = DraftRegistry(self.drafts)
        self.run = sample_run(64)

    def test_beat_order(self):
        beats = beat_order(self.run, self.registry)
        self.assertEqual([i for i, _ in beats], list(range(64)))

    def test_shuttle_changes(self):
        self.assertEqual(shuttle_changes(self.run), 63)

    def test_run_grade(self):
        self.assertIn(run_grade(self.run, self.registry),
                      {"firm", "supple", "slack", "unstable"})

    def test_sett_check(self):
        rows = sett_check(self.run, self.registry, reed_dents=10)
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(row["ends"], 320)
            self.assertEqual(row["ends_per_dent"], 32.0)

    def test_beam_load(self):
        rows = beam_load(self.run, self.registry)
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(row["shafts"], 8)

    def test_preview(self):
        rows = draft_preview(self.drafts[0], steps=3, width=20)
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertEqual(len(row), 20)
            self.assertTrue(set(row) <= {"#", "."})


if __name__ == "__main__":
    unittest.main()
