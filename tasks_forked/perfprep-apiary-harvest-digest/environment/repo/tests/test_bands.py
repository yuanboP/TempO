import unittest

from apiary.bands import band_index, band_of, group_ids_by_band
from apiary.survey import ForageSurvey

from . import fixtures


class BandTest(unittest.TestCase):
    def setUp(self):
        self.survey = ForageSurvey()
        self.hives = fixtures.roster()

    def test_index_covers_roster(self):
        index = band_index(self.survey, self.hives)
        self.assertEqual(sorted(index), sorted(h.hive_id for h in self.hives))

    def test_band_of_matches_index(self):
        index = band_index(self.survey, self.hives)
        for h in self.hives:
            self.assertEqual(band_of(self.survey, h), index[h.hive_id])

    def test_grouping_partitions_the_roster(self):
        grouped = group_ids_by_band(band_index(self.survey, self.hives))
        flat = sorted(i for ids in grouped.values() for i in ids)
        self.assertEqual(flat, sorted(h.hive_id for h in self.hives))

    def test_empty_roster(self):
        self.assertEqual(band_index(self.survey, []), {})


if __name__ == "__main__":
    unittest.main()
