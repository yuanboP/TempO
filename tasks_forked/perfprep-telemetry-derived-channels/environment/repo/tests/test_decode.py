import unittest

from sondelink import (
    Channel,
    FrameDecoder,
    FrameLayout,
    Group,
    ShortFrame,
    TrimTable,
    UnknownChannel,
    drift,
    parse_stream,
)

CAPTURE = """
# t, temp, rh, v0, v1
0, 2100, 450, 3700, 3690
1, 2120, 452, 3698, 3688
2, 2140, 449, 3695, 3684
"""


def layout():
    return FrameLayout(
        "mk4",
        [
            Channel("clock", "ms"),
            Group("env", [Channel("temp", "C", 0.01), Channel("rh", "pct", 0.1)]),
            Group("cell", [Channel("volt", "V", 0.001)], repeat=2),
        ],
    )


class DecodeTest(unittest.TestCase):
    def test_decode_all_channels(self):
        frames = parse_stream(CAPTURE)
        readings = FrameDecoder(layout()).decode(frames[0])
        self.assertEqual([r.name for r in readings],
                         ["clock", "env.temp", "env.rh", "cell0.volt", "cell1.volt"])
        self.assertAlmostEqual(readings[1].value, 21.0)
        self.assertEqual(readings[3].unit, "V")

    def test_select_order(self):
        frames = parse_stream(CAPTURE)
        decoder = FrameDecoder(layout(), select=["cell1.volt", "env.temp"])
        readings = decoder.decode(frames[1])
        self.assertEqual([r.name for r in readings], ["cell1.volt", "env.temp"])
        self.assertAlmostEqual(readings[0].value, 3.688)

    def test_select_unknown(self):
        with self.assertRaises(UnknownChannel):
            FrameDecoder(layout(), select=["env.dew"])

    def test_short_frame(self):
        with self.assertRaises(ShortFrame):
            FrameDecoder(layout()).decode((0, 1, 2))

    def test_decode_all(self):
        frames = parse_stream(CAPTURE)
        rows = FrameDecoder(layout(), select=["clock"]).decode_all(frames)
        self.assertEqual([r[0].value for r in rows], [0, 1, 2])


class CalibrateTest(unittest.TestCase):
    def test_trim(self):
        frames = parse_stream(CAPTURE)
        table = TrimTable(layout(), {"env.temp": -20})
        trimmed = table.apply_all(frames)
        readings = FrameDecoder(layout(), select=["env.temp"]).decode(trimmed[0])
        self.assertAlmostEqual(readings[0].value, 20.8)

    def test_trim_unknown(self):
        with self.assertRaises(UnknownChannel):
            TrimTable(layout(), {"nope": 1})

    def test_drift(self):
        frames = parse_stream(CAPTURE)
        self.assertEqual(drift(layout(), frames, "env.temp"), 40)


if __name__ == "__main__":
    unittest.main()
