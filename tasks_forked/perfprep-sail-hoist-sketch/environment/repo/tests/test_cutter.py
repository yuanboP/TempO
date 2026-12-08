import unittest

from sail_loft.cutter import cut_panels
from sail_loft.errors import SketchError
from sail_loft.rules import CutRules


class CutPanelsTests(unittest.TestCase):
    def setUp(self):
        self.rules = CutRules()
        self.source = "LUFF 12\nLEECH 13\nFOOT 6\nGORES 4\n"

    def test_layout_carries_edges(self):
        layout = cut_panels(self.source, self.rules)
        self.assertEqual(layout.luff, 12.0)
        self.assertEqual(layout.leech, 13.0)
        self.assertEqual(layout.foot, 6.0)
        self.assertEqual(layout.gores, 4)
        self.assertGreater(layout.area, 0)
        self.assertGreater(layout.cloth, 0)
        self.assertGreater(layout.seams, 0)

    def test_more_gores_add_seams(self):
        few = cut_panels("LUFF 12\nLEECH 13\nFOOT 6\nGORES 2\n", self.rules)
        many = cut_panels("LUFF 12\nLEECH 13\nFOOT 6\nGORES 5\n", self.rules)
        self.assertGreater(many.seams, few.seams)

    def test_bad_sketch_raises(self):
        with self.assertRaises(SketchError):
            cut_panels("LUFF 12\n", self.rules)
