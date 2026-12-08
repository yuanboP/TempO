import unittest

from atelier import blocks, compiler, grading


DRAFT = {
    "sizes": ["36", "38", "40"],
    "anchor": "38",
    "base": {"chest": 100.0, "waist": 92.0, "back": 43.0},
    "steps": {"chest": 4.0, "waist": 4.0, "back": 1.0},
    "ease": 5.0,
}


class GradeTest(unittest.TestCase):
    def test_run_covers_every_size(self):
        rows = grading.grade_run("house/shirt")
        self.assertEqual([row["size"] for row in rows], ["36", "38", "40", "42", "44"])

    def test_subset_keeps_the_order_given(self):
        rows = grading.grade_run("house/shirt", ["44", "36"])
        self.assertEqual([row["size"] for row in rows], ["44", "36"])

    def test_grade_size_matches_the_run(self):
        rows = grading.grade_run("house/jacket", ["50"])
        self.assertEqual(grading.grade_size("house/jacket", "50"), rows[0]["points"])

    def test_larger_size_is_larger(self):
        small = grading.grade_size("house/shirt", "36")
        large = grading.grade_size("house/shirt", "44")
        self.assertGreater(large["chest"], small["chest"])

    def test_unknown_size(self):
        with self.assertRaises(blocks.BlockError):
            grading.grade_size("house/shirt", "99")

    def test_sheet_reports_the_anchor(self):
        sheet = grading.sheet_for("house/trouser")
        self.assertEqual(sheet["anchor"], "32")
        self.assertEqual(len(sheet["run"]), 4)

    def test_submission_matches_the_same_spec_registered(self):
        blocks.register("test/draft", DRAFT)
        self.assertEqual(
            grading.import_submission(DRAFT),
            grading.grade_run("test/draft"),
        )

    def test_grader_is_reused_for_a_registered_block(self):
        first = compiler.load_block("house/shirt")
        second = compiler.load_block("house/shirt")
        self.assertIs(first, second)

    def test_carries(self):
        self.assertTrue(grading.carries("house/jacket", "46"))
        self.assertFalse(grading.carries("house/jacket", "60"))
