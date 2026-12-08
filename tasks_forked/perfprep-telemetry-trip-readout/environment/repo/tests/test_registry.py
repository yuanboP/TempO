import unittest

from sonde.frames import Frame
from sonde.layout import Channel
from sonde.registry import DuplicateTool, ToolRegistry, UnknownChannel
from sonde.report import pass_header, slot_table, trip_counts

CHANNELS = [
    Channel("gamma_total", "G001", 2, 0.25),
    Channel("tension", "T001", 1, 1.0),
    Channel("resistivity", "R001", 4, 0.001),
]


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.reg = ToolRegistry()

    def test_declare_normalises_trips(self):
        self.reg.declare("combo", CHANNELS, ["G001", "tension"])
        self.assertEqual(self.reg.trips("combo"), ("gamma_total", "tension"))
        self.assertIn("combo", self.reg)
        self.assertEqual(len(self.reg), 1)

    def test_declare_returns_tool(self):
        tool = self.reg.declare("combo", CHANNELS)
        self.assertEqual(tool.frame_width, 8)
        self.assertIs(self.reg.get("combo"), tool)

    def test_duplicate(self):
        self.reg.declare("combo", CHANNELS)
        with self.assertRaises(DuplicateTool):
            self.reg.declare("combo", CHANNELS)

    def test_unknown_trip(self):
        with self.assertRaises(UnknownChannel):
            self.reg.declare("combo", CHANNELS, ["porosity"])

    def test_names(self):
        self.reg.declare("b", CHANNELS)
        self.reg.declare("a", CHANNELS)
        self.assertEqual(self.reg.names(), ["a", "b"])


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.tool = ToolRegistry().declare("combo", CHANNELS)

    def test_slot_table(self):
        text = slot_table(self.tool, ["G001", "resistivity"])
        lines = text.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("gamma_total"))
        self.assertIn("@  0", lines[1])

    def test_pass_header(self):
        frames = [Frame(10.0, "", b""), Frame(11.0, "G001", b"")]
        text = pass_header(self.tool, frames)
        self.assertIn("combo", text)
        self.assertIn("2 frames", text)
        self.assertIn("10.0 to 11.0", text)

    def test_trip_counts(self):
        frames = [Frame(1.0, "", b""), Frame(2.0, "G001", b""), Frame(3.0, "G001", b"")]
        self.assertEqual(trip_counts(frames), {"G001": 2})


if __name__ == "__main__":
    unittest.main()
