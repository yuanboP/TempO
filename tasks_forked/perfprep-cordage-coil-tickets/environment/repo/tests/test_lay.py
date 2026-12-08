import unittest

from hawser.lay import apply_program, evaluate, schedule_lay
from hawser.specs import Coil, FiberMismatch
from tests.test_specs import sample_spec


class ScheduleTests(unittest.TestCase):
    def test_program_tracks_spec(self):
        spec = sample_spec()
        program = schedule_lay(spec)
        self.assertIs(program.spec, spec)
        self.assertEqual(len(program.ply_schedule), spec.strand_count)
        self.assertEqual(len(program.helix_table), 180)
        self.assertGreater(program.nominal_kg_per_m, 0)
        self.assertGreater(program.tension_n, 0)
        self.assertEqual(program.soak_minutes, 12.0)

    def test_untoasted_has_no_soak(self):
        program = schedule_lay(sample_spec(tarred=False))
        self.assertEqual(program.soak_minutes, 0.0)

    def test_tarred_is_heavier_and_weaker(self):
        plain = schedule_lay(sample_spec(tarred=False))
        tarred = schedule_lay(sample_spec(tarred=True))
        self.assertGreater(tarred.nominal_kg_per_m, plain.nominal_kg_per_m)
        self.assertLess(tarred.rated_break_kg, plain.rated_break_kg)

    def test_apply_scales_break_load_by_fill(self):
        spec = sample_spec(tarred=False)
        program = schedule_lay(spec)
        length = 100.0
        nominal = program.nominal_kg_per_m * length
        coil = Coil(tag="A", length_m=length, mass_kg=nominal * 0.5, fiber=spec.fiber)
        ticket = apply_program(program, coil)
        self.assertEqual(ticket["tag"], "A")
        self.assertEqual(ticket["diameter_mm"], spec.diameter_mm)
        self.assertEqual(ticket["lay"], spec.lay)
        self.assertAlmostEqual(ticket["break_load_kg"], program.rated_break_kg * 0.5)

    def test_fiber_mismatch(self):
        program = schedule_lay(sample_spec(fiber="hemp"))
        coil = Coil(tag="X", length_m=10.0, mass_kg=2.0, fiber="nylon")
        with self.assertRaises(FiberMismatch):
            apply_program(program, coil)

    def test_evaluate_matches_apply(self):
        spec = sample_spec()
        coil = Coil(tag="E", length_m=80.0, mass_kg=14.0, fiber="hemp")
        self.assertEqual(evaluate(spec, coil), apply_program(schedule_lay(spec), coil))


if __name__ == "__main__":
    unittest.main()
