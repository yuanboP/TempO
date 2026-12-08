import unittest

from patchbay.rack import Jack, Module, Rack, normalize_label
from tests.fixtures import studio_rack


class NormalizeTest(unittest.TestCase):
    def test_case_and_spacing(self):
        self.assertEqual(normalize_label("  VCF   Out "), "vcf out")

    def test_already_canonical(self):
        self.assertEqual(normalize_label("lfo tri"), "lfo tri")


class JackTest(unittest.TestCase):
    def test_rejects_bad_kind(self):
        with self.assertRaises(ValueError):
            Jack("x", "sideways", "audio")

    def test_rejects_bad_signal(self):
        with self.assertRaises(ValueError):
            Jack("x", "in", "steam")


class RackTest(unittest.TestCase):
    def test_with_module_bumps_revision(self):
        rack = studio_rack()
        grown = rack.with_module(Module(4, "delay", (Jack("Delay In", "in", "audio"),)))
        self.assertEqual(grown.revision, rack.revision + 1)
        self.assertEqual(grown.slot_count(), rack.slot_count() + 1)

    def test_without_slot(self):
        rack = studio_rack().without_slot(2)
        self.assertEqual([m.name for m in rack.modules], ["osc", "filter", "mixer"])

    def test_fingerprint(self):
        self.assertEqual(Rack("a", (), 2).fingerprint(), ("a", 2))

    def test_jack_labels(self):
        module = studio_rack().modules[2]
        self.assertEqual(module.jack_labels(), ["lfo tri", "lfo gate"])


if __name__ == "__main__":
    unittest.main()
