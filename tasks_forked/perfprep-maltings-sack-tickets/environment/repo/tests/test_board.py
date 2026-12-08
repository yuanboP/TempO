import unittest

from maltings import board
from maltings.board import PostedSlate, SlateTicket

from tests.common import sample_book


class BoardTests(unittest.TestCase):
    def setUp(self):
        board.reset()

    def test_post_returns_numbered_ticket(self):
        first = board.post_book(sample_book())
        second = board.post_book(sample_book(mark="ZZ-9"))
        self.assertIsInstance(first, SlateTicket)
        self.assertEqual(first.number, 1)
        self.assertEqual(second.number, 2)

    def test_read_returns_posted_book_and_hand(self):
        book = sample_book(variety="halcyon")
        ticket = board.post_book(book)
        posted = board.read_slate(ticket)
        self.assertIsInstance(posted, PostedSlate)
        self.assertEqual(posted.book, book)
        self.assertEqual(len(posted.hand), 16)
        self.assertTrue(all(c in "0123456789abcdef" for c in posted.hand))

    def test_same_book_same_hand(self):
        book = sample_book()
        a = board.read_slate(board.post_book(book))
        b = board.read_slate(board.post_book(book))
        self.assertEqual(a.hand, b.hand)

    def test_different_books_differ(self):
        a = board.read_slate(board.post_book(sample_book(mark="A")))
        b = board.read_slate(board.post_book(sample_book(mark="B")))
        self.assertNotEqual(a.hand, b.hand)

    def test_unknown_ticket(self):
        with self.assertRaises(KeyError):
            board.read_slate(SlateTicket(99))

    def test_reset_clears_wall(self):
        board.post_book(sample_book())
        board.reset()
        with self.assertRaises(KeyError):
            board.read_slate(SlateTicket(1))
        ticket = board.post_book(sample_book())
        self.assertEqual(ticket.number, 1)


if __name__ == "__main__":
    unittest.main()
