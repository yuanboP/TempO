import unittest

from shedmill.draft import parse_draft
from shedmill.errors import DraftError
from shedmill.recipes import BROKEN_TWILL, HERRINGBONE, TABBY


class ParseDraftTests(unittest.TestCase):
    def test_tabby_repeat_expansion(self):
        draft = parse_draft(TABBY)
        self.assertEqual(draft.title, "tabby")
        self.assertEqual(draft.shafts, 2)
        self.assertEqual(draft.threading, [1, 2, 1, 2, 1, 2, 1, 2])
        self.assertEqual(draft.treadling, [1, 2, 1, 2, 1, 2, 1, 2])
        self.assertEqual(draft.ends, 8)
        self.assertEqual(draft.repeat, 8)
        self.assertEqual(draft.warp_colors, ["cream", "navy"] * 4)

    def test_herringbone_point_threading(self):
        draft = parse_draft(HERRINGBONE)
        self.assertEqual(draft.threading, [1, 2, 3, 4, 4, 3, 2, 1])
        self.assertEqual(draft.tieup[1], frozenset({1, 2}))
        self.assertEqual(draft.lifted_shafts(0), frozenset({1, 2}))
        self.assertEqual(draft.lifted_shafts(4), frozenset({3, 4}))

    def test_default_warp_is_natural(self):
        src = """
        SHAFTS 2
        THREADING 1 2
        TIEUP 1:1 2:2
        TREADLING 1 2
        """
        draft = parse_draft(src)
        self.assertEqual(draft.warp_colors, ["natural", "natural"])
        self.assertEqual(draft.title, "untitled")

    def test_nested_repeat_groups(self):
        src = """
        SHAFTS 4
        THREADING 2(2(1 2))
        TIEUP 1:1 2:2 3:3 4:4
        TREADLING 1
        WARP 2(2(cream tan))
        """
        draft = parse_draft(src)
        self.assertEqual(draft.threading, [1, 2, 1, 2, 1, 2, 1, 2])
        self.assertEqual(draft.warp_colors, ["cream", "tan"] * 4)

    def test_comments_and_blank_lines(self):
        src = """
        # office copy
        TITLE comments

        SHAFTS 2
        THREADING 1 2
        TIEUP 1:1 2:2
        TREADLING 1 2
        """
        draft = parse_draft(src)
        self.assertEqual(draft.title, "comments")

    def test_missing_header(self):
        with self.assertRaises(DraftError):
            parse_draft("SHAFTS 2\nTHREADING 1 2\nTREADLING 1")

    def test_shaft_out_of_range(self):
        src = """
        SHAFTS 2
        THREADING 1 3
        TIEUP 1:1 2:2
        TREADLING 1 2
        """
        with self.assertRaises(DraftError):
            parse_draft(src)

    def test_untied_treadle(self):
        src = """
        SHAFTS 2
        THREADING 1 2
        TIEUP 1:1
        TREADLING 1 2
        """
        with self.assertRaises(DraftError):
            parse_draft(src)

    def test_unbalanced_parens(self):
        src = """
        SHAFTS 2
        THREADING 2(1 2
        TIEUP 1:1 2:2
        TREADLING 1 2
        """
        with self.assertRaises(DraftError):
            parse_draft(src)

    def test_warp_length_mismatch(self):
        src = """
        SHAFTS 2
        THREADING 1 2 1 2
        TIEUP 1:1 2:2
        TREADLING 1 2
        WARP cream
        """
        with self.assertRaises(DraftError):
            parse_draft(src)

    def test_ends_mismatch(self):
        src = """
        ENDS 3
        SHAFTS 2
        THREADING 1 2
        TIEUP 1:1 2:2
        TREADLING 1 2
        """
        with self.assertRaises(DraftError):
            parse_draft(src)

    def test_duplicate_header(self):
        src = """
        SHAFTS 2
        SHAFTS 2
        THREADING 1 2
        TIEUP 1:1 2:2
        TREADLING 1 2
        """
        with self.assertRaises(DraftError):
            parse_draft(src)

    def test_broken_twill_stock(self):
        draft = parse_draft(BROKEN_TWILL)
        self.assertEqual(draft.ends, 8)
        self.assertEqual(draft.repeat, 8)
        self.assertEqual(draft.warp_colors, ["gold"] * 8)


if __name__ == "__main__":
    unittest.main()
