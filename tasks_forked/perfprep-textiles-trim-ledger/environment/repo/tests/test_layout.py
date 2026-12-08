import unittest

from ripstop import grammar, layout

from fixtures import AWNING, shop_catalog


class PlanTests(unittest.TestCase):
    def setUp(self):
        layout.forget()

    def test_strips_pack_across_the_usable_width(self):
        plan = layout.build_plan(grammar.parse_cutsheet(AWNING), 1400)
        self.assertEqual(plan.usable_mm, 1376)
        self.assertEqual(plan.strip("panel").per_row, 2)
        self.assertEqual(plan.strip("panel").rows, 6)

    def test_totals_add_up(self):
        plan = layout.build_plan(grammar.parse_cutsheet(AWNING), 1400)
        self.assertEqual(
            plan.total_length_mm, sum(s.length_mm for s in plan.strips)
        )
        self.assertEqual(plan.waste_mm, sum(s.waste_mm for s in plan.strips))

    def test_pieces_wider_than_the_bolt_are_refused(self):
        sheet = grammar.parse_cutsheet("selvage 10\npiece slab 2000 x 100 qty 1\n")
        with self.assertRaises(layout.LayoutError):
            layout.build_plan(sheet, 1400)

    def test_plan_for_matches_a_direct_build(self):
        catalog = shop_catalog()
        pattern = catalog.require("AWN")
        direct = layout.build_plan(
            grammar.parse_cutsheet(pattern.source), pattern.bolt_width_mm
        )
        self.assertEqual(layout.plan_for(pattern), direct)

    def test_forget_clears_one_key(self):
        catalog = shop_catalog()
        layout.plan_for(catalog.require("AWN"))
        layout.plan_for(catalog.require("DUF"))
        layout.forget("AWN")
        self.assertEqual(list(layout._PLAN_CACHE), [("DUF", 1)])


if __name__ == "__main__":
    unittest.main()
