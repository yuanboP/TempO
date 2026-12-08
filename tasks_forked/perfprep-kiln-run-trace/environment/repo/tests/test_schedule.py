import unittest

from kilnplan import AMBIENT_C, Program, Segment, program_minutes, segment_minutes
from kilnplan.report import render_report, render_zone_ceilings
from kilnplan.kilns import get_kiln
from kilnplan.schedule import peak_target


class ScheduleTests(unittest.TestCase):
    def test_segment_minutes_counts_ramp_and_soak(self):
        self.assertEqual(segment_minutes(Segment("a", 620, 60, 30), AMBIENT_C), 630)

    def test_segment_minutes_ignores_downward_step(self):
        self.assertEqual(segment_minutes(Segment("a", 100, 60, 45), 900), 45)

    def test_program_minutes_walks_repeats(self):
        program = Program("p", "gt-9", (Segment("a", 200, 90, 10, 2),))
        self.assertEqual(program_minutes(program), 140)

    def test_peak_target(self):
        program = Program("p", "gt-9", (Segment("a", 200, 90, 0), Segment("b", 800, 60, 0)))
        self.assertEqual(peak_target(program), 800)

    def test_report_has_a_line_per_occurrence(self):
        program = Program("p", "gt-9", (Segment("a", 200, 90, 0, 3),))
        self.assertEqual(len(render_report(get_kiln("gt-9"), program).splitlines()), 5)

    def test_zone_ceilings(self):
        self.assertEqual(len(render_zone_ceilings(get_kiln("gt-9"))), 2)


if __name__ == "__main__":
    unittest.main()
