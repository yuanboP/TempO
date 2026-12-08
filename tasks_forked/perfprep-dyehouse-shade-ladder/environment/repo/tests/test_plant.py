import unittest

from dyehouse import UnknownRecipe, UnknownVat
from tests.fixtures import build_plant


class PlantTests(unittest.TestCase):
    def setUp(self):
        self.plant = build_plant()

    def test_dye_lot_report(self):
        row = self.plant.dye_lot("navy", "JET-1", 150.0)
        self.assertEqual(row["recipe"], "NAVY-114")
        self.assertEqual(row["vat"], "JET-1")
        self.assertGreater(row["depth"], 0.0)
        self.assertGreater(row["exhaustion"], 0.0)
        self.assertLessEqual(row["exhaustion"], 1.0)

    def test_shade_match_lands_on_the_floor(self):
        row = self.plant.shade_match("ROSE-063", "WINCH-A", 0.5)
        self.assertEqual(row["recipe"], "ROSE-063")
        self.assertGreater(row["goods_kg"], 0.0)
        self.assertLessEqual(row["goods_kg"], 400.0)

    def test_redye_shot(self):
        row = self.plant.redye("OLIVE-207", "JET-2", 90.0, 0.1)
        self.assertGreater(row["shot_gpl"], 0.0)

    def test_vats_for(self):
        self.assertEqual(self.plant.vats_for("SAND-330", 300.0), ["WINCH-A"])

    def test_unknown_inputs_raise(self):
        with self.assertRaises(UnknownRecipe):
            self.plant.dye_lot("TEAL-999", "JET-1", 10.0)
        with self.assertRaises(UnknownVat):
            self.plant.dye_lot("navy", "JET-9", 10.0)


if __name__ == "__main__":
    unittest.main()
