import unittest

from tests.support import NEWS

from furnish.exceptions import RecipeError
from furnish.parse import parse_recipe


class ParseTests(unittest.TestCase):
    def test_reads_fibers_and_limits(self):
        spec = parse_recipe(NEWS)
        names = [name for name, _ in spec.fibers]
        self.assertEqual(names, ["spruce", "balsam", "broke"])
        self.assertAlmostEqual(sum(f for _, f in spec.fibers), 1.0)
        self.assertEqual(spec.freeness, 340)
        self.assertEqual(spec.kappa, 32)
        self.assertEqual(spec.moisture_max, 18.5)
        self.assertEqual(spec.accepts, ["north*", "river*"])

    def test_rejects_empty(self):
        with self.assertRaises(RecipeError):
            parse_recipe("   \n  # comment\n")

    def test_rejects_unknown_key(self):
        with self.assertRaises(RecipeError):
            parse_recipe("fiber: spruce 1.0\ncolor: blue\n")

    def test_rejects_bad_fractions(self):
        with self.assertRaises(RecipeError):
            parse_recipe("fiber: spruce 0.4\nfiber: balsam 0.2\n")

    def test_default_accept_is_star(self):
        spec = parse_recipe("fiber: spruce 1.0\n")
        self.assertEqual(spec.accepts, ["*"])


if __name__ == "__main__":
    unittest.main()
