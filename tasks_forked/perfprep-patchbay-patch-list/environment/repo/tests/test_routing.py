import unittest

from patchbay import errors, tables
from patchbay.routing import Cable, double_driven, resolve_cables, signal_faults, trace_chain
from tests.fixtures import studio_rack


class RoutingTest(unittest.TestCase):
    def setUp(self):
        tables.forget()
        self.rack = studio_rack()

    def test_resolve_cables(self):
        wired = resolve_cables(self.rack, [Cable("OSC Saw", "VCF In")])
        self.assertEqual(wired[0].source.module, "osc")
        self.assertEqual(wired[0].sink.module, "filter")

    def test_resolve_unknown(self):
        with self.assertRaises(errors.UnknownJack):
            resolve_cables(self.rack, [Cable("osc saw", "tape in")])

    def test_direction_fault(self):
        faults = signal_faults(self.rack, [Cable("VCF In", "Main L")])
        self.assertEqual(faults[0][1], "direction")

    def test_signal_fault(self):
        faults = signal_faults(self.rack, [Cable("LFO Tri", "Main L")])
        self.assertEqual(faults[0][1], "signal")

    def test_clean_patch_has_no_faults(self):
        cables = [Cable("OSC Saw", "VCF In"), Cable("LFO Tri", "VCF Cutoff")]
        self.assertEqual(signal_faults(self.rack, cables), [])

    def test_double_driven(self):
        cables = [Cable("OSC Saw", "VCF In"), Cable("OSC Sub", "vcf in")]
        self.assertEqual(double_driven(self.rack, cables), ["vcf in"])

    def test_trace_chain(self):
        cables = [Cable("OSC Saw", "VCF In"), Cable("VCF Out", "Main L")]
        self.assertEqual(trace_chain(self.rack, "OSC Saw", cables), ["osc", "filter", "mixer"])

    def test_trace_chain_unknown_start(self):
        with self.assertRaises(errors.UnknownJack):
            trace_chain(self.rack, "tape out", [])


if __name__ == "__main__":
    unittest.main()
