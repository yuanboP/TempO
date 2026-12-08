import unittest

from hatchery import profiles
from hatchery.store import SpecStore


class ProfileBookTests(unittest.TestCase):
    def setUp(self):
        self.store = SpecStore()

    def test_book_holds_every_breed(self):
        book = profiles.load_book(self.store)
        self.assertEqual(len(book), 12)
        self.assertIn("leghorn", book)
        self.assertEqual(book.breeds()[0], "araucana")

    def test_profile_fields(self):
        book = profiles.load_book(self.store)
        marans = book.profile("marans")
        self.assertEqual(marans.incubation_days, 22)
        self.assertEqual(marans.tolerance_days, 2)
        self.assertTrue(marans.heavy)
        self.assertFalse(book.profile("leghorn").heavy)

    def test_unknown_breed(self):
        book = profiles.load_book(self.store)
        with self.assertRaises(profiles.UnknownBreed):
            book.profile("emu")

    def test_single_lookups(self):
        self.assertEqual(profiles.incubation_days_for(self.store, "sussex"), 21)
        self.assertEqual(profiles.tolerance_for(self.store, "faverolles"), 3)


if __name__ == "__main__":
    unittest.main()
