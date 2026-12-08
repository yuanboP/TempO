import unittest

from dyehouse import planning
from tests.fixtures import build_plant, sample_sheet


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.plant = build_plant()
        self.sheet = sample_sheet()

    def test_vat_loading(self):
        rows = planning.vat_loading(self.plant, self.sheet)
        self.assertEqual([row["vat"] for row in rows], ["JET-1", "JET-2", "WINCH-A"])
        self.assertEqual(rows[0]["lots"], 2)
        self.assertAlmostEqual(rows[0]["goods_kg"], 420.0)

    def test_recipe_spread(self):
        rows = planning.recipe_spread(self.plant, self.sheet)
        codes = [row["recipe"] for row in rows]
        self.assertEqual(codes, ["NAVY-114", "OLIVE-207", "ROSE-063"])
        for row in rows:
            self.assertLessEqual(row["shallowest"], row["deepest"])

    def test_sheet_order(self):
        ordered = planning.sheet_order(self.sheet)
        self.assertEqual(ordered[0]["vat"], "JET-1")
        self.assertEqual(len(ordered), len(self.sheet))


if __name__ == "__main__":
    unittest.main()
