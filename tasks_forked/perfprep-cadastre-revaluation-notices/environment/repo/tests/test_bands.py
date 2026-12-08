import unittest

from cadastre.bands import BandIndex
from cadastre.fixtures import sample_roll, sample_zones, sample_parcels


class BandIndexTests(unittest.TestCase):
    def test_index_covers_every_parcel(self):
        roll = sample_roll()
        index = roll.index()
        self.assertEqual(len(index), len(roll))
        self.assertEqual(index.pids, roll.pids())

    def test_codes_name_labels(self):
        index = BandIndex.build(sample_parcels(20), sample_zones())
        for pid, code in zip(index.pids, index.codes):
            self.assertEqual(index.label_of(pid), index.labels[code])

    def test_groups_partition_the_roll(self):
        index = sample_roll().index()
        members = [pid for group in index.groups().values() for pid in group]
        self.assertEqual(sorted(members), sorted(index.pids))

    def test_index_is_reused_across_calls(self):
        roll = sample_roll()
        self.assertIs(roll.index(), roll.index())


if __name__ == "__main__":
    unittest.main()
