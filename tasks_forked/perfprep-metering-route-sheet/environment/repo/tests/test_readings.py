import unittest

from tapline import loopback, readings


class ReadingsTest(unittest.TestCase):
    def setUp(self):
        self.values = loopback.synthetic_values()
        self.link = loopback.loopback_link(self.values, silent={"M-0003"})

    def test_snapshot_reports_answers(self):
        taken = readings.snapshot(self.link, ["M-0001", "M-0002"])
        self.assertEqual(taken, {"M-0001": self.values["M-0001"],
                                 "M-0002": self.values["M-0002"]})

    def test_silent_meter_absent(self):
        taken = readings.snapshot(self.link, ["M-0001", "M-0003"])
        self.assertNotIn("M-0003", taken)

    def test_empty_snapshot(self):
        self.assertEqual(readings.snapshot(self.link, []), {})

    def test_value_for(self):
        self.assertEqual(readings.value_for(self.link, "M-0002"),
                         self.values["M-0002"])
        self.assertIsNone(readings.value_for(self.link, "M-0003"))

    def test_spread(self):
        self.assertIsNone(readings.spread({}))
        self.assertEqual(readings.spread({"a": 4, "b": 9}), 5)


if __name__ == "__main__":
    unittest.main()
