import unittest

from tests.fixtures import frames, small_harness

from loomcraft import FrameReader, Loom, Mill, UnknownSlot


class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.reader = FrameReader(small_harness())
        self.frames = frames(4)

    def test_read_one(self):
        cloth = self.reader.read(self.frames[0])
        self.assertEqual(cloth.pick, 1)
        self.assertEqual(cloth["warp"], 5.0)
        self.assertEqual(cloth["speed"], 80.0)
        self.assertEqual(cloth["temp"], 20.0)

    def test_read_all(self):
        self.assertEqual(len(self.reader.read_all(self.frames)), 4)

    def test_channel(self):
        readings = self.reader.channel("reed_speed", self.frames)
        self.assertEqual(readings[0], (1, 80.0))
        self.assertEqual(readings[-1], (4, 86.0))

    def test_channel_unknown(self):
        self.assertRaises(UnknownSlot, self.reader.channel, "nope", self.frames)

    def test_span(self):
        rows = self.reader.span(["warp_tension", "cloth_temp"], self.frames)
        self.assertEqual(rows[0], (5.0, 20.0))
        self.assertEqual(len(rows), 4)


class MillTest(unittest.TestCase):
    def test_shift_report(self):
        mill = Mill()
        mill.add(Loom("A", small_harness()))
        mill.add(Loom("B", small_harness()))
        report = mill.shift_report("warp_tension", {"A": frames(4), "B": frames(2)})
        self.assertEqual(report["A"], 5.75)
        self.assertEqual(report["B"], 5.25)

    def test_widest(self):
        mill = Mill([Loom("A", small_harness())])
        self.assertEqual(mill.widest().ident, "A")


if __name__ == "__main__":
    unittest.main()
