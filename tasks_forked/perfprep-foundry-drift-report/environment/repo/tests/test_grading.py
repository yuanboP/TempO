import unittest

from meltworks.assay import Heat, read_rows
from meltworks.grading import breach_counts, certify, grade_batch, spot_check
from meltworks.recipes import UnknownGrade, load

GOOD = {"Cr": 22.5, "Ni": 5.5, "Mo": 3.2, "N": 0.18, "C": 0.020, "Mn": 1.2}
LOW_MO = dict(GOOD, Mo=2.4)
BAD = dict(GOOD, Cr=18.0, Mo=1.0, N=0.05)


class GradingTest(unittest.TestCase):
    def setUp(self):
        self.recipe = load("duplex-2205")
        self.heats = [
            Heat("H-1", dict(GOOD)),
            Heat("H-2", dict(LOW_MO)),
            Heat("H-3", dict(BAD)),
        ]

    def test_statuses(self):
        statuses = [verdict.status for verdict in grade_batch(self.recipe, self.heats)]
        self.assertEqual(statuses, ["accept", "rework", "reject"])

    def test_certify_splits(self):
        shipping, held = certify(self.recipe, self.heats)
        self.assertEqual([v.heat_id for v in shipping], ["H-1"])
        self.assertEqual([v.heat_id for v in held], ["H-2", "H-3"])

    def test_breach_counts(self):
        counts = breach_counts(self.recipe, self.heats)
        self.assertEqual(counts["Mo"], 2)
        self.assertEqual(counts["Cr"], 1)

    def test_spot_check_matches_batch(self):
        batch = grade_batch(self.recipe, self.heats)
        for heat, verdict in zip(self.heats, batch):
            self.assertEqual(spot_check("duplex-2205", heat), verdict)

    def test_unknown_grade(self):
        with self.assertRaises(UnknownGrade):
            load("nonesuch")

    def test_read_rows(self):
        heats = read_rows([{"heat_id": "H-9", "Cr": 22.0}])
        self.assertEqual(heats[0].assay, {"Cr": 22.0})


if __name__ == "__main__":
    unittest.main()
