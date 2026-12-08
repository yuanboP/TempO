import unittest

from canalworks.district import load_district, district_codes, UnknownDistrict
from canalworks import scheduling, report, alarms


class PlanningTest(unittest.TestCase):
    def setUp(self):
        self.d = load_district("EB")

    def test_codes(self):
        self.assertEqual(district_codes(), ["EB", "NR", "WB"])

    def test_unknown(self):
        with self.assertRaises(UnknownDistrict):
            load_district("QQ")

    def test_rotation_is_a_permutation(self):
        plan = scheduling.rotation_plan(self.d)
        self.assertEqual(sorted(r["slot"] for r in plan),
                         list(range(1, len(self.d.gates) + 1)))
        self.assertEqual(sorted(r["gate"] for r in plan),
                         sorted(g.name for g in self.d.gates))

    def test_shortfall_never_negative(self):
        for hours in scheduling.shortfall_hours(self.d).values():
            self.assertGreaterEqual(hours, 0.0)

    def test_freeboard_table_order(self):
        rows = report.freeboard_table(self.d)
        self.assertEqual([r["gate"] for r in rows],
                         [g.name for g in self.d.gates])
        self.assertIn("Padstow", report.render(rows))

    def test_alarms_are_a_subset(self):
        names = set(g.name for g in self.d.gates)
        for hit in alarms.overtopping_alarms(self.d):
            self.assertIn(hit["gate"], names)


if __name__ == "__main__":
    unittest.main()
