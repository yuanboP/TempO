import unittest

from sortline import rules
from tests.fixtures import CHAIN


class TestRules(unittest.TestCase):
    def test_normalise_strips_separators(self):
        self.assertEqual(rules.normalise_tag("n-w 04"), "NW04")

    def test_longest_prefix_wins(self):
        self.assertTrue(rules.evaluate_chute("NW 04", CHAIN).startswith("NWEST-"))
        self.assertTrue(rules.evaluate_chute("SE12", CHAIN).startswith("SEAST-"))

    def test_fallback(self):
        self.assertEqual(rules.evaluate_chute("ZZ9", CHAIN), "MANUAL")
        self.assertEqual(rules.evaluate_chute("   ", CHAIN), "MANUAL")

    def test_band_is_stable(self):
        self.assertEqual(
            rules.evaluate_chute("N-11", CHAIN), rules.evaluate_chute("n 11", CHAIN)
        )


if __name__ == "__main__":
    unittest.main()
