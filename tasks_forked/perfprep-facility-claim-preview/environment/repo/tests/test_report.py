import unittest

from zonecast import report
from zonecast.loader import load_sheet

from .sheets import SITE


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.registry = load_sheet(SITE)

    def test_handler_table_keeps_sheet_order(self):
        rows = report.handler_table(self.registry)
        self.assertEqual(rows[0]["handler"], "north_riser_valves")
        self.assertEqual(rows[0]["note"], "the retrofitted riser")
        self.assertEqual(len(rows), 6)

    def test_channel_summary(self):
        self.assertEqual(
            report.channel_summary(self.registry), {"control": 3, "telemetry": 3}
        )

    def test_resolution_order(self):
        order = report.resolution_order(self.registry)
        self.assertEqual(order[0], "north/riser-3/valve/:point")
        self.assertEqual(order[-1], "south/**")

    def test_trace_hit(self):
        self.assertEqual(
            report.trace(self.registry, "north/riser-1/meter/02"),
            {
                "address": "north/riser-1/meter/02",
                "handler": "meters",
                "channel": "telemetry",
                "params": {"riser": "riser-1", "point": "02"},
            },
        )

    def test_trace_miss(self):
        self.assertEqual(
            report.trace(self.registry, "west/nothing"),
            {"address": "west/nothing", "handler": None, "channel": None, "params": {}},
        )

    def test_shadowed(self):
        hidden = report.shadowed(self.registry)
        self.assertEqual(
            hidden,
            [
                {
                    "pattern": "south/**",
                    "shadowed_by": "south/*/valve/:point",
                    "example": "south/riser-9/valve/02",
                }
            ],
        )

    def test_orphan_handlers(self):
        self.assertEqual(
            report.orphan_handlers(self.registry, {"valves", "meters"}),
            ["north_riser_valves", "roof_units", "south_catchall"],
        )


if __name__ == "__main__":
    unittest.main()
