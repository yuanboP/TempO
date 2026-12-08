import unittest

from ropewalk.book import LayBook
from ropewalk.lay import compile_lay
from ropewalk.specs import LaySpec
from ropewalk.yarns import catalogue


class LayBookTests(unittest.TestCase):
    def test_empty_book(self):
        book = LayBook()
        self.assertEqual(len(book), 0)
        self.assertEqual(book.marks(), [])

    def test_record_keeps_order(self):
        hemp = LaySpec(catalogue("hemp"), strands=3, twist_dir="Z", twist_per_metre=30)
        coir = LaySpec(catalogue("coir"), strands=4, twist_dir="S", twist_per_metre=22)
        book = LayBook()
        book.record(hemp, compile_lay(hemp))
        book.record(coir, compile_lay(coir))
        self.assertEqual(book.entries[0]["yarn"], "hemp")
        self.assertEqual(book.entries[1]["yarn"], "coir")
        self.assertEqual(len(book.marks()), 2)
        self.assertNotEqual(book.marks()[0], book.marks()[1])


if __name__ == "__main__":
    unittest.main()
