import unittest

from kilnworks import curves, query, recipes


class QueryTest(unittest.TestCase):
    def setUp(self):
        self.recipe = recipes.glaze_recipe()

    def test_crossing_minute_includes_settle(self):
        trace = curves.expand_curve(self.recipe)
        index = curves.first_at(trace, 573)
        self.assertEqual(
            query.crossing_minute(self.recipe, 573),
            index + self.recipe.settle_minutes,
        )

    def test_crossing_minute_none_when_unreached(self):
        self.assertIsNone(query.crossing_minute(self.recipe, 1500))

    def test_peak_celsius(self):
        self.assertAlmostEqual(query.peak_celsius(self.recipe), 1120.0, places=3)

    def test_soak_minutes(self):
        self.assertEqual(
            query.soak_minutes(self.recipe, 1119),
            curves.minutes_above(curves.expand_curve(self.recipe), 1119),
        )

    def test_run_minutes(self):
        self.assertEqual(
            query.run_minutes(self.recipe),
            len(curves.expand_curve(self.recipe)) + self.recipe.settle_minutes,
        )


if __name__ == "__main__":
    unittest.main()
