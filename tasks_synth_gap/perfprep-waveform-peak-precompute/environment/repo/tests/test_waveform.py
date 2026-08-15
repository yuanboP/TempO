import unittest

from tapedeck.clip import Clip
from tapedeck import waveform


class WaveformTest(unittest.TestCase):
    def test_column_heights_scale(self):
        clip = Clip("x", [1.0] * 1024, 8000)
        self.assertEqual(waveform.column_heights(clip, 4, 8), [8, 8, 8, 8])

    def test_column_heights_empty_clip(self):
        clip = Clip("x", [], 8000)
        self.assertEqual(waveform.column_heights(clip, 4, 8), [0, 0, 0, 0])

    def test_ascii_strip_shape(self):
        clip = Clip("x", [0.5] * 4096, 8000)
        rows = waveform.ascii_strip(clip, width=16, height=4).split("\n")
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(len(row), 16)

    def test_bad_dimensions(self):
        clip = Clip("x", [0.5] * 100, 8000)
        with self.assertRaises(ValueError):
            waveform.column_heights(clip, 0, 8)
        with self.assertRaises(ValueError):
            waveform.column_heights(clip, 8, -1)


if __name__ == "__main__":
    unittest.main()
