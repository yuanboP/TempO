import unittest

from sluice.intake import open_run, summarise_card
from sluice.locator import compose
from sluice.report import build_report, district_rollup
from sluice.schedule import order_by_tier, window_plan


def card(district="h3", branch="north", service_class="c"):
    return {
        "locator": compose(district, branch, 7, 12, service_class),
        "operator": "okonkwo",
        "opened_at": "2031-04-02T06:00",
        "readings": [
            {"minutes": 20, "flow_rate": 2.0, "note": "opened"},
            {"minutes": 10, "flow_rate": 1.0},
        ],
    }


class ReportTest(unittest.TestCase):
    def test_report_fields(self):
        report = build_report(open_run(card()))
        self.assertEqual(report["channel"], "H3.NORTH/lat-7/gate-12")
        self.assertEqual(report["district"], "H3")
        self.assertEqual(report["tier"], "primary")
        self.assertEqual(report["entries"], 2)
        self.assertEqual(report["volume"], 50.0)

    def test_card_summary_matches_report(self):
        source = card("b1", "east", "d")
        summary = summarise_card(source)
        report = build_report(open_run(source))
        for key in ("channel", "district", "tier"):
            self.assertEqual(summary[key], report[key])
        self.assertEqual(summary["tier"], "tail")

    def test_rollup(self):
        runs = [open_run(card()), open_run(card("b1", "east", "r"))]
        rollup = district_rollup(runs)
        self.assertEqual(sorted(rollup), ["B1", "H3"])
        self.assertEqual(rollup["H3"]["runs"], 1)

    def test_window_plan(self):
        plan = window_plan(open_run(card("b1", "east", "r")), 100)
        self.assertEqual(plan["granted_minutes"], 70)
        self.assertEqual(plan["used_minutes"], 30)
        self.assertEqual(plan["remaining_minutes"], 40)

    def test_order_by_tier(self):
        runs = [open_run(card("b1", "east", "d")), open_run(card("h3", "north", "c"))]
        ordered = order_by_tier(runs)
        self.assertEqual(ordered[0].locator.district, "H3")


if __name__ == "__main__":
    unittest.main()
