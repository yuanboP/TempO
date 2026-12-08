import unittest

from dyeworks import trays


class TrayTests(unittest.TestCase):
    def test_capacity_floor(self):
        tray = trays.forge_tray(2)
        self.assertEqual(tray.capacity, trays.MIN_CAPACITY)
        self.assertEqual(len(tray.slots), trays.MIN_CAPACITY)

    def test_capacity_honours_span(self):
        tray = trays.forge_tray(500)
        self.assertEqual(tray.capacity, 500)

    def test_curve_is_stable(self):
        a = trays.forge_tray(8)
        b = trays.forge_tray(300)
        self.assertEqual(a.curve, b.curve)
        self.assertEqual(len(a.curve), trays.CURVE_POINTS)
        self.assertTrue(all(0.7 < p < 1.3 for p in a.curve))

    def test_clear(self):
        tray = trays.forge_tray(8)
        tray.slots[3] = 9.5
        tray.clear()
        self.assertEqual(set(tray.slots), {0.0})

    def test_borrow_hands_back_a_clean_tray(self):
        pool = trays.TrayPool()
        with pool.borrow(4) as tray:
            tray.slots[0] = 4.25
        self.assertEqual(pool.rack_size(), 1)
        with pool.borrow(4) as tray2:
            self.assertEqual(tray2.slots[0], 0.0)
        self.assertEqual(pool.rack_size(), 1)

    def test_rack_respects_limit(self):
        pool = trays.TrayPool(limit=2)
        held = [pool.take(4) for _ in range(5)]
        for tray in held:
            pool.give_back(tray)
        self.assertEqual(pool.rack_size(), 2)

    def test_take_skips_small_trays(self):
        pool = trays.TrayPool()
        pool.give_back(trays.forge_tray(64))
        tray = pool.take(900)
        self.assertGreaterEqual(tray.capacity, 900)
        self.assertEqual(pool.rack_size(), 1)


if __name__ == "__main__":
    unittest.main()
