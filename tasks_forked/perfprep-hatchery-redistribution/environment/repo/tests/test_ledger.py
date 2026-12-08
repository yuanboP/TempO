import unittest

from alevin.ledger import StockLedger, TransferEntry
from alevin.transport import Conduit, ConduitError


def entry(book="BK-NORTH", source="N-01", destination="N-02", count=10):
    return TransferEntry(book, "north-24", source, destination, count, "rhona")


class PostTransfersTest(unittest.TestCase):
    def test_receipts_come_back_in_order(self):
        ledger = StockLedger()
        receipts = ledger.post_transfers([entry(count=n) for n in (1, 2, 3)])
        self.assertEqual([r.seq for r in receipts], [1, 2, 3])
        self.assertTrue(all(r.book == "BK-NORTH" for r in receipts))

    def test_entries_are_kept(self):
        ledger = StockLedger()
        ledger.post_transfers([entry(), entry(destination="N-03")])
        self.assertEqual(len(ledger.entries()), 2)
        self.assertEqual(len(ledger.entries_for_book("BK-NORTH")), 2)

    def test_mixed_books_are_refused(self):
        ledger = StockLedger()
        with self.assertRaises(ValueError):
            ledger.post_transfers([entry(), entry(book="BK-SOUTH")])
        self.assertEqual(ledger.entries(), [])

    def test_empty_posting_is_a_no_op(self):
        ledger = StockLedger()
        self.assertEqual(ledger.post_transfers([]), [])
        self.assertEqual(ledger.conduit.rounds, 0)

    def test_single_entry_helper(self):
        ledger = StockLedger()
        receipt = ledger.post_transfer(entry())
        self.assertEqual(receipt.seq, 1)
        self.assertEqual(len(ledger.entries()), 1)

    def test_bad_entries_are_refused(self):
        ledger = StockLedger()
        with self.assertRaises(ValueError):
            ledger.post_transfer(entry(count=0))
        with self.assertRaises(ValueError):
            ledger.post_transfer(entry(destination="N-01"))


class ConduitTest(unittest.TestCase):
    def test_references_are_unique(self):
        conduit = Conduit()
        receipts = conduit.push("BK-NORTH", [{"a": 1}, {"a": 2}, {"a": 3}])
        self.assertEqual(len({r.reference for r in receipts}), 3)

    def test_a_book_is_required(self):
        with self.assertRaises(ConduitError):
            Conduit().push("", [{"a": 1}])

    def test_sent_frames_are_recorded(self):
        conduit = Conduit()
        conduit.push("BK-WEIR", [{"a": 1}])
        self.assertEqual(conduit.sent()[0][0], "BK-WEIR")


if __name__ == "__main__":
    unittest.main()
