import unittest

from patchbay.report import describe_jack, inventory
from tests.fixtures import studio_rack


class ReportTest(unittest.TestCase):
    def test_describe_jack(self):
        line = describe_jack(studio_rack(), "vcf cutoff")
        self.assertEqual(line, "VCF Cutoff: slot 1, filter, cv in")

    def test_describe_missing(self):
        self.assertIn("no such jack", describe_jack(studio_rack(), "tape in"))

    def test_inventory(self):
        counts = inventory(studio_rack())
        self.assertEqual(len(counts["outs"]), 6)
        self.assertEqual(len(counts["ins"]), 6)
        self.assertIn("main l", counts["audio"])


if __name__ == "__main__":
    unittest.main()
