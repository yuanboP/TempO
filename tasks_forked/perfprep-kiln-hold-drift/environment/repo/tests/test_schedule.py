import unittest

from kilnplan.fixtures import stock_profile, stock_program
from kilnplan.schedule import build_schedule, elapsed_minutes


class ScheduleTest(unittest.TestCase):
    def setUp(self):
        self.profile = stock_profile()
        self.program = stock_program(9)
        self.schedule = build_schedule(self.profile, self.program)

    def test_one_rendered_segment_per_program_segment(self):
        self.assertEqual(len(self.schedule), 9)
        self.assertEqual(
            [step.segment.label for step in self.schedule], self.program.labels()
        )

    def test_peaks_sit_under_their_targets(self):
        for step in self.schedule:
            self.assertLessEqual(step.peak_c, step.segment.target_c)

    def test_ramps_are_never_negative(self):
        self.assertTrue(all(step.ramp_minutes >= 0 for step in self.schedule))

    def test_elapsed_covers_ramp_and_hold(self):
        expected = sum(
            step.ramp_minutes + step.segment.hold_minutes for step in self.schedule
        )
        self.assertAlmostEqual(elapsed_minutes(self.schedule), round(expected, 3), 3)


if __name__ == "__main__":
    unittest.main()
