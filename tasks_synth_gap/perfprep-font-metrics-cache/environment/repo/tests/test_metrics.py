import unittest

from quire.metrics import load_metrics, width_of


class WidthOfTests(unittest.TestCase):
    def test_width_is_sum_of_glyph_widths(self):
        self.assertAlmostEqual(
            width_of("AB", "Helvetica", 12),
            width_of("A", "Helvetica", 12) + width_of("B", "Helvetica", 12),
        )

    def test_width_scales_with_size(self):
        self.assertAlmostEqual(
            width_of("hello", "Helvetica", 24),
            2 * width_of("hello", "Helvetica", 12),
        )

    def test_known_glyph_width(self):
        self.assertAlmostEqual(width_of("A", "Helvetica", 1000), 667.0)

    def test_courier_is_monospaced(self):
        self.assertAlmostEqual(
            width_of("iiii", "Courier", 10),
            width_of("WWWW", "Courier", 10),
        )

    def test_unknown_font_raises(self):
        with self.assertRaises(KeyError):
            width_of("x", "Comic Sans", 12)

    def test_empty_text_has_zero_width(self):
        self.assertEqual(width_of("", "Times-Roman", 12), 0.0)


class LoadMetricsTests(unittest.TestCase):
    def test_advance_matches_width_of(self):
        metrics = load_metrics("Times-Roman")
        self.assertAlmostEqual(
            metrics.advance("layout", 9),
            width_of("layout", "Times-Roman", 9),
        )

    def test_metrics_carry_font_name(self):
        self.assertEqual(load_metrics("Courier").name, "Courier")


if __name__ == "__main__":
    unittest.main()
