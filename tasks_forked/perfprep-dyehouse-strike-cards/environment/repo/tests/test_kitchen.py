from __future__ import annotations

import unittest

from tests.support import lot

from dyehouse.folio import UnknownShade
from dyehouse.kitchen import preview_lot, recipe_for, strike_card_for
from dyehouse.archive import pull_folio


class KitchenTests(unittest.TestCase):
    def test_recipe_for_matches_folio(self) -> None:
        item = lot("L1", "vat-indigo", 9.0)
        rec = recipe_for("mersey-mill", item)
        self.assertEqual(rec, pull_folio("mersey-mill").recipe("vat-indigo"))

    def test_strike_card_reactive_soaps(self) -> None:
        item = lot("L1", "navy-22", 10.0)
        rec = pull_folio("mersey-mill").recipe("navy-22")
        card = strike_card_for(item, rec)
        self.assertEqual(card.lot_ref, "L1")
        self.assertEqual(card.shade, "navy-22")
        self.assertEqual(card.dyestuff, "reactive-navy-k")
        self.assertEqual(card.liquor_l, 80.0)
        self.assertEqual(card.aftertreat, "soap")
        self.assertEqual(card.hold_minutes, 45)
        self.assertEqual(card.temp_c, 60)

    def test_strike_card_mordant_afterchromes(self) -> None:
        item = lot("K", "chrome-khaki", 4.0, greige="wool")
        rec = pull_folio("mersey-mill").recipe("chrome-khaki")
        card = strike_card_for(item, rec)
        self.assertEqual(card.aftertreat, "afterchrome")
        self.assertEqual(card.liquor_l, 48.0)
        self.assertEqual(card.mordant, "bichrome")

    def test_strike_card_other_rinses(self) -> None:
        item = lot("S", "sulphur-black", 3.0)
        rec = pull_folio("mersey-mill").recipe("sulphur-black")
        self.assertEqual(strike_card_for(item, rec).aftertreat, "rinse")

    def test_preview_lot(self) -> None:
        text = preview_lot("calder-works", lot("P", "madder-rose", 2.0, greige="wool"))
        self.assertEqual(text, "P: madder-extract @ 88C for 90m")

    def test_recipe_for_unknown(self) -> None:
        with self.assertRaises(UnknownShade):
            recipe_for("mersey-mill", lot("X", "ghost"))


if __name__ == "__main__":
    unittest.main()
