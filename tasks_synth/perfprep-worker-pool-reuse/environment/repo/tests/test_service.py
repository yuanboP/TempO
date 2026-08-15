
import unittest

from imgsvc import DecoderPool, ImageService, Raster
from imgsvc.convert import preview, to_formats
from imgsvc.thumbnails import is_square, largest, name_for

UPLOAD = {"width": 1600, "height": 900, "seed": 7}


class TestService(unittest.TestCase):
    def test_resize(self):
        self.assertEqual(ImageService().resize(UPLOAD, 64), Raster(64, 64, 7))

    def test_dimensions(self):
        self.assertEqual(ImageService().dimensions(UPLOAD), (1600, 900))

    def test_session_returns_the_decoder(self):
        service = ImageService(DecoderPool(size=1))
        with service.session() as decoder:
            decoder.decode(UPLOAD)
        self.assertEqual(len(service.pool.idle), 1)


class TestConvert(unittest.TestCase):
    def test_to_formats(self):
        out = to_formats(ImageService(), UPLOAD, [("small", 32), ("big", 512)])
        self.assertEqual(out["small"], Raster(32, 32, 7))
        self.assertEqual(out["big"], Raster(512, 512, 7))

    def test_preview(self):
        self.assertEqual(preview(ImageService(), UPLOAD), Raster(320, 320, 7))


class TestThumbnails(unittest.TestCase):
    def test_name_for(self):
        self.assertEqual(name_for(64), "thumb-64.png")

    def test_largest(self):
        self.assertEqual(largest([16, 128, 64]), 128)

    def test_is_square(self):
        self.assertTrue(is_square(Raster(8, 8)))


if __name__ == "__main__":
    unittest.main()
