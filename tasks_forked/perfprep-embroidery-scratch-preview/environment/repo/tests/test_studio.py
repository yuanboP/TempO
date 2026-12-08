import unittest

from stitchcraft.hoops import HOOPS
from stitchcraft.library import PatternLibrary
from stitchcraft.studio import Placement, StitchStudio, check_source

MOTIF = "thread crimson\nmove 2 2\nrun 10 0\nsatin 0 6\n"
BAND = "thread indigo\nrun 4 0\nrepeat 6 4 0\nthread gold\nfill 8 8 4\n"


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.library = PatternLibrary({"motif": MOTIF, "band": BAND})
        self.studio = StitchStudio(self.library)

    def test_preview_reports_bounds_and_totals(self):
        preview = self.studio.preview("motif")
        self.assertEqual(preview.threads, ("crimson",))
        self.assertEqual(preview.stitches, self.studio.stitch_count("motif"))
        self.assertEqual(preview.bounds, (12, 2, 12, 8))

    def test_placement_shifts_the_bounds(self):
        here = self.studio.preview("motif", Placement(5, 7))
        there = self.studio.preview("motif", Placement(0, 0))
        self.assertEqual(here.bounds[0] - there.bounds[0], 5)
        self.assertEqual(here.bounds[1] - there.bounds[1], 7)

    def test_mirror_flips_horizontally(self):
        plain = self.studio.preview("motif")
        flipped = self.studio.preview("motif", Placement(mirror=True))
        self.assertEqual(flipped.bounds[0], -plain.bounds[2])

    def test_thread_order_follows_the_source(self):
        self.assertEqual(self.studio.thread_order("band"), ("indigo", "gold"))

    def test_hoop_report(self):
        report = self.studio.hoop_report("band", hoop=HOOPS["small"])
        self.assertEqual(report["hoop"], "small")
        self.assertTrue(report["fits"])

    def test_export_previews_every_name(self):
        previews = self.studio.export(["motif", "band"])
        self.assertEqual(len(previews), 2)
        self.assertEqual(previews[0].digest, self.studio.preview("motif").digest)

    def test_check_source_accepts_valid_source(self):
        self.assertTrue(check_source(MOTIF))
