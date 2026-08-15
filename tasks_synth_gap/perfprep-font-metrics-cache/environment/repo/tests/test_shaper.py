import unittest

from quire.metrics import width_of
from quire.shaper import paragraph_height, shape_paragraph

TEXT = "The quick brown fox jumps over the lazy dog while the cat watches from the fence"


class ShapeParagraphTests(unittest.TestCase):
    def test_lines_fit_within_max_width(self):
        for line in shape_paragraph(TEXT, "Helvetica", 12, 150):
            self.assertLessEqual(width_of(line, "Helvetica", 12), 150)

    def test_words_are_preserved_in_order(self):
        lines = shape_paragraph(TEXT, "Helvetica", 12, 150)
        self.assertEqual(" ".join(lines).split(), TEXT.split())

    def test_empty_text_gives_no_lines(self):
        self.assertEqual(shape_paragraph("", "Helvetica", 12, 200), [])

    def test_overlong_word_gets_its_own_line(self):
        lines = shape_paragraph("a incomprehensibilities b", "Helvetica", 12, 40)
        self.assertIn("incomprehensibilities", lines)

    def test_height_counts_lines(self):
        lines = shape_paragraph(TEXT, "Times-Roman", 10, 120)
        self.assertAlmostEqual(
            paragraph_height(TEXT, "Times-Roman", 10, 120, 12.0),
            len(lines) * 12.0,
        )


if __name__ == "__main__":
    unittest.main()
