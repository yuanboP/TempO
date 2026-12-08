
import unittest

from slipway import Movement, Terminal, UnknownKind
from slipway.audit import first_crossing, replay, vessels
from slipway.status import busiest_kind, status


def terminal():
    t = Terminal()
    t.record(Movement(1, "Solent", "ferry", "in", 120, 0))
    t.record(Movement(2, "Hauler", "freight", "in", 3, 900))
    t.record(Movement(4, "Solent", "ferry", "out", 98, 0))
    t.record(Movement(6, "Nip", "tug", "in", 2, 0))
    t.record(Movement(8, "Skiff", "foot-ferry", "in", 40, 0))
    return t


class TestTerminal(unittest.TestCase):
    def test_totals(self):
        self.assertEqual(terminal().totals_for("ferry")["in_passengers"], 120)
        self.assertEqual(terminal().totals_for("ferry")["out_sailings"], 1)

    def test_totals_survive_departure(self):
        t = terminal()
        self.assertNotIn("Solent", t.alongside())
        self.assertEqual(t.totals_for("ferry")["in_sailings"], 1)

    def test_unknown_kind(self):
        with self.assertRaises(UnknownKind):
            Terminal().record(Movement(1, "X", "submarine", "in", 0, 0))
        with self.assertRaises(UnknownKind):
            Terminal().totals_for("submarine")

    def test_len_and_alongside(self):
        self.assertEqual(len(terminal()), 5)
        self.assertEqual(sorted(terminal().alongside()), ["Hauler", "Nip", "Skiff"])


class TestStatus(unittest.TestCase):
    def test_status(self):
        s = status(terminal())
        self.assertEqual(s["movements"], 5)
        self.assertEqual(s["ferry_in_passengers"], 120)
        self.assertEqual(s["service_in_sailings"], 0)

    def test_busiest(self):
        self.assertEqual(busiest_kind(terminal()), "ferry")


class TestAudit(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(len(replay(terminal())), 5)
        self.assertEqual(len(replay(terminal(), "ferry")), 2)

    def test_first_crossing(self):
        self.assertEqual(first_crossing(terminal(), "Solent"), 1)
        self.assertIsNone(first_crossing(terminal(), "Ghost"))

    def test_vessels(self):
        self.assertEqual(vessels(terminal(), "ferry"), ["Solent"])


if __name__ == "__main__":
    unittest.main()
