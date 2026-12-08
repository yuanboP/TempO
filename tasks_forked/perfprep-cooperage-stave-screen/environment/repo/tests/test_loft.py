import unittest

from caskloft.form import raise_form
from caskloft.loft import FormLoft
from caskloft.order import CaskOrder
from caskloft.stave import StaveBlank, dress_blank


def _order(species="white_oak", gallons=53):
    return CaskOrder(
        gallons=gallons,
        stave_species=species,
        char_level=2,
        hoop_count=6,
        heading_mm=20,
        bilge_swell=0.07,
    )


class LoftTests(unittest.TestCase):
    def test_form_for_holds_one_form_per_fingerprint(self):
        loft = FormLoft()
        order = _order()
        first = loft.form_for(order)
        second = loft.form_for(order)
        self.assertIs(first, second)
        self.assertTrue(loft.recorded(order))

    def test_distinct_orders_hold_distinct_forms(self):
        loft = FormLoft()
        oak = loft.form_for(_order("white_oak"))
        ash = loft.form_for(_order("ash"))
        self.assertIsNot(oak, ash)
        self.assertEqual(oak.species, "white_oak")
        self.assertEqual(ash.species, "ash")

    def test_forget_drops_recorded_form(self):
        loft = FormLoft()
        order = _order()
        loft.form_for(order)
        loft.forget(order)
        self.assertFalse(loft.recorded(order))

    def test_raise_form_is_deterministic(self):
        order = _order()
        a = raise_form(order)
        b = raise_form(order)
        self.assertEqual(a, b)
        self.assertEqual(len(a.hoop_stations), order.hoop_count)

    def test_separate_lofts_do_not_share_records(self):
        order = _order()
        a = FormLoft()
        b = FormLoft()
        a.form_for(order)
        self.assertTrue(a.recorded(order))
        self.assertFalse(b.recorded(order))

    def test_dressing_uses_raised_thresholds(self):
        order = _order("chestnut", gallons=30)
        form = raise_form(order)
        fit_width = max(form.min_width_mm, form.notch_span_mm) + 6
        ok = StaveBlank(
            ticket="ok",
            species="chestnut",
            length_mm=form.stave_length_mm + 20,
            width_mm=fit_width,
            thickness_mm=form.min_thick_mm + 1,
            moisture_pct=(form.min_moisture + form.max_moisture) / 2.0,
            quarter_sawn=False,
            heartwood=False,
        )
        short = StaveBlank(
            ticket="short",
            species="chestnut",
            length_mm=form.stave_length_mm - 5,
            width_mm=fit_width,
            thickness_mm=form.min_thick_mm + 1,
            moisture_pct=(form.min_moisture + form.max_moisture) / 2.0,
            quarter_sawn=False,
            heartwood=False,
        )
        self.assertTrue(dress_blank(form, ok).accepted)
        self.assertFalse(dress_blank(form, short).accepted)


if __name__ == "__main__":
    unittest.main()
