import unittest

from dyehouse import recipes
from dyehouse.errors import BadRecipe, UnknownShade


class ParseTests(unittest.TestCase):
    def test_slip_round_trip(self):
        r = recipes.parse("indigo/3/alum")
        self.assertEqual(r, recipes.Recipe("indigo", 3, "alum"))
        self.assertEqual(r.slip(), "indigo/3/alum")

    def test_slip_defaults(self):
        self.assertEqual(recipes.parse("madder"), recipes.Recipe("madder", 3, "alum"))
        self.assertEqual(recipes.parse("weld/2"), recipes.Recipe("weld", 2, "alum"))

    def test_mapping(self):
        r = recipes.parse({"shade": "Logwood", "depth": "4", "mordant": "Iron"})
        self.assertEqual(r, recipes.Recipe("logwood", 4, "iron"))

    def test_recipe_passes_through(self):
        r = recipes.Recipe("Osage", 1, "Tin")
        self.assertEqual(recipes.parse(r), recipes.Recipe("osage", 1, "tin"))

    def test_bad_forms(self):
        with self.assertRaises(BadRecipe):
            recipes.parse("a/b/c/d")
        with self.assertRaises(BadRecipe):
            recipes.parse("indigo/deep/alum")
        with self.assertRaises(BadRecipe):
            recipes.parse({"depth": 2})
        with self.assertRaises(BadRecipe):
            recipes.parse(17)


class ValidateTests(unittest.TestCase):
    def test_unknown_shade(self):
        with self.assertRaises(UnknownShade):
            recipes.canonical_key("puce/2/alum")

    def test_depth_off_card(self):
        with self.assertRaises(BadRecipe):
            recipes.canonical_key("indigo/9/alum")

    def test_no_such_mordant(self):
        with self.assertRaises(BadRecipe):
            recipes.canonical_key("indigo/2/vinegar")

    def test_key_normalises(self):
        self.assertEqual(
            recipes.canonical_key({"shade": "INDIGO", "depth": 3, "mordant": "ALUM"}),
            recipes.canonical_key("indigo/3/alum"),
        )


if __name__ == "__main__":
    unittest.main()
