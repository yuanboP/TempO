import unittest

from dyehouse.blending import preview_reading
from dyehouse.matching import distance, match_swatch, rank_swatch, reading_for
from dyehouse.recipes import from_card


class MatchingTest(unittest.TestCase):
    def test_reading_for_matches_a_preview(self):
        recipe = from_card("rust")
        self.assertEqual(reading_for(recipe, 1.0), preview_reading(recipe, 1.0))

    def test_exact_swatch_matches_itself(self):
        swatch = reading_for(from_card("moss"), 1.0)
        name, d = match_swatch(swatch)
        self.assertEqual(name, "moss")
        self.assertAlmostEqual(d, 0.0)

    def test_rank_puts_the_match_first(self):
        swatch = reading_for(from_card("slate"), 1.0)
        self.assertEqual(rank_swatch(swatch)[0], "slate")

    def test_distance_is_symmetric(self):
        a = reading_for(from_card("rust"), 1.0)
        b = reading_for(from_card("plum"), 1.0)
        self.assertEqual(distance(a, b), distance(b, a))


if __name__ == "__main__":
    unittest.main()
