import unittest

from waledock.desk import LockDesk
from waledock.fixtures import sample_craft, week_circular
from waledock.ledger import PassageLedger
from waledock.types import Craft


class LedgerTests(unittest.TestCase):
    def test_kinds_are_separated(self):
        desk = LockDesk(week_circular())
        a = sample_craft("l1", draft=4.0)
        b = sample_craft("l2", draft=9.0)
        desk.admit(a)
        desk.turn_away(b)
        desk.write_passage(a)
        self.assertEqual(len(desk.ledger.of_kind("admit")), 1)
        self.assertEqual(len(desk.ledger.of_kind("away")), 1)
        self.assertEqual(len(desk.ledger.of_kind("passage")), 1)

    def test_last_for_tracks_latest(self):
        desk = LockDesk(week_circular())
        craft = sample_craft("l3", draft=4.0)
        desk.turn_away(craft)
        desk.admit(craft)
        last = desk.ledger.last_for("l3")
        self.assertEqual(last.kind, "admit")

    def test_empty_ledger(self):
        ledger = PassageLedger()
        self.assertEqual(ledger.entries(), ())
        self.assertIsNone(ledger.last_for("x"))


if __name__ == "__main__":
    unittest.main()
