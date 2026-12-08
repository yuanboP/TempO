import unittest

from canal.errors import AlreadyLocked, DeepDraught, UnknownChamber
from canal.lockage import breast_up, pass_craft, pass_pair, shuttle_hopper
from canal.tables import hopper_template, standard_flight
from canal.types import Craft
from canal.yard import LockYard


def _narrow(craft_id):
    return Craft(craft_id, length=11.0, beam=3.4, draught=1.3)


class PassCraftTests(unittest.TestCase):
    def setUp(self):
        self.yard = LockYard(standard_flight())

    def test_pass_craft_issues_ticket_and_locks(self):
        craft = _narrow("solo")
        ticket = pass_craft(self.yard, "rise-1", craft)
        self.assertTrue(craft.locked)
        self.assertEqual(ticket.craft_id, "solo")
        self.assertEqual(ticket.chamber_id, "rise-1")
        self.assertEqual(ticket.rise, 2.1)

    def test_pass_craft_unknown_chamber(self):
        with self.assertRaises(UnknownChamber):
            pass_craft(self.yard, "missing", _narrow("x"))

    def test_pass_craft_deep_draught(self):
        craft = Craft("fat", 10.0, 3.0, 9.0)
        with self.assertRaises(DeepDraught):
            pass_craft(self.yard, "rise-1", craft)
        self.assertFalse(craft.locked)

    def test_second_pass_of_same_craft_is_rejected(self):
        craft = _narrow("once")
        pass_craft(self.yard, "rise-2", craft)
        with self.assertRaises(AlreadyLocked):
            pass_craft(self.yard, "rise-2", craft)


class PassPairTests(unittest.TestCase):
    def setUp(self):
        self.yard = LockYard(standard_flight())

    def test_pair_returns_two_tickets_in_order(self):
        head = _narrow("head")
        tail = _narrow("tail")
        first, second = pass_pair(self.yard, "rise-3", head, tail)
        self.assertEqual(first.craft_id, "head")
        self.assertEqual(second.craft_id, "tail")
        self.assertTrue(head.locked)
        self.assertTrue(tail.locked)
        self.assertEqual(first.chamber_id, second.chamber_id)
        self.assertIsNone(self.yard.held("rise-3"))

    def test_pair_stops_on_second_fault_and_keeps_first_locked(self):
        head = _narrow("ok")
        tail = Craft("deep", 10.0, 3.0, 8.0)
        with self.assertRaises(DeepDraught):
            pass_pair(self.yard, "rise-3", head, tail)
        self.assertTrue(head.locked)
        self.assertFalse(tail.locked)


class BreastAndShuttleTests(unittest.TestCase):
    def setUp(self):
        self.yard = LockYard(standard_flight())

    def test_breast_up_locks_and_releases_the_chamber(self):
        craft = _narrow("bow")
        ticket = breast_up(self.yard, "rise-2", craft)
        self.assertEqual(ticket.craft_id, "bow")
        self.assertTrue(craft.locked)
        self.assertIsNone(self.yard.held("rise-2"))

    def test_shuttle_hopper_on_side_pound(self):
        hopper = hopper_template("h-17")
        ticket = shuttle_hopper(self.yard, "side-pound", hopper)
        self.assertEqual(ticket.chamber_id, "side-pound")
        self.assertTrue(hopper.locked)
        self.assertEqual(ticket.rise, 1.2)

    def test_breast_then_shuttle_on_same_chamber(self):
        first = _narrow("one")
        second = hopper_template("two")
        breast_up(self.yard, "rise-3", first)
        shuttle_hopper(self.yard, "rise-3", second)
        self.assertTrue(first.locked)
        self.assertTrue(second.locked)


if __name__ == "__main__":
    unittest.main()
