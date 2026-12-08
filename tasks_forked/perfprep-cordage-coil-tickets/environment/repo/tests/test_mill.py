import unittest

from hawser.creel import Bobbin, Creel
from hawser.job import LayJob
from hawser.lay import apply_program, schedule_lay
from hawser.mill import (
    charge_bobbins,
    closing_setpoints,
    inspect_coil,
    set_tensioners,
    soak_tar,
)
from hawser.specs import Coil, FiberMismatch
from hawser.vat import TarVat
from tests.test_specs import sample_spec


def make_creel(spec, extra=0):
    count = spec.strand_count + extra
    return Creel(
        [Bobbin(station=i + 1, yarn_tex=spec.yarn_tex, meters=400.0) for i in range(count)]
    )


class JobTests(unittest.TestCase):
    def test_starts_unscheduled(self):
        job = LayJob(sample_spec(), bay="B2", shift="day")
        self.assertIsNone(job._program)

    def test_rejects_shift(self):
        with self.assertRaises(ValueError):
            LayJob(sample_spec(), bay="B2", shift="graveyard")


class MillOpTests(unittest.TestCase):
    def test_charge_populates_program(self):
        spec = sample_spec()
        job = LayJob(spec, bay="B1", shift="day")
        charged = charge_bobbins(job, make_creel(spec))
        self.assertIsNotNone(job._program)
        self.assertEqual(len(charged), spec.strand_count)
        self.assertEqual(charged[0]["station"], 1)

    def test_charge_rejects_short_creel(self):
        spec = sample_spec(strand_count=4)
        job = LayJob(spec, bay="B1", shift="swing")
        with self.assertRaises(ValueError):
            charge_bobbins(job, make_creel(spec, extra=-1))

    def test_charge_rejects_wrong_tex(self):
        spec = sample_spec()
        job = LayJob(spec, bay="B1", shift="day")
        creel = Creel([Bobbin(station=1, yarn_tex=999, meters=10.0)] * 3)
        with self.assertRaises(ValueError):
            charge_bobbins(job, creel)

    def test_tensioners_reuse_bound_program(self):
        spec = sample_spec()
        job = LayJob(spec, bay="B3", shift="night")
        first = set_tensioners(job)
        bound = job._program
        second = set_tensioners(job)
        self.assertIs(job._program, bound)
        self.assertEqual(first, second)
        self.assertEqual(len(first["per_strand"]), spec.strand_count)

    def test_closing_setpoints_match_program(self):
        spec = sample_spec()
        job = LayJob(spec, bay="B4", shift="day")
        points = closing_setpoints(job)
        self.assertEqual(points["flyer_ratio"], job._program.flyer_ratio)
        self.assertEqual(points["traverse_mm"], job._program.traverse_mm)
        self.assertEqual(points["bay"], "B4")

    def test_soak_tarred(self):
        job = LayJob(sample_spec(tarred=True), bay="B1", shift="day")
        result = soak_tar(job, TarVat(temp_c=90.0, level_l=80.0))
        self.assertEqual(result["minutes"], 12.0)
        self.assertEqual(result["temp_c"], 90.0)

    def test_soak_rejects_cold_vat(self):
        job = LayJob(sample_spec(tarred=True), bay="B1", shift="day")
        with self.assertRaises(ValueError):
            soak_tar(job, TarVat(temp_c=40.0, level_l=80.0))

    def test_soak_plain_skips_vat(self):
        job = LayJob(sample_spec(tarred=False), bay="B1", shift="day")
        result = soak_tar(job, TarVat(temp_c=20.0, level_l=1.0))
        self.assertEqual(result["minutes"], 0.0)
        self.assertIsNone(result["temp_c"])

    def test_ops_share_one_program(self):
        spec = sample_spec()
        job = LayJob(spec, bay="B2", shift="swing")
        charge_bobbins(job, make_creel(spec))
        bound = job._program
        set_tensioners(job)
        closing_setpoints(job)
        soak_tar(job, TarVat(temp_c=95.0, level_l=60.0))
        self.assertIs(job._program, bound)


class InspectTests(unittest.TestCase):
    def test_inspect_matches_fresh_schedule(self):
        spec = sample_spec()
        job = LayJob(spec, bay="B1", shift="day")
        coil = Coil(tag="K-9", length_m=90.0, mass_kg=16.2, fiber="hemp")
        ticket = inspect_coil(job, coil)
        expected = apply_program(schedule_lay(spec), coil)
        self.assertEqual(ticket, expected)
        self.assertIsNone(job._program)

    def test_inspect_mismatch(self):
        job = LayJob(sample_spec(fiber="sisal"), bay="B1", shift="day")
        coil = Coil(tag="K-2", length_m=40.0, mass_kg=6.0, fiber="nylon")
        with self.assertRaises(FiberMismatch):
            inspect_coil(job, coil)


if __name__ == "__main__":
    unittest.main()
