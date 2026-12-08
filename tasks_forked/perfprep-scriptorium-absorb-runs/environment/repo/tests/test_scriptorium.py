
import unittest

from scriptorium import Font, UnknownGlyph
from scriptorium.font import cast_font
from scriptorium.paging import glyph_count, set_pages
from scriptorium.proof import cast, coded, missing

RUNS = [["a", "b", "a"], ["b", "c"], ["d"]]


class TestFont(unittest.TestCase):
    def test_absorb_assigns_once(self):
        font = Font().absorb(["a", "b", "a"])
        self.assertEqual(len(font), 2)
        self.assertEqual(font.code("a"), 0)

    def test_absorb_is_incremental(self):
        font = Font().absorb(["a"]).absorb(["a", "b"])
        self.assertEqual(font.glyphs, ["a", "b"])

    def test_unknown(self):
        with self.assertRaises(UnknownGlyph):
            Font().code("z")

    def test_cast_font(self):
        self.assertEqual(cast_font(RUNS).glyphs, ["a", "b", "c", "d"])


class TestPaging(unittest.TestCase):
    def test_set_pages(self):
        font, pages = set_pages(RUNS)
        self.assertEqual(pages[0], [0, 1, 0])
        self.assertEqual(pages[1], [1, 2])
        self.assertEqual(len(font), 4)

    def test_glyph_count(self):
        self.assertEqual(glyph_count(RUNS), 4)


class TestProof(unittest.TestCase):
    def test_cast(self):
        self.assertEqual(cast(RUNS).name, "proof")
        self.assertEqual(len(cast(RUNS)), 4)

    def test_coded(self):
        self.assertEqual(coded(cast(RUNS), ["c", "a"]), [2, 0])

    def test_missing(self):
        self.assertEqual(missing(Font().absorb(["a"]), ["a", "b", "b"]), ["b"])


if __name__ == "__main__":
    unittest.main()
