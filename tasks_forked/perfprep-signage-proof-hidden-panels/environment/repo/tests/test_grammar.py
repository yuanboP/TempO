import unittest

from signworks import grammar
from signworks.errors import StencilSyntaxError

SAMPLE = '\n'.join([
    'sheet "Sample"',
    '# a comment',
    'panel top width=20',
    '  line "{who} here" case=upper',
    '  rule glyph=.',
    'panel bottom',
    '  line "plain"',
])


class ParseTest(unittest.TestCase):
    def test_panels_in_order(self):
        sheet = grammar.parse_stencil(SAMPLE)
        self.assertEqual(sheet.title, "Sample")
        self.assertEqual([p.name for p in sheet.panels], ["top", "bottom"])

    def test_attrs_and_slots(self):
        sheet = grammar.parse_stencil(SAMPLE)
        top = sheet.panels[0]
        self.assertEqual(top.attrs["width"], "20")
        self.assertEqual(top.items[0].slots, ("who",))
        self.assertEqual(top.items[1].attrs["glyph"], ".")

    def test_slot_names(self):
        self.assertEqual(grammar.slot_names(grammar.parse_stencil(SAMPLE)), ("who",))

    def test_line_outside_panel(self):
        with self.assertRaises(StencilSyntaxError):
            grammar.parse_stencil('line "stray"')

    def test_unknown_directive(self):
        with self.assertRaises(StencilSyntaxError):
            grammar.parse_stencil("badge blue")

    def test_duplicate_panel(self):
        text = 'panel a\n  line "x"\npanel a\n  line "y"'
        with self.assertRaises(StencilSyntaxError):
            grammar.parse_stencil(text)


if __name__ == "__main__":
    unittest.main()
