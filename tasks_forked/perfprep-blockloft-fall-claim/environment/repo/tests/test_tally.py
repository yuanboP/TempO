import unittest

from blockloft.loft import Loft
from blockloft.purchase import Purchase
from blockloft.tally import TallyBook, TallyRefused


class TallyTests(unittest.TestCase):
    def test_record_and_filter(self):
        loft = Loft("yard")
        loft.hang(Purchase("runner", "runner $cheek:sheave on $fall:rope"))
        loft.hang(Purchase("whip", "single whip $cheek:sheave on $fall:rope"))
        book = TallyBook(loft)
        book.record("runner", "runner bronze on hemp")
        book.record("whip", "single whip elm on manila")
        book.record("runner", "runner lignum on wire")
        self.assertEqual(len(book.rows), 3)
        self.assertEqual(len(book.for_tag("runner")), 2)
        self.assertEqual(book.for_tag("runner")[1].binds["fall"], "wire")

    def test_refused(self):
        loft = Loft("yard")
        loft.hang(Purchase("runner", "runner $cheek:sheave on $fall:rope"))
        book = TallyBook(loft)
        with self.assertRaises(TallyRefused):
            book.record("runner", "single whip elm on manila")


if __name__ == "__main__":
    unittest.main()
