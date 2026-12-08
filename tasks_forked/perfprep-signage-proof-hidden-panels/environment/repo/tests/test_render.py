import unittest

from signworks import render
from signworks.errors import MissingSlot, UnknownPanel, UnknownSheet

ROW = {
    "campus": "Kelso",
    "level": "3",
    "wing": "Maple",
    "room_range": "300-348",
    "code": "AN-7",
}


class RenderTest(unittest.TestCase):
    def test_render_sign(self):
        text = render.render_sign("atrium-north", ROW)
        lines = text.split("\n")
        self.assertEqual(lines[0].strip(), "KELSO")
        self.assertEqual(lines[1], "~" * 34)
        self.assertEqual(lines[2], "Level 3 - Maple Wing")
        self.assertTrue(lines[-1].endswith("ref AN-7"))
        self.assertEqual(len(lines[-1]), 34)

    def test_render_panel(self):
        text = render.render_panel("atrium-north", "body", ROW)
        self.assertEqual(text.split("\n"), ["Level 3 - Maple Wing", "Rooms 300-348"])

    def test_unknown_panel(self):
        with self.assertRaises(UnknownPanel):
            render.render_panel("atrium-north", "banner", ROW)

    def test_unknown_sheet(self):
        with self.assertRaises(UnknownSheet):
            render.render_sign("nowhere", ROW)

    def test_missing_slot(self):
        with self.assertRaises(MissingSlot):
            render.render_sign("atrium-north", {"campus": "Kelso"})


if __name__ == "__main__":
    unittest.main()
