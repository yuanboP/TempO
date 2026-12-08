import unittest

from tests.fixtures import small_harness, small_layout, small_pattern

from loomcraft import Field, Pattern, Harness, UnknownSlot, MismatchedUnit
from loomcraft import binding_map_for
from loomcraft.commission import check_pattern, describe_slot


class BindingMapTest(unittest.TestCase):
    def test_keys_are_slot_labels(self):
        bindings = binding_map_for(small_layout(), small_pattern())
        self.assertEqual(sorted(bindings), [
            "cloth_temp", "reed_speed", "shed_angle", "warp_tension", "weft_tension",
        ])

    def test_units_are_canonical(self):
        bindings = binding_map_for(small_layout(), small_pattern())
        self.assertEqual(bindings["weft_tension"].unit, "N")
        self.assertEqual(bindings["cloth_temp"].unit, "degC")

    def test_mismatched_unit_rejected(self):
        pattern = Pattern("bad", [Field("warp", "warp_tension", "rpm")])
        self.assertRaises(MismatchedUnit, binding_map_for, small_layout(), pattern)

    def test_missing_required_slot(self):
        pattern = Pattern("bad", [Field("selvedge", "selvedge_pull", "N")])
        self.assertRaises(UnknownSlot, binding_map_for, small_layout(), pattern)


class HarnessTest(unittest.TestCase):
    def test_bindings_need_ready(self):
        harness = Harness(small_layout(), small_pattern())
        self.assertRaises(RuntimeError, lambda: harness.bindings)
        harness.ensure_ready()
        self.assertEqual(harness.bindings["warp_tension"].field, "warp")

    def test_binding_for(self):
        harness = small_harness()
        self.assertEqual(harness.binding_for("reed_speed").field, "speed")
        self.assertRaises(UnknownSlot, harness.binding_for, "nope")

    def test_labels(self):
        self.assertEqual(small_harness().labels()[0], "warp_tension")


class CommissionTest(unittest.TestCase):
    def test_check_pattern_clean(self):
        self.assertEqual(check_pattern(small_harness()), [])

    def test_describe_slot(self):
        self.assertEqual(
            describe_slot(small_harness(), "cloth_temp"),
            "cloth_temp -> temp [degC] @4",
        )


if __name__ == "__main__":
    unittest.main()
