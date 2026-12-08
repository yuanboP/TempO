import unittest

from letterpress.jobs import (
    compose_line,
    set_caption,
    set_dateline,
    set_folio,
    set_headline,
    set_running_head,
)
from letterpress.shop import Job, Shop


class JobWorkTests(unittest.TestCase):
    def setUp(self):
        self.shop = Shop()
        self.job = Job("broadside", 180)

    def test_headline_uses_display_and_job_measure(self):
        slug = set_headline(self.shop, self.job, "CITY NEWS")
        self.assertEqual(slug.text, "CITY NEWS")
        self.assertEqual(slug.style, "display")
        self.assertEqual(slug.measure_pts, 180)
        self.assertGreater(slug.width_pts, 0)

    def test_caption_is_italic(self):
        slug = set_caption(self.shop, self.job, "A pressman pulls a proof.")
        self.assertEqual(slug.style, "italic")
        self.assertEqual(slug.text, "A pressman pulls a proof.")

    def test_folio_is_roman(self):
        slug = set_folio(self.shop, self.job, "12")
        self.assertEqual(slug.style, "roman")
        self.assertEqual(slug.text, "12")

    def test_running_head_is_smallcaps(self):
        slug = set_running_head(self.shop, self.job, "THE EVENING STAR")
        self.assertEqual(slug.style, "smallcaps")

    def test_dateline_is_italic(self):
        slug = set_dateline(self.shop, self.job, "Boston, June 4")
        self.assertEqual(slug.style, "italic")
        self.assertEqual(slug.text, "Boston, June 4")

    def test_two_headlines_on_the_same_shop(self):
        first = set_headline(self.shop, self.job, "ONE")
        second = set_headline(self.shop, self.job, "TWO")
        self.assertEqual(first.text, "ONE")
        self.assertEqual(second.text, "TWO")
        self.assertEqual(first.style, "display")
        self.assertEqual(second.style, "display")

    def test_compose_line_fields_match_job_slugs(self):
        via_job = set_caption(self.shop, self.job, "Galley proof")
        via_line = compose_line(self.shop, self.job.measure_pts, "Galley proof", "italic")
        self.assertEqual(via_job.text, via_line.text)
        self.assertEqual(via_job.style, via_line.style)
        self.assertEqual(via_job.measure_pts, via_line.measure_pts)
        self.assertAlmostEqual(via_job.width_pts, via_line.width_pts)

    def test_width_tracks_the_case(self):
        slug = set_folio(self.shop, self.job, "mmmm")
        expected = self.shop.case.text_width_pts("mmmm", "roman")
        self.assertAlmostEqual(slug.width_pts, expected)
