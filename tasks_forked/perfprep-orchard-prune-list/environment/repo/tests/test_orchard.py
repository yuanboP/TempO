import unittest

from orchard import canopy, grading, inspector, loader, report


class OrchardTests(unittest.TestCase):
    def setUp(self):
        canopy.forget()
        self.blocks = loader.sample_orchard()

    def test_sample_shape(self):
        self.assertEqual(len(self.blocks), 2)
        for block in self.blocks:
            self.assertEqual(block.tree_count(), 48)

    def test_survey_covers_every_tree(self):
        block = self.blocks[0]
        survey = canopy.survey_block(block)
        self.assertEqual(len(survey.exposure), block.tree_count())
        self.assertEqual(sorted(survey.row_mean), [0, 1, 2, 3, 4, 5])

    def test_survey_is_stable(self):
        block = self.blocks[0]
        first = canopy.survey_block(block)
        canopy.forget(block.key)
        second = canopy.survey_block(block)
        self.assertEqual(first.exposure, second.exposure)

    def test_bands_partition_the_block(self):
        block = self.blocks[1]
        bands = grading.yield_bands(block)
        total = sum(len(ids) for ids in bands.values())
        self.assertEqual(total, block.tree_count())

    def test_band_of_matches_bands(self):
        block = self.blocks[0]
        bands = grading.yield_bands(block)
        for name, ids in bands.items():
            for tree_id in ids:
                self.assertEqual(grading.band_of(block, tree_id), name)

    def test_thin_candidates_are_dimmest(self):
        block = self.blocks[0]
        survey = canopy.survey_block(block)
        picked = grading.thin_candidates(block, limit=4)
        self.assertEqual(len(picked), 4)
        worst = sorted(survey.exposure.values())[:4]
        self.assertEqual(sorted(survey.exposure[t] for t in picked), worst)

    def test_row_ranking_is_sorted(self):
        block = self.blocks[1]
        ranked = grading.row_ranking(block)
        means = [mean for _index, mean in ranked]
        self.assertEqual(means, sorted(means, reverse=True))

    def test_inspector_agrees_with_survey(self):
        block = self.blocks[0]
        survey = canopy.survey_block(block)
        tree_id = block.rows[2].trees[3].id
        described = inspector.describe_tree(block, tree_id)
        self.assertEqual(described["exposure"], survey.exposure[tree_id])
        self.assertEqual(described["block"], block.key)

    def test_harvest_report_sections(self):
        out = report.harvest_report(self.blocks)
        self.assertEqual([e["block"] for e in out], [b.key for b in self.blocks])
        for entry in out:
            self.assertEqual(entry["trees"], 48)
            self.assertIn("bands", entry)
            self.assertEqual(len(entry["rows"]), 6)


if __name__ == "__main__":
    unittest.main()
