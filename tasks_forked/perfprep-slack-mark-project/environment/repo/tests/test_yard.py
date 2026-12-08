import unittest

from tidegate.paddles import Paddle, list_paddles
from tidegate.stock import east_spit, pocket_creek, west_marsh
from tidegate.yard import Yard
from tidegate.culverts import Culvert


class YardTests(unittest.TestCase):
    def test_west_marsh_lays_six_paddles(self):
        yard = west_marsh()
        self.assertEqual(yard.name, "west-marsh")
        self.assertEqual(len(list_paddles(yard)), 6)
        self.assertEqual([c.name for c in yard.culverts], [
            "north-barrel", "mid-barrel", "south-barrel",
        ])

    def test_paddle_keys_and_scribes_differ(self):
        yard = west_marsh()
        for paddle in list_paddles(yard):
            self.assertNotEqual(paddle.key, paddle.scribe)

    def test_rejects_empty_yard(self):
        with self.assertRaises(ValueError):
            Yard("empty", [])

    def test_rejects_duplicate_keys(self):
        c = Culvert("x", 1)
        with self.assertRaises(ValueError):
            Yard("dup", [
                Paddle("p0", "S00", c, 1),
                Paddle("p0", "S01", c, 1),
            ])

    def test_rejects_duplicate_scribes(self):
        c = Culvert("x", 1)
        with self.assertRaises(ValueError):
            Yard("dup", [
                Paddle("p0", "S00", c, 1),
                Paddle("p1", "S00", c, 1),
            ])

    def test_paddles_property_matches_walk(self):
        yard = east_spit()
        self.assertEqual(yard.paddles, list_paddles(yard))

    def test_pocket_creek_is_a_single_paddle(self):
        yard = pocket_creek()
        self.assertEqual(len(list_paddles(yard)), 1)
        self.assertEqual(list_paddles(yard)[0].key, "k0")


if __name__ == "__main__":
    unittest.main()
