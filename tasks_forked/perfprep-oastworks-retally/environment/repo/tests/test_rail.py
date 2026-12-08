import unittest

from oastworks.poke import Poke
from oastworks.rail import find_poke, first_of_variety, poke_at


class RailTests(unittest.TestCase):
    def setUp(self):
        self.pokes = [
            Poke("Fuggle", 11.0, "east", 1),
            Poke("Goldings", 9.0, "east", 2),
            Poke("Fuggle", 8.0, "west", 3),
        ]

    def test_find_poke_hit(self):
        self.assertIs(find_poke(self.pokes, "east/002"), self.pokes[1])

    def test_find_poke_miss(self):
        self.assertIsNone(find_poke(self.pokes, "east/009"))

    def test_find_poke_first_match(self):
        extra = Poke("Cascade", 7.0, "east", 1)
        row = [self.pokes[0], extra]
        self.assertIs(find_poke(row, "east/001"), self.pokes[0])

    def test_poke_at(self):
        self.assertIs(poke_at(self.pokes, 2), self.pokes[2])
        self.assertIsNone(poke_at(self.pokes, 3))
        self.assertIsNone(poke_at(self.pokes, -1))

    def test_first_of_variety(self):
        self.assertIs(first_of_variety(self.pokes, "Fuggle"), self.pokes[0])
        self.assertIs(first_of_variety(self.pokes, "Goldings"), self.pokes[1])
        self.assertIsNone(first_of_variety(self.pokes, "Target"))
