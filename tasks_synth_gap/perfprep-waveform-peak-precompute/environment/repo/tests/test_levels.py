import unittest

from tapedeck.clip import Clip
from tapedeck import levels


class LevelsTest(unittest.TestCase):
    def test_peak_between(self):
        clip = Clip("x", [0.0, 0.5, -1.0, 0.25], 8000)
        self.assertEqual(levels.peak_between(clip, 0, 4), 1.0)
        self.assertEqual(levels.peak_between(clip, 0, 2), 0.5)
        self.assertEqual(levels.peak_between(clip, 2, 2), 0.0)

    def test_rms_between(self):
        clip = Clip("x", [0.5, -0.5, 0.5, -0.5], 8000)
        self.assertAlmostEqual(levels.rms_between(clip, 0, 4), 0.5)
        self.assertEqual(levels.rms_between(clip, 1, 1), 0.0)

    def test_crest_between(self):
        clip = Clip("x", [0.5, -0.5], 8000)
        self.assertAlmostEqual(levels.crest_between(clip, 0, 2), 1.0)
        flat = Clip("x", [0.0, 0.0], 8000)
        self.assertEqual(levels.crest_between(flat, 0, 2), 0.0)


if __name__ == "__main__":
    unittest.main()
