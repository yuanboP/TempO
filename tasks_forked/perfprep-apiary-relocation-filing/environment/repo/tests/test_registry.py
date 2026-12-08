import unittest

from apiary.records import yard_record
from apiary.registry import RegistryError, RegistryGateway, Transport
from apiary.model import Yard


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.transport = Transport()
        self.gateway = RegistryGateway(self.transport, apiary_code="AP-217")

    def test_one_entry_per_record(self):
        records = [
            {"kind": "inspection", "ref": "I-1"},
            {"kind": "inspection", "ref": "I-2"},
        ]
        receipts = self.gateway.submit_batch(records)
        self.assertEqual(
            [receipt.reference for receipt in receipts],
            ["RCP-INS-I-1", "RCP-INS-I-2"],
        )

    def test_empty_envelope_is_not_lodged(self):
        self.assertEqual(self.gateway.submit_batch([]), [])
        self.assertEqual(self.transport.trips, 0)

    def test_apiary_code_travels_with_the_envelope(self):
        self.gateway.submit_batch([{"kind": "yard", "ref": "Y-1"}])
        self.assertEqual(self.transport.envelopes[0]["apiary"], "AP-217")

    def test_record_without_ref_is_refused(self):
        with self.assertRaises(RegistryError):
            self.gateway.submit_batch([{"kind": "yard"}])

    def test_submit_one_answers_a_single_receipt(self):
        yard = Yard("Y-9", "Long Meadow", "Ashcombe")
        receipt = self.gateway.submit_one(yard_record(yard))
        self.assertEqual(receipt.reference, "RCP-YAR-Y-9")
        self.assertTrue(receipt.accepted)


if __name__ == "__main__":
    unittest.main()
