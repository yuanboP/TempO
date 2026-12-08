import unittest

from lockbook.marks import stamp_pool
from lockbook.reports import (
    cargo_by_pool,
    draught_by_pool,
    occupancy,
    peak_draught_members,
    wait_by_flag,
)
from lockbook.sample import day_log


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.log = day_log()

    def test_draught_by_pool(self):
        table = draught_by_pool(self.log)
        self.assertEqual(table[stamp_pool("East Cut")], 3.1 + 2.0)

    def test_wait_by_flag(self):
        table = wait_by_flag(self.log)
        self.assertEqual(table[stamp_pool("BE")], 20)

    def test_cargo_by_pool(self):
        table = cargo_by_pool(self.log)
        self.assertAlmostEqual(table[stamp_pool("South Reach")], 95.5 + 15.0)

    def test_occupancy(self):
        table = occupancy(self.log, "flag")
        self.assertEqual(table[stamp_pool("NL")], 3)

    def test_peak_members(self):
        mark = stamp_pool("North Basin")
        members = peak_draught_members(self.log, mark)
        self.assertEqual([p.vessel for p in members], ["Hera"])


if __name__ == "__main__":
    unittest.main()
