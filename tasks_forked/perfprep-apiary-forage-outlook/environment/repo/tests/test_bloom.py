import unittest

from apiary.bloom import HORIZON, bloom_map_for, build_bloom_map
from apiary.model import Parcel
from apiary.sample import build_sample_apiary


class BloomMapTest(unittest.TestCase):
    def test_forage_accumulates_across_overlapping_parcels(self):
        parcels = [
            Parcel("a", "north", "clover", 0, 2, 5),
            Parcel("b", "north", "borage", 1, 3, 2),
        ]
        bloom = build_bloom_map(parcels)
        self.assertEqual(bloom.forage("north", 0), 5)
        self.assertEqual(bloom.forage("north", 1), 7)
        self.assertEqual(bloom.forage("north", 3), 2)
        self.assertEqual(bloom.forage("north", 4), 0)

    def test_unknown_yard_has_no_forage(self):
        bloom = build_bloom_map([Parcel("a", "north", "clover", 0, 2, 5)])
        self.assertEqual(bloom.forage("south", 0), 0)

    def test_bloom_stops_at_the_horizon(self):
        bloom = build_bloom_map([Parcel("a", "north", "lime", 0, 500, 1)])
        self.assertEqual(len(list(bloom.days())), HORIZON)
        self.assertEqual(bloom.season_total("north"), HORIZON)

    def test_map_for_apiary_covers_every_yard(self):
        apiary = build_sample_apiary()
        bloom = bloom_map_for(apiary)
        self.assertEqual(bloom.yards(), apiary.yards())


if __name__ == "__main__":
    unittest.main()
