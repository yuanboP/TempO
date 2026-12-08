import unittest

from sortline import routing
from tests.fixtures import CHAIN, TAGS, wave


class TestRouting(unittest.TestCase):
    def test_chute_of_matches_grouping(self):
        parcels = wave(24)
        grouping = routing.build_grouping(parcels, CHAIN)
        for offset, parcel in enumerate(parcels):
            self.assertEqual(
                grouping.chute_at(grouping.codes[offset]),
                routing.chute_of(parcel, CHAIN),
            )

    def test_uniques_in_first_seen_order(self):
        grouping = routing.build_grouping(wave(24), CHAIN)
        self.assertEqual(grouping.uniques, TAGS)
        self.assertEqual(grouping.ngroups, len(TAGS))

    def test_offsets_cover_every_parcel(self):
        grouping = routing.build_grouping(wave(24), CHAIN)
        flat = sorted(o for group in grouping.offsets().values() for o in group)
        self.assertEqual(flat, list(range(24)))

    def test_empty_wave(self):
        grouping = routing.build_grouping([], CHAIN)
        self.assertEqual(len(grouping), 0)
        self.assertEqual(grouping.chute_labels(), [])


if __name__ == "__main__":
    unittest.main()
