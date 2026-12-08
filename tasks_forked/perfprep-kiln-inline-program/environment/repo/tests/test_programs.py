import unittest

from kilnworks import programs


class CompileTests(unittest.TestCase):
    def test_ramp_duration_from_rate(self):
        p = programs.compile_program("ramp 620 100")
        self.assertEqual(len(p.steps), 1)
        self.assertAlmostEqual(p.steps[0].minutes, 360.0)
        self.assertAlmostEqual(p.peak_c, 620.0)

    def test_hold_keeps_temperature(self):
        p = programs.compile_program("ramp 200 60\nhold 30")
        self.assertEqual(p.steps[1].start_c, 200.0)
        self.assertEqual(p.steps[1].end_c, 200.0)
        self.assertAlmostEqual(p.hold_minutes, 30.0)

    def test_soak_is_ramp_then_hold(self):
        p = programs.compile_program("soak 500 120 25")
        self.assertEqual([s.kind for s in p.steps], ["ramp", "hold"])
        self.assertAlmostEqual(p.steps[1].minutes, 25.0)

    def test_repeat_unrolls(self):
        src = "ramp 100 60\nrepeat 3\n  hold 10\nend"
        p = programs.compile_program(src)
        self.assertEqual(len(p.steps), 4)
        self.assertAlmostEqual(p.hold_minutes, 30.0)

    def test_nested_repeat(self):
        src = "repeat 2\n  repeat 2\n    ramp 100 600\n    ramp 20 600\n  end\nend"
        p = programs.compile_program(src)
        self.assertEqual(len(p.steps), 8)

    def test_comments_and_blank_lines_ignored(self):
        a = programs.compile_program("ramp 300 60")
        b = programs.compile_program("\n# heading\nramp 300 60   # trailing\n")
        self.assertEqual(a.steps, b.steps)

    def test_curve_is_sampled_per_minute(self):
        p = programs.compile_program("ramp 80 60")
        self.assertEqual(len(p.curve), 61)
        self.assertEqual(p.curve[0], (0.0, 20.0))
        self.assertEqual(p.curve[-1], (60.0, 80.0))

    def test_digest_follows_source(self):
        self.assertEqual(
            programs.compile_program("ramp 300 60").digest,
            programs.source_key("ramp 300 60"),
        )

    def test_from_source_matches_compile(self):
        self.assertEqual(
            programs.from_source("ramp 300 60"),
            programs.compile_program("ramp 300 60"),
        )

    def test_rate_property(self):
        p = programs.compile_program("ramp 80 60")
        self.assertAlmostEqual(p.steps[0].rate_c_per_hour, 60.0)


class ErrorTests(unittest.TestCase):
    def test_unknown_directive(self):
        with self.assertRaises(programs.ProgramError):
            programs.compile_program("wiggle 3")

    def test_end_without_repeat(self):
        with self.assertRaises(programs.ProgramError):
            programs.compile_program("end")

    def test_unclosed_repeat(self):
        with self.assertRaises(programs.ProgramError):
            programs.compile_program("repeat 2\n  hold 5")

    def test_zero_rate(self):
        with self.assertRaises(programs.ProgramError):
            programs.compile_program("ramp 500 0")

    def test_empty_program(self):
        with self.assertRaises(programs.ProgramError):
            programs.compile_program("# nothing here\n")

    def test_bad_number(self):
        with self.assertRaises(programs.ProgramError):
            programs.compile_program("hold soon")


if __name__ == "__main__":
    unittest.main()
