import unittest

from alevin.grading import post_grade_splits, split_by_grade
from alevin.harvest import Draw, draws_for_order, post_draws
from alevin.intake import Arrival, register_arrival
from alevin.ledger import StockLedger

from .support import build_facility


class GradingTest(unittest.TestCase):
    def test_split_shares_out_the_population(self):
        facility = build_facility()
        tank = facility.tank("N-04")
        splits = split_by_grade(
            tank, [("large", 0.5, "S-01"), ("small", 0.5, "W-01")]
        )
        self.assertEqual(sum(s.count for s in splits), tank.population)

    def test_posting_returns_a_receipt_per_split(self):
        facility = build_facility()
        ledger = StockLedger()
        tank = facility.tank("N-04")
        splits = split_by_grade(
            tank, [("large", 0.5, "S-01"), ("small", 0.5, "W-01")]
        )
        receipts = post_grade_splits(ledger, facility, splits, "rhona")
        self.assertEqual(len(receipts), len(splits))
        self.assertEqual([r.book for r in receipts], ["BK-SOUTH", "BK-WEIR"])
        self.assertEqual(facility.tank("N-04").population, 0)


class HarvestTest(unittest.TestCase):
    def test_draws_cover_the_order(self):
        facility = build_facility()
        draws = draws_for_order(facility, "south", 600)
        self.assertEqual(sum(d.count for d in draws), 600)

    def test_order_too_large(self):
        facility = build_facility()
        with self.assertRaises(ValueError):
            draws_for_order(facility, "south", 10 ** 6)

    def test_posting_draws_empties_the_tanks(self):
        facility = build_facility()
        ledger = StockLedger()
        draws = [Draw("south-24", "S-01", 100), Draw("south-24", "S-02", 50)]
        receipts = post_draws(ledger, facility, draws, "BAY", "eilidh")
        self.assertEqual(len(receipts), 2)
        self.assertEqual(facility.tank("S-01").population, 100)
        self.assertEqual(facility.tank("S-02").population, 300)


class IntakeTest(unittest.TestCase):
    def test_arrival_lands_in_the_tank(self):
        facility = build_facility()
        ledger = StockLedger()
        receipt = register_arrival(
            ledger, facility, Arrival("weir-25", "Kinloch", 400), "W-01", "callum"
        )
        self.assertEqual(receipt.book, "BK-WEIR")
        self.assertEqual(facility.tank("W-01").population, 600)

    def test_arrival_too_large(self):
        facility = build_facility()
        ledger = StockLedger()
        with self.assertRaises(ValueError):
            register_arrival(
                ledger, facility, Arrival("weir-25", "Kinloch", 5000), "W-01", "callum"
            )


if __name__ == "__main__":
    unittest.main()
