import unittest

from sail_loft.catalog import STOCK, stock_chest
from sail_loft.jobs import bend_on_named, hoist_named, inventory_cut, preview_cut, reef_named
from sail_loft.loft import Loft
from sail_loft.rules import CutRules
from sail_loft.wind import Wind


class JobsTests(unittest.TestCase):
    def setUp(self):
        self.loft = Loft(stock_chest(), CutRules())
        self.wind = Wind(16, "close")

    def test_hoist_named_keys(self):
        result = hoist_named(self.loft, "jib", self.wind)
        self.assertEqual(set(result), {"drive", "heel", "area", "reefed"})
        self.assertFalse(result["reefed"])
        self.assertGreater(result["drive"], 0)

    def test_reef_reduces_area(self):
        full = hoist_named(self.loft, "main", self.wind)
        reefed = reef_named(self.loft, "main", self.wind, 2)
        self.assertTrue(reefed["reefed"])
        self.assertLess(reefed["area"], full["area"])
        self.assertLess(reefed["drive"], full["drive"])

    def test_inventory_named(self):
        sheet = inventory_cut(self.loft, "storm")
        self.assertEqual(sheet["name"], "storm")
        self.assertEqual(sheet["gores"], 2)
        self.assertGreater(sheet["cloth"], 0)

    def test_bend_on_named(self):
        ticket = bend_on_named(self.loft, "stay", Wind(10, "broad"))
        self.assertEqual(ticket["name"], "stay")
        self.assertGreater(ticket["drive"], 0)
        self.assertGreater(ticket["cloth"], 0)

    def test_preview_cut_matches_named_inventory(self):
        named = inventory_cut(self.loft, "jib")
        preview = preview_cut(self.loft, STOCK["jib"])
        self.assertIsNone(preview["name"])
        self.assertEqual(preview["area"], named["area"])
        self.assertEqual(preview["gores"], named["gores"])
        self.assertEqual(preview["cloth"], named["cloth"])

    def test_point_changes_drive(self):
        beam = hoist_named(self.loft, "main", Wind(12, "beam"))
        run = hoist_named(self.loft, "main", Wind(12, "run"))
        self.assertGreater(beam["drive"], run["drive"])
        self.assertEqual(beam["area"], run["area"])
