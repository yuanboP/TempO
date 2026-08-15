"""Slug tests."""

import unittest

from inkwell import slugify


class SlugTest(unittest.TestCase):
    def test_lowercases_and_hyphenates(self):
        self.assertEqual(slugify("Tea Log 2024"), "tea-log-2024")

    def test_empty_title_falls_back(self):
        self.assertEqual(slugify("!!!"), "untitled")


if __name__ == "__main__":
    unittest.main()
