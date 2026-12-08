import unittest

from belfry.parish import ParishBook
from belfry.sample import CATALOGUE
from belfry.types import Bell


class ParishBookTests(unittest.TestCase):
    def test_fetch_and_list_round_trip(self):
        book = ParishBook(CATALOGUE)
        listed = {b.mark: b for b in book.list_register()}
        self.assertEqual(set(listed), {b.mark for b in CATALOGUE})
        one = book.fetch_bell("Chad")
        self.assertEqual(one.cwt, 13)
        self.assertIsNone(book.fetch_bell("NoSuch"))

    def test_put_amends_register(self):
        book = ParishBook(CATALOGUE[:1])
        book.put(Bell("New", "C4", 3, "free", False, "front", "left"))
        self.assertEqual(book.fetch_bell("New").note, "C4")

    def test_fetch_returns_independent_copy(self):
        book = ParishBook(CATALOGUE)
        a = book.fetch_bell("Gabriel")
        b = book.fetch_bell("Gabriel")
        self.assertEqual(a, b)
        self.assertIsNot(a, b)


if __name__ == "__main__":
    unittest.main()
