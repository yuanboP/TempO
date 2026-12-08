import unittest

from aviary.link import Consignment, LinkError, RegistryLink
from aviary.schemes import SchemeError

from .helpers import entry, fresh_station


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.station = fresh_station()

    def test_record_encounter_returns_receipt(self):
        receipt = self.station.record_encounter(entry(1))
        self.assertEqual(receipt["ring"], "GB-4400001")
        self.assertEqual(receipt["state"], "lodged")
        self.assertTrue(receipt["reference"].startswith("HOLT/"))

    def test_record_encounter_raises_on_bad_record(self):
        with self.assertRaises(SchemeError):
            self.station.record_encounter(entry(2, species="NOPE"))

    def test_record_many_preserves_order(self):
        entries = [entry(n) for n in range(1, 8)]
        receipts = self.station.record_many(entries)
        self.assertEqual([r["ring"] for r in receipts],
                         ["GB-%07d" % (4400000 + n) for n in range(1, 8)])

    def test_record_many_handles_more_than_the_ceiling(self):
        entries = [entry(n) for n in range(1, 640)]
        receipts = self.station.record_many(entries)
        self.assertEqual(len(receipts), 639)
        self.assertEqual(len(set(r["reference"] for r in receipts)), 639)

    def test_record_many_on_nothing(self):
        self.assertEqual(self.station.record_many([]), [])

    def test_record_many_raises_on_bad_record(self):
        with self.assertRaises(SchemeError):
            self.station.record_many([entry(1), entry(2, day="soon")])

    def test_retrieve_round_trip(self):
        receipt = self.station.record_encounter(entry(9, handler="ajb"))
        stored = self.station.retrieve(receipt["reference"])
        self.assertEqual(stored["handler"], "ajb")
        self.assertEqual(stored["species"], entry(9)["species"])

    def test_retrieve_unknown_reference(self):
        self.assertIsNone(self.station.retrieve("HOLT/99999"))


class LinkTests(unittest.TestCase):
    def test_oversized_consignment_is_refused(self):
        link = RegistryLink()
        too_many = Consignment("HOLT", [entry(n) for n in range(300)])
        with self.assertRaises(LinkError):
            link.submit(too_many)

    def test_submit_wants_a_consignment(self):
        with self.assertRaises(LinkError):
            RegistryLink().submit([entry(1)])

    def test_consignment_payload_is_a_copy(self):
        records = [entry(1)]
        consignment = Consignment("HOLT", records)
        consignment.payload()["entries"][0]["site"] = "ELSEWHERE"
        self.assertEqual(consignment.entries[0]["site"], records[0]["site"])


if __name__ == "__main__":
    unittest.main()
