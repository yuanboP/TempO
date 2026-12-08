import unittest

from pressroom import build_plate_set, press, stock


class PlateSetTest(unittest.TestCase):
    def setUp(self):
        self.plates = build_plate_set(press("roland-704"), stock("gloss-90"))

    def test_units_follow_the_press(self):
        self.assertEqual(self.plates.units, ("K", "C", "M", "Y"))

    def test_every_unit_has_a_limit_and_a_curve(self):
        for unit in self.plates.units:
            self.assertIn(unit, self.plates.coverage_limit)
            self.assertEqual(len(self.plates.gain_curve[unit]), 11)
            self.assertTrue(0.0 < self.plates.coverage_limit[unit] <= 1.0)

    def test_gain_never_reduces_density(self):
        for unit in self.plates.units:
            for raw in (0.0, 0.25, 0.5, 0.75, 1.0):
                self.assertGreaterEqual(self.plates.apply_gain(unit, raw), raw)

    def test_gain_is_capped_at_solid(self):
        for unit in self.plates.units:
            self.assertLessEqual(self.plates.apply_gain(unit, 1.0), 1.0)

    def test_describe(self):
        self.assertTrue(self.plates.describe().startswith("roland-704/gloss-90"))


if __name__ == "__main__":
    unittest.main()
