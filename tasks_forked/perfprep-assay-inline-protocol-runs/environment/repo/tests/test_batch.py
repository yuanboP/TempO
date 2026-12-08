import unittest

from assaylab import batch
from assaylab.samples import MissingChannel, Sample

from tests.fixtures import PANELS, SOIL, WATER, library


class RunNamedTests(unittest.TestCase):
    def setUp(self):
        self.library = library()

    def test_verdicts_follow_sample_order(self):
        verdicts = batch.run_named(self.library, "water", PANELS)
        self.assertEqual(batch.sample_ids(verdicts), ["S-1", "S-2", "S-3"])

    def test_grades(self):
        verdicts = batch.run_named(self.library, "water", PANELS)
        self.assertEqual([v.grade for v in verdicts], ["pass", "reject", "rework"])

    def test_empty_sample_set(self):
        self.assertEqual(batch.run_named(self.library, "water", []), [])

    def test_single_sample_helper_agrees(self):
        one = batch.run_named_one(self.library, "soil", PANELS[1])
        self.assertEqual(one, batch.run_named(self.library, "soil", PANELS)[1])

    def test_matrix_covers_every_named_protocol(self):
        matrix = batch.run_matrix(self.library, ["water", "soil"], PANELS)
        self.assertEqual(sorted(matrix), ["soil", "water"])
        self.assertEqual([v.grade for v in matrix["soil"]], ["pass", "reject", "reject"])

    def test_group_by_batch(self):
        grouped = batch.run_by_batch(self.library, "water", PANELS)
        self.assertEqual(sorted(grouped), ["B1", "B2"])
        self.assertEqual(len(grouped["B1"]), 2)

    def test_failing_skips_the_passing_grade(self):
        failed = batch.failing(self.library, "water", PANELS)
        self.assertEqual(batch.sample_ids(failed), ["S-2", "S-3"])

    def test_missing_channel_propagates(self):
        with self.assertRaises(MissingChannel):
            batch.run_named(self.library, "water", [Sample("S-9", {"ph": 7.0})])


class RunInlineOneTests(unittest.TestCase):
    def test_matches_the_named_run(self):
        inline = batch.run_inline_one(WATER, PANELS[2])
        named = batch.run_named_one(library(), "water", PANELS[2])
        self.assertEqual(inline, named)

    def test_soil_text(self):
        self.assertEqual(batch.run_inline_one(SOIL, PANELS[0]).grade, "pass")


if __name__ == "__main__":
    unittest.main()
