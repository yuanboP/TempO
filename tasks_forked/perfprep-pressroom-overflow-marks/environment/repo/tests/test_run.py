import unittest

from pressroom import compose, marks, records, registry, report, run


def sample_records():
    return records.parse_manifest(
        [
            {"id": "R001", "lines": ["alpha"] * 10, "stock": "book"},
            {"id": "R002", "lines": ["beta"] * 80, "stock": "cover"},
            {"id": "R003", "lines": ["gamma"] * 4, "stock": "insert"},
            {"id": "R004", "lines": ["delta"] * 60, "stock": "book"},
        ]
    )


class RunTest(unittest.TestCase):
    def setUp(self):
        self.registry = registry.house_registry()
        self.run = run.open_run("trade", sample_records(), registry=self.registry)

    def test_signature(self):
        self.assertEqual(self.run.signature(), ("trade", "book", 4))

    def test_sheet_is_the_run_default_stock(self):
        self.assertEqual(self.run.sheet.stock, "book")
        self.assertEqual(self.run.sheet.sheet_id, "trade")

    def test_compose_all(self):
        pages = compose.compose_all(self.run)
        self.assertEqual([page["record"] for page in pages], ["R001", "R002", "R003", "R004"])
        self.assertEqual(pages[0]["used"], 10)

    def test_page_count(self):
        self.assertEqual(compose.page_count(self.run), 1 + 2 + 1 + 2)

    def test_widest(self):
        self.assertEqual(compose.widest(self.run), ("R002", 80))

    def test_stock_summary(self):
        rows = report.stock_summary(self.run)
        self.assertEqual([row["stock"] for row in rows], ["book", "cover", "insert"])
        self.assertEqual([row["records"] for row in rows], [2, 1, 1])
        self.assertEqual(rows[0]["capacity"], 54)
        self.assertEqual(rows[1]["capacity"], 45)

    def test_line_totals(self):
        self.assertEqual(report.line_totals(self.run), {"book": 70, "cover": 80, "insert": 4})

    def test_marks(self):
        self.assertEqual(len(marks.trim_marks(self.run)), 4)
        self.assertEqual(len(marks.fold_marks(self.run)), 2)
        self.assertEqual(len(marks.baseline_marks(self.run)), 54)

    def test_registry_lookup(self):
        self.assertEqual(self.registry.ids(), ["base", "pocket", "trade"])
        self.assertEqual(self.registry.extends("pocket"), "trade")
        with self.assertRaises(KeyError):
            self.registry.source("missing")

    def test_bad_stock_rejected(self):
        with self.assertRaises(ValueError):
            records.Record("R900", ["x"], "foil")


if __name__ == "__main__":
    unittest.main()
