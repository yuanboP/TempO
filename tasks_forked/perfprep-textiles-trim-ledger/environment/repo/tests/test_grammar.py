import unittest

from ripstop import grammar

from fixtures import AWNING, TARP


class ScanTests(unittest.TestCase):
    def test_pieces_keep_declaration_order(self):
        sheet = grammar.parse_cutsheet(AWNING)
        self.assertEqual([p.name for p in sheet.pieces], ["panel", "gusset"])

    def test_repeat_multiplies_group_members(self):
        sheet = grammar.parse_cutsheet(AWNING)
        self.assertEqual(sheet.piece("panel").qty, 12)
        self.assertEqual(sheet.piece("gusset").qty, 18)

    def test_selvage_is_read(self):
        self.assertEqual(grammar.parse_cutsheet(TARP).selvage_mm, 10)

    def test_comments_and_blank_lines_are_ignored(self):
        sheet = grammar.parse_cutsheet(
            "\n# note\nselvage 8  # narrow\npiece a 100 x 200 qty 1\n"
        )
        self.assertEqual(sheet.selvage_mm, 8)
        self.assertEqual(len(sheet.pieces), 1)

    def test_unknown_directive_is_rejected(self):
        with self.assertRaises(grammar.CutsheetError):
            grammar.parse_cutsheet("selvage 8\nfold a 2\n")

    def test_group_must_name_declared_pieces(self):
        with self.assertRaises(grammar.CutsheetError):
            grammar.parse_cutsheet("selvage 8\ngroup g ghost\n")

    def test_selvage_is_required(self):
        with self.assertRaises(grammar.CutsheetError):
            grammar.parse_cutsheet("piece a 100 x 200 qty 1\n")

    def test_quantities_must_be_positive_numbers(self):
        with self.assertRaises(grammar.CutsheetError):
            grammar.parse_cutsheet("selvage 8\npiece a 100 x 200 qty 0\n")


if __name__ == "__main__":
    unittest.main()
