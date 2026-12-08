import unittest

from loomworks.analysis import is_balanced, treadle_wear, warp_floats, weft_floats
from loomworks.drafts import Draft, straight_twill


PLAIN = Draft("plain weave", 2, (0, 1, 0, 1), ((0,), (1,)), (0, 1))


class FloatTests(unittest.TestCase):
    def test_plain_weave_floats_are_one(self):
        self.assertEqual(warp_floats(PLAIN), [1, 1, 1, 1])
        self.assertEqual(weft_floats(PLAIN), [1, 1])

    def test_twill_floats_match_rise(self):
        draft = straight_twill(shafts=4, ends=8, picks=4, rise=2)
        self.assertEqual(set(warp_floats(draft)), {2})


class BalanceTests(unittest.TestCase):
    def test_plain_weave_balanced(self):
        self.assertTrue(is_balanced(PLAIN))

    def test_heavy_rise_unbalanced(self):
        draft = straight_twill(shafts=4, ends=8, picks=4, rise=3)
        self.assertFalse(is_balanced(draft))


class WearTests(unittest.TestCase):
    def test_each_treadle_used_once_per_repeat(self):
        draft = straight_twill(shafts=4, ends=8, picks=4)
        self.assertEqual(treadle_wear(draft), {0: 1, 1: 1, 2: 1, 3: 1})

    def test_plain_weave_wear(self):
        self.assertEqual(treadle_wear(PLAIN), {0: 1, 1: 1})


if __name__ == "__main__":
    unittest.main()
