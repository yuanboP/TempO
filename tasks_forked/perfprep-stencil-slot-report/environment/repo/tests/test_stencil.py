import unittest

import stencil
from stencil import grammar


class ParseTests(unittest.TestCase):
    def test_slot_with_fallback(self):
        node = grammar.parse_layout("a {b|c} d")
        kinds = [type(n).__name__ for n in node.children]
        self.assertEqual(kinds, ["Text", "Slot", "Text"])
        self.assertEqual(node.children[1].key, "b")
        self.assertEqual(node.children[1].fallback, "c")

    def test_nested_groups(self):
        node = grammar.parse_layout("[each rows]{x}[when flag]{y}[/when][/each]")
        keys = grammar.placeholder_names("[each rows]{x}[when flag]{y}[/when][/each]")
        self.assertEqual(keys, ["flag", "rows", "x", "y"])
        self.assertEqual(node.children[0].kind, "each")

    def test_unclosed_group(self):
        with self.assertRaises(grammar.LayoutError):
            grammar.parse_layout("[when a]oops")

    def test_stray_close(self):
        with self.assertRaises(grammar.LayoutError):
            grammar.parse_layout("nope[/each]")

    def test_blank_source(self):
        self.assertEqual(grammar.placeholder_names(""), [])

    def test_runs_of_blanks_fold(self):
        node = grammar.parse_layout("a    b")
        self.assertEqual(node.children[0].value, "a b")


class PressTests(unittest.TestCase):
    def setUp(self):
        self.press = stencil.standard_press()

    def test_prints_slots_and_fallbacks(self):
        out = self.press.print_label("bay_tag", {"bay": "12"})
        self.assertIn("BAY 12", out)
        self.assertIn("LOT --", out)
        self.assertIn("handler unassigned", out)

    def test_when_group_is_skipped(self):
        out = self.press.print_label("bay_tag", {"bay": "12"})
        self.assertNotIn("HAZMAT", out)

    def test_when_group_is_kept(self):
        out = self.press.print_label("bay_tag", {"bay": "12", "hazmat": True})
        self.assertIn("HAZMAT UN0000", out)

    def test_each_group_repeats(self):
        out = self.press.print_label(
            "pick_slip",
            {
                "slip_no": "9",
                "cartons": [{"carton_id": "A1", "qty": 3}, {"carton_id": "B2", "chilled": True}],
            },
        )
        self.assertIn("A1 x3", out)
        self.assertIn("B2 x1 COLD", out)

    def test_width_and_depth(self):
        bindings = {"bay": "12", "lot": "77"}
        self.assertEqual(self.press.width("bay_tag", bindings), len("handler unassigned"))
        self.assertEqual(self.press.depth("bay_tag", bindings), 2)

    def test_fallbacks(self):
        self.assertEqual(
            self.press.fallbacks("bay_tag"),
            {"lot": "--", "un_code": "UN0000", "handler": "unassigned"},
        )

    def test_group_kinds(self):
        self.assertEqual(self.press.group_kinds("return_note"), {"inspected": "when", "faults": "each"})

    def test_plate_is_stable(self):
        self.assertIs(self.press.plate("bay_tag"), self.press.plate("bay_tag"))

    def test_forget(self):
        first = self.press.plate("bay_tag")
        self.press.forget("bay_tag")
        self.assertIsNot(first, self.press.plate("bay_tag"))

    def test_unknown_plate(self):
        with self.assertRaises(stencil.UnknownPlate):
            self.press.print_label("nope", {})


class ValidateTests(unittest.TestCase):
    def test_reserved_key(self):
        self.assertTrue(stencil.check_plate("{self}"))

    def test_shipped_plates_are_clean(self):
        self.assertEqual(stencil.check_library(stencil.standard_library()), {})

    def test_unparsable_plate(self):
        self.assertTrue(stencil.check_plate("[when a]"))


if __name__ == "__main__":
    unittest.main()
