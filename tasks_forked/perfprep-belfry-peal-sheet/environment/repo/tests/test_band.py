import unittest

from belfry.band import circle_pairs, cracked_list, mute_report, rope_order
from belfry.sample import opened_tower


class BandTests(unittest.TestCase):
    def setUp(self):
        self.tower = opened_tower()

    def test_mute_report(self):
        muted = set(mute_report(self.tower))
        self.assertEqual(muted, {"Bede", "Aidan", "Dunstan", "Botolph"})

    def test_cracked_list(self):
        self.assertEqual(set(cracked_list(self.tower)), {"Oswald", "Dunstan"})

    def test_rope_order_front(self):
        order = rope_order(self.tower, "front")
        self.assertEqual(len(order), 7)
        notes = [self.tower.card.bell(m).note for m in order]
        self.assertEqual(notes, sorted(notes))

    def test_circle_pairs_wraps(self):
        pairs = circle_pairs(self.tower, "front")
        self.assertEqual(len(pairs), 7)
        self.assertEqual(pairs[0][0], pairs[-1][1])


if __name__ == "__main__":
    unittest.main()
