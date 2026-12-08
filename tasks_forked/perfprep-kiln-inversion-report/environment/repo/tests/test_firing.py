import unittest

from kilnworks import query, recipes
from kilnworks.firing import Firing


class FiringTest(unittest.TestCase):
    def setUp(self):
        self.recipe = recipes.bisque_recipe()
        self.firing = Firing(self.recipe, ref="B-11")

    def test_total_minutes_matches_query(self):
        self.assertEqual(self.firing.total_minutes(), query.run_minutes(self.recipe))

    def test_peak_matches_query(self):
        self.assertEqual(self.firing.peak_celsius(), query.peak_celsius(self.recipe))

    def test_soak_matches_query(self):
        self.assertEqual(
            self.firing.soak_minutes(900), query.soak_minutes(self.recipe, 900)
        )

    def test_reaches(self):
        self.assertTrue(self.firing.reaches(1000))
        self.assertFalse(self.firing.reaches(1400))

    def test_temperature_at_settle_is_first_reading(self):
        self.assertEqual(
            self.firing.temperature_at(self.recipe.settle_minutes),
            self.firing.trace[0],
        )

    def test_cooling_starts_after_settle(self):
        self.assertGreater(self.firing.cooling_starts(), self.recipe.settle_minutes)

    def test_repr(self):
        self.assertIn("bisque-04", repr(self.firing))


if __name__ == "__main__":
    unittest.main()
