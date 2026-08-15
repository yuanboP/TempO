import unittest

from thumbcraft import codec
from thumbcraft.image import Image


class CodecTest(unittest.TestCase):
    def test_roundtrip(self):
        img = Image(3, 2, bytes([1, 2, 3, 4, 5, 6]))
        self.assertEqual(codec.decode(codec.encode(img)), img)

    def test_rejects_wrong_magic(self):
        with self.assertRaises(ValueError):
            codec.decode(b"P6\n1 1\n255\nx")

    def test_rejects_truncated(self):
        with self.assertRaises(ValueError):
            codec.decode(b"P5\n2 2\n255\nab")


if __name__ == "__main__":
    unittest.main()
