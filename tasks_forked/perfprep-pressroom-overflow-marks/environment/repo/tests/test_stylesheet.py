import unittest

from pressroom import library, stylesheet


class CompileTest(unittest.TestCase):
    def test_inheritance_chain_merges_parents(self):
        sheet = stylesheet.compile_sheet("pocket", library.sources(), "book")
        self.assertEqual(sheet.block("body")["width"], 58)
        self.assertEqual(sheet.block("margin")["width"], 8)
        self.assertEqual(sheet.block("folio")["leading"], 10)

    def test_stock_trims_geometry(self):
        sources = library.sources()
        book = stylesheet.compile_sheet("trade", sources, "book")
        cover = stylesheet.compile_sheet("trade", sources, "cover")
        self.assertEqual(cover.block("body")["height"], book.block("body")["height"] - 60)
        self.assertEqual(cover.block("body")["leading"], book.block("body")["leading"] + 1)

    def test_capacity_and_measure(self):
        sheet = stylesheet.compile_sheet("trade", library.sources(), "book")
        self.assertEqual(sheet.capacity("body"), 54)
        self.assertEqual(sheet.measure("body", ["a", "b"]), 2)
        long_line = "x" * 200
        self.assertEqual(sheet.measure("body", [long_line]), 4)

    def test_unknown_sheet_and_stock(self):
        with self.assertRaises(KeyError):
            stylesheet.compile_sheet("nope", library.sources(), "book")
        with self.assertRaises(ValueError):
            stylesheet.compile_sheet("trade", library.sources(), "foil")

    def test_cycle_detected(self):
        sources = {"a": {"extends": "b"}, "b": {"extends": "a"}}
        with self.assertRaises(ValueError):
            stylesheet.compile_sheet("a", sources, "book")


if __name__ == "__main__":
    unittest.main()
