
import unittest

from ledgerbook import Ledger, UnknownFolio
from ledgerbook.extract import missing, rows_for, totals
from ledgerbook.slicing import after, row_of, span


def ledger():
    return Ledger(["a", "b", "c", "d"],
                  [{"amount": 1}, {"amount": 2}, {"amount": 3}, {"amount": 4}])


class TestLedger(unittest.TestCase):
    def test_at(self):
        self.assertEqual(ledger().at("c"), 2)

    def test_unknown(self):
        with self.assertRaises(UnknownFolio):
            ledger().at("z")

    def test_row_and_len(self):
        self.assertEqual(ledger().row("b")["amount"], 2)
        self.assertEqual(len(ledger()), 4)

    def test_mismatched_lengths(self):
        with self.assertRaises(ValueError):
            Ledger(["a"], [])

    def test_first_entry_wins(self):
        self.assertEqual(Ledger(["a", "a"], [{"amount": 1}, {"amount": 9}]).at("a"), 0)


class TestExtract(unittest.TestCase):
    def test_rows_for(self):
        self.assertEqual([r["amount"] for r in rows_for(ledger(), ["c", "a"])], [3, 1])

    def test_rows_for_skips_absent(self):
        self.assertEqual(rows_for(ledger(), ["zz"]), [])

    def test_totals(self):
        self.assertEqual(totals(ledger(), ["a", "d"]), 5)

    def test_missing(self):
        self.assertEqual(missing(ledger(), ["a", "zz"]), ["zz"])


class TestSlicing(unittest.TestCase):
    def test_row_of(self):
        self.assertEqual(row_of(ledger(), "d"), 3)

    def test_row_of_unknown(self):
        with self.assertRaises(UnknownFolio):
            row_of(ledger(), "zz")

    def test_after(self):
        self.assertEqual(after(ledger(), "b"), ["c", "d"])

    def test_after_unknown(self):
        with self.assertRaises(UnknownFolio):
            after(ledger(), "zz")

    def test_span(self):
        self.assertEqual(span(ledger(), "b", "d"), ["b", "c", "d"])
        self.assertEqual(span(ledger(), "d", "b"), ["b", "c", "d"])


if __name__ == "__main__":
    unittest.main()
