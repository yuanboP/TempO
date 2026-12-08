import unittest

from dyehouse.matching import match_recipe, spread, verify_batch
from dyehouse.spectra import WAVELENGTHS

from .helpers import curve, lots


class MatchTests(unittest.TestCase):

    def test_exact_candidate_wins(self):
        target = curve(4)
        candidates = [("far", curve(20)), ("exact", target), ("near", curve(5))]
        name, distance = match_recipe(target, candidates)
        self.assertEqual(name, "exact")
        self.assertAlmostEqual(distance, 0.0, places=9)

    def test_verify_batch_flags_outliers(self):
        standard = [0.3] * len(WAVELENGTHS)
        batch = lots(6)
        rejects = verify_batch(standard, batch, tolerance=0.0)
        self.assertEqual(len(rejects), 6)
        self.assertEqual(verify_batch(standard, batch, tolerance=500.0), [])

    def test_spread_is_non_negative(self):
        self.assertGreater(spread(lots(5)), 0.0)
        self.assertEqual(spread([]), 0.0)


if __name__ == "__main__":
    unittest.main()
