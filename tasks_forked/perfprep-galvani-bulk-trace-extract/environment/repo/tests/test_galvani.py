
import unittest

from galvani import Frame, MissingChannel
from galvani.extract import first, present, scan_for
from galvani.sampler import sample, sample_all


def frame():
    return Frame([("volts", 1.0), ("amps", 0.2), ("volts", 1.4),
                  ("temp", 31.0), ("amps", 0.25)])


class TestFrame(unittest.TestCase):
    def test_channel(self):
        self.assertEqual(frame().channel("volts"), [1.0, 1.4])

    def test_missing(self):
        with self.assertRaises(MissingChannel):
            frame().channel("nope")

    def test_channels_and_len(self):
        self.assertEqual(sorted(frame().channels()), ["amps", "temp", "volts"])
        self.assertEqual(len(frame()), 5)


class TestSampler(unittest.TestCase):
    def test_sample(self):
        self.assertEqual(sample(frame(), ["volts", "temp"]), {"volts": 1.4, "temp": 31.0})

    def test_sample_skips_absent(self):
        self.assertEqual(sample(frame(), ["ghost"]), {})

    def test_sample_all(self):
        self.assertEqual(sample_all(frame())["amps"], 0.25)


class TestExtract(unittest.TestCase):
    def test_scan_for(self):
        self.assertEqual(scan_for(frame(), "volts"), 1.0)

    def test_scan_missing(self):
        with self.assertRaises(MissingChannel):
            scan_for(frame(), "ghost")

    def test_first_default(self):
        self.assertIsNone(first(frame(), "ghost"))

    def test_present(self):
        self.assertEqual(present(frame(), ["volts", "ghost"]), ["volts"])


if __name__ == "__main__":
    unittest.main()
