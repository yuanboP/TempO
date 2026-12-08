import unittest

from dyehouse.calibration import report, white_point


class CalibrationTests(unittest.TestCase):

    def test_white_point_y_is_one_hundred(self):
        self.assertAlmostEqual(white_point("D65")[1], 100.0, places=6)

    def test_report_covers_every_name(self):
        names = ["D65", "A"]
        found = report(names)
        self.assertEqual(sorted(found), sorted(names))


if __name__ == "__main__":
    unittest.main()
