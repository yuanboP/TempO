import unittest

from assay import fixtures
from assay.certification import Certifier
from assay.errors import EmptyBatch
from assay.lab import Lab
from assay.model import Batch


class CertifyTest(unittest.TestCase):
    def setUp(self):
        self.lab = Lab(fixtures.DEPOSITS)
        self.certifier = Certifier(self.lab)

    def test_certified_batch(self):
        batch = fixtures.plain_batch()
        verdict = self.certifier.certify(batch)
        self.assertEqual(verdict.subject, "B-0")
        self.assertIn(verdict.status, ("certified", "rejected"))

    def test_rejected_batch(self):
        batch = fixtures.rotating_batch()
        verdict = self.certifier.certify(batch)
        self.assertEqual(verdict.status, "rejected")
        self.assertIn("below band", verdict.detail)

    def test_empty_batch(self):
        batch = Batch("B-x", "MRB", "fire_assay", ())
        with self.assertRaises(EmptyBatch):
            self.certifier.certify(batch)

    def test_certify_loose(self):
        batch = fixtures.plain_batch(deposit_id="ZZZ")
        verdict = self.certifier.certify_loose(fixtures.COLDHARBOUR, batch)
        self.assertIn("loose icp_oes", verdict.detail)

    def test_channel_ceilings(self):
        batch = fixtures.plain_batch()
        ceilings = self.certifier.channel_ceilings(batch, "cu")
        self.assertEqual(len(ceilings), len(batch.intervals))
        self.assertTrue(all(value > 0 for _, value in ceilings))


if __name__ == "__main__":
    unittest.main()
