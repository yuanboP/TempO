import unittest

from apiary.bloom import bloom_map_for
from apiary.rotation import best_yard, plan_rotations
from apiary.sample import build_sample_apiary


class RotationTest(unittest.TestCase):
    def test_best_yard_is_the_richest_one(self):
        apiary = build_sample_apiary()
        bloom = bloom_map_for(apiary)
        target = best_yard(bloom, apiary.yards())
        totals = {yard: bloom.season_total(yard) for yard in apiary.yards()}
        self.assertEqual(totals[target], max(totals.values()))

    def test_no_hive_is_asked_to_stay_put(self):
        apiary = build_sample_apiary()
        for move in plan_rotations(apiary):
            self.assertNotEqual(move.from_yard, move.to_yard)

    def test_hives_already_in_the_best_yard_are_left_alone(self):
        apiary = build_sample_apiary()
        bloom = bloom_map_for(apiary)
        target = best_yard(bloom, apiary.yards())
        moved = {move.hive_id for move in plan_rotations(apiary)}
        for hive in apiary.hives_in(target):
            self.assertNotIn(hive.hive_id, moved)


if __name__ == "__main__":
    unittest.main()
