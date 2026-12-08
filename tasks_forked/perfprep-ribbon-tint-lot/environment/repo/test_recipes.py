import unittest

from dyehouse.errors import UnknownFibre
from dyehouse.mordants import accepts
from dyehouse.recipes import INDIGO, MADDER, WELD, named


class RecipeTests(unittest.TestCase):
    def test_key_holds_the_bath_parts(self):
        self.assertEqual(MADDER.key(), ("madder", "alum", 15, 80))

    def test_named_stock(self):
        self.assertIs(named("weld"), WELD)

    def test_named_unknown(self):
        with self.assertRaises(KeyError):
            named("woad")

    def test_madder_needs_a_salt(self):
        bare = type(MADDER)("madder", "none", 15, 80)
        self.assertFalse(accepts(bare, "wool"))
        self.assertTrue(accepts(MADDER, "wool"))

    def test_indigo_on_known_staples(self):
        for fibre in ("wool", "silk", "linen", "cotton"):
            self.assertTrue(accepts(INDIGO, fibre))

    def test_unknown_staple(self):
        with self.assertRaises(UnknownFibre):
            accepts(INDIGO, "hemp")


if __name__ == "__main__":
    unittest.main()
