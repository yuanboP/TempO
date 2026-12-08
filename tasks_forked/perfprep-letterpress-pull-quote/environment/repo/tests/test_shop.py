import unittest

from letterpress.case import TypeCase, tabulate_widths
from letterpress.shop import Job, Shop
from letterpress.stick import ComposingStick


class ShopAndCaseTests(unittest.TestCase):
    def test_default_shop_has_a_case_and_empty_crib(self):
        shop = Shop()
        self.assertTrue(shop.case.glyphs("roman"))
        self.assertEqual(shop.crib._idle, [])

    def test_job_keeps_its_measure(self):
        job = Job("handbill", 144)
        self.assertEqual(job.name, "handbill")
        self.assertEqual(job.measure_pts, 144)

    def test_tabulate_matches_live_widths(self):
        case = TypeCase()
        table = tabulate_widths(case)
        for style in case.styles():
            for glyph in ("m", "i", " ", "W"):
                self.assertAlmostEqual(table[style][glyph], case.width_pts(glyph, style))

    def test_stick_cast_clears_the_line(self):
        stick = ComposingStick(TypeCase(), 120)
        stick.set_style("roman")
        stick.compose("quad")
        slug = stick.cast_slug()
        self.assertEqual(slug.text, "quad")
        self.assertEqual(stick.cast_slug().text, "")

    def test_reseat_updates_the_measure(self):
        case = TypeCase()
        stick = ComposingStick(case, 100)
        stick.compose("em")
        stick.reseat(case, 160)
        self.assertEqual(stick.measure_pts, 160)
        self.assertEqual(stick.cast_slug().text, "")
