import unittest

from patchbay import lookup
from tests.fixtures import studio_rack


class LookupTest(unittest.TestCase):
    def test_locate(self):
        ref = lookup.locate(studio_rack(), " LFO  Gate ")
        self.assertEqual(ref.module, "lfo")
        self.assertEqual(ref.signal, "gate")

    def test_locate_missing(self):
        self.assertIsNone(lookup.locate(studio_rack(), "reverb in"))

    def test_module_of(self):
        self.assertEqual(lookup.module_of(studio_rack(), "Main R"), "mixer")

    def test_jacks_of_kind(self):
        outs = lookup.jacks_of_kind(studio_rack(), "out")
        self.assertEqual(outs, ["lfo gate", "lfo tri", "mix out", "osc saw", "osc sub", "vcf out"])

    def test_jacks_carrying(self):
        self.assertEqual(lookup.jacks_carrying(studio_rack(), "gate"), ["lfo gate", "osc sync"])


if __name__ == "__main__":
    unittest.main()
