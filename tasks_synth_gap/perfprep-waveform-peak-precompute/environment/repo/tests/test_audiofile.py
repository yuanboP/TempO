import os
import tempfile
import unittest

from tapedeck.clip import Clip
from tapedeck import audiofile


class AudioFileTest(unittest.TestCase):
    def test_round_trip(self):
        clip = Clip("tone", [0.0, 0.5, -0.5, 0.25], 8000)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tone.wav")
            audiofile.write(path, clip)
            back = audiofile.read(path)
        self.assertEqual(back.rate, 8000)
        self.assertEqual(back.name, "tone")
        self.assertEqual(len(back), 4)
        for got, want in zip(back.samples, clip.samples):
            self.assertAlmostEqual(got, want, places=3)

    def test_write_clamps(self):
        clip = Clip("hot", [1.5, -1.5], 8000)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "hot.wav")
            audiofile.write(path, clip)
            back = audiofile.read(path)
        self.assertAlmostEqual(back.samples[0], 1.0, places=3)
        self.assertAlmostEqual(back.samples[1], -1.0, places=3)


if __name__ == "__main__":
    unittest.main()
