import unittest

from oast.ledger import Book, card_for, compile_merchant_book
from oast.varieties import CODES


class LedgerTests(unittest.TestCase):
    def test_book_covers_every_listed_code(self):
        book = compile_merchant_book()
        self.assertEqual(len(book), len(CODES))
        for code in CODES:
            self.assertIn(code, book)
            card = book.card(code)
            self.assertIsNotNone(card)
            self.assertEqual(card.code, code)
            self.assertTrue(card.name)
            self.assertTrue(card.alpha.endswith("%"))
            self.assertIn(card.floor, ("lower", "upper"))
            self.assertIn(card.draught, ("slow", "brisk"))

    def test_card_accepts_common_name(self):
        book = compile_merchant_book()
        self.assertEqual(book.card("Fuggle").code, "FUG")
        self.assertEqual(book.card("cascade").name, "Cascade")

    def test_missing_variety_is_none(self):
        book = compile_merchant_book()
        self.assertIsNone(book.card("NOPE"))
        self.assertNotIn("NOPE", book)

    def test_card_for_single_lookup(self):
        card = card_for("GLD")
        self.assertEqual(card.name, "Goldings")
        self.assertIsNone(card_for("ZZZ"))

    def test_book_is_independent_copy(self):
        a = compile_merchant_book()
        b = compile_merchant_book()
        self.assertEqual(len(a), len(b))
        self.assertIsNot(a, b)


if __name__ == "__main__":
    unittest.main()
