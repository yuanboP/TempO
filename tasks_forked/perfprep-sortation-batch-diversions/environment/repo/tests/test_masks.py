import unittest

from sortation.masks import MaskError, compile_mask, mask_matches, most_specific


class CompileMaskTest(unittest.TestCase):
    def test_exact(self):
        m = compile_mask("NL/AMS/ZUID")
        self.assertTrue(m.test("NL/AMS/ZUID"))
        self.assertFalse(m.test("NL/AMS/NOORD"))
        self.assertFalse(m.test("NL/AMS/ZUID/EXTRA"))
        self.assertEqual(m.depth, 3)

    def test_single_wildcard(self):
        m = compile_mask("NL/AMS/*")
        self.assertTrue(m.test("NL/AMS/ZUID"))
        self.assertFalse(m.test("NL/AMS"))
        self.assertFalse(m.test("NL/AMS/ZUID/EXTRA"))

    def test_tail_wildcard(self):
        m = compile_mask("DE/**")
        self.assertTrue(m.test("DE/BER"))
        self.assertTrue(m.test("DE/BER/MITTE"))
        self.assertFalse(m.test("DE"))
        self.assertFalse(m.test("NL/AMS"))
        self.assertEqual(m.depth, -1)

    def test_bare_tail_wildcard(self):
        m = compile_mask("**")
        self.assertTrue(m.test("DE/BER"))
        self.assertTrue(m.test("X"))

    def test_alternation(self):
        m = compile_mask("FR/{LYS,CDG}")
        self.assertTrue(m.test("FR/LYS"))
        self.assertTrue(m.test("FR/CDG"))
        self.assertFalse(m.test("FR/ORY"))

    def test_non_string_destination(self):
        self.assertFalse(compile_mask("**").test(None))

    def test_bad_masks(self):
        for bad in ["", "NL//AMS", "NL/**/AMS", "NL/AM*S", "{}"]:
            with self.assertRaises(MaskError):
                compile_mask(bad)
        with self.assertRaises(MaskError):
            compile_mask(None)

    def test_mask_matches(self):
        self.assertTrue(mask_matches("NL/**", "NL/AMS/ZUID"))
        self.assertFalse(mask_matches("NL/**", "BE/BRU"))

    def test_most_specific(self):
        self.assertEqual(most_specific(["NL/**", "NL/AMS/*", "NL/AMS"]), "NL/AMS/*")
        self.assertIsNone(most_specific([]))


if __name__ == "__main__":
    unittest.main()
