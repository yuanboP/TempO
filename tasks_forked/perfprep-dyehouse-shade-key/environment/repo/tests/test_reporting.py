import unittest

from dyehouse.inspection import describe_recipe, preview_lot
from dyehouse.loading import bundles_for_recipes
from dyehouse.planning import plan_run
from dyehouse.recipes import Lot, default_catalog
from dyehouse.reporting import HEADER, calibration_notes, run_sheet
from dyehouse.workload import weekly_lots


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.catalog = default_catalog()

    def test_run_sheet_has_a_line_per_lot(self):
        lots = weekly_lots(6)
        sheet = run_sheet(plan_run(self.catalog, lots))
        lines = sheet.splitlines()
        self.assertEqual(lines[0], HEADER)
        self.assertEqual(len(lines), len(lots) + 1)

    def test_calibration_notes(self):
        bundles = bundles_for_recipes(["R-100", "R-205"], self.catalog)
        notes = calibration_notes(bundles)
        self.assertEqual(sorted(notes), ["R-100", "R-205"])
        self.assertEqual(notes["R-100"]["code"], "AZUR")

    def test_preview_lot(self):
        lot = Lot("L-77", "R-260", 500, -2, "cotton")
        preview = preview_lot(lot, self.catalog)
        self.assertEqual(preview["code"], "INDG")
        self.assertEqual(preview["tint"], -2)
        self.assertTrue(preview["shade_key"].startswith("INDG-"))

    def test_describe_recipe(self):
        described = describe_recipe("R-380", self.catalog)
        self.assertEqual(described["code"], "TYRN")
        self.assertEqual(described["dwell"], 61)


if __name__ == "__main__":
    unittest.main()
