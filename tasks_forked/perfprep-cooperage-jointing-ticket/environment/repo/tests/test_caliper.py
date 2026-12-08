import unittest

from rivenloft.caliper import caliper_stave
from rivenloft.catalog import stave


class CaliperTests(unittest.TestCase):
    def test_plain_bilge(self):
        board = stave("a", bilge=10, croze=0, shave=0, grain=())
        self.assertEqual(caliper_stave(board), 10)

    def test_croze_both_ends(self):
        board = stave("b", bilge=10, croze=3, shave=0, grain=())
        self.assertEqual(caliper_stave(board), 16)

    def test_shave_and_grain(self):
        board = stave("c", bilge=8, croze=2, shave=1, grain=(0, 1))
        self.assertEqual(caliper_stave(board), 12)


if __name__ == "__main__":
    unittest.main()
