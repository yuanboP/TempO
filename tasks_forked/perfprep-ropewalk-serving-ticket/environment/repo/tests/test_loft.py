import unittest

from ropewalk.builders import cable_laid, three_strand_hawser, yarn
from ropewalk.hemp import yarn_run
from ropewalk.lay import Lay
from ropewalk.loft import cut_list, fits_reel, quote_hemp, reel_plan, walk_passes


class LayBooksTests(unittest.TestCase):
    def test_totals_match_tree(self):
        root = three_strand_hawser("H", fathoms=8, ply=1)
        lay = Lay(root, walk_id="W1")
        self.assertEqual(lay.yarn_run(), yarn_run(root))
        self.assertEqual(lay.run, lay.yarn_run())
        self.assertEqual(lay.yarn_count, 9)
        self.assertEqual(lay.strand_count, 3)
        self.assertEqual(lay.label(), "W1:H")

    def test_plain_label(self):
        lay = Lay(yarn("solo", 3))
        self.assertEqual(lay.label(), "solo")


class LoftTests(unittest.TestCase):
    def setUp(self):
        self.lay = Lay(three_strand_hawser("H", fathoms=10, ply=1), walk_id="A")

    def test_fits_reel(self):
        self.assertTrue(fits_reel(self.lay, 90))
        self.assertTrue(fits_reel(self.lay, 90.0))
        self.assertFalse(fits_reel(self.lay, 89))

    def test_fits_reel_rejects_negative(self):
        with self.assertRaises(ValueError):
            fits_reel(self.lay, -1)

    def test_quote_hemp(self):
        self.assertEqual(quote_hemp(self.lay, 2), 180.0)

    def test_walk_passes_ceil(self):
        # run is 90
        self.assertEqual(walk_passes(self.lay, 90), 1)
        self.assertEqual(walk_passes(self.lay, 50), 2)
        self.assertEqual(walk_passes(self.lay, 30), 3)

    def test_walk_passes_rejects_non_positive(self):
        with self.assertRaises(ValueError):
            walk_passes(self.lay, 0)

    def test_cut_list(self):
        issued = cut_list(self.lay, waste_rate=0.1)
        self.assertEqual(issued["booked"], 90.0)
        self.assertAlmostEqual(issued["issued"], 99.0)
        self.assertEqual(issued["yarns"], 9)
        self.assertEqual(issued["mark"], "A:H")

    def test_reel_plan_splits(self):
        a = Lay(yarn("a", 40))
        b = Lay(yarn("b", 40))
        c = Lay(yarn("c", 30))
        plan = reel_plan([a, b, c], reel_fathoms=70)
        self.assertEqual(len(plan), 2)
        self.assertEqual([lay.root.mark for lay in plan[0]], ["a"])
        self.assertEqual([lay.root.mark for lay in plan[1]], ["b", "c"])

    def test_cable_on_the_books(self):
        lay = Lay(cable_laid("Cab", fathoms=2, ply=2), walk_id="N")
        self.assertEqual(lay.yarn_run(), 3 * 9 * 2 * 2)
        self.assertTrue(fits_reel(lay, lay.yarn_run()))
        self.assertFalse(fits_reel(lay, lay.yarn_run() - 1))


if __name__ == "__main__":
    unittest.main()
