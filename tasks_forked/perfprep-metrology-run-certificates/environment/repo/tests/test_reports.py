import unittest

from caliper import reports

READINGS = [
    {"channel": "torque", "value": 12.58},
    {"channel": "torque", "value": 12.38},
    {"channel": "preload", "value": 905.0},
    {"channel": "humidity", "value": 41.0},
]


class ReportTest(unittest.TestCase):
    def test_drift_report(self):
        report = reports.drift_report("MX-14", READINGS)
        self.assertEqual(sorted(report), ["preload", "torque"])
        self.assertEqual(report["torque"]["count"], 2)
        self.assertAlmostEqual(report["torque"]["worst"], 0.1)
        self.assertAlmostEqual(report["torque"]["mean"], 0.0)
        self.assertAlmostEqual(report["preload"]["worst"], 25.0)

    def test_unknown_channels_are_ignored(self):
        self.assertNotIn("humidity", reports.drift_report("MX-14", READINGS))

    def test_coverage(self):
        self.assertEqual(
            reports.coverage("MX-14", READINGS),
            ["backlash", "flatness", "runout"],
        )


if __name__ == "__main__":
    unittest.main()
