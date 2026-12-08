import unittest

from dyeworks import blending, calibrate, trays
from dyeworks.orders import build_order

ROWS = [
    ("L-1", "madder", 12.0, 1),
    ("L-2", "woad", 8.5, 7),
    ("L-3", "weld", 20.0, 13),
    ("L-4", "logwood", 4.25, 29),
]


def sample_order():
    return build_order("ORD-1", "Thackeray Mills", ROWS)


class BlendingTests(unittest.TestCase):
    def test_water_ladder(self):
        self.assertEqual(len(blending.WATER_STEPS), 12)
        self.assertEqual(blending.WATER_STEPS[0], 0.05)
        self.assertEqual(blending.WATER_STEPS[-1], 0.6)

    def test_blend_lot_falls_with_water(self):
        lot = sample_order().lots[0]
        wet = blending.blend_lot(lot, 0.6)
        dry = blending.blend_lot(lot, 0.05)
        self.assertLess(wet, dry)

    def test_blend_lot_matches_ramp(self):
        lot = sample_order().lots[2]
        tray = trays.forge_tray(4)
        expected = blending.ramp_density(tray, lot, (0.25,))[0]
        self.assertEqual(blending.blend_lot(lot, 0.25), expected)

    def test_settle_run_rows(self):
        rows = blending.settle_run(sample_order())
        self.assertEqual([lot_id for lot_id, _ in rows], ["L-1", "L-2", "L-3", "L-4"])
        self.assertTrue(all(value > 0 for _, value in rows))

    def test_settle_run_is_repeatable(self):
        order = sample_order()
        self.assertEqual(blending.settle_run(order), blending.settle_run(order))

    def test_rebalance_picks_a_ladder_step(self):
        picks = blending.rebalance(sample_order(), 3.0)
        self.assertEqual(len(picks), 4)
        for lot_id, water, value in picks:
            self.assertIn(water, blending.WATER_STEPS)
            self.assertGreater(value, 0.0)

    def test_spread_is_non_negative(self):
        self.assertGreaterEqual(blending.spread_of(sample_order()), 0.0)

    def test_spread_of_empty_order(self):
        empty = build_order("ORD-0", "nobody", [])
        self.assertEqual(blending.spread_of(empty), 0.0)

    def test_ramp_writes_into_the_tray(self):
        lot = sample_order().lots[1]
        tray = trays.forge_tray(12)
        steps = blending.ramp_density(tray, lot, blending.WATER_STEPS)
        self.assertEqual(len(steps), 12)
        self.assertEqual(round(tray.slots[0], 6), steps[0])

    def test_tray_for_gives_room(self):
        self.assertGreaterEqual(blending.tray_for(12).capacity, 12)


class CalibrateTests(unittest.TestCase):
    def test_reference_ladder_length(self):
        self.assertEqual(len(calibrate.house_reference()), 12)

    def test_drift_against_itself_is_zero(self):
        reference = calibrate.house_reference()
        self.assertEqual(set(calibrate.drift(reference)), {0.0})

    def test_drift_rejects_bad_length(self):
        with self.assertRaises(ValueError):
            calibrate.drift((1.0, 2.0))


if __name__ == "__main__":
    unittest.main()
