import unittest

from stagecast.decode import FrameDecoder
from stagecast.frames import span
from tests.fixtures import LAYOUT, RECORDS


class DecodeTests(unittest.TestCase):
    def test_orders_by_stamp(self):
        frames = FrameDecoder(LAYOUT).decode(RECORDS)
        self.assertEqual([f.stamp for f in frames], [10, 20, 30])

    def test_places_aliases_in_the_right_slots(self):
        frames = FrameDecoder(LAYOUT).decode(RECORDS)
        self.assertEqual(frames[0].values[0], 1.4)
        self.assertEqual(frames[1].values[0], 1.6)
        self.assertEqual(frames[2].values[0], 1.9)
        self.assertEqual(frames[1].values[5], 1.5)

    def test_flags_and_span(self):
        frames = FrameDecoder(LAYOUT).decode(RECORDS)
        self.assertTrue(frames[1].suspect())
        self.assertFalse(frames[0].suspect())
        self.assertEqual(span(frames), (10, 30))

    def test_unknown_keys_are_dropped(self):
        decoder = FrameDecoder(LAYOUT)
        decoder.decode([{"stamp": 1, "conductivity": 5}])
        self.assertEqual(decoder.dropped, ["conductivity"])

    def test_missing_stamp(self):
        with self.assertRaises(ValueError):
            FrameDecoder(LAYOUT).decode([{"flow": 1.0}])


if __name__ == "__main__":
    unittest.main()
