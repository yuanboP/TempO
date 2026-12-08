import unittest

from belfry.practice import free_in_ring, practice_slate, sally_board, weight_total
from belfry.sample import opened_tower


class PracticeTests(unittest.TestCase):
    def setUp(self):
        self.tower = opened_tower()

    def test_sally_board(self):
        board = sally_board(self.tower, "back")
        self.assertTrue(board)
        marks = [row[0] for row in board]
        self.assertIn("Wulstan", marks)
        self.assertEqual(marks[0], "Botolph")

    def test_weight_total(self):
        self.assertEqual(weight_total(self.tower, "front"), 4 + 5 + 5 + 6 + 7 + 8 + 9)

    def test_free_in_ring(self):
        free = set(free_in_ring(self.tower, "front"))
        self.assertIn("Gabriel", free)
        self.assertNotIn("Bede", free)
        self.assertNotIn("Aidan", free)

    def test_practice_slate_covers_every_card_row(self):
        slate = practice_slate(self.tower)
        self.assertEqual(len(slate), len(self.tower.card.all()))


if __name__ == "__main__":
    unittest.main()
