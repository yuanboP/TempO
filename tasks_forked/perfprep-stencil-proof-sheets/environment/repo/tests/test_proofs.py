import unittest

from stencilworks.geometry import Glyph, Panel
from stencilworks.proofs import (
    format_row,
    label_for,
    render_sheet,
    summarise,
    wide_panels,
)


class ProofsTest(unittest.TestCase):
    def test_label(self):
        self.assertEqual(label_for(Panel("front", 8, 4)), "front (8x4)")

    def test_format_row(self):
        row = {"label": "front (8x4)", "marked": 4, "ratio": 0.125}
        self.assertEqual(format_row(row).split(), ["front", "(8x4)", "4", "0.1250"])

    def test_empty_sheet(self):
        self.assertEqual(render_sheet([]), "(no panels)")

    def test_wide_panels(self):
        panels = [Panel("a", 48, 24), Panel("b", 24, 30)]
        self.assertEqual([p.name for p in wide_panels(panels)], ["a"])

    def test_summarise(self):
        rows = [{"marked": 3}, {"marked": 4}]
        self.assertEqual(summarise(rows), {"panels": 2, "marked": 7})

    def test_glyph_is_reachable(self):
        self.assertEqual(Glyph("A", 0, 0, 1, 1).area(), 1)


if __name__ == "__main__":
    unittest.main()
