import unittest

from riggingplan import NoSlingRated, Pick, Sling, Catalog
from riggingplan import select_sling, sling_for_leg, yard_stock
from riggingplan.sling import rated_load

from fixtures import sample_rig


class RatedLoadTest(unittest.TestCase):
    def test_design_factor_is_applied(self):
        self.assertEqual(rated_load(1000.0), 1250.0)


class SelectSlingTest(unittest.TestCase):
    def test_pick_gets_the_smallest_sling_that_holds_it(self):
        stock = yard_stock()
        self.assertEqual(select_sling(Pick("P", 100.0), stock).code, "SL-025")
        self.assertEqual(select_sling(Pick("P", 300.0), stock).code, "SL-050")
        self.assertEqual(select_sling(Pick("P", 1200.0), stock).code, "SL-200")

    def test_empty_stock_has_nothing_to_offer(self):
        with self.assertRaises(NoSlingRated):
            select_sling(Pick("P", 10.0), Catalog([]))


class SlingForLegTest(unittest.TestCase):
    def test_lone_leg_is_quoted_on_everything_below_it(self):
        twins = sample_rig().legs[0]
        self.assertEqual(sling_for_leg(twins, yard_stock()).code, "SL-100")

    def test_stock_is_searched_in_order(self):
        stock = Catalog([Sling("B", 900.0, 2.0), Sling("A", 700.0, 1.0)])
        twins = sample_rig().legs[0]
        self.assertEqual(sling_for_leg(twins, stock).code, "B")


if __name__ == "__main__":
    unittest.main()
