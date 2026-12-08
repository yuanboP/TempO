import unittest

from warpline.draft import broken_diamond, plain_twill
from warpline.motif import Band, Pick, Repeat
from warpline.validate import DraftError, check_fits, preflight


class ValidateTest(unittest.TestCase):
    def test_preflight_passes(self):
        self.assertTrue(preflight(plain_twill()))
        self.assertTrue(preflight(broken_diamond()))

    def test_too_wide(self):
        draft = plain_twill()
        draft.loom_width = 10
        with self.assertRaises(DraftError):
            check_fits(draft)

    def test_bad_shaft(self):
        from warpline.draft import Draft

        draft = Draft("bad", Band("c", [Pick("x", 2, (99,))]), 100)
        with self.assertRaises(DraftError):
            preflight(draft)

    def test_bad_repeat(self):
        from warpline.draft import Draft

        draft = Draft("bad", Repeat("r", 0, Pick("x", 2, (1,))), 100)
        with self.assertRaises(DraftError):
            preflight(draft)


if __name__ == "__main__":
    unittest.main()
