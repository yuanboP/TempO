import unittest

from oastworks.clerk import FloorClerk
from oastworks.poke import Poke
from oastworks.tray import CoolingTray


class ClerkTests(unittest.TestCase):
    def setUp(self):
        self.a = Poke("Fuggle", 11.0, "east", 1)
        self.b = Poke("Goldings", 9.0, "east", 2)
        self.c = Poke("Target", 8.0, "west", 3)
        self.tray = CoolingTray([self.a, self.b, self.c])

    def test_claim_returns_poke_and_removes_it(self):
        clerk = FloorClerk(self.tray)
        self.assertIs(clerk.claim("east/002"), self.b)
        self.assertIsNone(clerk.claim("east/002"))
        leftover = clerk.unclaimed()
        self.assertEqual(leftover, [self.a, self.c])

    def test_unknown_tally_is_none(self):
        clerk = FloorClerk(self.tray)
        self.assertIsNone(clerk.claim("south/099"))
        self.assertEqual(clerk.unclaimed(), [self.a, self.b, self.c])

    def test_unclaimed_preserves_tray_order(self):
        clerk = FloorClerk(self.tray)
        clerk.claim("west/003")
        clerk.claim("east/001")
        self.assertEqual(clerk.unclaimed(), [self.b])

    def test_claim_all(self):
        clerk = FloorClerk(self.tray)
        clerk.claim("east/001")
        clerk.claim("east/002")
        clerk.claim("west/003")
        self.assertEqual(clerk.unclaimed(), [])
