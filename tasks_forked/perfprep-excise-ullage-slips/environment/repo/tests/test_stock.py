import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from excise.fixtures import sample_bond
from excise.stock import stock_book


class TestStock(unittest.TestCase):
    def test_book_follows_floor_order_and_bond_dip(self):
        bond = sample_bond()
        book = stock_book(bond)
        self.assertEqual(book.dip, bond.dip)
        self.assertEqual(book.vault_id, bond.vault_id)
        self.assertEqual(len(book.lines), len(bond.casks))
        for line, cask in zip(book.lines, bond.casks):
            self.assertEqual(line.mark, cask.mark)
            self.assertEqual(line.dip, bond.dip)
        self.assertAlmostEqual(
            book.total_litres(),
            sum(c.litres for c in bond.casks),
        )


if __name__ == "__main__":
    unittest.main()
