import unittest

from assaylab.codes import canonical_code, spelled_like


class CanonicalCodeTests(unittest.TestCase):
    def test_punctuation_and_case_are_folded(self):
        self.assertEqual(canonical_code("au"), "AU")
        self.assertEqual(canonical_code("Cu-ppm"), "CU")

    def test_unit_suffix_is_dropped(self):
        self.assertEqual(canonical_code("Fe_ppm"), "FE")
        self.assertEqual(canonical_code("S_pct"), "S")

    def test_bare_unit_is_left_alone(self):
        self.assertEqual(canonical_code("ppm"), "PPM")

    def test_synonyms(self):
        self.assertEqual(canonical_code("copper"), "CU")
        self.assertEqual(canonical_code("Sulphur"), "S")
        self.assertTrue(spelled_like("gold", "Au_gpt"))


if __name__ == "__main__":
    unittest.main()
