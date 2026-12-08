import unittest

from signworks import proof

FRAGMENT = '\n'.join([
    'panel scratch width=12',
    '  line "{who}" case=upper',
    '  rule',
])


class ProofTest(unittest.TestCase):
    def test_proof_fragment(self):
        text = proof.proof_fragment(FRAGMENT, {"who": "ana"})
        self.assertEqual(text.split("\n"), ["ANA", "-" * 12])

    def test_fragment_slots(self):
        self.assertEqual(proof.fragment_slots(FRAGMENT), ("who",))

    def test_source_digest_is_stable(self):
        first = proof.source_digest("clinic-west")
        self.assertEqual(first, proof.source_digest("clinic-west"))
        self.assertEqual(len(first), 12)
        self.assertNotEqual(first, proof.source_digest("dock-east"))


if __name__ == "__main__":
    unittest.main()
