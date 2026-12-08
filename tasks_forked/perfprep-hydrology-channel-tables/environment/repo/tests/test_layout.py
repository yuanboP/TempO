import unittest

from stagecast.layout import ChannelSpec, FrameLayout, LayoutError, normalise
from tests.fixtures import LAYOUT


class NormaliseTests(unittest.TestCase):
    def test_folds_case_space_and_separators(self):
        self.assertEqual(normalise("  Stage Height "), "stage_height")
        self.assertEqual(normalise("Water-Temp.C"), "water_temp_c")
        self.assertEqual(normalise("flow"), "flow")


class LayoutTests(unittest.TestCase):
    def test_slot_for_canonical_and_alias(self):
        self.assertEqual(LAYOUT.slot_for("stage_m"), 0)
        self.assertEqual(LAYOUT.slot_for("Stage Height"), 0)
        self.assertEqual(LAYOUT.slot_for("LEVEL"), 0)
        self.assertEqual(LAYOUT.slot_for("rain"), 5)

    def test_slot_for_unknown(self):
        self.assertIsNone(LAYOUT.slot_for("conductivity"))

    def test_slot_index_agrees_with_slot_for(self):
        for key, slot in LAYOUT.slot_index.items():
            self.assertEqual(LAYOUT.slot_for(key), slot)

    def test_spec_for(self):
        self.assertEqual(LAYOUT.spec_for("temp").name, "water_temp_c")
        self.assertIsNone(LAYOUT.spec_for("nope"))

    def test_width(self):
        self.assertEqual(LAYOUT.width(), 6)

    def test_duplicate_labels_rejected(self):
        with self.assertRaises(LayoutError):
            FrameLayout("X", (ChannelSpec("a", "u", ("b",)), ChannelSpec("B", "u")))


if __name__ == "__main__":
    unittest.main()
