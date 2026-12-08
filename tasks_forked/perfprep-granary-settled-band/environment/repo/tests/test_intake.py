import unittest

from granary.envelope import forget
from granary.intake import IntakeRun
from granary.lots import Lot, parse_lot
from granary.spec import spec_from_rows


ROWS = [("feed", 50.0, 58.0), ("mill", 62.0, 68.0), ("seed", 68.0, 74.0)]


def spec():
    return spec_from_rows("winter", 3, ROWS, floor=44.0)


class IntakeTests(unittest.TestCase):
    def setUp(self):
        forget()

    def test_damp_lots_are_rejected(self):
        run = IntakeRun(spec(), [Lot("L1", 63.0, 18.0, 900.0)])
        line = run.settle()[0]
        self.assertFalse(line.accepted)
        self.assertEqual(line.note, "damp")

    def test_short_lots_are_rejected(self):
        run = IntakeRun(spec(), [Lot("L2", 63.0, 11.0, 100.0)])
        line = run.settle()[0]
        self.assertFalse(line.accepted)
        self.assertEqual(line.note, "short")

    def test_good_lots_are_accepted(self):
        run = IntakeRun(spec(), [Lot("L3", 63.0, 11.0, 900.0)])
        line = run.settle()[0]
        self.assertTrue(line.accepted)
        self.assertEqual(line.note, "accepted")
        self.assertEqual(line.lot_id, "L3")
        self.assertEqual(line.mass_kg, 900.0)

    def test_accepted_mass_and_notes(self):
        lots = [
            Lot("L1", 63.0, 11.0, 900.0),
            Lot("L2", 63.0, 18.0, 900.0),
            Lot("L3", 51.0, 11.0, 100.0),
        ]
        run = IntakeRun(spec(), lots)
        self.assertEqual(run.accepted_mass(), 900.0)
        self.assertEqual(run.rejected_notes(), ["damp", "short"])

    def test_order_is_preserved(self):
        lots = [parse_lot("A,63,11,900"), parse_lot("B,51,11,900")]
        run = IntakeRun(spec(), lots)
        self.assertEqual([l.lot_id for l in run.settle()], ["A", "B"])


if __name__ == "__main__":
    unittest.main()
