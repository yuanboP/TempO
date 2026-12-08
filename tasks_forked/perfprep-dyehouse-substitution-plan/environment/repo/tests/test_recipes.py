import unittest

from dyehouse.recipes import Recipe, Lot, RecipeBook, load_book


class RecipeBookTest(unittest.TestCase):
    def test_load_book(self):
        book = load_book(
            [
                {"code": "A1", "family": "vat", "channels": [0.1, 0.2, 0.3]},
                {"code": "A2", "family": "vat", "channels": [0.4, 0.5, 0.6]},
                {"code": "B1", "family": "acid", "channels": [0.7, 0.1, 0.0]},
            ]
        )
        self.assertEqual(len(book), 3)
        self.assertEqual(book.codes(), ["A1", "A2", "B1"])
        self.assertEqual(book.families(), ["vat", "acid"])
        self.assertEqual([r.code for r in book.in_family("vat")], ["A1", "A2"])

    def test_duplicate_codes_rejected(self):
        book = RecipeBook([Recipe("A1", "vat", (0.1, 0.2, 0.3))])
        with self.assertRaises(ValueError):
            book.add(Recipe("A1", "acid", (0.4, 0.4, 0.4)))

    def test_shape_is_checked(self):
        with self.assertRaises(ValueError):
            Recipe("A1", "vat", (0.1, 0.2))
        with self.assertRaises(ValueError):
            Lot("L1", "poplin", (0.1, 0.2))

    def test_missing_recipe_is_none(self):
        book = RecipeBook([Recipe("A1", "vat", (0.1, 0.2, 0.3))])
        self.assertIsNone(book.get("ZZ"))


if __name__ == "__main__":
    unittest.main()
