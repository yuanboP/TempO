
import unittest

from waybill import Binding, MissingSlot, Template, index
from waybill.despatch import label, labels, satisfies
from waybill.preview import filled, slot_value, unbound


def bindings():
    return [Binding("X-Consignee", "Ada"),
            Binding("wb-town", "Bath"),
            Binding(" META-Ref ", "R-1"),
            Binding("x-consignee", "ignored")]


def template():
    return Template("card", "To {consignee} of {town} re {ref}")


class TestBinding(unittest.TestCase):
    def test_key_is_normalised(self):
        self.assertEqual(Binding("X-Consignee", "v").key, "consignee")
        self.assertEqual(Binding(" META-Ref ", "v").key, "ref")

    def test_index_first_wins(self):
        self.assertEqual(index(bindings())["consignee"], "Ada")


class TestTemplate(unittest.TestCase):
    def test_slots(self):
        self.assertEqual(template().slots, ["consignee", "town", "ref"])

    def test_render(self):
        self.assertEqual(template().render({"consignee": "Ada", "town": "Bath", "ref": "R-1"}),
                         "To Ada of Bath re R-1")

    def test_render_missing(self):
        with self.assertRaises(MissingSlot):
            template().render({"consignee": "Ada"})


class TestDespatch(unittest.TestCase):
    def test_label(self):
        self.assertEqual(label(template(), bindings()), "To Ada of Bath re R-1")

    def test_labels(self):
        self.assertEqual(len(labels([template(), template()], bindings())), 2)

    def test_satisfies(self):
        self.assertTrue(satisfies(template(), bindings()))
        self.assertFalse(satisfies(template(), bindings()[:1]))


class TestPreview(unittest.TestCase):
    def test_slot_value(self):
        self.assertEqual(slot_value(bindings(), "town"), "Bath")

    def test_slot_value_missing(self):
        with self.assertRaises(MissingSlot):
            slot_value(bindings(), "ghost")

    def test_filled(self):
        self.assertEqual(filled(template(), bindings(), "ref"), "R-1")

    def test_filled_unknown_slot(self):
        with self.assertRaises(MissingSlot):
            filled(template(), bindings(), "ghost")

    def test_unbound(self):
        self.assertEqual(unbound(template(), bindings()[:1]), ["town", "ref"])


if __name__ == "__main__":
    unittest.main()
