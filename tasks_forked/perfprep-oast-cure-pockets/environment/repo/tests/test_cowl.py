import unittest

from oasting.cowl import opposite, settle_facing


class CowlTests(unittest.TestCase):
    def test_opposite(self):
        self.assertEqual(opposite("windward"), "lee")
        self.assertEqual(opposite("north"), "south")

    def test_unknown_facing(self):
        with self.assertRaises(ValueError):
            opposite("up")

    def test_settle_facing(self):
        self.assertEqual(settle_facing("west"), "lee")
        self.assertEqual(settle_facing("east"), "windward")
        self.assertEqual(settle_facing("north"), "south")


if __name__ == "__main__":
    unittest.main()
