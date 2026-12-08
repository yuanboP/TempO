import unittest

from atelier import grading, markers


SUBMISSION = {
    "sizes": ["s", "m"],
    "anchor": "s",
    "base": {"chest": 96.0, "back": 42.0, "sleeve": 60.0},
    "steps": {"chest": 4.0, "back": 1.0, "sleeve": 1.5},
}


class MarkerTest(unittest.TestCase):
    def test_plan_covers_the_run(self):
        plan = markers.plan_marker("house/shirt")
        self.assertEqual(len(plan), 5)
        self.assertTrue(all(entry["metres"] > 0 for entry in plan))

    def test_plan_subset(self):
        plan = markers.plan_marker("house/jacket", ["48"])
        self.assertEqual([entry["size"] for entry in plan], ["48"])

    def test_total(self):
        plan = markers.plan_marker("house/trouser")
        self.assertAlmostEqual(
            markers.total_metres(plan),
            round(sum(entry["metres"] for entry in plan), 3),
        )

    def test_submission_plan_matches_grading(self):
        plan = markers.plan_submission(SUBMISSION)
        rows = grading.import_submission(SUBMISSION)
        self.assertEqual(
            [entry["size"] for entry in plan],
            [row["size"] for row in rows],
        )
