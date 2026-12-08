import unittest

from assaykit import compile_protocol
from assaykit.compiler import ProtocolError
from assaykit.library import STAIN_PANEL, TURBIDITY, VISCOSITY
from assaykit.reagents import UnknownReagent
from assaykit.tokens import ScanError, tokenize


class TokenizeTests(unittest.TestCase):
    def test_comments_and_blanks_drop_out(self):
        lines = tokenize("# note\n\nprotocol p  # trailing\nread a 340nm\n")
        self.assertEqual([l.verb for l in lines], ["protocol", "read"])
        self.assertEqual(lines[0].args, ("p",))

    def test_empty_source_rejected(self):
        with self.assertRaises(ScanError):
            tokenize("   \n# nothing\n")


class CompileTests(unittest.TestCase):
    def test_shipped_protocols_compile(self):
        for source in (VISCOSITY, TURBIDITY, STAIN_PANEL):
            plan = compile_protocol(source)
            self.assertTrue(plan.steps)
            self.assertTrue(plan.channels)

    def test_clock_is_cumulative(self):
        plan = compile_protocol(VISCOSITY)
        offsets = [s.offset for s in plan.steps]
        self.assertEqual(offsets, sorted(offsets))
        self.assertAlmostEqual(plan.duration, sum(s.seconds for s in plan.steps), places=3)

    def test_channels_and_doses_are_sorted_sets(self):
        plan = compile_protocol(TURBIDITY)
        self.assertEqual(plan.channels, ("scatter",))
        self.assertEqual(plan.doses, ("quench", "saline"))

    def test_header_required(self):
        with self.assertRaises(ProtocolError):
            compile_protocol("read absorbance 340nm\n")

    def test_read_before_dose_rejected(self):
        with self.assertRaises(ProtocolError):
            compile_protocol("protocol p\nread absorbance 340nm\n")

    def test_unrinsed_reagent_rejected(self):
        source = "protocol p\ndose stain 10uL\nread fluorescence 488nm\n"
        with self.assertRaises(ProtocolError):
            compile_protocol(source)

    def test_unknown_reagent_rejected(self):
        with self.assertRaises(UnknownReagent):
            compile_protocol("protocol p\ndose unobtainium 10uL\nread a 340nm\n")

    def test_no_read_rejected(self):
        with self.assertRaises(ProtocolError):
            compile_protocol("protocol p\ndose buffer 10uL\n")

    def test_off_detector_wavelength_rejected(self):
        with self.assertRaises(ProtocolError):
            compile_protocol("protocol p\ndose buffer 10uL\nread a 1400nm\n")


if __name__ == "__main__":
    unittest.main()
