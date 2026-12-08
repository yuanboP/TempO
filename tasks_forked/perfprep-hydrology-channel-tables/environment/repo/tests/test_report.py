import unittest

from stagecast.access import read_channel, snapshot
from stagecast.decode import FrameDecoder
from stagecast.report import channel_names, extremes, latest_snapshot
from tests.fixtures import LAYOUT, RECORDS


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.frames = FrameDecoder(LAYOUT).decode(RECORDS)

    def test_channel_names(self):
        self.assertEqual(channel_names(LAYOUT)[0], "stage_m")
        self.assertEqual(len(channel_names(LAYOUT)), 6)

    def test_extremes_skips_suspect_frames(self):
        result = extremes(LAYOUT, self.frames, "level")
        self.assertEqual(result.label, "stage_m")
        self.assertEqual(result.low, 1.4)
        self.assertEqual(result.high, 1.9)
        self.assertEqual(result.low_stamp, 10)
        self.assertEqual(result.high_stamp, 30)

    def test_extremes_unknown_channel(self):
        self.assertIsNone(extremes(LAYOUT, self.frames, "conductivity"))

    def test_latest_snapshot(self):
        shot = latest_snapshot(LAYOUT, self.frames, ["flow", "batt"])
        self.assertEqual(shot, {"flow": 12.0, "batt": 12.6})
        self.assertEqual(latest_snapshot(LAYOUT, [], ["flow"]), {})

    def test_read_channel_and_snapshot(self):
        self.assertEqual(read_channel(LAYOUT, self.frames[0], "Stage Height"), 1.4)
        self.assertIsNone(read_channel(LAYOUT, self.frames[0], "conductivity"))
        self.assertEqual(len(snapshot(LAYOUT, self.frames[0])), 6)


if __name__ == "__main__":
    unittest.main()
