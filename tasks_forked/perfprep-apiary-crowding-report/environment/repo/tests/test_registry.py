import unittest

from apiary import registry
from apiary.registry import RegistryClient


class RegistryClientTest(unittest.TestCase):
    def setUp(self):
        self.sent = []
        self.real = registry.dispatch

        def spy(codes):
            self.sent.append(list(codes))
            return self.real(codes)

        registry.dispatch = spy
        self.addCleanup(setattr, registry, "dispatch", self.real)

    def test_bulk_load_answers_every_code_asked_for(self):
        client = RegistryClient()
        answer = client.bulk_load(["QR-0001", "QR-0002", "QR-7777"])
        self.assertEqual(sorted(answer), ["QR-0001", "QR-0002", "QR-7777"])
        self.assertEqual(answer["QR-0001"].code, "QR-0001")
        self.assertIsNone(answer["QR-7777"])

    def test_repeated_codes_are_asked_for_a_single_time(self):
        client = RegistryClient()
        client.bulk_load(["QR-0001", "QR-0001", "QR-0002"])
        client.bulk_load(["QR-0002", "QR-0003"])
        self.assertEqual(self.sent, [["QR-0001", "QR-0002"], ["QR-0003"]])

    def test_record_reads_one_queen(self):
        client = RegistryClient()
        self.assertEqual(client.record("QR-0004").code, "QR-0004")
        self.assertIsNone(client.record("QR-9999"))
        self.assertEqual(client.known_codes(), ["QR-0004", "QR-9999"])

    def test_missing_codes_are_not_asked_for_twice(self):
        client = RegistryClient()
        client.record("QR-9999")
        client.record("QR-9999")
        self.assertEqual(self.sent, [["QR-9999"]])


if __name__ == "__main__":
    unittest.main()
