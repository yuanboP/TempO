import unittest

from dyehouse import UnknownVat, VatFloor
from tests.fixtures import VATS


class VatFloorTests(unittest.TestCase):
    def setUp(self):
        self.floor = VatFloor(VATS)

    def test_ids(self):
        self.assertEqual(self.floor.ids(), ["JET-1", "JET-2", "WINCH-A"])

    def test_lookup_is_case_insensitive(self):
        self.assertEqual(self.floor.vat("jet-2").capacity_kg, 140.0)

    def test_unknown_vat_raises(self):
        with self.assertRaises(UnknownVat):
            self.floor.vat("JET-9")

    def test_fitting(self):
        self.assertEqual(self.floor.fitting(300.0), [self.floor.vat("WINCH-A")])
        self.assertEqual(len(self.floor.fitting(100.0)), 3)


if __name__ == "__main__":
    unittest.main()
