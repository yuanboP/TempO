
import unittest

from grainstore import Silo, UnknownBin
from grainstore.capacity import headroom, total_level, wettest
from grainstore.manifest import dry_enough, entry, probe


def layers(n, moisture=12.0):
    return [{"depth": 10, "moisture": moisture + i} for i in range(n)]


def silo():
    s = Silo()
    s.admit("b1", layers(3))
    s.admit("b2", layers(5, moisture=18.0))
    return s


class TestSilo(unittest.TestCase):
    def test_admit_and_read(self):
        self.assertEqual(silo().admitted_reading("b1").level, 30)

    def test_unknown(self):
        with self.assertRaises(UnknownBin):
            silo().admitted_reading("nope")

    def test_bins(self):
        self.assertEqual(silo().bins(), ["b1", "b2"])


class TestCapacity(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total_level(silo()), 80)

    def test_wettest(self):
        self.assertEqual(wettest(silo()), "b2")

    def test_headroom(self):
        self.assertEqual(headroom(silo(), 100)["b1"], 70)


class TestManifest(unittest.TestCase):
    def test_probe_matches_admitted(self):
        s = silo()
        self.assertEqual(probe(s, "b1"), s.admitted_reading("b1"))

    def test_entry(self):
        self.assertEqual(entry(silo(), "b1")[1], 30)

    def test_dry_enough(self):
        self.assertTrue(dry_enough(silo(), "b1", 100))
        self.assertFalse(dry_enough(silo(), "b2", 1))


if __name__ == "__main__":
    unittest.main()
