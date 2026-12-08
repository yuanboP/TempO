import unittest

from clewloft.lofting import loft, loft_panel, ticket_from_lofting
from clewloft.patterns import crosscut_main, radial_trysail, working_jib
from clewloft.yard import cloth_bill, cut_suit, preview_panel


class LoftTests(unittest.TestCase):
    def test_bind_is_stable_on_a_suit(self):
        suit = working_jib()
        self.assertIs(loft(suit), loft(suit))

    def test_narrow_suit_has_its_own_bind(self):
        suit = working_jib()
        whole = loft(suit)
        part = loft(suit.narrow(0))
        self.assertIsNot(whole, part)
        self.assertEqual(part.panel_count, 1)
        self.assertEqual(whole.panel_count, 2)

    def test_loft_panel_matches_first_cut(self):
        suit = working_jib()
        whole = loft(suit)
        part = loft_panel(suit, 0)
        self.assertEqual(part.cut(0).name, whole.cut(0).name)
        self.assertEqual(part.cut(0).luff_mm, whole.cut(0).luff_mm)
        self.assertEqual(part.cut(0).leech_mm, whole.cut(0).leech_mm)
        self.assertEqual(part.cut(0).foot_mm, whole.cut(0).foot_mm)


class YardTests(unittest.TestCase):
    def test_cut_suit_order_and_count(self):
        suit = working_jib()
        cuts = cut_suit(suit)
        self.assertEqual([c.name for c in cuts], ["luff-mitre", "leech-mitre"])
        self.assertTrue(all(c.luff_mm > 0 for c in cuts))

    def test_cloth_bill_is_the_sum_of_narrow_bills(self):
        suit = crosscut_main(4)
        whole = cloth_bill(suit)
        parts = [cloth_bill(suit.narrow(i)) for i in range(len(suit))]
        self.assertAlmostEqual(
            whole["metres"], sum(p["metres"] for p in parts), places=9
        )
        self.assertEqual(whole["weight_g"], sum(p["weight_g"] for p in parts))

    def test_preview_is_the_single_panel_ticket(self):
        suit = working_jib()
        ticket = preview_panel(suit, 1)
        via = ticket_from_lofting(loft_panel(suit, 1))
        self.assertEqual(ticket, via)
        self.assertEqual(ticket["name"], "leech-mitre")
        self.assertEqual(ticket["cloth"], suit.cloth.id)
        for key in (
            "luff_mm",
            "leech_mm",
            "foot_mm",
            "cloth_run_mm",
            "weight_g",
        ):
            self.assertIn(key, ticket)
            self.assertIsInstance(ticket[key], int)

    def test_ticket_from_lofting_rejects_multi_panel(self):
        with self.assertRaises(ValueError):
            ticket_from_lofting(loft(working_jib()))

    def test_empty_suit(self):
        from clewloft.patterns import CROSSCUT
        from clewloft.suit import Suit

        empty = Suit(CROSSCUT)
        self.assertEqual(cut_suit(empty), [])
        bill = cloth_bill(empty)
        self.assertEqual(bill["metres"], 0)
        self.assertEqual(bill["weight_g"], 0)

    def test_main_has_requested_broads(self):
        self.assertEqual(len(crosscut_main(5)), 5)
        self.assertEqual(len(cut_suit(crosscut_main(5))), 5)

    def test_radial_preview_keys(self):
        suit = radial_trysail(3)
        ticket = preview_panel(suit, 0)
        self.assertEqual(ticket["name"], "sector-1")
        self.assertGreater(ticket["cloth_run_mm"], 0)


if __name__ == "__main__":
    unittest.main()
