import unittest

from tipyard.catchment import lot_of, normalize_mark, precinct_of, resolve_origin


class NormalizeTests(unittest.TestCase):
    def test_case_and_hyphen(self):
        self.assertEqual(normalize_mark("Ash-Meadow"), "ash meadow")

    def test_abbrev_lane(self):
        self.assertEqual(normalize_mark("Cinder Ln"), "cinder lane")

    def test_none(self):
        self.assertEqual(normalize_mark(None), "")


class ResolveTests(unittest.TestCase):
    def test_known_mark(self):
        rec = resolve_origin("Ash Meadow")
        self.assertIsNotNone(rec)
        self.assertEqual(rec.lot, "W-12")
        self.assertEqual(rec.precinct, "north-ridge")

    def test_brook_shares_lot(self):
        rec = resolve_origin("Brook Cut")
        self.assertEqual(rec.lot, "W-12")
        self.assertEqual(rec.precinct, "north-ridge")

    def test_cinder_lane(self):
        rec = resolve_origin("cinder-lane")
        self.assertEqual(rec.lot, "W-07")
        self.assertEqual(rec.precinct, "mill-hollow")

    def test_unknown(self):
        self.assertIsNone(resolve_origin("nowhere-in-particular"))

    def test_helpers(self):
        self.assertEqual(precinct_of("Quarry End"), "south-fen")
        self.assertEqual(lot_of("Capstan Yard"), "W-03")
        self.assertIsNone(precinct_of("nope"))
        self.assertIsNone(lot_of("nope"))


if __name__ == "__main__":
    unittest.main()
