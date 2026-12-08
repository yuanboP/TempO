import unittest

from assay import fixtures
from assay.lab import Lab
from assay.reporting import deposit_summary, method_table
from assay.preview import preview_channels, preview_cutoffs
from assay.screening import rescreen, screen_batch, screen_depth


class ScreeningTest(unittest.TestCase):
    def setUp(self):
        self.lab = Lab(fixtures.DEPOSITS)

    def test_screen_batch_flags(self):
        flagged = screen_batch(self.lab, fixtures.rotating_batch())
        self.assertTrue(flagged)
        self.assertTrue(all(item.startswith("B-1-") for item in flagged))

    def test_screen_depth(self):
        cutoff, tolerance = screen_depth(self.lab, "MRB", "FA", 90.0)
        self.assertGreater(cutoff, 0)
        self.assertGreater(tolerance, 0)

    def test_rescreen_uses_named_method(self):
        verdict = rescreen(self.lab, fixtures.plain_batch(), "pxrf")
        self.assertIn("xrf", verdict.detail)


class ReportingTest(unittest.TestCase):
    def setUp(self):
        self.lab = Lab(fixtures.DEPOSITS)

    def test_deposit_summary(self):
        lines = deposit_summary(self.lab, "CHB", ("fa", "icp"))
        self.assertEqual(len(lines), 2)
        self.assertIn("Coldharbour", lines[0])

    def test_method_table(self):
        table = method_table(self.lab, "TRN", ("FA", "pxrf"), (0.0, 30.0))
        self.assertEqual(sorted(table), ["fire_assay", "xrf"])
        self.assertEqual(len(table["xrf"]), 2)


class PreviewTest(unittest.TestCase):
    def test_preview_cutoffs(self):
        rows = preview_cutoffs(fixtures.MARROWBANK, "icp", (0.0, 90.0))
        self.assertEqual(len(rows), 2)

    def test_preview_channels(self):
        limits = preview_channels(fixtures.COLDHARBOUR, "fa", 55.0)
        self.assertEqual(sorted(limits), sorted(fixtures.COLDHARBOUR.channels))


if __name__ == "__main__":
    unittest.main()
