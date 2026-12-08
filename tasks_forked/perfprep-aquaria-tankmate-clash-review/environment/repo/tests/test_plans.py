import unittest

from stocking import model, plans, taxonomy


def _plan(entries, litres=180, floor=4500):
    return model.Plan("demo", litres, floor, [model.Entry(a, b) for a, b in entries])


class PlanTest(unittest.TestCase):
    def test_clean_plan(self):
        plan = _plan([("neon-tetra", 12), ("bronze-cory", 8)])
        review = plans.review_plan(plan)
        self.assertTrue(review.ok(), review.findings)

    def test_group_size_flagged(self):
        plan = _plan([("neon-tetra", 3), ("bronze-cory", 8)])
        review = plans.review_plan(plan)
        self.assertEqual(review.codes(), ("group-size",))
        self.assertEqual(review.of_code("group-size")[0].subject, "paracheirodon-innesi")

    def test_temperature_conflict(self):
        plan = _plan([("sewellia-lineolata", 4), ("mikrogeophagus-ramirezi", 2)])
        self.assertIn("temp-band", plans.review_plan(plan).codes())

    def test_bioload_flagged(self):
        plan = _plan([("metynnis-argenteus", 6)], litres=60, floor=99999)
        self.assertIn("bioload", plans.review_plan(plan).codes())

    def test_duplicate_species_rejected(self):
        with self.assertRaises(model.DuplicateSpecies):
            _plan([("guppy", 3), ("poecilia-reticulata", 2)])

    def test_findings_sorted_and_unique(self):
        plan = _plan([("neon-tetra", 2), ("corydoras-panda", 2)])
        findings = plans.review_plan(plan).findings
        self.assertEqual(list(findings), sorted(set(findings)))

    def test_preview_addition(self):
        plan = _plan([("neon-tetra", 12)])
        preview = plans.preview_addition(plan, "cardinal-tetra")
        self.assertEqual(preview.species_id, "paracheirodon-axelrodi")
        self.assertIn("shoaling", preview.shared)

    def test_unknown_species_rejected(self):
        with self.assertRaises(taxonomy.UnknownSpecies):
            _plan([("nessie", 1)])


if __name__ == "__main__":
    unittest.main()
