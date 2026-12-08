import unittest

from inletvac.oneshot import clean_inlet
from inletvac.report import (
    by_ward,
    complaint_total,
    operator_names,
    route_total,
    ticket_count,
)
from inletvac.roster import Catalog
from inletvac.shift import OpsShift


class TestOneshot(unittest.TestCase):
    def test_clean_inlet_stamps(self):
        inlet = Catalog.sample().get("S-010")
        rec = clean_inlet(inlet, operator="desk", truck="float", tank_litres=2500)
        self.assertEqual(rec.asset_id, inlet.asset_id)
        self.assertEqual(rec.operator, "desk")
        self.assertEqual(rec.truck, "float")
        self.assertGreater(rec.debris_kg, 0)


class TestReport(unittest.TestCase):
    def setUp(self):
        self.catalog = Catalog.sample()
        self.shift = OpsShift(operator="R. Hale", truck="V-14")

    def test_route_total_and_count(self):
        north = self.catalog.by_ward("north")
        recs = [self.shift.clean_one(i) for i in north]
        self.assertEqual(ticket_count(recs), 8)
        self.assertEqual(route_total(recs), round(sum(r.debris_kg for r in recs), 3))
        grouped = by_ward(recs, self.catalog)
        self.assertEqual(set(grouped), {"north"})

    def test_complaint_total_matches_sum(self):
        inlets = self.catalog.by_ward("east")[:3]
        total = complaint_total(inlets, operator="desk")
        manual = round(
            sum(
                clean_inlet(i, operator="desk", truck="float").debris_kg
                for i in inlets
            ),
            3,
        )
        self.assertEqual(total, manual)

    def test_operator_names(self):
        north = self.catalog.by_ward("north")[:2]
        recs = [self.shift.clean_one(i) for i in north]
        self.assertEqual(operator_names(recs), ["R. Hale"])
        self.assertEqual(operator_names([]), [])


if __name__ == "__main__":
    unittest.main()
