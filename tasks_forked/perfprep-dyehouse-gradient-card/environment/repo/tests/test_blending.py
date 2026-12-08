import unittest

from dyehouse import journal
from dyehouse.blending import blend_lot, double_strike, preview_reading, restrike_lot
from dyehouse.recipes import from_card


class BlendingTest(unittest.TestCase):
    def setUp(self):
        journal.clear()

    def test_blend_lot_journals_one_line(self):
        reading = blend_lot(from_card("rust"), 2.0)
        self.assertEqual(len(journal.LOT_JOURNAL), 1)
        self.assertEqual(journal.LOT_JOURNAL[0]["reading"], reading)

    def test_preview_matches_a_lot_reading(self):
        recipe = from_card("plum")
        self.assertEqual(preview_reading(recipe, 1.5), blend_lot(recipe, 1.5))

    def test_preview_leaves_the_journal_alone(self):
        preview_reading(from_card("moss"), 1.0)
        self.assertEqual(journal.LOT_JOURNAL, [])

    def test_load_scales_the_reading(self):
        recipe = from_card("slate")
        one = preview_reading(recipe, 1.0)
        two = preview_reading(recipe, 2.0)
        for a, b in zip(one, two):
            self.assertAlmostEqual(a * 2.0, b)

    def test_double_strike_is_twice_a_single(self):
        recipe = from_card("rust")
        single = preview_reading(recipe, 1.0)
        doubled = double_strike(recipe, 1.0)
        for a, b in zip(single, doubled):
            self.assertAlmostEqual(a * 2.0, b)

    def test_restrike_gives_both_reads(self):
        first, second = restrike_lot(from_card("moss"), 1.0, 0.25)
        self.assertNotEqual(first, second)
        self.assertEqual(len(journal.LOT_JOURNAL), 2)
        self.assertEqual(len(journal.lots_for("moss")), 1)

    def test_a_reused_bath_reads_the_same_as_a_fresh_one(self):
        recipe = from_card("plum")
        fresh = preview_reading(recipe, 1.0)
        for _ in range(4):
            self.assertEqual(blend_lot(recipe, 1.0), fresh)


if __name__ == "__main__":
    unittest.main()
