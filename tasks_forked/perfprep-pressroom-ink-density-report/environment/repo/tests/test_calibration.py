import unittest

from pressroom import calibration, presses, stock


class CurveTest(unittest.TestCase):
    def test_monotonic_endpoints(self):
        curve = calibration.compile_curve("kba-105", "gloss-90")
        self.assertEqual(curve.at(0.0), 0.0)
        self.assertLessEqual(curve.at(1.0), 1.0)

    def test_length(self):
        curve = calibration.compile_curve("heidel-xl", "board-250")
        self.assertEqual(len(curve.points), calibration.STEPS)

    def test_clamps(self):
        curve = calibration.compile_curve("roland-700", "matte-120")
        self.assertEqual(curve.at(-4.0), curve.at(0.0))
        self.assertEqual(curve.at(9.0), curve.at(1.0))

    def test_unknown_inputs(self):
        with self.assertRaises(presses.UnknownPress):
            calibration.compile_curve("nope", "gloss-90")
        with self.assertRaises(stock.UnknownStock):
            calibration.compile_curve("kba-105", "nope")


if __name__ == "__main__":
    unittest.main()
