import unittest

from loomworks import Reed
from loomworks.analysis import float_lengths, selvedge_takeup, balance, sett_hint
from tests.sample import twill


class AnalysisTest(unittest.TestCase):
    def test_float_lengths(self):
        self.assertEqual(float_lengths(twill()), (1, 2, 2, 2, 1, 2, 2, 2))

    def test_selvedge_takeup(self):
        self.assertEqual(selvedge_takeup(twill()), (0, 8))

    def test_balance(self):
        self.assertEqual(balance(twill()), (0.5, 0.5, 0.5, 0.5))

    def test_sett_hint(self):
        self.assertEqual(sett_hint(twill(), Reed(4, 2)), 1.0)


if __name__ == "__main__":
    unittest.main()
