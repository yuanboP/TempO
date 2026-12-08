import unittest

from assay.bench import Bench, BenchPool, UnknownGrade
from assay.catalogue import load_catalogue
from assay.models import Parcel


def parcel(pid, grade, **assays):
    return Parcel(parcel_id=pid, grade_code=grade, mass_kg=1000.0, assays=assays)


class BenchTests(unittest.TestCase):
    def setUp(self):
        self.catalogue = load_catalogue()

    def test_clear_parcel(self):
        bench = Bench("OX-14", self.catalogue["OX-14"])
        verdict = bench.evaluate(parcel("P1", "OX-14", cu=0.1))
        self.assertEqual(verdict.status, "clear")
        self.assertEqual(verdict.flags, ())

    def test_hold_parcel(self):
        bench = Bench("OX-14", self.catalogue["OX-14"])
        verdict = bench.evaluate(parcel("P2", "OX-14", cu=0.9, **{"as": 0.06}))
        self.assertEqual(verdict.status, "hold")
        self.assertIn("CU_RICH", verdict.flags)
        self.assertIn("AS_PENALTY", verdict.flags)

    def test_flags_are_sorted(self):
        bench = Bench("SUL-3", self.catalogue["SUL-3"])
        verdict = bench.evaluate(parcel("P3", "SUL-3", s=9.0, zn=3.0))
        self.assertEqual(list(verdict.flags), sorted(verdict.flags))


class PoolTests(unittest.TestCase):
    def test_pool_returns_same_stand(self):
        pool = BenchPool(load_catalogue())
        self.assertIs(pool.bench("OX-14"), pool.bench("OX-14"))

    def test_pool_tracks_what_is_standing(self):
        pool = BenchPool(load_catalogue())
        pool.bench("OX-14")
        pool.bench("MIX-2")
        self.assertEqual(pool.standing(), ["MIX-2", "OX-14"])

    def test_unknown_grade(self):
        pool = BenchPool(load_catalogue())
        with self.assertRaises(UnknownGrade):
            pool.bench("NOPE-1")


if __name__ == "__main__":
    unittest.main()
