import unittest

from placard import layout


SRC = """
columns 2
text "Header"
rule
field title bold width=10
group care
  field notes width=20
  rule
end
"""


class LayoutTest(unittest.TestCase):
    def test_columns(self):
        self.assertEqual(layout.parse_sheet(SRC).columns, 2)

    def test_declared_fields(self):
        self.assertEqual(
            layout.parse_sheet(SRC).declared_fields(), ["title", "notes"]
        )

    def test_groups_and_rules(self):
        sheet = layout.parse_sheet(SRC)
        self.assertEqual(sheet.group_names(), ["care"])
        self.assertEqual(sheet.rule_count(), 2)

    def test_field_options(self):
        sheet = layout.parse_sheet(SRC)
        title = sheet.blocks[2]
        self.assertEqual(title.kind, "field")
        self.assertTrue(title.emphasis)
        self.assertEqual(title.width, 10)

    def test_unclosed_group(self):
        with self.assertRaises(layout.LayoutError):
            layout.parse_sheet("group care\n  field notes\n")

    def test_unterminated_caption(self):
        with self.assertRaises(layout.LayoutError):
            layout.parse_sheet('text "oops\n')

    def test_unknown_directive(self):
        with self.assertRaises(layout.LayoutError):
            layout.parse_sheet("shrug 3\n")

    def test_sheet_for(self):
        sheet = layout.sheet_for({"stock": "PLI-090", "values": {}})
        self.assertIn("gallery", sheet.declared_fields())


if __name__ == "__main__":
    unittest.main()
