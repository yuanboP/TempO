import unittest

from oastworks.pocket import press_pockets, weigh_out
from oastworks.poke import Poke
from oastworks.ticket import PocketTicket
from oastworks.tray import CoolingTray


class PocketTests(unittest.TestCase):
    def setUp(self):
        self.a = Poke("Fuggle", 11.0, "east", 1)
        self.b = Poke("Goldings", 9.5, "east", 2)
        self.tray = CoolingTray([self.a, self.b])
        self.tickets = [
            PocketTicket("east/002", "Hook Norton", 14),
            PocketTicket("missing/001", "Hook Norton", 15),
            PocketTicket("east/001", "Hook Norton", 16),
        ]

    def test_press_skips_unknown_and_keeps_ticket_order(self):
        pockets = press_pockets(self.tray, self.tickets)
        self.assertEqual(len(pockets), 2)
        self.assertIs(pockets[0]["poke"], self.b)
        self.assertEqual(pockets[0]["pocket_no"], 14)
        self.assertEqual(pockets[0]["variety"], "Goldings")
        self.assertIs(pockets[1]["poke"], self.a)
        self.assertEqual(pockets[1]["kg"], 11.0)

    def test_weigh_out_sums_and_reports_gaps(self):
        total, missing = weigh_out(self.tray, ["east/001", "nope", "east/002"])
        self.assertAlmostEqual(total, 20.5)
        self.assertEqual(missing, ["nope"])
