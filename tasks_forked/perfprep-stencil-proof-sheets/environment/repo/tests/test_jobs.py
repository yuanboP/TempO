import unittest

from stencilworks.beds import Bed
from stencilworks.catalog import block_letters, estimate_table, house_panel
from stencilworks.geometry import Glyph, Panel
from stencilworks.jobs import cut_panel, cut_run, run_totals
from stencilworks.raster import coverage_of, rasterize, rasterize_onto


def sample_panel(name="front", width=8, height=4):
    return Panel(name, width, height, [Glyph("X", 1, 1, 2, 2)])


class RasterTest(unittest.TestCase):
    def test_marked_count_is_the_glyph_area(self):
        bed = Bed(8, 4)
        self.assertEqual(rasterize_onto(sample_panel(), bed), 4)

    def test_overlap_is_counted_once(self):
        panel = Panel("p", 8, 4, [Glyph("X", 0, 0, 3, 2), Glyph("Y", 1, 0, 3, 2)])
        bed = Bed(8, 4)
        self.assertEqual(rasterize_onto(panel, bed), 8)

    def test_mismatched_bed_is_refused(self):
        with self.assertRaises(ValueError):
            rasterize_onto(sample_panel(), Bed(2, 2))

    def test_rasterize_hands_back_a_marked_bed(self):
        bed = rasterize(sample_panel())
        self.assertEqual(bed.marked(), 4)
        self.assertEqual(bed.dressed_for, "front")

    def test_coverage(self):
        self.assertEqual(coverage_of(4, sample_panel()), 0.125)


class JobsTest(unittest.TestCase):
    def test_cut_panel_record(self):
        record = cut_panel(sample_panel())
        self.assertEqual(record.name, "front")
        self.assertEqual(record.marked, 4)
        self.assertEqual(record.ratio, 0.125)

    def test_run_is_widest_first(self):
        records = cut_run([sample_panel("a", 8, 4), sample_panel("b", 12, 4)])
        self.assertEqual([r.name for r in records], ["b", "a"])

    def test_totals(self):
        records = cut_run([sample_panel("a"), sample_panel("b")])
        self.assertEqual(run_totals(records), {"panels": 2, "marked": 8})

    def test_repeated_runs_agree(self):
        first = cut_panel(sample_panel()).as_dict()
        second = cut_panel(sample_panel()).as_dict()
        self.assertEqual(first, second)


class CatalogTest(unittest.TestCase):
    def test_house_panel_size(self):
        panel = house_panel("yard-1", "yard", block_letters("HI"))
        self.assertEqual(panel.size(), (48, 24))

    def test_estimate_table(self):
        panels = [house_panel("yard-1", "yard", block_letters("HI"))]
        rows = estimate_table(panels)
        self.assertEqual(rows[0][0], "yard-1")
        self.assertEqual(rows[0][1], 48)


if __name__ == "__main__":
    unittest.main()
