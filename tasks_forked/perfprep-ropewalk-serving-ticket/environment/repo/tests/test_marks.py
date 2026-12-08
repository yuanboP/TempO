import unittest

from ropewalk.builders import cable_laid, three_strand_hawser, yarn
from ropewalk.hemp import count_kind, count_yarns, run_of, yarn_run
from ropewalk.marks import Bundle, Yarn, is_yarn


class YarnTests(unittest.TestCase):
    def test_tally_matches_length_times_ply(self):
        y = yarn("a", 12.5, ply=3)
        self.assertEqual(run_of(y), 37.5)
        self.assertEqual(yarn_run(y), 37.5)

    def test_rejects_negative_fathoms(self):
        with self.assertRaises(ValueError):
            Yarn(mark="bad", fathoms=-1)

    def test_rejects_zero_ply(self):
        with self.assertRaises(ValueError):
            Yarn(mark="bad", fathoms=1, ply=0)

    def test_is_yarn(self):
        self.assertTrue(is_yarn(yarn("a", 1)))
        self.assertFalse(is_yarn(Bundle(mark="s", parts=(), kind="strand")))


class BundleTests(unittest.TestCase):
    def test_unknown_kind(self):
        with self.assertRaises(ValueError):
            Bundle(mark="x", parts=(), kind="coil")

    def test_hawser_run_is_sum_of_yarns(self):
        h = three_strand_hawser("H", fathoms=10, ply=2)
        # 3 strands * 3 yarns * 10 * 2
        self.assertEqual(yarn_run(h), 180.0)
        self.assertEqual(count_yarns(h), 9)
        self.assertEqual(count_kind(h, "strand"), 3)

    def test_cable_run_nests(self):
        c = cable_laid("C", fathoms=4, ply=1)
        self.assertEqual(yarn_run(c), 3 * 9 * 4)
        self.assertEqual(count_kind(c, "hawser"), 3)
        self.assertEqual(count_kind(c, "cable"), 1)
        self.assertEqual(count_yarns(c), 27)


if __name__ == "__main__":
    unittest.main()
