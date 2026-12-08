import unittest

from kilnhouse import probe, report
from tests.support import drop_studio_folder, make_studio_folder


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.root = make_studio_folder()
        self.addCleanup(drop_studio_folder, self.root)

    def test_describe_glaze(self):
        self.assertEqual(
            report.describe_glaze(self.root, "ash-01"),
            "ash-01: cone 10, hold 20m, reduction",
        )

    def test_describe_ramp(self):
        self.assertEqual(
            report.describe_ramp(self.root, "shino-02"),
            "shino-02 ramps at 80 C/h",
        )

    def test_describe_unknown(self):
        self.assertEqual(report.describe_glaze(self.root, "zz"), "unknown glaze zz")

    def test_probe_scalars(self):
        self.assertEqual(probe.hold_minutes(self.root, "celadon-04"), 15)
        self.assertEqual(probe.peak_cone(self.root, "tenmoku-07"), 6)
        self.assertEqual(probe.atmosphere(self.root, "ash-01"), "reduction")
        self.assertIn("house-white", probe.known_codes(self.root))


if __name__ == "__main__":
    unittest.main()
