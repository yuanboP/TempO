import unittest

from sortline import reports
from tests.fixtures import consignment


class TestReports(unittest.TestCase):
    def setUp(self):
        self.con = consignment(48)

    def test_counts_sum_to_wave(self):
        self.assertEqual(sum(reports.count_by_chute(self.con).values()), 48)

    def test_weights_sum_to_wave(self):
        total = sum(p.weight_g for p in self.con.parcels)
        self.assertEqual(sum(reports.weight_by_chute(self.con).values()), total)

    def test_oversize_ids_are_oversize(self):
        expected = {p.parcel_id for p in self.con.parcels if p.oversize}
        seen = {pid for ids in reports.oversize_by_chute(self.con).values() for pid in ids}
        self.assertEqual(seen, expected)

    def test_tags_by_chute_partitions_tags(self):
        tags = sorted(t for group in reports.tags_by_chute(self.con).values() for t in group)
        self.assertEqual(tags, sorted(self.con.grouping.uniques))

    def test_busiest_chute_is_a_real_chute(self):
        self.assertIn(reports.busiest_chute(self.con), reports.count_by_chute(self.con))


if __name__ == "__main__":
    unittest.main()
