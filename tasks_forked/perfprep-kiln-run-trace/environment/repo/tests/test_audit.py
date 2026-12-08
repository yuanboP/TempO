import unittest

from kilnplan import Program, Segment, audit_program, audit_segment, get_kiln
from kilnplan.audit import worst_ramp_gap


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.kiln = get_kiln("sk-1210")

    def test_stalled_ramp(self):
        self.assertIn("stalled-ramp", audit_segment(self.kiln, Segment("s", 900, 0, 10)))

    def test_long_soak(self):
        findings = audit_segment(self.kiln, Segment("s", 900, 90, 240))
        self.assertIn("soak-over-limit", findings)

    def test_target_above_ladder(self):
        findings = audit_segment(self.kiln, Segment("s", 1400, 60, 0))
        self.assertIn("above-ladder", findings)

    def test_clean_segment_has_no_findings(self):
        self.assertEqual(audit_segment(self.kiln, Segment("s", 600, 60, 30)), ())

    def test_audit_program_labels_every_segment(self):
        program = Program(
            "p", "sk-1210", (Segment("a", 300, 60, 0), Segment("b", 900, 0, 5))
        )
        self.assertEqual([row[0] for row in audit_program(self.kiln, program)], ["a", "b"])

    def test_worst_ramp_gap_is_zero_for_gentle_program(self):
        program = Program("p", "sk-1210", (Segment("a", 300, 40, 0),))
        self.assertEqual(worst_ramp_gap(self.kiln, program), 0)


if __name__ == "__main__":
    unittest.main()
