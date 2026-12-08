import unittest

from tests.support import LINER, NEWS, lot

from furnish.exceptions import RecipeError
from furnish.sheets import apply_sheet, compile_sheet, cook_from_text


class SheetTests(unittest.TestCase):
    def test_compile_then_apply_matches_cook_from_text(self):
        sample = lot("L1")
        sheet = compile_sheet(NEWS)
        self.assertEqual(apply_sheet(sheet, sample), cook_from_text(NEWS, sample))

    def test_same_sheet_on_two_lots(self):
        sheet = compile_sheet(NEWS)
        a = apply_sheet(sheet, lot("A", moisture=12.0))
        b = apply_sheet(sheet, lot("B", moisture=17.0))
        self.assertTrue(a.accepted)
        self.assertTrue(b.accepted)
        self.assertGreater(a.yield_pct, b.yield_pct)
        self.assertEqual(a.lot_id, "A")
        self.assertEqual(b.lot_id, "B")

    def test_mill_glob_rejects(self):
        result = cook_from_text(NEWS, lot("X", mill="south-yard"))
        self.assertFalse(result.accepted)
        self.assertEqual(result.reason, "mill")

    def test_moisture_rejects(self):
        result = cook_from_text(NEWS, lot("W", moisture=19.0))
        self.assertFalse(result.accepted)
        self.assertEqual(result.reason, "moisture")

    def test_unknown_fiber(self):
        with self.assertRaises(RecipeError):
            compile_sheet("fiber: bamboo 1.0\n")

    def test_liner_accepts_any_mill(self):
        result = cook_from_text(LINER, lot("Y", mill="west-chip"))
        self.assertTrue(result.accepted)
        self.assertGreater(result.freeness, 500)


if __name__ == "__main__":
    unittest.main()
