import unittest

from stencilworks.geometry import Glyph, Panel, panel_from_spec, sort_key


class GeometryTest(unittest.TestCase):
    def test_glyph_cells_are_clipped_to_the_bed(self):
        glyph = Glyph("A", 2, 0, 4, 2)
        self.assertEqual(sorted(glyph.cells(4, 1)), [2, 3])

    def test_glyph_area(self):
        self.assertEqual(Glyph("B", 0, 0, 3, 5).area(), 15)

    def test_panel_from_spec(self):
        panel = panel_from_spec(
            {
                "name": "front",
                "width": 8,
                "height": 4,
                "glyphs": [{"mark": "X", "x": 1, "y": 1, "w": 2, "h": 2}],
            }
        )
        self.assertEqual(panel.size(), (8, 4))
        self.assertEqual(panel.cell_count(), 32)
        self.assertEqual(len(panel.glyphs), 1)

    def test_widest_panel_sorts_first(self):
        panels = [Panel("a", 10, 4), Panel("b", 20, 4)]
        self.assertEqual([p.name for p in sorted(panels, key=sort_key)], ["b", "a"])


if __name__ == "__main__":
    unittest.main()
