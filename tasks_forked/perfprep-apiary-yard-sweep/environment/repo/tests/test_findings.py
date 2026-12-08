import unittest

from apiary.findings import (
    grade_summary,
    inspection_row,
    requeen_row,
    rows_for_tags,
    sweep_row,
    treatment_row,
    worst_grade,
)
from apiary.hives import Hive, Observation


class TestFindings(unittest.TestCase):
    def setUp(self):
        self.hive = Hive(tag="H-07", slot=7, queen_marked=True)
        self.obs = [Observation("brood", 3), Observation("stores", 2, "light")]

    def test_grade_summary_joins_phrases(self):
        self.assertEqual(grade_summary(self.obs), "brood:sound,stores:fair")

    def test_grade_summary_of_nothing(self):
        self.assertEqual(grade_summary([]), "none")

    def test_worst_grade(self):
        self.assertEqual(worst_grade(self.obs), 2)
        self.assertEqual(worst_grade([]), 0)

    def test_sweep_row_shape(self):
        row = sweep_row(self.hive, self.obs, "2024-05-11")
        self.assertEqual(row["form"], "sweep")
        self.assertEqual(row["hive"], "H-07")
        self.assertEqual(row["slot"], 7)
        self.assertEqual(row["worst"], 2)

    def test_inspection_row_carries_marking(self):
        row = inspection_row(self.hive, self.obs, "2024-05-11")
        self.assertTrue(row["marked"])

    def test_treatment_and_requeen_rows(self):
        t = treatment_row(self.hive, "thymol", 12, "2024-05-11")
        self.assertEqual(t["dose_g"], 12)
        r = requeen_row(self.hive, "Buckfast nuc", "2024-05-12")
        self.assertEqual(r["source"], "Buckfast nuc")

    def test_rows_for_tags(self):
        rows = [sweep_row(self.hive, [], "2024-05-11")]
        self.assertEqual(rows_for_tags(rows), ["H-07"])


if __name__ == "__main__":
    unittest.main()
