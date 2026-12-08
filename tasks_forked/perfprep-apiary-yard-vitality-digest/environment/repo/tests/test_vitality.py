import unittest

from apiary.model import Hive, Reading
from apiary.telemetry import brood_gap, by_hive
from apiary.vitality import band, vitality_score


class VitalityTest(unittest.TestCase):
    def test_perfect_colony(self):
        score = vitality_score(Reading("x", 34.5, 55.0, 22.0), Hive("x", 10, 2023))
        self.assertEqual(score, 1.0)

    def test_weak_colony(self):
        score = vitality_score(Reading("x", 28.0, 90.0, 2.0), Hive("x", 10, 2023))
        self.assertTrue(0.0 <= score < 0.35)

    def test_bands(self):
        self.assertEqual(band(1.0), "strong")
        self.assertEqual(band(0.70), "strong")
        self.assertEqual(band(0.5), "steady")
        self.assertEqual(band(0.1), "frail")

    def test_brood_gap(self):
        self.assertEqual(brood_gap(Reading("x", 36.0, 55.0, 1.0)), 1.5)

    def test_by_hive(self):
        r = Reading("x", 34.0, 55.0, 1.0)
        self.assertEqual(by_hive([r]), {"x": r})


if __name__ == "__main__":
    unittest.main()
