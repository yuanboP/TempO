import unittest

from tallyroom import reports
from tallyroom.codebook import Codebook
from tallyroom.table import ResponseTable


def wave():
    return ResponseTable(
        Codebook({"yeah": "yes", "nope": "no"}),
        {
            "attended": ["Yes", "no", "YES ", "Yeah", "Nope", "yes"],
            "region": ["North", "north", "South", "South", "North", "SOUTH"],
            "spend": [10, 4, 6, 20, 1, 9],
        },
    )


class ReportsTest(unittest.TestCase):
    def test_answer_counts(self):
        counts = reports.answer_counts(wave(), "attended")
        self.assertEqual([(c.label, c.responses) for c in counts], [("yes", 4), ("no", 2)])

    def test_crosstab(self):
        cells = reports.crosstab(wave(), "attended", "region")
        seen = {(c.row_label, c.column_label): c.responses for c in cells}
        self.assertEqual(seen[("yes", "north")], 1)
        self.assertEqual(seen[("yes", "south")], 3)
        self.assertEqual(seen[("no", "north")], 2)
        self.assertEqual(seen[("no", "south")], 0)

    def test_top_answers(self):
        top = reports.top_answers(wave(), "attended", limit=1)
        self.assertEqual(top[0].label, "yes")
        self.assertEqual(top[0].responses, 4)
        self.assertAlmostEqual(top[0].share, 4 / 6)

    def test_label_column(self):
        self.assertEqual(
            reports.label_column(wave(), "attended"),
            ["yes", "no", "yes", "yes", "no", "yes"],
        )

    def test_distinct_labels(self):
        self.assertEqual(reports.distinct_labels(wave(), "region"), ["north", "south"])


if __name__ == "__main__":
    unittest.main()
