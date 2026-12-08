import unittest

from cadastre import audit, export, rollup
from cadastre.fixtures import sample_roll


class ReportTests(unittest.TestCase):
    def test_counts_sum_to_roll_size(self):
        roll = sample_roll()
        self.assertEqual(sum(rollup.band_counts(roll).values()), len(roll))

    def test_totals_sum_to_assessed_values(self):
        roll = sample_roll()
        expected = sum(parcel.assessed_value for parcel in roll.parcels)
        self.assertEqual(sum(rollup.band_totals(roll).values()), expected)

    def test_largest_band_is_a_real_band(self):
        roll = sample_roll()
        self.assertIn(rollup.largest_band(roll), roll.index().labels)

    def test_csv_has_a_line_per_parcel(self):
        roll = sample_roll()
        lines = export.to_csv(roll).splitlines()
        self.assertEqual(lines[0], export.HEADER)
        self.assertEqual(len(lines), len(roll) + 1)

    def test_thin_bands_are_small(self):
        roll = sample_roll()
        counts = rollup.band_counts(roll)
        for label in audit.thin_bands(roll, minimum=4):
            self.assertLess(counts[label], 4)

    def test_band_spread(self):
        roll = sample_roll()
        self.assertEqual(audit.band_spread(roll), len(set(roll.index().labels)))

    def test_check_amendments(self):
        roll = sample_roll()
        proposed = roll.parcels[:3]
        result = audit.check_amendments(roll, proposed)
        self.assertEqual(sorted(result), sorted(p.pid for p in proposed))


if __name__ == "__main__":
    unittest.main()
