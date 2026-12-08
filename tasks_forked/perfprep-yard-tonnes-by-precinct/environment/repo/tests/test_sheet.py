import unittest

from tipyard.models import Ticket
from tipyard.sheet import compile_sheet


def _t(ref, mark, tonnes=1.0, moisture=0.4):
    return Ticket(ref, mark, tonnes, moisture)


class CompileSheetTests(unittest.TestCase):
    def test_codes_align_with_tickets(self):
        tickets = [
            _t("a", "Ash Meadow"),
            _t("b", "Cinder Lane"),
            _t("c", "Brook Cut"),
            _t("d", "ghost-mark"),
        ]
        sheet = compile_sheet(tickets)
        self.assertEqual(len(sheet.lot_codes), 4)
        self.assertEqual(sheet.lot_labels, ("W-12", "W-07"))
        self.assertEqual(sheet.lot_precincts, ("north-ridge", "mill-hollow"))
        self.assertEqual(sheet.lot_codes[0], sheet.lot_codes[2])
        self.assertNotEqual(sheet.lot_codes[0], sheet.lot_codes[1])
        self.assertEqual(sheet.lot_codes[3], -1)

    def test_first_seen_lot_order(self):
        tickets = [
            _t("a", "Kiln Row"),
            _t("b", "Ash Meadow"),
            _t("c", "Quarry End"),
        ]
        sheet = compile_sheet(tickets)
        self.assertEqual(sheet.lot_labels, ("W-09", "W-12", "W-21"))
        self.assertEqual(
            sheet.lot_precincts, ("mill-hollow", "north-ridge", "south-fen")
        )

    def test_empty(self):
        sheet = compile_sheet([])
        self.assertEqual(sheet.tickets, ())
        self.assertEqual(sheet.lot_codes, ())
        self.assertEqual(sheet.lot_labels, ())


if __name__ == "__main__":
    unittest.main()
