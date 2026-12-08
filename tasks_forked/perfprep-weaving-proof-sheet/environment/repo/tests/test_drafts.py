import unittest

from loomworks.drafts import Draft, DraftError, check_draft, rosepath, straight_twill


class DraftShapeTests(unittest.TestCase):
    def test_straight_twill_shape(self):
        draft = straight_twill(shafts=4, ends=16, picks=8)
        self.assertEqual(draft.ends(), 16)
        self.assertEqual(draft.picks(), 8)
        self.assertEqual(draft.treadles(), 4)
        self.assertEqual(draft.threading[:5], (0, 1, 2, 3, 0))

    def test_rosepath_turns_back(self):
        draft = rosepath(shafts=4, repeats=2, picks=12)
        self.assertEqual(draft.threading[:6], (0, 1, 2, 3, 2, 1))

    def test_tieup_rise(self):
        draft = straight_twill(shafts=4, ends=8, picks=4, rise=3)
        self.assertEqual(draft.tieup[0], (0, 1, 2))


class DraftValidationTests(unittest.TestCase):
    def test_shaft_out_of_range(self):
        bad = Draft("bad", 4, (0, 9), ((0, 1),), (0,))
        with self.assertRaises(DraftError):
            check_draft(bad)

    def test_empty_treadling(self):
        bad = Draft("bad", 4, (0, 1), ((0, 1),), ())
        with self.assertRaises(DraftError):
            check_draft(bad)

    def test_treadle_out_of_range(self):
        bad = Draft("bad", 4, (0, 1), ((0, 1),), (3,))
        with self.assertRaises(DraftError):
            check_draft(bad)

    def test_good_draft_returned(self):
        good = Draft("good", 2, (0, 1), ((0,), (1,)), (0, 1))
        self.assertIs(check_draft(good), good)


if __name__ == "__main__":
    unittest.main()
