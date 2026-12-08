import unittest

from lockbook.marks import bin_passages, echo_passages, stamp_pool
from lockbook.sample import day_log


class StampTests(unittest.TestCase):
    def test_folds_case_and_spacing(self):
        self.assertEqual(stamp_pool("North Basin"), stamp_pool(" north basin "))
        self.assertEqual(stamp_pool("EAST CUT"), stamp_pool("east cut"))
        self.assertEqual(stamp_pool("south   reach"), stamp_pool("South Reach"))

    def test_distinct_pools_differ(self):
        self.assertNotEqual(stamp_pool("North Basin"), stamp_pool("East Cut"))

    def test_rejects_non_string(self):
        with self.assertRaises(TypeError):
            stamp_pool(3)


class BinTests(unittest.TestCase):
    def test_first_seen_legend(self):
        slots, legend = bin_passages(
            ["North Basin", "East Cut", " north basin ", "EAST CUT", "Weir Arm"]
        )
        self.assertEqual(len(legend), 3)
        self.assertEqual(slots, [0, 1, 0, 1, 2])
        self.assertEqual(legend[0], stamp_pool("North Basin"))
        self.assertEqual(legend[1], stamp_pool("East Cut"))

    def test_empty(self):
        slots, legend = bin_passages([])
        self.assertEqual(slots, [])
        self.assertEqual(legend, [])


class EchoRawTests(unittest.TestCase):
    def test_total_aligned_with_passages(self):
        log = day_log()
        echoed = echo_passages(log.passages(), "pool", "draught", "total")
        self.assertEqual(len(echoed), len(log))
        north = stamp_pool("North Basin")
        from lockbook.marks import bin_passages

        names = [p.pool for p in log.passages()]
        slots, legend = bin_passages(names)
        slot = legend.index(north)
        expected = sum(p.draught for p, s in zip(log.passages(), slots) if s == slot)
        for p, value, s in zip(log.passages(), echoed, slots):
            if s == slot:
                self.assertAlmostEqual(value, expected)

    def test_peak(self):
        log = day_log()
        echoed = echo_passages(log.passages(), "flag", "wait_min", "peak")
        nl = [p.wait_min for p in log.passages() if p.flag == "NL"]
        self.assertIn(max(nl), echoed)

    def test_unknown_field(self):
        with self.assertRaises(KeyError):
            echo_passages(day_log().passages(), "pool", "nope", "total")

    def test_unknown_op(self):
        with self.assertRaises(ValueError):
            echo_passages(day_log().passages(), "pool", "draught", "median")

    def test_empty(self):
        self.assertEqual(echo_passages([], "pool", "draught", "total"), [])
        with self.assertRaises(ValueError):
            echo_passages([], "pool", "draught", "nope")


if __name__ == "__main__":
    unittest.main()
