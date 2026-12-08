import unittest

from loomworks import drafts, library


class BuildTest(unittest.TestCase):
    def test_shape(self):
        draft = library.twill_2_2(ends=12, picks=8)
        self.assertEqual(draft.ends, 12)
        self.assertEqual(draft.picks, 8)
        self.assertEqual(draft.shafts, 4)
        self.assertEqual(draft.treadles, 4)

    def test_lifted(self):
        draft = library.twill_2_2(ends=8, picks=4)
        self.assertEqual(draft.lifted(0), frozenset({0, 1}))
        self.assertEqual(draft.lifted(3), frozenset({3, 0}))

    def test_signature_follows_structure(self):
        one = library.twill_2_2(ends=8, picks=4)
        two = library.twill_2_2(ends=8, picks=4)
        other = library.plain_weave(ends=8, picks=4)
        self.assertEqual(one.signature(), two.signature())
        self.assertNotEqual(one.signature(), other.signature())

    def test_empty_warp_rejected(self):
        with self.assertRaises(drafts.DraftError):
            drafts.build("bare", [], [[0]], [0])

    def test_missing_treadle_rejected(self):
        with self.assertRaises(drafts.DraftError):
            drafts.build("bad", [0, 1], [[0]], [0, 1])

    def test_tieup_beyond_shafts_rejected(self):
        with self.assertRaises(drafts.DraftError):
            drafts.build("bad", [0, 1], [[0, 5]], [0])


class ParseTest(unittest.TestCase):
    def test_roundtrip(self):
        text = """
        0 1 2 3
        --
        0 1
        1 2
        2 3
        3 0
        --
        0 1 2 3
        """
        draft = drafts.parse("hand written", text)
        self.assertEqual(draft.threading, (0, 1, 2, 3))
        self.assertEqual(draft.treadling, (0, 1, 2, 3))
        self.assertEqual(draft.tieup[0], frozenset({0, 1}))

    def test_block_count_checked(self):
        with self.assertRaises(drafts.DraftError):
            drafts.parse("short", "0 1 -- 0 1")


if __name__ == "__main__":
    unittest.main()
