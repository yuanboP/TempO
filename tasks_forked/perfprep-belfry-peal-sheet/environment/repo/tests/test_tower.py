import unittest

from belfry.sample import sample_parish
from belfry.tower import Tower
from belfry.types import Bell


class TowerTests(unittest.TestCase):
    def test_open_fills_card_from_register(self):
        tower = Tower(sample_parish())
        self.assertEqual(tower.card.all(), [])
        tower.open_for_practice()
        self.assertTrue(tower.opened)
        self.assertEqual(
            {b.mark for b in tower.card.all()},
            set(tower.parish.marks()),
        )

    def test_close_clears_card(self):
        tower = Tower(sample_parish()).open_for_practice()
        tower.close()
        self.assertFalse(tower.opened)
        self.assertEqual(tower.card.all(), [])

    def test_note_amendment_updates_open_card(self):
        tower = Tower(sample_parish()).open_for_practice()
        amended = Bell("Gabriel", "F#5", 4, "seized", False, "front", "right")
        tower.note_amendment(amended)
        self.assertEqual(tower.card.bell("Gabriel").clapper, "seized")
        self.assertEqual(tower.parish.fetch_bell("Gabriel").clapper, "seized")


if __name__ == "__main__":
    unittest.main()
