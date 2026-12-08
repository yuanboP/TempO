import unittest

from assay import fixtures
from assay.envelopes import envelope_key
from assay.errors import UnknownDeposit
from assay.lab import Lab


class LabTest(unittest.TestCase):
    def setUp(self):
        self.lab = Lab(fixtures.DEPOSITS)

    def test_deposit_ids(self):
        self.assertEqual(self.lab.deposit_ids(), ("CHB", "MRB", "TRN"))

    def test_unknown_deposit(self):
        with self.assertRaises(UnknownDeposit):
            self.lab.deposit("ZZZ")

    def test_envelope_identity(self):
        first = self.lab.envelope(envelope_key("MRB", "FA"))
        second = self.lab.envelope(envelope_key("MRB", "fire_assay"))
        self.assertIs(first, second)

    def test_register_replaces(self):
        self.lab.envelope(envelope_key("TRN", "xrf"))
        self.lab.register(fixtures.TERNMOOR)
        self.assertEqual(self.lab.deposit("TRN").name, "Ternmoor")


if __name__ == "__main__":
    unittest.main()
