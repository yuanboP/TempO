import unittest

from underwood.coupes import Coupe
from underwood.marks import cant_name, cant_of
from underwood.roll import load_roll


class MarkRollTests(unittest.TestCase):
    def setUp(self):
        self.roll = load_roll()

    def test_stamp_lookup(self):
        self.assertEqual(cant_of("HAW-W3-17", self.roll), "hawthorn")
        self.assertEqual(cant_of("WIT-B1-05", self.roll), "withy")

    def test_alias_and_folding(self):
        self.assertEqual(cant_of("hawthorn/w3/17", self.roll), "hawthorn")
        self.assertEqual(cant_of("W3-HAW-17", self.roll), "hawthorn")
        self.assertEqual(cant_of("old-ash-04", self.roll), "ashpole")

    def test_tenant_prefix(self):
        self.assertEqual(cant_of("CRW42", self.roll), "hawthorn")
        self.assertEqual(cant_of("SFT-9", self.roll), "withy")
        self.assertEqual(cant_of("WLD17", self.roll), "chestnut")

    def test_merger(self):
        self.assertEqual(cant_of("SPN-00-01", self.roll), "hawthorn")
        self.assertEqual(cant_of("OSI-00-02", self.roll), "withy")
        self.assertEqual(cant_of("MST-00-03", self.roll), "oakcoppice")

    def test_unknown_scribe(self):
        with self.assertRaises(KeyError):
            cant_of("NO-SUCH-MARK", self.roll)
        with self.assertRaises(KeyError):
            cant_of("   ", self.roll)

    def test_cant_name_matches_scribe(self):
        coupe = Coupe("c1", "maple.p1.07", 4, "2024/25")
        self.assertEqual(cant_name(coupe, self.roll), "maple")
        self.assertEqual(cant_name(coupe, self.roll), cant_of(coupe.scribe, self.roll))


if __name__ == "__main__":
    unittest.main()
