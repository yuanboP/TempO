import unittest

from assaylab import compiler
from assaylab.samples import MissingChannel, Sample

from tests.fixtures import PANELS, WATER


class TokenizeTests(unittest.TestCase):
    def test_drops_blank_lines_and_comments(self):
        lines = compiler.tokenize("# note\n\nrequire ph  # trailing\n")
        self.assertEqual(lines, [(3, ["require", "ph"])])


class CompileTests(unittest.TestCase):
    def test_required_channels_keep_declaration_order(self):
        protocol = compiler.compile_protocol(WATER)
        self.assertEqual(protocol.required, ("ph", "turbidity"))

    def test_flag_names_keep_declaration_order(self):
        protocol = compiler.compile_protocol(WATER)
        self.assertEqual(protocol.flag_names, ("alkaline", "cloudy"))

    def test_unknown_directive_is_rejected(self):
        with self.assertRaises(compiler.ProtocolError):
            compiler.compile_protocol("wobble ph\n")

    def test_grade_rule_needs_known_flag(self):
        with self.assertRaises(compiler.ProtocolError):
            compiler.compile_protocol("require ph\ngrade nope -> reject\n")

    def test_adjustment_needs_required_channel(self):
        with self.assertRaises(compiler.ProtocolError):
            compiler.compile_protocol("require ph\nscale turbidity 2\n")

    def test_bad_number_reports_line(self):
        with self.assertRaises(compiler.ProtocolError) as caught:
            compiler.compile_protocol("require ph\nscale ph two\n")
        self.assertEqual(caught.exception.line_no, 2)


class RunTests(unittest.TestCase):
    def setUp(self):
        self.protocol = compiler.compile_protocol(WATER)

    def test_scaling_is_applied_before_flagging(self):
        verdict = self.protocol.run(PANELS[0])
        self.assertEqual(verdict.readings["turbidity"], 1.0)
        self.assertEqual(verdict.flags, ())
        self.assertEqual(verdict.grade, "pass")

    def test_first_matching_grade_rule_wins(self):
        self.assertEqual(self.protocol.run(PANELS[1]).grade, "reject")
        self.assertEqual(self.protocol.run(PANELS[2]).grade, "rework")

    def test_flags_are_reported_in_declaration_order(self):
        self.assertEqual(self.protocol.run(PANELS[1]).flags, ("alkaline", "cloudy"))

    def test_missing_channel_is_reported_with_sample(self):
        with self.assertRaises(MissingChannel) as caught:
            self.protocol.run(Sample("S-9", {"ph": 7.0}))
        self.assertEqual(caught.exception.channel, "turbidity")
        self.assertEqual(caught.exception.sample_id, "S-9")


if __name__ == "__main__":
    unittest.main()
