import unittest

from kilnworks import curves, recipes


class ExpandCurveTest(unittest.TestCase):
    def test_climbs_to_top_target(self):
        trace = curves.expand_curve(recipes.glaze_recipe())
        self.assertAlmostEqual(max(trace), 1120.0, places=3)

    def test_ends_on_final_segment_target(self):
        trace = curves.expand_curve(recipes.lustre_recipe())
        self.assertAlmostEqual(trace[-1], 720.0, places=3)

    def test_first_at_finds_threshold(self):
        trace = curves.expand_curve(recipes.bisque_recipe())
        index = curves.first_at(trace, 573)
        self.assertIsNotNone(index)
        self.assertGreaterEqual(trace[index], 573)
        self.assertLess(trace[index - 1], 573)

    def test_first_at_returns_none_when_unreached(self):
        trace = curves.expand_curve(recipes.lustre_recipe())
        self.assertIsNone(curves.first_at(trace, 1400))

    def test_minutes_above(self):
        trace = curves.expand_curve(recipes.glaze_recipe())
        self.assertGreater(curves.minutes_above(trace, 1000), 0)
        self.assertEqual(curves.minutes_above(trace, 2000), 0)

    def test_reading_at_bounds(self):
        trace = curves.expand_curve(recipes.lustre_recipe())
        self.assertIsNone(curves.reading_at(trace, -1))
        self.assertIsNone(curves.reading_at(trace, len(trace)))
        self.assertEqual(curves.reading_at(trace, 0), trace[0])


if __name__ == "__main__":
    unittest.main()
