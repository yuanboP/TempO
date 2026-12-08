import unittest

from haulage import selectors


class NormalizeTest(unittest.TestCase):
    def test_case_and_space(self):
        self.assertEqual(selectors.normalize_point(" us-ca "), "US-CA")

    def test_underscore_becomes_dash(self):
        self.assertEqual(selectors.normalize_point("us_ca"), "US-CA")

    def test_lane(self):
        self.assertEqual(selectors.normalize_lane("us-ca", "mx-nl"), "US-CA>MX-NL")


class CompileTest(unittest.TestCase):
    def test_literal(self):
        probe = selectors.compile_selector("US-CA>US-NY")
        self.assertTrue(probe.test("US-CA>US-NY"))
        self.assertFalse(probe.test("US-CA>US-NV"))

    def test_trailing_star(self):
        probe = selectors.compile_selector("US-CA>US-*")
        self.assertTrue(probe.test("US-CA>US-NY"))
        self.assertTrue(probe.test("US-CA>US"))
        self.assertFalse(probe.test("US-CA>CA-BC"))

    def test_single_token(self):
        probe = selectors.compile_selector("NAM-?>NAM-?")
        self.assertTrue(probe.test("US-CA>CA-ON"))
        self.assertFalse(probe.test("GB-LND>CA-ON"))

    def test_catch_all(self):
        probe = selectors.compile_selector("*>*")
        self.assertTrue(probe.test("ZZ-AAA>ZZ-BBB"))

    def test_missing_separator(self):
        with self.assertRaises(ValueError):
            selectors.compile_selector("US-CA")

    def test_specificity_prefers_literals(self):
        literal = selectors.compile_selector("US-CA>US-NY")
        loose = selectors.compile_selector("*>*")
        self.assertGreater(literal.specificity, loose.specificity)

    def test_helper(self):
        self.assertTrue(selectors.selector_matches("US-*>CA-*", "us-wa", "ca-bc"))
        self.assertFalse(selectors.selector_matches("US-*>CA-*", "us-wa", "mx-nl"))


if __name__ == "__main__":
    unittest.main()
