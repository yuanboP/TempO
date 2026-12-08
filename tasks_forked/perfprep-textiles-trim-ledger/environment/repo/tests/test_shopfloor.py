import unittest

from ripstop import costing, intake, layout, nesting, reports

from fixtures import TARP, shop_catalog, week_run


class IntakeTests(unittest.TestCase):
    def setUp(self):
        layout.forget()
        self.catalog = shop_catalog()

    def test_resubmitting_bumps_the_revision(self):
        filed = intake.submit(self.catalog, "TRP", "Yard tarp", 1600, TARP)
        self.assertEqual(filed.revision, 2)

    def test_a_broken_sheet_is_not_filed(self):
        with self.assertRaises(intake.RejectedSubmission):
            intake.submit(self.catalog, "NEW", "Bad", 1400, "piece a 1 x 1 qty 1\n")
        self.assertFalse(self.catalog.has("NEW"))

    def test_a_broken_resubmission_leaves_the_old_one_filed(self):
        with self.assertRaises(intake.RejectedSubmission):
            intake.submit(self.catalog, "TRP", "Yard tarp", 1600, "selvage 900\n")
        self.assertEqual(self.catalog.require("TRP").revision, 1)

    def test_withdraw_removes_the_pattern(self):
        intake.withdraw(self.catalog, "DUF")
        self.assertFalse(self.catalog.has("DUF"))

    def test_plan_from_key_agrees_with_the_filed_plan(self):
        self.assertEqual(
            intake.plan_from_key(self.catalog, "DUF"),
            layout.plan_for(self.catalog.require("DUF")),
        )


class ShopFloorTests(unittest.TestCase):
    def setUp(self):
        layout.forget()
        self.catalog = shop_catalog()
        self.run = week_run()

    def test_run_metres_is_the_sum_of_its_orders(self):
        by_order = sum(
            costing.order_metres(self.catalog, order) for order in self.run.orders
        )
        self.assertAlmostEqual(costing.run_metres(self.catalog, self.run), by_order)

    def test_cost_by_pattern_covers_every_key(self):
        spend = costing.cost_by_pattern(self.catalog, self.run, 4.0)
        self.assertEqual(sorted(spend), ["AWN", "DUF", "TRP"])

    def test_table_minutes_is_positive(self):
        self.assertGreater(costing.table_minutes(self.catalog, self.run), 0)

    def test_short_bolts_are_reported_when_stock_is_empty(self):
        self.assertEqual(
            nesting.bolts_short(self.catalog, self.run, {}), ["AWN", "DUF", "TRP"]
        )

    def test_rows_per_bolt_counts_every_strip(self):
        self.assertEqual(nesting.rows_per_bolt(self.catalog, "TRP"), 2)

    def test_submission_sheet_names_the_pattern(self):
        text = reports.submission_sheet(self.catalog, "AWN")
        self.assertIn("Shop awning", text)
        self.assertIn("trim", text)

    def test_strip_breakdown_lists_every_strip(self):
        rows = reports.strip_breakdown(self.catalog, "DUF")
        self.assertEqual([r["name"] for r in rows], ["body", "end", "strap"])

    def test_run_header_counts_orders(self):
        self.assertIn("12 orders", reports.run_header(self.catalog, self.run))


if __name__ == "__main__":
    unittest.main()
