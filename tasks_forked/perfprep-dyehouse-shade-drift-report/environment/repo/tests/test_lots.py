import unittest

from dyehouse import blending, lots, recipes, vats


def card(code, seed):
    grams = [((seed * (i + 2)) % 9) * 0.75 for i in range(len(recipes.CHANNELS))]
    return recipes.Recipe(code, grams)


def sample_lot(n=5):
    return lots.build_lot("L-1", [card("C%02d" % i, i + 1) for i in range(n)], 1.0, 24)


class LotTests(unittest.TestCase):
    def test_run_lot_matches_single_samples(self):
        lot = sample_lot()
        got = lots.run_lot(lot)
        for r in lot.recipes:
            self.assertAlmostEqual(
                got[r.code], round(blending.sample_shade(r, lot.capacity), 6), places=9
            )

    def test_lot_span_brackets_readings(self):
        lot = sample_lot()
        low, high = lots.lot_span(lot)
        for shade in lots.run_lot(lot).values():
            self.assertLessEqual(low, shade + 1e-9)
            self.assertGreaterEqual(high, shade - 1e-9)

    def test_pool_returns_vats(self):
        pool = vats.VatPool()
        with pool.borrow(8) as vat:
            self.assertEqual(vat.capacity, 8)
        self.assertEqual(pool.idle_count(), 1)
        with pool.borrow(8):
            self.assertEqual(pool.idle_count(), 0)


if __name__ == "__main__":
    unittest.main()
