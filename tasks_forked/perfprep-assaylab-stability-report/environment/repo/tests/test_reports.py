import unittest

from assaylab import audit, catalog, hardware, panels, reports


SAMPLES = [
    catalog.Sample("s-1", "steel", 12.0, 12.1),
    catalog.Sample("s-2", "brass", 9.0, 8.8),
    catalog.Sample("s-3", "steel", 12.0, 11.4),
    catalog.Sample("s-4", "titanium", 20.0, 20.4),
    catalog.Sample("s-5", "brass", 9.0, 9.05),
]


class ReportTest(unittest.TestCase):
    def setUp(self):
        hardware.BENCHES.stand_down()

    def test_panel_keeps_input_order(self):
        idents = [ident for ident, _ in panels.run_panel("alloy-a", SAMPLES)]
        self.assertEqual(idents, ["s-1", "s-2", "s-3", "s-4", "s-5"])

    def test_panel_spread_is_non_negative(self):
        self.assertGreater(panels.panel_spread("alloy-a", SAMPLES), 0.0)
        self.assertEqual(panels.panel_spread("alloy-a", []), 0.0)

    def test_coverage_counts(self):
        report = reports.coverage_report("alloy-a", SAMPLES)
        self.assertEqual(sorted(report), ["brass", "steel", "titanium"])
        self.assertEqual(report["steel"][0], 2)
        self.assertEqual(report["titanium"][0], 1)

    def test_material_leaders(self):
        leaders = reports.material_leaders("alloy-a", SAMPLES)
        self.assertEqual(leaders["steel"], "s-1")
        self.assertEqual(leaders["titanium"], "s-4")

    def test_recheck_only_returns_flagged(self):
        got = audit.recheck_flagged("alloy-a", SAMPLES, ["s-2", "s-4"])
        self.assertEqual(sorted(got), ["s-2", "s-4"])

    def test_settled_is_sorted(self):
        got = audit.settled("alloy-a", SAMPLES, ["s-1", "s-2", "s-3", "s-4", "s-5"])
        self.assertEqual(got, sorted(got))


if __name__ == "__main__":
    unittest.main()
