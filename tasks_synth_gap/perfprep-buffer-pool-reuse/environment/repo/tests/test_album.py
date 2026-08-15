import os
import tempfile
import unittest

from thumbcraft import codec
from thumbcraft.album import Album, from_dir
from thumbcraft.image import Image


class AlbumTest(unittest.TestCase):
    def test_iteration_preserves_order(self):
        first = Image(1, 1, bytes([1]))
        second = Image(1, 1, bytes([2]))
        album = Album("trip", [first, second])
        self.assertEqual(list(album), [first, second])

    def test_len(self):
        album = Album("empty")
        self.assertEqual(len(album), 0)
        album.add(Image(1, 1, bytes(1)))
        self.assertEqual(len(album), 1)

    def test_from_dir_sorted_by_name(self):
        with tempfile.TemporaryDirectory() as root:
            for name, value in [("b.pgm", 20), ("a.pgm", 10)]:
                with open(os.path.join(root, name), "wb") as fh:
                    fh.write(codec.encode(Image(1, 1, bytes([value]))))
            with open(os.path.join(root, "notes.txt"), "w") as fh:
                fh.write("skip me")
            album = from_dir(root)
        self.assertEqual([img.pixels[0] for img in album], [10, 20])


if __name__ == "__main__":
    unittest.main()
