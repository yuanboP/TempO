import unittest

from sonde.layout import Channel, ToolString, compute_codes, compute_slots, resolve_channel

CHANNELS = [
    Channel("gamma_total", "G001", 2, 0.25),
    Channel("tension", "T001", 1, 1.0),
    Channel("resistivity", "R001", 4, 0.001),
    Channel("cable_speed", "S001", 2, 0.5, signed=True),
]


class SlotTest(unittest.TestCase):
    def test_widest_first_packing(self):
        slots = compute_slots(CHANNELS)
        self.assertEqual(slots["resistivity"].offset, 0)
        self.assertEqual(slots["gamma_total"].offset, 4)
        self.assertEqual(slots["cable_speed"].offset, 6)
        self.assertEqual(slots["tension"].offset, 8)

    def test_slots_carry_calibration(self):
        slot = compute_slots(CHANNELS)["gamma_total"]
        self.assertEqual(slot.scale, 0.25)
        self.assertFalse(slot.signed)

    def test_codes(self):
        self.assertEqual(compute_codes(CHANNELS)["R001"], "resistivity")


class ToolStringTest(unittest.TestCase):
    def setUp(self):
        self.tool = ToolString("triple-combo", CHANNELS)

    def test_frame_width_is_padded(self):
        self.assertEqual(self.tool.frame_width, 12)

    def test_len_and_repr(self):
        self.assertEqual(len(self.tool), 4)
        self.assertIn("triple-combo", repr(self.tool))

    def test_slots_match_module_helper(self):
        self.assertEqual(self.tool.slots, compute_slots(CHANNELS))


class ResolveTest(unittest.TestCase):
    def test_by_name(self):
        name, slot = resolve_channel(CHANNELS, "tension")
        self.assertEqual(name, "tension")
        self.assertEqual(slot.width, 1)

    def test_by_code(self):
        name, slot = resolve_channel(CHANNELS, "S001")
        self.assertEqual(name, "cable_speed")
        self.assertTrue(slot.signed)

    def test_unknown(self):
        with self.assertRaises(KeyError):
            resolve_channel(CHANNELS, "nope")


if __name__ == "__main__":
    unittest.main()
