import unittest

from cellar.labels import looks_like_house_prefix, normalize_label


class NormalizeLabelTests(unittest.TestCase):
    def test_folds_accents_case_and_punctuation(self):
        self.assertEqual(normalize_label("  Ch\u00e2teau L\u00e9oville!  "), "leoville")

    def test_hyphens_become_word_breaks(self):
        self.assertEqual(normalize_label("Clos-du-Vent"), "clos du vent")

    def test_house_words_are_dropped(self):
        self.assertEqual(normalize_label("Domaine Ardenne"), "ardenne")

    def test_a_label_that_is_only_house_words_survives(self):
        self.assertEqual(normalize_label("Domaine"), "domaine")

    def test_prefix_probe(self):
        self.assertTrue(looks_like_house_prefix("Weingut"))
        self.assertFalse(looks_like_house_prefix("Ardenne"))


if __name__ == "__main__":
    unittest.main()
