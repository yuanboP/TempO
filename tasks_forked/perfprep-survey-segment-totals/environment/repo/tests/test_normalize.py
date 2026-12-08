import unittest

from tallyroom import normalize


class CanonicalizeTest(unittest.TestCase):
    def test_case_and_padding_collapse(self):
        self.assertEqual(normalize.canonicalize("  YES  "), "yes")
        self.assertEqual(normalize.canonicalize("Yes."), "yes")

    def test_fillers_drop(self):
        self.assertEqual(normalize.canonicalize("I think yes"), "yes")
        self.assertEqual(normalize.canonicalize("yes, probably"), "yes")

    def test_contractions_expand(self):
        self.assertEqual(normalize.canonicalize("I don't know"), "i do not know")

    def test_spellings_fold(self):
        self.assertEqual(normalize.canonicalize("Favourite colour"), "favorite color")

    def test_blank(self):
        self.assertEqual(normalize.canonicalize("   "), "(blank)")


if __name__ == "__main__":
    unittest.main()
