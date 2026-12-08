import unittest

from ropewalk.table import LaySpec, LayTable


class LaySpecTests(unittest.TestCase):
    def test_normalizes(self):
        s = LaySpec(" Hemp ", "200", "800", "35", "3", "18", " Tallow ")
        self.assertEqual(s.fiber, "hemp")
        self.assertEqual(s.tex_lo, 200)
        self.assertEqual(s.tex_hi, 800)
        self.assertEqual(s.twists_per_m, 35.0)
        self.assertEqual(s.wax, "tallow")

    def test_rejects_inverted_window(self):
        with self.assertRaises(ValueError):
            LaySpec("hemp", 800, 200, 35.0, 3, 18.0, "tallow")

    def test_rejects_single_strand(self):
        with self.assertRaises(ValueError):
            LaySpec("hemp", 200, 800, 35.0, 1, 18.0, "tallow")


class LayTableTests(unittest.TestCase):
    def test_rejects_empty(self):
        with self.assertRaises(ValueError):
            LayTable([])

    def test_rejects_overlap_on_same_fiber(self):
        rows = [
            LaySpec("hemp", 200, 800, 35.0, 3, 18.0, "tallow"),
            LaySpec("hemp", 800, 2000, 22.0, 3, 28.0, "tallow"),
        ]
        with self.assertRaises(ValueError):
            LayTable(rows)

    def test_allows_same_window_on_different_fibers(self):
        table = LayTable(
            [
                LaySpec("hemp", 200, 800, 35.0, 3, 18.0, "tallow"),
                LaySpec("sisal", 200, 800, 32.0, 3, 19.0, "dry"),
            ]
        )
        self.assertEqual(len(table._specs), 2)

    def test_adjacent_windows_are_fine(self):
        table = LayTable(
            [
                LaySpec("hemp", 200, 800, 35.0, 3, 18.0, "tallow"),
                LaySpec("hemp", 801, 2000, 22.0, 3, 28.0, "tallow"),
            ]
        )
        self.assertEqual(len(table._specs), 2)


if __name__ == "__main__":
    unittest.main()
