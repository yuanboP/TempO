import unittest

from tipyard.inspect import describe_origin
from tipyard.models import Ticket
from tipyard.reports import (
    mean_moisture_by_lot,
    ticket_count_by_lot,
    tickets_in_lot,
    tonnes_by_lot,
)
from tipyard.sheet import compile_sheet


def _t(ref, mark, tonnes=1.0, moisture=0.4):
    return Ticket(ref, mark, tonnes, moisture)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.sheet = compile_sheet(
            [
                _t("a", "Ash Meadow", 2.0, 0.5),
                _t("b", "Cinder Lane", 1.0, 0.2),
                _t("c", "Brook Cut", 3.0, 0.4),
                _t("d", "ghost-mark", 9.0, 0.9),
            ]
        )

    def test_tonnes_by_lot(self):
        self.assertEqual(tonnes_by_lot(self.sheet), {"W-12": 5.0, "W-07": 1.0})

    def test_ticket_count_skips_unknown(self):
        self.assertEqual(ticket_count_by_lot(self.sheet), {"W-12": 2, "W-07": 1})

    def test_mean_moisture_weighted(self):
        got = mean_moisture_by_lot(self.sheet)
        self.assertAlmostEqual(got["W-12"], (0.5 * 2.0 + 0.4 * 3.0) / 5.0)
        self.assertAlmostEqual(got["W-07"], 0.2)

    def test_tickets_in_lot(self):
        members = tickets_in_lot(self.sheet, "W-12")
        self.assertEqual([t.ref for t in members], ["a", "c"])
        self.assertEqual(tickets_in_lot(self.sheet, "W-99"), [])

    def test_describe_origin(self):
        rec = describe_origin("Reed Bed")
        self.assertEqual(rec["lot"], "W-21")
        self.assertEqual(rec["precinct"], "south-fen")
        missing = describe_origin("no-such")
        self.assertIsNone(missing["lot"])
        self.assertIsNone(missing["precinct"])


if __name__ == "__main__":
    unittest.main()
