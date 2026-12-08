import unittest

from moorage.reporting import berth_line, service_roll, wall_table
from moorage.tides import berths_open_to, depths_at, first_tide_admitting

from fixtures import sample_quay


class TideTests(unittest.TestCase):
    def test_depths_rise_with_the_tide(self):
        quay = sample_quay()
        self.assertEqual(depths_at(quay, 2.0)["A01"], 12.0)

    def test_open_berths_grow_with_the_tide(self):
        quay = sample_quay()
        low = berths_open_to(quay, 0.0, 12.0)
        high = berths_open_to(quay, 3.0, 12.0)
        self.assertTrue(set(low) < set(high))

    def test_first_admitting_height(self):
        quay = sample_quay()
        self.assertEqual(first_tide_admitting(quay, "a-03", 10.0, [0, 1, 2, 3]), 2)
        self.assertIsNone(first_tide_admitting(quay, "a-03", 40.0, [0, 1]))


class ReportingTests(unittest.TestCase):
    def test_wall_table_follows_wall_order(self):
        rows = wall_table(sample_quay())
        self.assertEqual([r[0] for r in rows], ["A01", "A02", "A03", "B01", "B02"])

    def test_service_roll_groups_codes(self):
        roll = service_roll(sample_quay())
        self.assertEqual(roll["shorepower"], ("A01", "A02"))
        self.assertEqual(roll["crane"], ("A02",))

    def test_berth_line_is_padded(self):
        self.assertIn("A-01", berth_line(sample_quay(), "a01"))


if __name__ == "__main__":
    unittest.main()
