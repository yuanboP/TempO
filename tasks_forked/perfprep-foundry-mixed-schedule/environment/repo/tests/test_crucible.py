import unittest

from foundry import alloys
from foundry.crucible import Crucible


class CrucibleTests(unittest.TestCase):
    def test_tap_sits_above_liquidus(self):
        spec = alloys.lookup("GX40")
        crucible = Crucible.charge(spec)
        self.assertGreater(crucible.tap_c, spec.liquidus_c)
        self.assertLess(crucible.tap_c, spec.liquidus_c + 60)

    def test_charge_is_deterministic(self):
        spec = alloys.lookup("CF8M")
        self.assertEqual(Crucible.charge(spec).ramp, Crucible.charge(spec).ramp)

    def test_pour_applies_shrink(self):
        crucible = Crucible.charge(alloys.lookup("LM25"))
        net = crucible.pour(2)
        self.assertAlmostEqual(net, round(90.0 / 40.0 * 2 * 0.9875, 4))
        self.assertEqual(crucible.pours, 1)

    def test_heel_falls_as_metal_is_drawn(self):
        crucible = Crucible.charge(alloys.lookup("B148"))
        before = crucible.heel_kg()
        crucible.pour(1)
        self.assertLess(crucible.heel_kg(), before)


if __name__ == "__main__":
    unittest.main()
