import unittest

from ropewalk.builders import three_strand_hawser, yarn
from ropewalk.lay import Lay
from ropewalk.tickets import heart_ticket, parcel_ticket, worming_ticket


class TicketTests(unittest.TestCase):
    def setUp(self):
        self.lay = Lay(three_strand_hawser("H", fathoms=5, ply=2), walk_id="T")

    def test_worming_follows_booked_run(self):
        ticket = worming_ticket(self.lay)
        self.assertEqual(ticket["kind"], "worming")
        self.assertEqual(ticket["mark"], "T:H")
        self.assertAlmostEqual(ticket["fathoms"], self.lay.yarn_run() * 0.04)

    def test_parcel_follows_booked_run(self):
        ticket = parcel_ticket(self.lay)
        self.assertAlmostEqual(ticket["yards"], self.lay.yarn_run() * 0.15)

    def test_heart_rate(self):
        ticket = heart_ticket(self.lay, heart_rate=0.1)
        self.assertAlmostEqual(ticket["fathoms"], self.lay.yarn_run() * 0.1)

    def test_rejects_non_lay(self):
        with self.assertRaises(TypeError):
            worming_ticket(yarn("x", 1))
        with self.assertRaises(TypeError):
            parcel_ticket("nope")

    def test_heart_rejects_negative_rate(self):
        with self.assertRaises(ValueError):
            heart_ticket(self.lay, heart_rate=-0.1)

    def test_single_yarn_lay(self):
        lay = Lay(yarn("solo", 20, ply=4))
        self.assertAlmostEqual(worming_ticket(lay)["fathoms"], 80 * 0.04)


if __name__ == "__main__":
    unittest.main()
