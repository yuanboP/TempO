import unittest

from crucible import assay
from crucible.foundry import Foundry
from crucible.heats import UnknownHeat

from tests.fixtures import sample_heats


class FoundryTest(unittest.TestCase):
    def setUp(self):
        self.heats = sample_heats()
        self.foundry = Foundry(self.heats)

    def test_lookup(self):
        self.assertIs(self.foundry.heat("H1002"), self.heats[1])

    def test_unknown_heat(self):
        with self.assertRaises(UnknownHeat):
            self.foundry.heat("nope")

    def test_signature_matches_assay(self):
        heat = self.heats[0]
        self.assertEqual(self.foundry.signature(heat), assay.compute_signature(heat))

    def test_stamp_matches_assay(self):
        heat = self.heats[2]
        self.assertEqual(self.foundry.stamp(heat), assay.short_stamp(heat))

    def test_alloys(self):
        self.assertEqual(self.foundry.alloys(), ["AA5052", "AA6061", "AA6063"])


if __name__ == "__main__":
    unittest.main()
