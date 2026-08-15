import unittest

from docsmith.slugs import slugify


class SlugifyTest(unittest.TestCase):
    def test_lowercases_and_hyphenates(self):
        self.assertEqual(slugify("Getting Started"), "getting-started")

    def test_strips_punctuation(self):
        self.assertEqual(slugify("What's new, in 2.0?"), "what-s-new-in-2-0")


if __name__ == "__main__":
    unittest.main()
