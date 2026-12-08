import unittest

from assaykit import calibration


class BuildCalibrationTests(unittest.TestCase):
    def test_curve_has_expected_length(self):
        curve = calibration.build_calibration("serum-basic")
        self.assertEqual(len(curve.curve), calibration.CURVE_POINTS)

    def test_curve_is_sorted_by_signal(self):
        curve = calibration.build_calibration("urine-basic")
        signals = [point[0] for point in curve.curve]
        self.assertEqual(signals, sorted(signals))

    def test_unknown_profile_is_rejected(self):
        with self.assertRaises(calibration.CalibrationError):
            calibration.build_calibration("plasma-imaginary")

    def test_repeated_builds_agree(self):
        first = calibration.build_calibration("serum-wide")
        second = calibration.build_calibration("serum-wide")
        self.assertEqual(first, second)


class ConcentrationTests(unittest.TestCase):
    def setUp(self):
        self.curve = calibration.build_calibration("serum-basic")

    def test_below_curve_clamps_low(self):
        self.assertEqual(self.curve.concentration(-5.0), self.curve.curve[0][1])

    def test_above_curve_clamps_high(self):
        self.assertEqual(self.curve.concentration(1e6), self.curve.curve[-1][1])

    def test_interpolates_between_points(self):
        s0, c0 = self.curve.curve[10]
        s1, c1 = self.curve.curve[11]
        middle = self.curve.concentration((s0 + s1) / 2.0)
        self.assertGreater(middle, c0)
        self.assertLess(middle, c1)

    def test_monotone_across_curve(self):
        previous = -1.0
        for signal, _ in self.curve.curve:
            value = self.curve.concentration(signal)
            self.assertGreaterEqual(value, previous)
            previous = value


if __name__ == "__main__":
    unittest.main()
