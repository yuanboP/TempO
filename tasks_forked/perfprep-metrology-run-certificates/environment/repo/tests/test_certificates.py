import unittest

from caliper import certificates


class CertificateTest(unittest.TestCase):
    def test_passing_reading(self):
        cert = certificates.certify_reading("MX-14", {"channel": "torque", "value": 12.60})
        self.assertEqual(cert["model"], "MX-14")
        self.assertEqual(cert["revision"], 4)
        self.assertEqual(cert["unit"], "Nm")
        self.assertAlmostEqual(cert["deviation"], 0.12)
        self.assertEqual(cert["verdict"], "pass")

    def test_failing_reading(self):
        cert = certificates.certify_reading("MX-14", {"channel": "runout", "value": 4.90})
        self.assertEqual(cert["verdict"], "fail")
        self.assertAlmostEqual(cert["deviation"], 1.85)

    def test_unspecified_channel(self):
        cert = certificates.certify_reading("MX-14", {"channel": "humidity", "value": 41.0})
        self.assertEqual(cert["verdict"], "unspecified")
        self.assertIsNone(cert["deviation"])
        self.assertIsNone(cert["unit"])
        self.assertEqual(cert["channel"], "humidity")


if __name__ == "__main__":
    unittest.main()
