import unittest

from quire.content import centered_text_op, escape_text, right_aligned_text_op, text_op
from quire.metrics import width_of


class ContentOpsTests(unittest.TestCase):
    def test_escape_parens_and_backslash(self):
        self.assertEqual(escape_text("a(b)c"), "a\\(b\\)c")
        self.assertEqual(escape_text("a\\b"), "a\\\\b")

    def test_text_op_format(self):
        self.assertEqual(
            text_op("Hi", "Helvetica", 12, 72, 700),
            "BT /Helvetica 12 Tf 72 700 Td (Hi) Tj ET",
        )

    def test_centered_text_op_centers(self):
        op = centered_text_op("Title", "Helvetica", 18, 0, 595.28, 800)
        x = float(op.split()[4])
        self.assertAlmostEqual(
            x + width_of("Title", "Helvetica", 18) / 2.0,
            595.28 / 2.0,
            places=2,
        )

    def test_right_aligned_text_op_ends_at_edge(self):
        op = right_aligned_text_op("total", "Times-Roman", 10, 400, 120)
        x = float(op.split()[4])
        self.assertAlmostEqual(x + width_of("total", "Times-Roman", 10), 400.0, places=2)


if __name__ == "__main__":
    unittest.main()
