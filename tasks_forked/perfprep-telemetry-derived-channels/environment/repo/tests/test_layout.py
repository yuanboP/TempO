import unittest

from sondelink import Channel, FrameLayout, Group, UnknownChannel, expand_groups


def sample():
    return FrameLayout(
        "mk4",
        [
            Channel("clock", "ms"),
            Group("env", [Channel("temp", "C", 0.01), Channel("rh", "pct", 0.1)]),
            Group("cell", [Channel("volt", "V", 0.001)], repeat=3),
        ],
    )


class LayoutTest(unittest.TestCase):
    def test_wire_order(self):
        names = [c.name for c in sample().channels]
        self.assertEqual(
            names,
            ["clock", "env.temp", "env.rh", "cell0.volt", "cell1.volt", "cell2.volt"],
        )

    def test_slot_of(self):
        layout = sample()
        self.assertEqual(layout.slot_of("cell2.volt"), 5)
        with self.assertRaises(UnknownChannel):
            layout.slot_of("cell9.volt")

    def test_index_matches_slot_of(self):
        layout = sample()
        for name, slot in layout.slot_index().items():
            self.assertEqual(layout.slot_of(name), slot)

    def test_channel_at(self):
        layout = sample()
        self.assertEqual(layout.channel_at(1).unit, "C")
        with self.assertRaises(IndexError):
            layout.channel_at(99)

    def test_add_reopens_layout(self):
        layout = sample()
        self.assertEqual(layout.width(), 6)
        layout.add(Channel("crc"))
        self.assertEqual(layout.width(), 7)
        self.assertEqual(layout.slot_index()["crc"], 6)

    def test_nested_groups(self):
        groups = [Group("bay", [Group("probe", [Channel("t")], repeat=2)], repeat=2)]
        names = [c.name for c in expand_groups(groups)]
        self.assertEqual(
            names, ["bay0.probe0.t", "bay0.probe1.t", "bay1.probe0.t", "bay1.probe1.t"]
        )

    def test_convert(self):
        self.assertAlmostEqual(Channel("x", "C", 0.5, 1.0).convert(4), 3.0)


if __name__ == "__main__":
    unittest.main()
