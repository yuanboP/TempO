import unittest

from hawser.book import LayBook
from hawser.types import Yarn


class LayBookTests(unittest.TestCase):
    def test_add_returns_book(self):
        book = LayBook(lay="cable")
        again = book.add(Yarn("k1", "wire", 400))
        self.assertIs(again, book)
        self.assertEqual(len(book.waiting()), 1)

    def test_close_clears_waiting(self):
        book = LayBook()
        book.add(Yarn("k2", "hemp", 100))
        book.add(Yarn("k3", "hemp", 110))
        tickets = book.close()
        self.assertEqual(len(tickets), 2)
        self.assertEqual(book.waiting(), ())
        self.assertEqual(tickets[0].hawser_id, tickets[1].hawser_id)

    def test_empty_close(self):
        self.assertEqual(LayBook().close(), [])

    def test_rejects_non_yarn(self):
        with self.assertRaises(TypeError):
            LayBook().add("not-a-yarn")

    def test_second_close_is_a_new_hawser(self):
        book = LayBook()
        book.add(Yarn("a", "hemp", 80))
        first = book.close()[0].hawser_id
        book.add(Yarn("b", "hemp", 80))
        second = book.close()[0].hawser_id
        self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main()
