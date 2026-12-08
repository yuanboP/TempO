import unittest

from limeworks.book import BurnBook, house_book
from limeworks.errors import UnknownBurn


class BurnBookTests(unittest.TestCase):
    def test_put_and_source(self) -> None:
        book = BurnBook()
        book.put("trial", "stone: chalk\nlayers: 1\n")
        self.assertEqual(book.source_for("trial"), "stone: chalk\nlayers: 1\n")
        self.assertTrue(book.has("trial"))
        self.assertEqual(len(book), 1)

    def test_drop_removes_entry(self) -> None:
        book = house_book()
        book.drop("chalk-four")
        self.assertFalse(book.has("chalk-four"))
        with self.assertRaises(UnknownBurn):
            book.source_for("chalk-four")

    def test_house_book_has_three_burns(self) -> None:
        book = house_book()
        self.assertEqual(len(book), 3)
        for name in book.names():
            self.assertIn("stone:", book.source_for(name))


if __name__ == "__main__":
    unittest.main()
