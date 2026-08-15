
import unittest

from docproc import parse
from docproc.outline import build
from docproc.report import count_of, deepest, headings_in, longest_text, words_in

LINES = [
    "# Title",
    "some words here",
    "## Section",
    "more words",
    "### Deep",
    "last",
]


class TestReport(unittest.TestCase):
    def setUp(self):
        self.tree = parse(LINES)

    def test_count_of(self):
        self.assertEqual(count_of(self.tree, "heading"), 3)
        self.assertEqual(count_of(self.tree, "text"), 3)

    def test_deepest(self):
        self.assertEqual(deepest(self.tree), 4)

    def test_words_in(self):
        self.assertEqual(words_in(self.tree), 9)

    def test_headings_in(self):
        self.assertEqual(headings_in(self.tree), ["Title", "Section", "Deep"])

    def test_longest_text(self):
        self.assertEqual(longest_text(self.tree), "some words here")


class TestOutline(unittest.TestCase):
    def test_build(self):
        out = build(parse(LINES))
        self.assertEqual(out["headings"], ["Title", "Section", "Deep"])
        self.assertEqual(out["census"]["heading"], 3)


if __name__ == "__main__":
    unittest.main()
