import unittest

from foundry.heats import Ingot, ingot_by_tag, ingot_profile, master_profile, poured_moulds
from foundry.roster import STOCK_HEAT, stock_bench
from foundry.tolerances import limits_for


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.bench = stock_bench()
        self.limits = limits_for(STOCK_HEAT.grade)

    def test_clean_ingot(self):
        profile = ingot_profile(self.bench, STOCK_HEAT.ingots[0], self.limits)
        self.assertEqual(profile.dominant, "Fe")
        self.assertEqual(profile.flagged, ())

    def test_flagged_ingot(self):
        profile = ingot_profile(self.bench, STOCK_HEAT.ingots[1], self.limits)
        self.assertEqual(profile.flagged, ("Cu", "S"))

    def test_unlogged_ingot(self):
        profile = ingot_profile(self.bench, STOCK_HEAT.ingots[3], self.limits)
        self.assertIsNone(profile)

    def test_master(self):
        profile = master_profile(self.bench, STOCK_HEAT, self.limits)
        self.assertEqual(profile.tag, "master")
        self.assertEqual(profile.dominant, "Fe")


class HeatTests(unittest.TestCase):
    def test_moulds(self):
        self.assertEqual(poured_moulds(STOCK_HEAT), ["M11", "M12", "M13", "M14"])

    def test_lookup(self):
        self.assertEqual(ingot_by_tag(STOCK_HEAT, "A02").sample_id, "R-102")

    def test_missing_lookup(self):
        self.assertIsNone(ingot_by_tag(STOCK_HEAT, "Z99"))

    def test_ingot_is_hashable(self):
        self.assertEqual(len({Ingot("A", "M", "S"), Ingot("A", "M", "S")}), 1)


if __name__ == "__main__":
    unittest.main()
