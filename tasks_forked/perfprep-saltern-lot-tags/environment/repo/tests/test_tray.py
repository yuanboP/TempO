import unittest

from saltern.brine import classify, tray_factor
from saltern.gauge import Gauge, default_gauge
from saltern.tray import Tray, draw_tray, lay_cells
from saltern.types import Rake


class TestGauge(unittest.TestCase):
    def test_rejects_empty_grid(self):
        with self.assertRaises(ValueError):
            Gauge(rows=0, cols=4, bay=1.0, fall=0.2, lip=0.1, camber=0.01)

    def test_rejects_nonpositive_bay(self):
        with self.assertRaises(ValueError):
            Gauge(rows=2, cols=2, bay=0.0, fall=0.2, lip=0.1, camber=0.01)

    def test_default_is_usable(self):
        g = default_gauge()
        self.assertGreater(g.rows * g.cols, 1)


class TestLayCells(unittest.TestCase):
    def test_grid_shape_matches_gauge(self):
        g = Gauge(rows=3, cols=5, bay=1.0, fall=0.3, lip=0.1, camber=0.02)
        cells = lay_cells(g)
        self.assertEqual(len(cells), 3)
        self.assertTrue(all(len(row) == 5 for row in cells))

    def test_lip_rises_along_fall(self):
        g = Gauge(rows=4, cols=2, bay=1.0, fall=0.6, lip=0.1, camber=0.0)
        cells = lay_cells(g)
        lips = [row[0]["lip"] for row in cells]
        self.assertEqual(lips, sorted(lips))
        self.assertGreater(lips[-1], lips[0])

    def test_factor_is_mean_lip(self):
        g = Gauge(rows=2, cols=2, bay=1.0, fall=0.4, lip=0.2, camber=0.0)
        cells = lay_cells(g)
        lips = [c["lip"] for row in cells for c in row]
        self.assertAlmostEqual(tray_factor(cells), sum(lips) / len(lips))


class TestTrayProtocol(unittest.TestCase):
    def setUp(self):
        self.gauge = Gauge(rows=3, cols=3, bay=1.1, fall=0.3, lip=0.12, camber=0.01)
        self.tray = draw_tray(self.gauge)

    def test_draw_returns_tray_with_cells(self):
        self.assertIsInstance(self.tray, Tray)
        self.assertEqual(len(self.tray.cells), 3)
        self.assertIsNone(self.tray.reading())

    def test_grade_after_receive(self):
        self.tray.receive(14.0)
        self.tray.settle(8.0)
        grade = self.tray.grade("first")
        expected = classify(14.0, 8.0, "first", tray_factor(self.tray.cells))
        self.assertEqual(grade, expected)
        self.assertEqual(self.tray.reading(), expected)

    def test_scrape_clears_residue(self):
        self.tray.receive(20.0)
        self.tray.settle(10.0)
        self.tray.grade("middle")
        dirty = self.tray.reading()
        self.tray.scrape()
        self.tray.receive(10.0)
        self.tray.settle(4.0)
        self.tray.grade("last")
        clean = classify(10.0, 4.0, "last", tray_factor(self.tray.cells))
        self.assertEqual(self.tray.reading(), clean)
        self.assertNotEqual(self.tray.reading(), dirty)

    def test_residue_changes_grade(self):
        self.tray.receive(12.0)
        self.tray.settle(4.0)
        self.tray.grade("middle")
        once = self.tray.reading()
        self.tray.receive(12.0)
        self.tray.settle(4.0)
        self.tray.grade("middle")
        twice = self.tray.reading()
        self.assertNotEqual(once, twice)

    def test_stamp_needs_grade(self):
        rake = Rake("A1", "halite", 3.2, 15.0, 5.0, "middle")
        with self.assertRaises(RuntimeError):
            self.tray.stamp("PECK", rake)

    def test_stamp_copies_rake_fields(self):
        rake = Rake("A1", "halite", 3.2, 15.0, 5.0, "middle")
        self.tray.receive(rake.baume)
        self.tray.settle(rake.hours)
        self.tray.grade(rake.cut)
        tag = self.tray.stamp("PECK", rake)
        self.assertEqual(tag.mark, "A1")
        self.assertEqual(tag.variety, "halite")
        self.assertEqual(tag.stone_weight, 3.2)
        self.assertEqual(tag.brand, "PECK")
        self.assertEqual(tag.grade, self.tray.reading())

    def test_serial_stable_for_same_gauge(self):
        other = draw_tray(self.gauge)
        self.assertEqual(self.tray.serial, other.serial)


if __name__ == "__main__":
    unittest.main()
