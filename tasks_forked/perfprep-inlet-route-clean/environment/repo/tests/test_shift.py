import unittest

from inletvac.dispatch import open_shift, reclean_grate, run_pair_job, stamp_matches
from inletvac.roster import Catalog
from inletvac.shift import OpsShift


class TestOpsShift(unittest.TestCase):
    def setUp(self):
        self.catalog = Catalog.sample()
        self.shift = OpsShift(operator="R. Hale", truck="V-14", tank_litres=2500)

    def test_clean_one_stamps_crew(self):
        inlet = self.catalog.get("N-002")
        rec = self.shift.clean_one(inlet)
        self.assertEqual(rec.asset_id, inlet.asset_id)
        self.assertEqual(rec.operator, "R. Hale")
        self.assertEqual(rec.truck, "V-14")
        self.assertEqual(rec.pass_no, 1)
        self.assertTrue(stamp_matches(rec, self.shift))

    def test_reclean_marks_second_pass(self):
        inlet = self.catalog.get("E-017")
        rec = self.shift.reclean(inlet)
        self.assertEqual(rec.pass_no, 2)
        self.assertEqual(rec.operator, "R. Hale")
        self.assertEqual(rec.truck, "V-14")

    def test_clean_pair_order(self):
        a = self.catalog.get("N-001")
        b = self.catalog.get("S-009")
        left, right = self.shift.clean_pair(a, b)
        self.assertEqual(left.asset_id, a.asset_id)
        self.assertEqual(right.asset_id, b.asset_id)
        self.assertEqual(left.truck, "V-14")
        self.assertEqual(right.truck, "V-14")

    def test_dispatch_wrappers(self):
        shift = open_shift("K. Cho", "V-3", tank_litres=1800)
        a = self.catalog.get("N-003")
        b = self.catalog.get("N-004")
        pair = run_pair_job(shift, a, b)
        self.assertEqual(len(pair), 2)
        rec = reclean_grate(shift, a)
        self.assertEqual(rec.pass_no, 2)
        self.assertEqual(rec.operator, "K. Cho")


if __name__ == "__main__":
    unittest.main()
