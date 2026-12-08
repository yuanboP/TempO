import unittest

from vaultgrid import patterns


class CompileTests(unittest.TestCase):
    def test_literal_pattern(self):
        matcher = patterns.compile_matcher("ZEA-2014-KE-0031")
        self.assertTrue(matcher.matches("ZEA-2014-KE-0031"))
        self.assertFalse(matcher.matches("ZEA-2014-KE-0032"))

    def test_single_segment_wildcard(self):
        matcher = patterns.compile_matcher("ZEA-*-KE-0031")
        self.assertTrue(matcher.matches("ZEA-1999-KE-0031"))
        self.assertFalse(matcher.matches("ZEA-1999-PE-0031"))
        self.assertFalse(matcher.matches("ZEA-19-99-KE-0031"))

    def test_rest_wildcard(self):
        matcher = patterns.compile_matcher("HOR-**")
        self.assertTrue(matcher.matches("HOR-2013-MX-0007"))
        self.assertTrue(matcher.matches("HOR-2013"))
        self.assertFalse(matcher.matches("HOR"))

    def test_rest_must_be_last(self):
        with self.assertRaises(patterns.PatternError):
            patterns.compile_matcher("HOR-**-KE")

    def test_empty_segment_rejected(self):
        with self.assertRaises(patterns.PatternError):
            patterns.compile_matcher("HOR--KE")

    def test_blank_pattern_rejected(self):
        with self.assertRaises(patterns.PatternError):
            patterns.compile_matcher("   ")

    def test_specificity_orders_literals_above_wildcards(self):
        broad = patterns.compile_matcher("AVE-*-*-**")
        narrow = patterns.compile_matcher("AVE-2014-KE-**")
        self.assertGreater(narrow.specificity, broad.specificity)

    def test_describe(self):
        described = patterns.describe("ZEA-*-KE-**")
        self.assertEqual(described["kinds"], ["literal", "any", "literal", "rest"])

    def test_non_string_accession(self):
        matcher = patterns.compile_matcher("HOR-**")
        self.assertFalse(matcher.matches(None))


if __name__ == "__main__":
    unittest.main()
