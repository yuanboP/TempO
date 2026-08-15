import unittest

from thumbcraft.image import Image
from thumbcraft.resample import reduce_into


class ReduceIntoTest(unittest.TestCase):
    def test_average_of_quadrants(self):
        img = Image(2, 2, bytes([10, 20, 30, 40]))
        out = bytearray(1)
        reduce_into(img, 1, 1, out)
        self.assertEqual(out[0], 25)

    def test_uniform_stays_uniform(self):
        img = Image(9, 6, bytes([77] * 54))
        out = bytearray(6)
        reduce_into(img, 3, 2, out)
        self.assertEqual(bytes(out), bytes([77] * 6))

    def test_columns_average_independently(self):
        img = Image(4, 2, bytes([0, 0, 100, 100] * 2))
        out = bytearray(2)
        reduce_into(img, 2, 1, out)
        self.assertEqual(list(out), [0, 100])

    def test_rejects_small_buffer(self):
        img = Image(4, 4, bytes(16))
        with self.assertRaises(ValueError):
            reduce_into(img, 2, 2, bytearray(3))

    def test_rejects_upscale(self):
        img = Image(2, 2, bytes(4))
        with self.assertRaises(ValueError):
            reduce_into(img, 4, 4, bytearray(16))


if __name__ == "__main__":
    unittest.main()
