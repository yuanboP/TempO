import struct
import unittest

from sonde.calib import clamp_series, full_scale, resample, shift_zero
from sonde.decode import (channel_series, decode_frame, decode_pass, peek,
                          read_channel, unpack_slot)
from sonde.frames import Frame, pack_frame, split_pass
from sonde.layout import Channel, ToolString

CHANNELS = [
    Channel("gamma_total", "G001", 2, 0.25),
    Channel("tension", "T001", 1, 1.0),
    Channel("resistivity", "R001", 4, 0.001),
    Channel("cable_speed", "S001", 2, 0.5, signed=True),
]
TOOL = ToolString("triple-combo", CHANNELS)


def payload(res, gamma, speed, tension):
    return struct.pack(">IHhB", res, gamma, speed, tension) + b"\x00" * 3


class DecodeTest(unittest.TestCase):
    def setUp(self):
        self.buf = payload(2000, 400, -20, 33)

    def test_read_channel(self):
        self.assertAlmostEqual(read_channel(TOOL, self.buf, "gamma_total"), 100.0)
        self.assertAlmostEqual(read_channel(TOOL, self.buf, "resistivity"), 2.0)
        self.assertAlmostEqual(read_channel(TOOL, self.buf, "cable_speed"), -10.0)

    def test_decode_frame(self):
        readings = decode_frame(TOOL, self.buf)
        self.assertEqual(sorted(readings), sorted(c.name for c in CHANNELS))
        self.assertAlmostEqual(readings["tension"], 33.0)

    def test_peek_accepts_code(self):
        self.assertAlmostEqual(peek(TOOL, self.buf, "G001"), 100.0)
        self.assertAlmostEqual(peek(TOOL, self.buf, "gamma_total"), 100.0)

    def test_unpack_slot(self):
        self.assertAlmostEqual(unpack_slot(self.buf, TOOL.slots["tension"]), 33.0)


class PassTest(unittest.TestCase):
    def setUp(self):
        blob = b"".join([
            pack_frame(100.0, "", payload(1000, 400, 10, 5)),
            pack_frame(100.5, "G001", payload(1000, 800, 10, 6)),
            pack_frame(101.0, "tension", payload(1000, 200, 10, 7)),
        ])
        self.frames = split_pass(blob, TOOL.frame_width)

    def test_split_pass(self):
        self.assertEqual(len(self.frames), 3)
        self.assertEqual(self.frames[0].trip, "")
        self.assertEqual(self.frames[1].trip, "G001")
        self.assertAlmostEqual(self.frames[2].depth, 101.0)

    def test_decode_pass(self):
        rows = decode_pass(TOOL, self.frames)
        self.assertEqual(len(rows), 3)
        self.assertAlmostEqual(rows[1][1]["gamma_total"], 200.0)

    def test_channel_series(self):
        series = channel_series(TOOL, self.frames, "gamma_total")
        self.assertEqual([round(v, 3) for _d, v in series], [100.0, 200.0, 50.0])


class CalibTest(unittest.TestCase):
    def test_full_scale(self):
        low, high = full_scale(TOOL, "tension")
        self.assertEqual(low, 0.0)
        self.assertEqual(high, 255.0)
        low, high = full_scale(TOOL, "cable_speed")
        self.assertEqual(low, -16384.0)

    def test_clamp_series(self):
        out = clamp_series(TOOL, "tension", [(0.0, 900.0), (1.0, -5.0)])
        self.assertEqual(out, [(0.0, 255.0), (1.0, 0.0)])

    def test_shift_zero(self):
        out = shift_zero(TOOL, "gamma_total", [(0.0, 10.0)], 4)
        self.assertAlmostEqual(out[0][1], 11.0)

    def test_resample(self):
        out = resample([(0.1, 1), (0.4, 2), (1.2, 3), (1.9, 4)], 1.0)
        self.assertEqual(out, [(0.1, 1), (1.2, 3)])


if __name__ == "__main__":
    unittest.main()
