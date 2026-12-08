
import unittest

from folio import Cart, CartFull, Item
from folio.intake import accession, accession_delivery, by_section
from folio.trips import sections_touched, shelve, trip_height


def items(n, section="A"):
    return [Item(f"b{i}", section, 10 + i) for i in range(n)]


class TestCart(unittest.TestCase):
    def test_place(self):
        c = Cart()
        self.assertEqual(c.place(items(3)), 3)
        self.assertEqual(c.depth(), 3)

    def test_place_empty(self):
        self.assertEqual(Cart().place([]), 0)

    def test_admit(self):
        c = Cart()
        self.assertEqual(c.admit(items(1)[0]), 1)
        self.assertEqual(c.depth(), 1)

    def test_full(self):
        c = Cart(capacity=2)
        with self.assertRaises(CartFull):
            c.place(items(3))


class TestIntake(unittest.TestCase):
    def test_accession(self):
        self.assertEqual(accession(Cart(), items(4)), 4)

    def test_by_section(self):
        mixed = items(2, "A") + items(2, "B")
        self.assertEqual(sorted(by_section(mixed)), ["A", "B"])

    def test_accession_delivery(self):
        c = Cart()
        self.assertEqual(accession_delivery(c, items(2, "A") + items(2, "B")), 4)
        self.assertEqual(c.depth(), 4)


class TestTrips(unittest.TestCase):
    def test_shelve(self):
        c = Cart()
        shelve(c, Item("x", "A"))
        self.assertEqual(c.depth(), 1)

    def test_depth_is_the_next_slot(self):
        c = Cart()
        self.assertEqual(c.depth(), 0)
        c.place(items(3))
        self.assertEqual(c.depth(), 3)

    def test_trip_height(self):
        self.assertEqual(trip_height(items(2)), 21)

    def test_sections_touched(self):
        self.assertEqual(sections_touched(items(1, "A") + items(1, "B")), ["A", "B"])


if __name__ == "__main__":
    unittest.main()
