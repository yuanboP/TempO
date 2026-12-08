import unittest

from caliper import verification

READINGS = [
    {"channel": "torque", "value": 12.60},
    {"channel": "runout", "value": 4.90},
    {"channel": "flatness", "value": 0.88},
    {"channel": "humidity", "value": 41.0},
]


class VerificationTest(unittest.TestCase):
    def test_verdicts_follow_reading_order(self):
        self.assertEqual(
            verification.verify_run("MX-14", READINGS),
            ["pass", "fail", "pass", "unspecified"],
        )

    def test_failing_channels(self):
        self.assertEqual(verification.failing_channels("MX-14", READINGS), ["runout"])

    def test_empty_run(self):
        self.assertEqual(verification.verify_run("MX-14", []), [])


if __name__ == "__main__":
    unittest.main()
