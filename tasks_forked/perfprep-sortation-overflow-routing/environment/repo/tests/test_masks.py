import unittest

from sortation.masks import MaskError, compile_mask, matches, validate_pattern


class MaskTest(unittest.TestCase):
    def test_literal(self):
        self.assertTrue(matches("NW/12/BULK", "NW/12/BULK"))
        self.assertFalse(matches("NW/12/BULK", "NW/13/BULK"))

    def test_digit_token(self):
        self.assertTrue(matches("NW/##/BULK", "NW/07/BULK"))
        self.assertFalse(matches("NW/##/BULK", "NW/7/BULK"))

    def test_star_stays_in_segment(self):
        self.assertTrue(matches("NE/##/*", "NE/40/ANYTHING"))
        self.assertFalse(matches("NE/##/*", "NE/40/DEEP/ER"))

    def test_double_star_crosses_segments(self):
        self.assertTrue(matches("EX/**", "EX/40/DEEP/ER"))
        self.assertTrue(matches("**", "WHATEVER/1"))

    def test_alternation(self):
        mask = compile_mask("SW/##/{BULK|TRAY}")
        self.assertTrue(mask.test("SW/09/TRAY"))
        self.assertTrue(mask.test("SW/09/BULK"))
        self.assertFalse(mask.test("SW/09/SACK"))
        self.assertEqual(len(mask.alternatives), 2)

    def test_bad_patterns(self):
        for bad in ["", "NW/{BULK", "NW/}", "NW/{}", "NW/{A||B}"]:
            with self.assertRaises(MaskError):
                validate_pattern(bad)


if __name__ == "__main__":
    unittest.main()
