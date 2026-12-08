import unittest

from ropewalk.errors import UnknownMark
from ropewalk.lookup import spindle_named

from tests.fixtures import sample_plan


class TestLookup(unittest.TestCase):
    def test_spindle_named_finds_each_mark(self):
        plan = sample_plan()
        self.assertEqual(spindle_named(plan, "H-1").strand.heart, True)
        self.assertEqual(spindle_named(plan, "V-9").strand.key, "serving")
        self.assertEqual(spindle_named(plan, "S-4").hook, "closed")

    def test_spindle_named_unknown(self):
        plan = sample_plan()
        with self.assertRaises(UnknownMark) as ctx:
            spindle_named(plan, "Q-0")
        self.assertEqual(ctx.exception.mark, "Q-0")


if __name__ == "__main__":
    unittest.main()
