import unittest

from loomcraft.drafts import Draft
from loomcraft.report import form_counts, summary_lines


DRAFTS = [
    Draft("a", 4, (0, 1, 2, 3), (0,)),
    Draft("b", 4, (1, 2, 3, 0), (0,)),
    Draft("c", 4, (0, 0, 1, 1), (0,)),
]


class ReportTests(unittest.TestCase):
    def test_form_counts(self):
        counts = form_counts(DRAFTS)
        self.assertEqual(sorted(counts.values()), [1, 2])

    def test_summary_lines(self):
        lines = summary_lines(DRAFTS)
        self.assertEqual(len(lines), 3)
        self.assertIn("shared", lines[0])
        self.assertIn("unique", lines[2])

    def test_empty(self):
        self.assertEqual(summary_lines([]), [])


if __name__ == "__main__":
    unittest.main()
