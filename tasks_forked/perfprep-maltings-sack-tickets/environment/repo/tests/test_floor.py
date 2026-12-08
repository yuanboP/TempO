import unittest

from maltings import board
from maltings.floor import alley_cards, rake_passes

from tests.common import sample_book


class FloorTests(unittest.TestCase):
    def setUp(self):
        board.reset()

    def test_alley_cards(self):
        book = sample_book(variety="optic", moisture=12.2)
        cards = alley_cards(["L1", "L2", "L3"], book)
        self.assertEqual(len(cards), 3)
        self.assertEqual(cards[2]["alley"], "L3")
        self.assertEqual(cards[0]["variety"], "optic")
        self.assertEqual(cards[1]["moisture"], 12.2)
        self.assertEqual(cards[0]["slate_hand"], cards[2]["slate_hand"])

    def test_rake_passes(self):
        rows = rake_passes([1, 2, 3, 4], sample_book(protein=11.0))
        self.assertEqual([r["pass"] for r in rows], [1, 2, 3, 4])
        self.assertEqual(rows[0]["protein"], 11.0)
        hands = {r["slate_hand"] for r in rows}
        self.assertEqual(len(hands), 1)

    def test_empty_floor(self):
        self.assertEqual(alley_cards([], sample_book()), [])
        self.assertEqual(rake_passes([], sample_book()), [])


if __name__ == "__main__":
    unittest.main()
