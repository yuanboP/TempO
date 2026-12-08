import unittest

from canal.tables import standard_flight
from canal.types import Craft
from canal.yard import LockYard


class LockYardTests(unittest.TestCase):
    def setUp(self):
        self.yard = LockYard(standard_flight())

    def test_lookup_known_and_missing(self):
        spec = self.yard.lookup("rise-1")
        self.assertIsNotNone(spec)
        self.assertEqual(spec.rise, 2.1)
        self.assertIsNone(self.yard.lookup("ghost"))

    def test_chambers_lists_the_flight(self):
        ids = [spec.chamber_id for spec in self.yard.chambers()]
        self.assertEqual(ids, ["rise-1", "rise-2", "rise-3", "side-pound"])

    def test_retain_returns_same_chamber_while_held(self):
        first = self.yard.retain("rise-3")
        second = self.yard.retain("rise-3")
        self.assertIs(first, second)
        self.assertTrue(first.flooded)

    def test_retain_after_release_opens_a_new_chamber(self):
        first = self.yard.retain("rise-2")
        self.yard.release(first)
        self.assertTrue(first.drained)
        self.assertIsNone(self.yard.held("rise-2"))
        second = self.yard.retain("rise-2")
        self.assertIsNot(first, second)
        self.assertTrue(second.flooded)

    def test_retain_two_chambers_independently(self):
        a = self.yard.retain("rise-1")
        b = self.yard.retain("rise-2")
        self.assertIsNot(a, b)
        self.assertEqual(a.chamber_id, "rise-1")
        self.assertEqual(b.chamber_id, "rise-2")

    def test_held_chamber_can_accept_two_craft(self):
        opened = self.yard.retain("rise-3")
        first = Craft("a", 12.0, 3.0, 1.2)
        second = Craft("b", 12.0, 3.0, 1.2)
        opened.accept(first)
        opened.accept(second)
        self.assertEqual(opened.occupants, ["a", "b"])
        self.yard.release(opened)
        self.assertTrue(first.locked)
        self.assertTrue(second.locked)


if __name__ == "__main__":
    unittest.main()
