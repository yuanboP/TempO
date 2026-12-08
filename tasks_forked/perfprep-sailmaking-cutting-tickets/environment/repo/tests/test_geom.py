import math
import unittest

from clewloft.cloth import Cloth
from clewloft.geom import (
    LUFF_CAMBER,
    camber_arc,
    measure_panel,
    round_half_up,
    triangle_area,
)
from clewloft.panel import Panel


class RoundTests(unittest.TestCase):
    def test_half_up(self):
        self.assertEqual(round_half_up(1.4), 1)
        self.assertEqual(round_half_up(1.5), 2)
        self.assertEqual(round_half_up(2.0), 2)


class AreaTests(unittest.TestCase):
    def test_345(self):
        self.assertAlmostEqual(triangle_area(3, 4, 5), 6.0)

    def test_degenerate(self):
        self.assertEqual(triangle_area(1, 2, 3), 0.0)


class CamberTests(unittest.TestCase):
    def test_arc_exceeds_chord(self):
        chord = 4000
        arc = camber_arc(chord, LUFF_CAMBER)
        self.assertGreater(arc, chord)
        self.assertLess(arc, chord * 1.05)

    def test_zero_camber_is_chord(self):
        self.assertEqual(camber_arc(1000, 0), 1000.0)


class MeasureTests(unittest.TestCase):
    def setUp(self):
        self.cloth = Cloth(id="c", width_mm=900, grams_per_m2=200)

    def test_free_edges_take_tabling(self):
        panel = Panel("p", 3000, 3100, 1800)
        free = measure_panel(panel, self.cloth, seam_mm=12, tabling_mm=40)
        joined = measure_panel(
            Panel("p", 3000, 3100, 1800, joins=frozenset({"foot"})),
            self.cloth,
            seam_mm=12,
            tabling_mm=40,
        )
        self.assertGreater(free.foot_mm, joined.foot_mm)

    def test_weight_tracks_area(self):
        panel = Panel("p", 4000, 4200, 2000)
        m = measure_panel(panel, self.cloth, 10, 20)
        expected = round_half_up(m.area_mm2 / 1_000_000.0 * 200)
        self.assertEqual(m.weight_g, expected)

    def test_broads_follow_cloth_width(self):
        panel = Panel("p", 2000, 2000, 2000)
        narrow = Cloth(id="n", width_mm=500, grams_per_m2=200)
        wide = Cloth(id="w", width_mm=2500, grams_per_m2=200)
        self.assertGreater(
            measure_panel(panel, narrow, 10, 20).run_mm,
            measure_panel(panel, wide, 10, 20).run_mm,
        )


if __name__ == "__main__":
    unittest.main()
