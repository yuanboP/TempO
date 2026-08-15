import unittest

from thumbcraft.image import Image
from thumbcraft.preview import PreviewBuilder


class PreviewBuilderTest(unittest.TestCase):
    def test_strip_lays_frames_left_to_right(self):
        with PreviewBuilder(2) as builder:
            builder.add(Image(4, 4, bytes([10] * 16)))
            builder.add(Image(4, 4, bytes([30] * 16)))
            strip = builder.strip()
        self.assertEqual((strip.width, strip.height), (4, 2))
        self.assertEqual(strip.pixels, bytes([10, 10, 30, 30] * 2))

    def test_empty_strip(self):
        with PreviewBuilder(4) as builder:
            self.assertEqual(builder.strip(), Image(0, 0, b""))

    def test_mixed_shapes_top_aligned(self):
        with PreviewBuilder(2) as builder:
            builder.add(Image(4, 4, bytes([50] * 16)))
            builder.add(Image(4, 2, bytes([90] * 8)))
            strip = builder.strip()
        self.assertEqual((strip.width, strip.height), (4, 2))
        self.assertEqual(strip.pixels, bytes([50, 50, 90, 90, 50, 50, 0, 0]))


if __name__ == "__main__":
    unittest.main()
