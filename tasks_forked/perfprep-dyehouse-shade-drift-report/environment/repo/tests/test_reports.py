import unittest

from dyehouse import inspection, lots, recipes, reports


def card(code, seed):
    grams = [((seed * (i + 5)) % 13) * 0.4 for i in range(len(recipes.CHANNELS))]
    return recipes.Recipe(code, grams)


def sample_lot(n=6):
    return lots.build_lot("L-9", [card("D%02d" % i, i + 2) for i in range(n)], 2.0, 32)


class ReportTests(unittest.TestCase):
    def test_strength_table_keeps_card_order(self):
        lot = sample_lot()
        rows = reports.strength_table(lot)
        self.assertEqual([r[0] for r in rows], [r.code for r in lot.recipes])

    def test_strength_table_agrees_with_bench(self):
        lot = sample_lot()
        for code, shade in reports.strength_table(lot):
            recipe = [r for r in lot.recipes if r.code == code][0]
            self.assertAlmostEqual(
                shade, inspection.spot_check(recipe, lot.capacity), places=9
            )

    def test_channel_load_reports_dominant(self):
        lot = sample_lot()
        for code, channel, _shade in reports.channel_load(lot):
            recipe = [r for r in lot.recipes if r.code == code][0]
            self.assertEqual(channel, recipe.dominant())

    def test_heaviest_is_sorted(self):
        lot = sample_lot()
        table = dict(reports.strength_table(lot))
        top = reports.heaviest(lot, 3)
        rest = [c for c in table if c not in top]
        for code in top:
            for other in rest:
                self.assertGreaterEqual(table[code], table[other])


if __name__ == "__main__":
    unittest.main()
