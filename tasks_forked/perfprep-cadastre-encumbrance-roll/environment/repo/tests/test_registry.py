import unittest

from cadastre.fixtures import sample_folios
from cadastre.registry import ParcelRegistry
from cadastre.transport import RegisterError, RegisterLink


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.link = RegisterLink(sample_folios(12))
        self.registry = ParcelRegistry(self.link)

    def test_resolve_many_normalises_band(self):
        parcels = self.registry.resolve_many(["PL-1000", "PL-1001"])
        self.assertEqual(parcels["PL-1000"]["band"], "agricultural")
        self.assertEqual(parcels["PL-1001"]["band"], "residential")

    def test_resolve_many_keeps_every_code(self):
        codes = ["PL-1000", "PL-1003", "PL-1000", "PL-1007"]
        parcels = self.registry.resolve_many(codes)
        self.assertEqual(sorted(parcels), ["PL-1000", "PL-1003", "PL-1007"])

    def test_resolve_single(self):
        parcel = self.registry.resolve("PL-1002")
        self.assertEqual(parcel["code"], "PL-1002")
        self.assertEqual(parcel["holder"], "Corran Holdings")

    def test_unknown_code(self):
        with self.assertRaises(RegisterError):
            self.registry.resolve("PL-9999")

    def test_empty_request_touches_nothing(self):
        self.assertEqual(self.registry.resolve_many([]), {})
        self.assertEqual(self.link.requests, 0)


if __name__ == "__main__":
    unittest.main()
