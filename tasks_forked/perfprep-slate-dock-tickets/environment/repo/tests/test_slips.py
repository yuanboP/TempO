import unittest

from slateyard.sealing import walk_bargain
from slateyard.tickets import dock_ticket
from tests.fixtures import make_bargain


class TestDockTicket(unittest.TestCase):
    def test_single_ticket_fields(self):
        bargain = make_bargain("A1", "A2")
        ticket = dock_ticket(bargain.slabs[0], bargain)
        self.assertEqual(ticket.tally_mark, "A1")
        self.assertEqual(ticket.vein, "Old Vein")
        self.assertEqual(ticket.length_in, 24)
        self.assertEqual(ticket.width_in, 12)
        self.assertEqual(ticket.thickness_in, 1)
        self.assertEqual(ticket.bargain_stamp, walk_bargain(bargain.slabs))

    def test_ticket_stamp_matches_bargain(self):
        bargain = make_bargain("P3", "P4", "P5")
        ticket = dock_ticket(bargain.slabs[2], bargain)
        self.assertEqual(ticket.bargain_stamp, bargain.stamp)


if __name__ == "__main__":
    unittest.main()
