import unittest

from dyehouse.sorting import band_edges, label_band, relabel, sort_by_depth

from .helpers import lots


class EdgeTests(unittest.TestCase):

    def test_edges_span_the_range(self):
        edges = band_edges(10.0, 20.0, 5)
        self.assertEqual(len(edges), 6)
        self.assertAlmostEqual(edges[0], 10.0)
        self.assertAlmostEqual(edges[-1], 20.0)

    def test_label_band(self):
        edges = band_edges(0.0, 10.0, 2)
        self.assertEqual(label_band(1.0, edges), 0)
        self.assertEqual(label_band(6.0, edges), 1)
        self.assertEqual(label_band(99.0, edges), 1)


class DepthTests(unittest.TestCase):

    def test_empty(self):
        self.assertEqual(sort_by_depth([]), [])

    def test_every_reading_lands_once(self):
        readings = [("a", 1.0), ("b", 4.0), ("c", 9.0), ("d", 3.0)]
        bands = sort_by_depth(readings, count=3)
        flat = [lot_id for band in bands for lot_id in band]
        self.assertEqual(sorted(flat), ["a", "b", "c", "d"])
        self.assertEqual(len(bands), 3)


class RelabelTests(unittest.TestCase):

    def test_prefix(self):
        renamed = relabel(lots(3), "AW-")
        self.assertTrue(all(lot.lot_id.startswith("AW-") for lot in renamed))


if __name__ == "__main__":
    unittest.main()
