import unittest

from canal.chamber import Chamber, flood_chamber
from canal.errors import (
    AlreadyLocked,
    ChamberDrained,
    CraftTooLong,
    CraftTooWide,
    DeepDraught,
    UnknownChamber,
)
from canal.tables import standard_flight
from canal.types import Craft
from canal.yard import LockYard


class FloodChamberTests(unittest.TestCase):
    def setUp(self):
        self.yard = LockYard(standard_flight())

    def test_flood_unknown_chamber(self):
        with self.assertRaises(UnknownChamber) as ctx:
            flood_chamber(self.yard, "no-such")
        self.assertEqual(ctx.exception.chamber_id, "no-such")

    def test_flood_seats_gates_and_sets_rise(self):
        opened = flood_chamber(self.yard, "rise-3")
        self.assertTrue(opened.flooded)
        self.assertTrue(opened.gates_seated)
        self.assertEqual(opened.water, 2.8)
        self.assertEqual(opened.chamber_id, "rise-3")

    def test_accept_marks_craft_and_returns_ticket(self):
        opened = flood_chamber(self.yard, "rise-3")
        craft = Craft("barge-4", length=14.0, beam=4.0, draught=1.5)
        ticket = opened.accept(craft)
        self.assertTrue(craft.locked)
        self.assertEqual(ticket.craft_id, "barge-4")
        self.assertEqual(ticket.chamber_id, "rise-3")
        self.assertEqual(ticket.rise, 2.8)
        self.assertEqual(opened.occupants, ["barge-4"])

    def test_accept_rejects_deep_draught(self):
        opened = flood_chamber(self.yard, "side-pound")
        craft = Craft("keel-9", length=10.0, beam=3.0, draught=2.5)
        with self.assertRaises(DeepDraught):
            opened.accept(craft)
        self.assertFalse(craft.locked)

    def test_accept_rejects_overlong(self):
        opened = flood_chamber(self.yard, "rise-1")
        craft = Craft("long-haul", length=40.0, beam=3.0, draught=1.0)
        with self.assertRaises(CraftTooLong):
            opened.accept(craft)

    def test_accept_rejects_overwide(self):
        opened = flood_chamber(self.yard, "rise-1")
        craft = Craft("wide-beam", length=10.0, beam=8.0, draught=1.0)
        with self.assertRaises(CraftTooWide):
            opened.accept(craft)

    def test_accept_rejects_already_locked(self):
        opened = flood_chamber(self.yard, "rise-2")
        craft = Craft("repeat", length=10.0, beam=3.0, draught=1.0)
        opened.accept(craft)
        with self.assertRaises(AlreadyLocked):
            opened.accept(craft)

    def test_drain_blocks_further_accepts(self):
        opened = flood_chamber(self.yard, "rise-2")
        opened.drain()
        craft = Craft("late", length=10.0, beam=3.0, draught=1.0)
        with self.assertRaises(ChamberDrained):
            opened.accept(craft)

    def test_equalize_without_gates_still_blocks_accept(self):
        spec = self.yard.lookup("rise-1")
        raw = Chamber(spec)
        raw.equalize()
        craft = Craft("ungated", length=10.0, beam=3.0, draught=1.0)
        with self.assertRaises(ChamberDrained):
            raw.accept(craft)


if __name__ == "__main__":
    unittest.main()
