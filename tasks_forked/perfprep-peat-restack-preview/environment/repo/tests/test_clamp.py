import unittest

from peatworks.clamp import Clamp, chain_sods
from peatworks.sod import Sod


class ClampTests(unittest.TestCase):
    def test_chain_and_sods(self):
        a = Sod(12, "north", "N12-A")
        b = Sod(12, "north", "N12-B")
        clamp = Clamp("west-bank", chain_sods([a, b]))
        self.assertEqual(clamp.sods(), [a, b])
        self.assertIs(clamp.head.sod, a)
        self.assertIs(clamp.head.under.sod, b)
        self.assertIsNone(clamp.head.under.under)

    def test_empty(self):
        clamp = Clamp("idle")
        self.assertEqual(clamp.sods(), [])
        self.assertIsNone(clamp.head)


if __name__ == "__main__":
    unittest.main()
