import unittest

from oastworks.poke import Poke
from oastworks.shift import cull_spent, merge_trays, relabel_one, restack, transfer
from oastworks.tray import CoolingTray


class ShiftTests(unittest.TestCase):
    def setUp(self):
        self.a = Poke("Fuggle", 11.0, "east", 1)
        self.b = Poke("Goldings", 9.0, "east", 2)
        self.c = Poke("Target", 8.0, "west", 3)
        self.d = Poke("Cascade", 7.5, "west", 4)
        self.tray = CoolingTray([self.a, self.b, self.c])

    def test_restack_orders_known_and_skips_missing(self):
        ordered = restack(self.tray, ["west/003", "missing", "east/001"])
        self.assertEqual(ordered, [self.c, self.a])
        self.assertEqual(self.tray.pokes, [self.a, self.b, self.c])

    def test_transfer_moves_named_pokes(self):
        dest = CoolingTray([self.d], bay="B")
        moved = transfer(self.tray, dest, ["east/002", "nope"])
        self.assertEqual(moved, [self.b])
        self.assertEqual(self.tray.pokes, [self.a, self.c])
        self.assertEqual(dest.pokes, [self.d, self.b])
        self.assertIs(dest.tally_slate()["east/002"], self.b)

    def test_cull_spent_removes_named(self):
        culled = cull_spent(self.tray, ["east/001", "west/003"])
        self.assertEqual(culled, [self.a, self.c])
        self.assertEqual(self.tray.pokes, [self.b])
        self.assertEqual(set(self.tray.tally_slate()), {"east/002"})

    def test_merge_overlays_right_and_appends_new(self):
        other = Poke("Challenger", 6.0, "east", 2)
        extra = Poke("Target", 5.0, "south", 9)
        right = CoolingTray([other, extra])
        merged = merge_trays(self.tray, right)
        self.assertEqual(merged.pokes, [self.a, other, self.c, extra])
        self.assertEqual(merged.bay, "A")
        self.assertIs(merged.tally_slate()["east/002"], other)

    def test_relabel_one_rewrites_a_single_poke(self):
        poke = relabel_one(self.tray, "east/002", "north", 12)
        self.assertIs(poke, self.b)
        self.assertEqual(self.b.kiln_id, "north")
        self.assertEqual(self.b.cloth_no, 12)
        self.assertEqual(self.b.tally, "north/012")
        self.assertNotIn("east/002", self.tray.tally_slate())
        self.assertIs(self.tray.tally_slate()["north/012"], self.b)

    def test_relabel_one_missing(self):
        self.assertIsNone(relabel_one(self.tray, "gone/001", "x", 1))
        self.assertEqual(self.tray.pokes, [self.a, self.b, self.c])
