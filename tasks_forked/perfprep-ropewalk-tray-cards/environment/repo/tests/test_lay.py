import unittest

from ropewalk.lay import check_heart, start_lay

from tests.fixtures import sample_plan


class TestLay(unittest.TestCase):
    def test_start_lay_follows_assignment_order(self):
        plan = sample_plan()
        lay = start_lay(plan, {"S-3": 12.0, "H-1": 8.5, "V-9": 3.0})
        self.assertEqual(lay.keys(), ("shroud", "heart-yarn", "serving"))
        self.assertEqual(len(lay), 3)
        self.assertAlmostEqual(lay.laid[1].tension, 8.5)

    def test_start_lay_unknown_mark_is_keyerror(self):
        plan = sample_plan()
        with self.assertRaises(KeyError):
            start_lay(plan, {"NOPE": 1.0})

    def test_check_heart(self):
        plan = sample_plan()
        self.assertTrue(check_heart(plan, "H-1"))
        self.assertTrue(check_heart(plan, "H-1b"))
        self.assertFalse(check_heart(plan, "S-3"))
        self.assertFalse(check_heart(plan, "V-9"))


if __name__ == "__main__":
    unittest.main()
