from __future__ import annotations

import unittest

from tests.support import lot

from dyehouse.folio import UnknownShade
from dyehouse.planning import check_batch, liquor_total, mix_sheet, plan_vats
from dyehouse.vats import liquor_for
from dyehouse.archive import pull_folio


class PlanningTests(unittest.TestCase):
    def test_plan_vats_splits_on_klass_and_capacity(self) -> None:
        lots = [
            lot("A", "navy-22", 10.0),          # 80 L reactive
            lot("B", "navy-22", 12.0),          # 96 L reactive
            lot("C", "sulphur-black", 8.0),     # 80 L sulfur
            lot("D", "vat-indigo", 10.0),       # 60 L vat
        ]
        loads = plan_vats("mersey-mill", lots, vat_capacity_l=200.0)
        self.assertEqual([load.klass for load in loads], ["reactive", "sulfur", "vat"])
        self.assertEqual(loads[0].lot_refs, ("A", "B"))
        self.assertEqual(loads[0].liquor_l, 176.0)
        self.assertEqual(loads[1].lot_refs, ("C",))
        self.assertEqual(loads[2].lot_refs, ("D",))

    def test_plan_vats_packs_same_klass_until_full(self) -> None:
        lots = [
            lot("A", "direct-sky", 8.0),   # 160 L
            lot("B", "direct-sky", 6.0),   # 120 L — will not fit with A in 200
            lot("C", "direct-sky", 2.0),   # 40 L — fits with B
        ]
        loads = plan_vats("mersey-mill", lots, vat_capacity_l=200.0)
        self.assertEqual(len(loads), 2)
        self.assertEqual(loads[0].lot_refs, ("A",))
        self.assertEqual(loads[1].lot_refs, ("B", "C"))
        self.assertEqual(loads[1].liquor_l, 160.0)

    def test_check_batch_flags_greige(self) -> None:
        lots = [
            lot("ok", "navy-22", 10.0, greige="cotton"),
            lot("bad", "navy-22", 10.0, greige="wool"),
            lot("khaki", "chrome-khaki", 5.0, greige="wool"),
        ]
        notes = check_batch("mersey-mill", lots)
        self.assertEqual(len(notes), 1)
        self.assertIn("bad", notes[0])
        self.assertIn("wool", notes[0])

    def test_mix_sheet_weighs_percent_on_goods(self) -> None:
        lots = [
            lot("N", "navy-22", 10.0),          # reactive 2%
            lot("S", "sulphur-black", 5.0),     # sulfur 4%
        ]
        lines = mix_sheet("mersey-mill", lots)
        self.assertEqual(lines[0].dyestuff, "reactive-navy-k")
        self.assertEqual(lines[0].grams, 200.0)
        self.assertEqual(lines[1].dyestuff, "sulphur-black-t")
        self.assertEqual(lines[1].grams, 200.0)

    def test_liquor_total_matches_per_lot_sum(self) -> None:
        lots = [lot("A", "navy-22", 10.0), lot("B", "direct-sky", 4.0)]
        folio = pull_folio("mersey-mill")
        expected = sum(liquor_for(item, folio.recipe(item.shade)) for item in lots)
        self.assertEqual(liquor_total("mersey-mill", lots), expected)
        self.assertEqual(expected, 80.0 + 80.0)

    def test_unknown_shade_in_plan(self) -> None:
        with self.assertRaises(UnknownShade):
            plan_vats("mersey-mill", [lot("Z", "nope")], vat_capacity_l=100.0)


if __name__ == "__main__":
    unittest.main()
