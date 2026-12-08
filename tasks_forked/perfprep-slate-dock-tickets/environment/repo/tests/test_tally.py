import unittest

from slateyard.tally import YardBook
from tests.fixtures import make_bargain, sample_sett


class TestYardBook(unittest.TestCase):
    def test_post_and_lookup(self):
        book = YardBook()
        book.register_sett(sample_sett())
        bargain = make_bargain("A1", "A2")
        note = book.post_bargain(bargain)
        self.assertEqual(note.stamp, bargain.stamp)
        found = book.lookup("Cwt-y-bugail", 14)
        self.assertIs(found, bargain)

    def test_unknown_sett_rejected(self):
        book = YardBook()
        with self.assertRaises(KeyError):
            book.post_bargain(make_bargain("A1"))

    def test_bargains_for_sett(self):
        book = YardBook()
        book.register_sett(sample_sett())
        book.post_bargain(make_bargain("A1", no=1))
        book.post_bargain(make_bargain("B1", no=2))
        self.assertEqual(len(book.bargains_for("Cwt-y-bugail")), 2)
        self.assertEqual(len(book.posted_stamps()), 2)

    def test_lookup_miss(self):
        book = YardBook()
        book.register_sett(sample_sett())
        self.assertIsNone(book.lookup("Cwt-y-bugail", 99))


if __name__ == "__main__":
    unittest.main()
