import unittest

from assay import fixtures
from assay.envelopes import (
    canonical_method,
    compile_envelope,
    envelope_key,
    envelope_of,
)


class CanonicalMethodTest(unittest.TestCase):
    def test_aliases_fold(self):
        self.assertEqual(canonical_method("FA"), "fire_assay")
        self.assertEqual(canonical_method(" icp-oes "), "icp_oes")
        self.assertEqual(canonical_method("pXRF"), "xrf")

    def test_unknown_method_kept(self):
        self.assertEqual(canonical_method("neutron"), "neutron")

    def test_key_is_canonical(self):
        self.assertEqual(envelope_key("MRB", "FA"), ("MRB", "fire_assay"))


class CompileEnvelopeTest(unittest.TestCase):
    def test_lattice_shape(self):
        envelope = compile_envelope(fixtures.MARROWBANK, "fire_assay")
        self.assertEqual(len(envelope.rows), 97)
        self.assertEqual(envelope.method, "fire_assay")
        self.assertEqual(envelope.channels, fixtures.CHANNELS)

    def test_bias_lowers_band(self):
        strong = compile_envelope(fixtures.MARROWBANK, "fire_assay")
        weak = compile_envelope(fixtures.MARROWBANK, "xrf")
        self.assertLess(weak.band(40.0)[0], strong.band(40.0)[0])

    def test_envelope_of_matches_compile(self):
        a = envelope_of(fixtures.TERNMOOR, "ICP")
        b = compile_envelope(fixtures.TERNMOOR, "icp_oes")
        self.assertEqual(a.rows, b.rows)

    def test_accepts(self):
        envelope = compile_envelope(fixtures.COLDHARBOUR, "icp")
        cutoff, tolerance = envelope.band(55.0)
        self.assertTrue(envelope.accepts(55.0, cutoff))
        self.assertFalse(envelope.accepts(55.0, cutoff - tolerance - 0.5))

    def test_rejects_non_deposit(self):
        with self.assertRaises(TypeError):
            compile_envelope("MRB", "fire_assay")


if __name__ == "__main__":
    unittest.main()
