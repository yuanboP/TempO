import unittest

from dyehouse import RecipeBook, UnknownRecipe
from tests.fixtures import RECIPES, build_plant


class RecipeBookTests(unittest.TestCase):
    def setUp(self):
        self.book = RecipeBook(RECIPES)
        self.book.add_shorthand("navy", "NAVY-114")

    def test_codes_are_sorted(self):
        self.assertEqual(
            self.book.codes(), ["NAVY-114", "OLIVE-207", "ROSE-063", "SAND-330"]
        )

    def test_shorthand_and_case_resolve(self):
        self.assertEqual(self.book.normalise("navy").code, "NAVY-114")
        self.assertEqual(self.book.normalise(" rose-063 ").code, "ROSE-063")

    def test_unknown_code_raises(self):
        with self.assertRaises(UnknownRecipe):
            self.book.normalise("TEAL-999")

    def test_contains(self):
        self.assertIn("navy", self.book)
        self.assertNotIn("TEAL-999", self.book)

    def test_load_and_components(self):
        recipe = self.book.normalise("OLIVE-207")
        self.assertEqual(recipe.components, 3)
        self.assertAlmostEqual(recipe.load, 27.75)

    def test_plant_exposes_book(self):
        self.assertEqual(len(build_plant().book), 4)


if __name__ == "__main__":
    unittest.main()
