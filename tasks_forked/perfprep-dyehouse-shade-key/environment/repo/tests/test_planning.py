import unittest

from dyehouse.loading import bundles_for_recipes, calibration_for
from dyehouse.planning import plan_lot, plan_run, run_totals
from dyehouse.recipes import Lot, default_catalog
from dyehouse.workload import weekly_lots


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.catalog = default_catalog()
        self.lots = weekly_lots(12)

    def test_plan_run_covers_every_lot(self):
        records = plan_run(self.catalog, self.lots)
        self.assertEqual(len(records), len(self.lots))
        self.assertEqual(
            [r["lot_id"] for r in records], [lot.lot_id for lot in self.lots]
        )

    def test_vessels_respect_capacity(self):
        records = plan_run(self.catalog, self.lots)
        for record in records:
            self.assertGreaterEqual(record["vessels"], 1)
            for charge in record["charges"]:
                self.assertLessEqual(charge["litres"], 420.0)

    def test_silk_drops_caustic(self):
        lot = Lot("L-9", "R-100", 400, 0, "silk")
        bundles = bundles_for_recipes(["R-100"], self.catalog)
        record = plan_lot(lot, bundles["R-100"], self.catalog)
        self.assertNotIn("caustic", record["dosing"])
        self.assertIn("levelling", record["dosing"])

    def test_stage_clock_is_contiguous(self):
        records = plan_run(self.catalog, self.lots)
        for record in records:
            clock = 0
            for stage in record["stages"]:
                self.assertEqual(stage["starts_at"], clock)
                clock += stage["minutes"]
            self.assertEqual(clock, record["total_minutes"])

    def test_totals(self):
        records = plan_run(self.catalog, self.lots)
        totals = run_totals(records)
        self.assertEqual(totals["lots"], len(records))
        self.assertEqual(totals["vessels"], sum(r["vessels"] for r in records))

    def test_calibration_for_applies_lot_tint(self):
        lot = Lot("L-3", "R-311", 250, 6, "linen")
        bundle = calibration_for(lot, self.catalog)
        self.assertEqual(bundle.tint, 6)
        self.assertEqual(bundle.code, "OCHR")


if __name__ == "__main__":
    unittest.main()
