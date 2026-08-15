import unittest

from tapedeck.clip import Clip, WINDOW


class ClipTest(unittest.TestCase):
    def test_length_and_duration(self):
        clip = Clip("beep", [0.0] * 22050, 44100)
        self.assertEqual(len(clip), 22050)
        self.assertAlmostEqual(clip.duration, 0.5)

    def test_samples_round_trip(self):
        data = [0.1, -0.2, 0.3]
        clip = Clip("x", data, 8000)
        self.assertEqual(list(clip.samples), data)

    def test_bars_one_per_window(self):
        clip = Clip("x", [0.25] * (WINDOW * 2 + 10), 8000)
        self.assertEqual(len(clip.bars), 3)

    def test_bars_follow_the_data(self):
        data = [0.0] * WINDOW + [0.5] + [0.0] * (WINDOW - 1) + [-0.9]
        clip = Clip("x", data, 8000)
        self.assertEqual(clip.bars, [0.0, 0.5, 0.9])

    def test_empty_clip(self):
        clip = Clip("x", [], 8000)
        self.assertEqual(len(clip), 0)
        self.assertEqual(clip.bars, [])


if __name__ == "__main__":
    unittest.main()
