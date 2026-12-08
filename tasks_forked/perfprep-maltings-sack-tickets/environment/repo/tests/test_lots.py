import unittest

from maltings.lots import BarleyLot, SteepBook

from tests.common import sample_book, sample_lot


class LotTests(unittest.TestCase):
    def test_lot_fields(self):
        lot = sample_lot(mark="YK-4", variety="golden promise")
        self.assertEqual(lot.mark, "YK-4")
        self.assertEqual(lot.variety, "golden promise")
        self.assertEqual(lot.moisture, 13.5)

    def test_book_is_frozen(self):
        book = sample_book()
        with self.assertRaises(Exception):
            book.wet_hours = 12

    def test_book_holds_lot(self):
        lot = BarleyLot("AB-1", "plumage", 12.0, 10.1)
        book = SteepBook(lot, 40, (6,), 4, ((10, 55),))
        self.assertIs(book.lot, lot)
        self.assertEqual(book.air_rests, (6,))


if __name__ == "__main__":
    unittest.main()
