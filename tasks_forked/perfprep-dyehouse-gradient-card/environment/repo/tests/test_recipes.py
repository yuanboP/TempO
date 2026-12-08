import unittest

from dyehouse.recipes import SHADE_CARD, Recipe, from_card


class RecipeTest(unittest.TestCase):
    def test_card_lookup(self):
        self.assertIs(from_card("rust"), SHADE_CARD["rust"])

    def test_unknown_shade(self):
        with self.assertRaises(KeyError):
            from_card("chartreuse")

    def test_wrong_width_rejected(self):
        with self.assertRaises(ValueError):
            Recipe("short", (0.1, 0.2))

    def test_tint_pulls_warm_channels_up(self):
        base = from_card("moss")
        pulled = base.tinted(0.5)
        self.assertGreater(pulled.weights[0], base.weights[0])
        self.assertLess(pulled.weights[1], base.weights[1])

    def test_strength_is_the_sum(self):
        self.assertAlmostEqual(from_card("slate").strength(), sum(from_card("slate").weights))


if __name__ == "__main__":
    unittest.main()
