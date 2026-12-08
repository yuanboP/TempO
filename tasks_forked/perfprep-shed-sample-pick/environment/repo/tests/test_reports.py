import unittest

from shedmill.palette import hex_for, known_yarns
from shedmill.recipes import STOCK, TABBY
from shedmill.reports import colourway_chart, liftplan_chart, threading_chart
from shedmill.scan import inspect_recipe, threading_length
from shedmill.vault import DraftVault


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.vault = DraftVault()
        for name, source in STOCK.items():
            self.vault.catalog(name, source)

    def test_threading_chart_reads_the_vault(self):
        chart = threading_chart(self.vault, "herringbone")
        self.assertEqual(chart["title"], "herringbone")
        self.assertEqual(chart["shafts"], 4)
        self.assertEqual(chart["threading"][0], 1)
        self.assertEqual(chart["threading"][-1], 1)

    def test_liftplan_chart_covers_the_repeat(self):
        chart = liftplan_chart(self.vault, "tabby")
        self.assertEqual(chart["repeat"], 8)
        self.assertEqual(chart["picks"][0], [1])
        self.assertEqual(chart["picks"][1], [2])

    def test_colourway_chart(self):
        colours = colourway_chart(self.vault, "tabby")
        self.assertEqual(colours, ["cream", "navy"] * 4)

    def test_inspect_recipe_summarises_the_desk_copy(self):
        info = inspect_recipe(TABBY)
        self.assertEqual(info["title"], "tabby")
        self.assertEqual(info["ends"], 8)
        self.assertEqual(info["shafts"], 2)
        self.assertEqual(info["repeat"], 8)
        self.assertEqual(info["treadles"], [1, 2])
        self.assertEqual(threading_length(TABBY), 8)

    def test_palette_hex(self):
        self.assertTrue(hex_for("navy").startswith("#"))
        self.assertIn("madder", known_yarns())
        with self.assertRaises(KeyError):
            hex_for("not-a-yarn")


if __name__ == "__main__":
    unittest.main()
