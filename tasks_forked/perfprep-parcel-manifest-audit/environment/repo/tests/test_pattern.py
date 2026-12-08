import unittest

from parcelyard.pattern import (
    PatternError,
    compile_pattern,
    match_address,
    normalize_address,
)


class NormalizeTest(unittest.TestCase):
    def test_folds_case_and_blank_segments(self):
        self.assertEqual(normalize_address(" na//us/alpha/ "), "NA/US/ALPHA")

    def test_idempotent(self):
        once = normalize_address("na/us/alpha")
        self.assertEqual(normalize_address(once), once)


class CompileTest(unittest.TestCase):
    def test_literal_only(self):
        m = compile_pattern("NA/US/ALPHA")
        self.assertEqual(m.match("NA/US/ALPHA"), {})
        self.assertIsNone(m.match("NA/US/BRAVO"))
        self.assertEqual(m.depth, 3)

    def test_named_capture(self):
        m = compile_pattern("NA/US/:state/:city")
        self.assertEqual(m.fields, ("state", "city"))
        self.assertEqual(m.match("NA/US/ALPHA/CHICAGO"), {"state": "ALPHA", "city": "CHICAGO"})
        self.assertIsNone(m.match("NA/US/ALPHA"))

    def test_numeric_capture(self):
        m = compile_pattern("NA/US/ALPHA/#lot")
        self.assertEqual(m.match("NA/US/ALPHA/00417"), {"lot": 417})
        self.assertIsNone(m.match("NA/US/ALPHA/WEST"))

    def test_tail(self):
        m = compile_pattern("NA/US/ALPHA/*")
        self.assertTrue(m.open_tail)
        self.assertEqual(m.match("NA/US/ALPHA/CHICAGO/EXPRESS"), {"tail": "CHICAGO/EXPRESS"})
        self.assertIsNone(m.match("NA/US/ALPHA"))

    def test_bad_specs(self):
        for spec in ("", "NA/*/US", "*", "NA/:1bad", "NA/:city/:city", "NA/us city"):
            with self.assertRaises(PatternError):
                compile_pattern(spec)

    def test_match_address_normalizes(self):
        self.assertEqual(match_address("NA/US/:state", "na/us/alpha"), {"state": "ALPHA"})
        self.assertIsNone(match_address("NA/US/:state", "na/ca/alpha"))


if __name__ == "__main__":
    unittest.main()
