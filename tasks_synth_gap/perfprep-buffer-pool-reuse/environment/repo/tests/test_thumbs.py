import unittest

from thumbcraft.image import Image
from thumbcraft.thumbs import fit, shrink


class FitTest(unittest.TestCase):
    def test_landscape(self):
        self.assertEqual(fit(Image(100, 50, bytes(5000)), 10), (10, 5))

    def test_portrait(self):
        self.assertEqual(fit(Image(50, 100, bytes(5000)), 10), (5, 10))

    def test_never_collapses(self):
        self.assertEqual(fit(Image(300, 2, bytes(600)), 6), (6, 1))

    def test_rejects_zero(self):
        with self.assertRaises(ValueError):
            fit(Image(10, 10, bytes(100)), 0)


class ShrinkTest(unittest.TestCase):
    def test_dimensions(self):
        thumb = shrink(Image(64, 48, bytes(64 * 48)), 16)
        self.assertEqual((thumb.width, thumb.height), (16, 12))

    def test_constant_content(self):
        thumb = shrink(Image(20, 20, bytes([9] * 400)), 5)
        self.assertEqual(thumb.pixels, bytes([9] * 25))

    def test_gradient_rows(self):
        img = Image(4, 4, bytes([0] * 8 + [200] * 8))
        thumb = shrink(img, 2)
        self.assertEqual(list(thumb.pixels), [0, 0, 200, 200])


if __name__ == "__main__":
    unittest.main()
