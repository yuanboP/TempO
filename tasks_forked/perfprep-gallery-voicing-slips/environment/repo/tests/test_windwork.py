import unittest

from organloft.bellows import reservoir_weight, rise_inches
from organloft.catalog import chapel_loft
from organloft.shutters import shade_angle
from organloft.slips import headed_load, slip_title
from organloft.speech import load_for
from organloft.tremulant import beat_rate, depth_mm
from organloft.wind import toe_pressure, toe_ratio


class WindworkTests(unittest.TestCase):
    def test_bellows_track_loft_load(self):
        loft = chapel_loft()
        load = load_for(loft)
        self.assertGreater(rise_inches(loft), 3.5)
        self.assertAlmostEqual(reservoir_weight(loft), 40.0 + 1.8 * load)

    def test_tremulant_tracks_loft_load(self):
        loft = chapel_loft()
        load = load_for(loft)
        self.assertEqual(beat_rate(loft), max(4.0, 8.0 - 0.01 * load))
        self.assertAlmostEqual(depth_mm(loft), 2.0 + 0.05 * load)

    def test_shutters_clamp(self):
        loft = chapel_loft()
        angle = shade_angle(loft)
        self.assertGreater(angle, 12.0)
        self.assertLessEqual(angle, 85.0)

    def test_toe_tables(self):
        self.assertEqual(toe_pressure("chapel/great"), 80)
        self.assertEqual(toe_pressure("unknown"), 75)
        self.assertAlmostEqual(toe_ratio("unknown"), 1.0)

    def test_slip_title_and_headed_load(self):
        loft = chapel_loft()
        self.assertEqual(slip_title(loft), "loft chapel")
        title, load = headed_load(loft)
        self.assertEqual(title, "loft chapel")
        self.assertAlmostEqual(load, load_for(loft))
