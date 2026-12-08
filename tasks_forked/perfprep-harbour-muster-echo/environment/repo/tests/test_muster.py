import unittest

from lockbook.marks import stamp_pool
from lockbook.sample import day_log


class MusterTests(unittest.TestCase):
    def setUp(self):
        self.log = day_log()
        self.muster = self.log.muster("pool")

    def test_length_and_key(self):
        self.assertEqual(len(self.muster), len(self.log))
        self.assertEqual(self.muster.key(), "pool")

    def test_legend_is_stamped(self):
        legend = self.muster.legend()
        self.assertEqual(legend[0], stamp_pool("North Basin"))
        self.assertEqual(len(legend), 4)

    def test_stamp_at_uses_slots(self):
        self.assertEqual(self.muster.stamp_at(0), stamp_pool("North Basin"))
        self.assertEqual(self.muster.stamp_at(1), stamp_pool("North Basin"))
        self.assertEqual(self.muster.stamp_at(2), stamp_pool("East Cut"))

    def test_members_by_mark(self):
        mark = stamp_pool("north basin")
        members = self.muster.members(mark)
        self.assertEqual(len(members), 3)
        self.assertTrue(all(stamp_pool(p.pool) == mark for p in members))

    def test_members_unknown(self):
        self.assertEqual(self.muster.members("missing:00000000"), [])

    def test_total_draught_collapses_aliases(self):
        totals = self.muster.total("draught")
        north = stamp_pool("North Basin")
        self.assertEqual(totals[north], 2.4 + 1.8 + 0.9)

    def test_peak_wait_by_flag(self):
        flags = self.log.muster("flag")
        peaks = flags.peak("wait_min")
        self.assertEqual(peaks[stamp_pool("NL")], 18)
        self.assertEqual(peaks[stamp_pool("DE")], 30)

    def test_count(self):
        counts = self.muster.count()
        self.assertEqual(counts[stamp_pool("North Basin")], 3)
        self.assertEqual(counts[stamp_pool("East Cut")], 2)

    def test_unknown_field(self):
        with self.assertRaises(KeyError):
            self.muster.total("width")

    def test_unknown_muster_key(self):
        with self.assertRaises(AttributeError):
            self.log.muster("berth")


if __name__ == "__main__":
    unittest.main()
