import unittest

from caskloft.loft import FormLoft
from caskloft.order import CaskOrder
from caskloft.shop import char_pass, hoop_kit, raise_cask, waste_card
from caskloft.stave import StaveBlank, blank_dresses, dress_blank


def _order(**overrides):
    base = dict(
        gallons=59,
        stave_species="white_oak",
        char_level=3,
        hoop_count=6,
        heading_mm=22,
        bilge_swell=0.08,
    )
    base.update(overrides)
    return CaskOrder(**base)


def _blank(ticket, **overrides):
    base = dict(
        ticket=ticket,
        species="white_oak",
        length_mm=980,
        width_mm=110,
        thickness_mm=26,
        moisture_pct=14.0,
        quarter_sawn=True,
        heartwood=True,
    )
    base.update(overrides)
    return StaveBlank(**base)


class ShopTests(unittest.TestCase):
    def setUp(self):
        self.loft = FormLoft()
        self.order = _order()
        self.good_a = _blank("A")
        self.good_b = _blank("B", length_mm=1005)
        self.short = _blank("S", length_mm=200)
        self.ash = _blank("W", species="ash")
        self.flat = _blank("F", quarter_sawn=False)

    def test_raise_cask_keeps_only_dressing_blanks(self):
        kept = raise_cask(
            self.loft, self.order, [self.short, self.good_a, self.ash, self.good_b]
        )
        tickets = [blank.ticket for blank, _dressing in kept]
        self.assertEqual(tickets, ["A", "B"])

    def test_raise_cask_empty_truck(self):
        self.assertEqual(raise_cask(self.loft, self.order, []), [])

    def test_hoop_kit_follows_order(self):
        kit = hoop_kit(self.loft, self.order)
        self.assertEqual(len(kit), self.order.hoop_count)
        self.assertEqual([row["index"] for row in kit], list(range(self.order.hoop_count)))
        for row in kit:
            self.assertGreater(row["radius_mm"], 0)
            self.assertGreater(row["notch_mm"], 0)

    def test_char_pass_aligns_with_dressing(self):
        thin = _blank("T", thickness_mm=22)
        flags = char_pass(self.loft, self.order, [self.good_a, thin, self.short])
        form = self.loft.form_for(self.order)
        expected = []
        for blank in (self.good_a, thin, self.short):
            dressing = dress_blank(form, blank)
            expected.append(dressing.accepted and dressing.char_ok)
        self.assertEqual(flags, expected)

    def test_waste_card_lists_accepted_only(self):
        rows = waste_card(self.loft, self.order, [self.ash, self.good_a, self.short])
        self.assertEqual([ticket for ticket, _waste in rows], ["A"])
        self.assertGreaterEqual(rows[0][1], 0)

    def test_siblings_share_one_form_object(self):
        raise_cask(self.loft, self.order, [self.good_a])
        hoop_kit(self.loft, self.order)
        char_pass(self.loft, self.order, [self.good_a])
        waste_card(self.loft, self.order, [self.good_a])
        self.assertIs(
            self.loft.form_for(self.order),
            self.loft.form_for(self.order),
        )

    def test_blank_dresses_matches_dress_blank(self):
        form = self.loft.form_for(self.order)
        for blank in (self.good_a, self.short, self.ash, self.flat):
            self.assertEqual(
                blank_dresses(blank, self.order),
                dress_blank(form, blank).accepted,
            )

    def test_does_not_mutate_blanks(self):
        truck = [self.good_a, self.short]
        before = list(truck)
        raise_cask(self.loft, self.order, truck)
        self.assertEqual(truck, before)


if __name__ == "__main__":
    unittest.main()
