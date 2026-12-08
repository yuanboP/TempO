import datetime
import unittest

from hatchery import planner, trays
from hatchery.store import SpecStore
from hatchery.validate import check_clutch


def session():
    return planner.Session(
        SpecStore(),
        [trays.Tray("T1", 40), trays.Tray("T2", 40)],
    )


class PlanTests(unittest.TestCase):
    def test_places_in_set_date_order(self):
        s = session()
        clutches = [
            planner.Clutch("C2", "leghorn", 10, datetime.date(2024, 3, 4)),
            planner.Clutch("C1", "marans", 12, datetime.date(2024, 3, 1)),
        ]
        result = planner.plan(s, clutches)
        self.assertEqual([p.clutch.code for p in result], ["C1", "C2"])
        self.assertEqual(result[0].slots, 14)
        self.assertEqual(result[1].slots, 10)
        self.assertEqual(result[0].tray, "T1")

    def test_spills_into_second_tray(self):
        s = session()
        clutches = [
            planner.Clutch("C1", "leghorn", 30, datetime.date(2024, 3, 1)),
            planner.Clutch("C2", "leghorn", 30, datetime.date(2024, 3, 2)),
        ]
        result = planner.plan(s, clutches)
        self.assertEqual([p.tray for p in result], ["T1", "T2"])

    def test_no_room(self):
        s = planner.Session(SpecStore(), [trays.Tray("T1", 5)])
        with self.assertRaises(trays.NoRoom):
            planner.plan(s, [planner.Clutch("C1", "sussex", 9, datetime.date(2024, 3, 1))])

    def test_estimate_single(self):
        s = session()
        clutch = planner.Clutch("C1", "orpington", 8, datetime.date(2024, 3, 1))
        self.assertEqual(planner.estimate_single(s, clutch), datetime.date(2024, 3, 24))

    def test_validate(self):
        s = session()
        good = planner.Clutch("C1", "sussex", 6, datetime.date(2024, 3, 1))
        bad = planner.Clutch("C2", "sussex", 0, datetime.date(2024, 3, 1))
        self.assertEqual(check_clutch(s, good), [])
        self.assertEqual(len(check_clutch(s, bad)), 1)


if __name__ == "__main__":
    unittest.main()
