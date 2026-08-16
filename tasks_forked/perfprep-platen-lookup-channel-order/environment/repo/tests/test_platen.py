
import unittest

from platen import Frame, Template, UnknownTemplate
from platen.layouts import derive, for_name, for_template
from platen.press import impose, sheet_area
from platen.proof import describe, fits, field_names
from platen.templates import register, names


def setup_templates():
    register(Template("invoice", Frame("page", 200, 300, [
        Frame("header", 180, 40), Frame("body", 180, 200, [Frame("total", 80, 20)]),
    ])))
    register(Template("label", Frame("page", 90, 50, [Frame("code", 80, 20)])))


setup_templates()


class TestLayouts(unittest.TestCase):
    def test_derive(self):
        layout = derive(Template("t", Frame("page", 10, 10, [Frame("a", 4, 4)])))
        self.assertEqual(layout.box("page"), (0, 0, 10, 10))
        self.assertEqual(layout.box("a"), (4, 4, 4, 4))

    def test_cached_per_template(self):
        self.assertIs(for_name("invoice"), for_name("invoice"))

    def test_unknown(self):
        with self.assertRaises(UnknownTemplate):
            for_name("nope")

    def test_area(self):
        self.assertGreater(sheet_area("invoice"), 0)


class TestPress(unittest.TestCase):
    def test_impose(self):
        out = impose("invoice", [{"header": "ACME", "total": "12.00"}])
        self.assertEqual(len(out), 1)
        self.assertIn("header", out[0])

    def test_impose_empty(self):
        self.assertEqual(impose("label", []), [])


class TestProof(unittest.TestCase):
    def test_describe(self):
        got = describe({"template": "invoice", "fields": ["header", "total"]})
        self.assertEqual(sorted(got), ["header", "total"])

    def test_fits(self):
        self.assertTrue(fits({"template": "label", "fields": ["code"]}))
        self.assertFalse(fits({"template": "label", "fields": ["code", "ghost"]}))

    def test_field_names(self):
        self.assertEqual(field_names({"template": "label", "fields": ["code"]}), ["code"])

    def test_registered(self):
        self.assertIn("invoice", names())


if __name__ == "__main__":
    unittest.main()
