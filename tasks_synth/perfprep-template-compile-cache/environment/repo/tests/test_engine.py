
import unittest

from mini import render, Template, ParseError
from mini.engine import slots_of
from mini.registry import TemplateSet, render_named, render_rows
from mini.report import document, heading, joined, row_line


class TestRender(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(render("hello", {}), "hello")

    def test_slot(self):
        self.assertEqual(render("hi {{name}}!", {"name": "ada"}), "hi ada!")

    def test_missing_slot_is_empty(self):
        self.assertEqual(render("[{{nope}}]", {}), "[]")

    def test_unclosed(self):
        with self.assertRaises(ParseError):
            render("a {{b", {})

    def test_slots_of(self):
        self.assertEqual(slots_of("{{a}}-{{b}}"), ["a", "b"])


class TestRegistry(unittest.TestCase):
    def setUp(self):
        self.templates = TemplateSet()
        self.templates.load("row", "<td>{{value}}</td>")

    def test_named(self):
        self.assertEqual(render_named(self.templates, "row", {"value": 1}), "<td>1</td>")

    def test_rows(self):
        out = render_rows(self.templates, "row", [{"value": 1}, {"value": 2}])
        self.assertEqual(out, ["<td>1</td>", "<td>2</td>"])


class TestReport(unittest.TestCase):
    def test_heading(self):
        self.assertEqual(heading("  {{t}}  ", {"t": "Hi"}), "Hi")

    def test_joined(self):
        self.assertEqual(joined("{{c}}", {"c": "x"}, 3), "xxx")

    def test_row_line(self):
        self.assertEqual(row_line("<td>{{v}}</td>", {"v": 1}), "<td>1</td>")

    def test_document(self):
        self.assertEqual(document("{{t}}", "body", {"t": "T"}), "T\nbody")


if __name__ == "__main__":
    unittest.main()
