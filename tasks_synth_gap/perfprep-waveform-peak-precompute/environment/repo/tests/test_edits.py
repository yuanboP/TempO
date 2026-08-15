import unittest

from tapedeck.clip import Clip
from tapedeck import edits


class EditsTest(unittest.TestCase):
    def test_trim(self):
        clip = Clip("x", [0.1, 0.2, 0.3, 0.4], 8000)
        cut = edits.trim(clip, 1, 3)
        self.assertEqual(list(cut.samples), [0.2, 0.3])
        with self.assertRaises(ValueError):
            edits.trim(clip, 3, 1)
        with self.assertRaises(ValueError):
            edits.trim(clip, 0, 5)

    def test_gain(self):
        clip = Clip("x", [0.1, -0.2], 8000)
        louder = edits.gain(clip, 2.0)
        self.assertAlmostEqual(louder.samples[0], 0.2)
        self.assertAlmostEqual(louder.samples[1], -0.4)

    def test_fade_in(self):
        clip = Clip("x", [1.0, 1.0, 1.0, 1.0], 8000)
        faded = edits.fade_in(clip, 4)
        self.assertEqual(faded.samples, [0.0, 0.25, 0.5, 0.75])
        same = edits.fade_in(clip, 0)
        self.assertEqual(same.samples, clip.samples)

    def test_reverse(self):
        clip = Clip("x", [0.1, 0.2, 0.3], 8000)
        self.assertEqual(edits.reverse(clip).samples, [0.3, 0.2, 0.1])

    def test_concat(self):
        first = Clip("a", [0.1], 8000)
        second = Clip("b", [0.2], 8000)
        joined = edits.concat(first, second)
        self.assertEqual(joined.samples, [0.1, 0.2])
        other = Clip("c", [0.3], 44100)
        with self.assertRaises(ValueError):
            edits.concat(first, other)


if __name__ == "__main__":
    unittest.main()
