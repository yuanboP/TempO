import datetime
import unittest

from hatchery import planner, report, trays
from hatchery.store import SpecStore


def build():
    s = planner.Session(
        SpecStore(),
        [trays.Tray("T1", 60), trays.Tray("T2", 60)],
    )
    clutches = [
        planner.Clutch("C1", "marans", 10, datetime.date(2024, 3, 1)),
        planner.Clutch("C2", "leghorn", 8, datetime.date(2024, 3, 2)),
        planner.Clutch("C3", "marans", 6, datetime.date(2024, 3, 3)),
        planner.Clutch("C4", "hamburg", 12, datetime.date(2024, 3, 4)),
    ]
    return s, planner.plan(s, clutches)


class ReportTests(unittest.TestCase):
    def test_capacity_rows(self):
        s, result = build()
        rows = report.capacity_rows(s, result)
        self.assertEqual(rows[0], {"tray": "T1", "used": 40, "left": 20})
        self.assertEqual(rows[1], {"tray": "T2", "used": 0, "left": 60})

    def test_breed_summary(self):
        s, result = build()
        rows = report.breed_summary(s, result)
        self.assertEqual([r["breed"] for r in rows], ["hamburg", "leghorn", "marans"])
        marans = [r for r in rows if r["breed"] == "marans"][0]
        self.assertEqual(marans["clutches"], 2)
        self.assertEqual(marans["eggs"], 16)
        self.assertEqual(marans["shell"], "dark")

    def test_tolerance_rows(self):
        s, result = build()
        rows = report.tolerance_rows(s, result)
        self.assertEqual([r["clutch"] for r in rows], ["C1", "C2", "C3", "C4"])
        self.assertEqual(rows[0]["drift"], 2)
        self.assertEqual(rows[1]["drift"], 1)

    def test_heavy_frame_codes(self):
        s, result = build()
        self.assertEqual(report.heavy_frame_codes(s, result), ["C1", "C3"])


if __name__ == "__main__":
    unittest.main()
