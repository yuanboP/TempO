import unittest

from dyehouse import samples
from dyehouse.gamut import (
    LADDER_STEPS,
    compile_gamut,
    ladder,
    project,
    rank_shades,
    best_shade,
)
from dyehouse.recipes import Recipe, Lot, RecipeBook
from dyehouse.substrate import SUBSTRATES


class GamutTest(unittest.TestCase):
    def test_ladder_spans_the_window(self):
        recipe = Recipe("A1", "vat", (0.5, 0.5, 0.5), 0.20, 1.00)
        steps = ladder(recipe)
        self.assertEqual(len(steps), LADDER_STEPS)
        self.assertAlmostEqual(steps[0], 0.20)
        self.assertAlmostEqual(steps[-1], 1.00)

    def test_projection_is_clamped(self):
        recipe = Recipe("A1", "vat", (1.0, 1.0, 1.0), 0.20, 1.00)
        point = project(recipe, 1.0, "jersey")
        self.assertTrue(all(c <= 1.0 for c in point))

    def test_gamut_covers_every_substrate(self):
        book = RecipeBook(
            [
                Recipe("A1", "vat", (0.1, 0.2, 0.3)),
                Recipe("A2", "acid", (0.6, 0.5, 0.4)),
            ]
        )
        gamut = compile_gamut(book)
        for substrate in SUBSTRATES:
            self.assertEqual(len(gamut.points(substrate)), 2 * LADDER_STEPS)
        self.assertEqual(gamut.size, 3 * 2 * LADDER_STEPS)

    def test_ranking_is_one_row_per_recipe(self):
        book = samples.demo_book(12)
        gamut = compile_gamut(book)
        lot = Lot("L1", "twill", (0.3, 0.4, 0.5))
        ranked = rank_shades(gamut, lot)
        self.assertEqual(len(ranked), 12)
        self.assertEqual(len({c.recipe for c in ranked}), 12)
        deltas = [c.delta for c in ranked]
        self.assertEqual(deltas, sorted(deltas))
        self.assertEqual(best_shade(gamut, lot), ranked[0])

    def test_unlisted_substrate_has_no_candidates(self):
        gamut = compile_gamut(samples.demo_book(5))
        lot = Lot("L1", "hemp", (0.3, 0.4, 0.5))
        self.assertEqual(rank_shades(gamut, lot), [])
        self.assertIsNone(best_shade(gamut, lot))


if __name__ == "__main__":
    unittest.main()
