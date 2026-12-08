import unittest

from oastworks.poke import Poke, read_tally


class PokeTests(unittest.TestCase):
    def test_tally_joins_kiln_and_cloth(self):
        poke = Poke("Fuggle", 12.5, "east", 7)
        self.assertEqual(read_tally(poke), "east/007")
        self.assertEqual(poke.tally, "east/007")

    def test_identity_not_field_equality(self):
        a = Poke("Goldings", 10.0, "west", 1)
        b = Poke("Goldings", 10.0, "west", 1)
        self.assertIsNot(a, b)
        self.assertFalse(a == b)

    def test_cloth_zero(self):
        poke = Poke("Target", 8.0, "k1", 0)
        self.assertEqual(poke.tally, "k1/000")
