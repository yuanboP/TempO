import unittest

from sail_loft.catalog import STOCK, stock_chest
from sail_loft.errors import PlanMissing, SketchError
from sail_loft.loft import Loft
from sail_loft.rules import CutRules
from sail_loft.wind import Wind


class LoftTests(unittest.TestCase):
    def setUp(self):
        self.loft = Loft(stock_chest(), CutRules())
        self.wind = Wind(14, "beam")

    def test_unfurl_sets_name(self):
        sail = self.loft.unfurl("main")
        self.assertEqual(sail.name, "main")
        self.assertGreater(sail.layout.area, 0)

    def test_unfurl_unknown(self):
        with self.assertRaises(PlanMissing):
            self.loft.unfurl("mizzen")

    def test_from_sketch_matches_named_layout(self):
        named = self.loft.unfurl("stay")
        sketched = self.loft.from_sketch(STOCK["stay"])
        self.assertIsNone(sketched.name)
        self.assertEqual(sketched.layout.area, named.layout.area)
        self.assertEqual(sketched.layout.gores, named.layout.gores)
        self.assertEqual(sketched.hoist(self.wind), named.hoist(self.wind))

    def test_from_sketch_rejects_junk(self):
        with self.assertRaises(SketchError):
            self.loft.from_sketch("not a sail")

    def test_same_name_returns_same_object(self):
        first = self.loft.unfurl("jib")
        second = self.loft.unfurl("jib")
        self.assertIs(first, second)
