import unittest

from tests.support import LINER, NEWS, TISSUE, lot

from furnish.exceptions import UnknownGrade
from furnish.kitchen import Kitchen
from furnish.sheets import apply_sheet, cook_from_text


class KitchenTests(unittest.TestCase):
    def setUp(self):
        self.kitchen = Kitchen()
        self.kitchen.register_grade("news", NEWS)
        self.kitchen.register_grade("liner", LINER)

    def test_cook_lot_uses_registered_sheet(self):
        sample = lot("K1")
        got = self.kitchen.cook_lot("news", sample)
        sheet = self.kitchen.snapshot()["news"]
        self.assertEqual(got, apply_sheet(sheet, sample))

    def test_recook_bin_keeps_order(self):
        lots = [lot("A"), lot("B", moisture=16.0), lot("C", mill="south-yard")]
        cooked = self.kitchen.recook_bin("news", lots)
        self.assertEqual([c.lot_id for c in cooked], ["A", "B", "C"])
        self.assertTrue(cooked[0].accepted)
        self.assertFalse(cooked[2].accepted)

    def test_lab_tray_matches_cook_from_text(self):
        sample = lot("tray")
        self.assertEqual(
            self.kitchen.lab_tray(TISSUE, sample),
            cook_from_text(TISSUE, sample),
        )

    def test_lab_tray_does_not_enter_the_book(self):
        before = self.kitchen.grades()
        self.kitchen.lab_tray(TISSUE, lot("tray"))
        self.assertEqual(self.kitchen.grades(), before)

    def test_replace_grade_changes_cook(self):
        sample = lot("R1", mill="east-1", species={"aspen": 0.6, "birch": 0.3, "broke": 0.1})
        self.kitchen.register_grade("soft", LINER)
        first = self.kitchen.cook_lot("soft", sample)
        self.kitchen.replace_grade("soft", TISSUE)
        second = self.kitchen.cook_lot("soft", sample)
        self.assertNotEqual(first, second)

    def test_unknown_grade(self):
        with self.assertRaises(UnknownGrade):
            self.kitchen.cook_lot("ghost", lot("Z"))

    def test_drop_grade(self):
        self.kitchen.drop_grade("liner")
        self.assertEqual(self.kitchen.grades(), ("news",))


if __name__ == "__main__":
    unittest.main()
