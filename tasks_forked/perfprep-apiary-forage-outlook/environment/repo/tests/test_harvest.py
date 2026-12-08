import unittest

from apiary.bloom import build_bloom_map
from apiary.harvest import harvest_forecast, hive_surplus, strongest_hives
from apiary.model import Hive, Parcel
from apiary.sample import build_sample_apiary


class HarvestTest(unittest.TestCase):
    def test_surplus_ignores_days_below_demand(self):
        bloom = build_bloom_map([Parcel("a", "north", "clover", 0, 2, 10)])
        hive = Hive("h1", "north", 8, 4)
        self.assertEqual(hive_surplus(bloom, hive), 18)

    def test_forecast_covers_every_hive(self):
        apiary = build_sample_apiary()
        forecast = harvest_forecast(apiary)
        self.assertEqual(set(forecast), {hive.hive_id for hive in apiary.hives})

    def test_strongest_hives_are_ranked(self):
        apiary = build_sample_apiary()
        forecast = harvest_forecast(apiary)
        ranked = strongest_hives(apiary, limit=2)
        self.assertEqual(len(ranked), 2)
        self.assertGreaterEqual(forecast[ranked[0]], forecast[ranked[1]])


if __name__ == "__main__":
    unittest.main()
