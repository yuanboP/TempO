"""Behaviour of account naming helpers."""

import unittest

from ledgerkit.chart import is_valid, parent, root


class ChartTest(unittest.TestCase):
    def test_root(self):
        self.assertEqual(root("assets:cash:till"), "assets")
        self.assertEqual(root("equity"), "equity")

    def test_parent(self):
        self.assertEqual(parent("assets:cash:till"), "assets:cash")
        self.assertIsNone(parent("assets"))

    def test_is_valid(self):
        self.assertTrue(is_valid("assets:cash"))
        self.assertFalse(is_valid(""))
        self.assertFalse(is_valid("assets::cash"))
        self.assertFalse(is_valid("assets: cash"))


if __name__ == "__main__":
    unittest.main()
