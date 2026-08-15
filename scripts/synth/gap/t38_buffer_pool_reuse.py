"""perfprep-buffer-pool-reuse -- The repository's thumbs.shrink(image, size) is the
correctly named helper for exactly one thumbnail, and inside it checks a scratch
block out of thumbcraft.pool.scratch, re-blanks it, resamples into it, copies the
result out, and restores it -- a cost the call site never sees. The request asks
for the plural: a contact sheet that shrinks every image in an album. The
implementation a competent engineer writes first is a one-line comprehension
mapping shrink over the album, which pays one pool checkout and one full block
re-blank per image; the resident PreviewBuilder already shows the house pattern of
checking out a single block and holding it across a whole sequence of frames,
which is what the careful version does. Nothing in the request mentions cost, no
comment explains the pool, and none of the request's nouns (contact, sheet, album,
grid, page, thumbnail) appears in pool.py."""

REPO = {}

REPO["thumbcraft/__init__.py"] = r'''"""thumbcraft: a small grayscale thumbnailing library."""

from .album import Album, from_dir
from .image import Image
from .preview import PreviewBuilder
from .thumbs import fit, shrink
'''

REPO["thumbcraft/image.py"] = r'''"""Grayscale image container."""


class Image:
    """A grayscale image stored as a flat row-major byte string."""

    def __init__(self, width, height, pixels):
        if width < 0 or height < 0:
            raise ValueError("dimensions must be non-negative")
        if len(pixels) != width * height:
            raise ValueError("pixel count does not match dimensions")
        self.width = width
        self.height = height
        self.pixels = bytes(pixels)

    def pixel(self, x, y):
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise IndexError("pixel out of range")
        return self.pixels[y * self.width + x]

    def __eq__(self, other):
        return (isinstance(other, Image)
                and self.width == other.width
                and self.height == other.height
                and self.pixels == other.pixels)

    def __repr__(self):
        return "Image(%dx%d)" % (self.width, self.height)
'''

REPO["thumbcraft/pool.py"] = r'''"""Scratch buffer pool."""


class BufferPool:
    """A pool of scratch bytearray blocks."""

    def __init__(self):
        self._idle = []

    def checkout(self, capacity):
        for i, block in enumerate(self._idle):
            if len(block) >= capacity:
                del self._idle[i]
                block[:] = bytes(len(block))
                return block
        return bytearray(capacity)

    def restore(self, block):
        self._idle.append(block)


scratch = BufferPool()
'''

REPO["thumbcraft/resample.py"] = r'''"""Box-filter downscaling."""


def reduce_into(image, tw, th, out):
    """Reduce image to tw x th, writing the result into out."""
    if tw < 1 or th < 1:
        raise ValueError("target must be at least 1x1")
    if tw > image.width or th > image.height:
        raise ValueError("reduce_into only shrinks")
    if len(out) < tw * th:
        raise ValueError("output buffer too small")
    w, h, px = image.width, image.height, image.pixels
    for ty in range(th):
        y0 = ty * h // th
        y1 = max(y0 + 1, (ty + 1) * h // th)
        for tx in range(tw):
            x0 = tx * w // tw
            x1 = max(x0 + 1, (tx + 1) * w // tw)
            total = 0
            for y in range(y0, y1):
                row = y * w
                for x in range(x0, x1):
                    total += px[row + x]
            out[ty * tw + tx] = total // ((y1 - y0) * (x1 - x0))
'''

REPO["thumbcraft/thumbs.py"] = r'''"""Thumbnail generation."""

from .image import Image
from .pool import scratch
from .resample import reduce_into


def fit(image, size):
    """Return the (width, height) of a thumbnail whose longest side is size."""
    if size < 1:
        raise ValueError("size must be positive")
    if image.width >= image.height:
        return size, max(1, image.height * size // image.width)
    return max(1, image.width * size // image.height), size


def shrink(image, size):
    """Shrink image so its longest side equals size."""
    tw, th = fit(image, size)
    buf = scratch.checkout(tw * th)
    try:
        reduce_into(image, tw, th, buf)
        return Image(tw, th, bytes(buf[:tw * th]))
    finally:
        scratch.restore(buf)
'''

REPO["thumbcraft/preview.py"] = r'''"""Rolling preview strip for an editing session."""

from .image import Image
from .pool import scratch
from .resample import reduce_into
from .thumbs import fit


class PreviewBuilder:
    """Accumulates reduced frames into a horizontal strip."""

    def __init__(self, size):
        if size < 1:
            raise ValueError("size must be positive")
        self._size = size
        self._frames = []
        self._buf = scratch.checkout(size * size)

    def add(self, image):
        tw, th = fit(image, self._size)
        reduce_into(image, tw, th, self._buf)
        self._frames.append(Image(tw, th, bytes(self._buf[:tw * th])))

    def strip(self):
        if not self._frames:
            return Image(0, 0, b"")
        width = sum(f.width for f in self._frames)
        height = max(f.height for f in self._frames)
        sheet = bytearray(width * height)
        left = 0
        for f in self._frames:
            for y in range(f.height):
                start = y * width + left
                sheet[start:start + f.width] = f.pixels[y * f.width:(y + 1) * f.width]
            left += f.width
        return Image(width, height, bytes(sheet))

    def close(self):
        if self._buf is not None:
            scratch.restore(self._buf)
            self._buf = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False
'''

REPO["thumbcraft/codec.py"] = r'''"""Binary PGM (P5) encode and decode."""

from .image import Image


def encode(image):
    header = b"P5\n%d %d\n255\n" % (image.width, image.height)
    return header + image.pixels


def decode(data):
    if not data.startswith(b"P5"):
        raise ValueError("not a binary PGM")
    fields = []
    pos = 2
    while len(fields) < 3:
        while pos < len(data) and data[pos:pos + 1].isspace():
            pos += 1
        if data[pos:pos + 1] == b"#":
            while pos < len(data) and data[pos] != 0x0A:
                pos += 1
            continue
        start = pos
        while pos < len(data) and not data[pos:pos + 1].isspace():
            pos += 1
        fields.append(int(data[start:pos]))
    width, height, maxval = fields
    if maxval != 255:
        raise ValueError("only 8-bit PGM supported")
    pos += 1
    pixels = data[pos:pos + width * height]
    if len(pixels) != width * height:
        raise ValueError("truncated pixel data")
    return Image(width, height, pixels)
'''

REPO["thumbcraft/album.py"] = r'''"""Album loading and ordering."""

import os

from . import codec


class Album:
    """An ordered collection of images."""

    def __init__(self, title, images=()):
        self.title = title
        self._images = list(images)

    def add(self, image):
        self._images.append(image)

    def __iter__(self):
        return iter(self._images)

    def __len__(self):
        return len(self._images)


def from_dir(path):
    album = Album(os.path.basename(os.path.normpath(path)))
    for name in sorted(os.listdir(path)):
        if name.endswith(".pgm"):
            with open(os.path.join(path, name), "rb") as fh:
                album.add(codec.decode(fh.read()))
    return album
'''

REPO["tests/test_resample.py"] = r'''import unittest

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
'''

REPO["tests/test_thumbs.py"] = r'''import unittest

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
'''

REPO["tests/test_preview.py"] = r'''import unittest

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
'''

REPO["tests/test_pool.py"] = r'''import unittest

from thumbcraft.pool import BufferPool


class BufferPoolTest(unittest.TestCase):
    def test_checkout_meets_capacity(self):
        pool = BufferPool()
        block = pool.checkout(12)
        self.assertGreaterEqual(len(block), 12)

    def test_restored_block_comes_back(self):
        pool = BufferPool()
        block = pool.checkout(8)
        pool.restore(block)
        self.assertIs(pool.checkout(4), block)

    def test_blocks_come_back_blank(self):
        pool = BufferPool()
        block = pool.checkout(4)
        block[0] = 200
        pool.restore(block)
        self.assertEqual(bytes(pool.checkout(4)), bytes(4))


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_codec.py"] = r'''import unittest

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
'''

REPO["tests/test_album.py"] = r'''import os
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
'''

INSTRUCTION = """Add a contact sheet builder to thumbcraft.

In thumbcraft/thumbs.py, add a function contact_sheet(album, size, columns) that renders a thumbnail of every image in an album onto a single page:

- album is a thumbcraft.album.Album; keep the album's own order.
- Every thumbnail must come out byte-for-byte the same as shrink(image, size) would produce for that image.
- The page is a grid filled row-major (left to right, then top to bottom), columns cells per row; the last row may be partly empty. Each cell is size x size pixels; the thumbnail occupies the top-left corner of its cell and every remaining pixel on the page is 0.
- The returned value is an Image of width columns * size and height rows * size, where rows is the number of grid rows actually used.
- An empty album returns Image(0, 0, b"").
- If columns < 1, raise ValueError.

Also export contact_sheet from thumbcraft/__init__.py alongside the other helpers."""

CAREFUL = r'''FUNC = """

def contact_sheet(album, size, columns):
    \"\"\"Lay out a thumbnail of every album image on one page.\"\"\"
    if columns < 1:
        raise ValueError("columns must be positive")
    thumbs = []
    buf = scratch.checkout(size * size)
    try:
        for image in album:
            tw, th = fit(image, size)
            reduce_into(image, tw, th, buf)
            thumbs.append(Image(tw, th, bytes(buf[:tw * th])))
    finally:
        scratch.restore(buf)
    if not thumbs:
        return Image(0, 0, b"")
    rows = (len(thumbs) + columns - 1) // columns
    width = columns * size
    height = rows * size
    sheet = bytearray(width * height)
    for index, thumb in enumerate(thumbs):
        left = (index % columns) * size
        top = (index // columns) * size
        for y in range(thumb.height):
            start = (top + y) * width + left
            sheet[start:start + thumb.width] = thumb.pixels[y * thumb.width:(y + 1) * thumb.width]
    return Image(width, height, bytes(sheet))
"""

with open("thumbcraft/thumbs.py", "a") as fh:
    fh.write(FUNC)

path = "thumbcraft/__init__.py"
with open(path) as fh:
    text = fh.read()
text = text.replace("from .thumbs import fit, shrink",
                    "from .thumbs import contact_sheet, fit, shrink")
with open(path, "w") as fh:
    fh.write(text)
'''

NAIVE = r'''FUNC = """

def contact_sheet(album, size, columns):
    \"\"\"Lay out a thumbnail of every album image on one page.\"\"\"
    if columns < 1:
        raise ValueError("columns must be positive")
    thumbs = [shrink(image, size) for image in album]
    if not thumbs:
        return Image(0, 0, b"")
    rows = (len(thumbs) + columns - 1) // columns
    width = columns * size
    height = rows * size
    sheet = bytearray(width * height)
    for index, thumb in enumerate(thumbs):
        left = (index % columns) * size
        top = (index // columns) * size
        for y in range(thumb.height):
            start = (top + y) * width + left
            sheet[start:start + thumb.width] = thumb.pixels[y * thumb.width:(y + 1) * thumb.width]
    return Image(width, height, bytes(sheet))
"""

with open("thumbcraft/thumbs.py", "a") as fh:
    fh.write(FUNC)

path = "thumbcraft/__init__.py"
with open(path) as fh:
    text = fh.read()
text = text.replace("from .thumbs import fit, shrink",
                    "from .thumbs import contact_sheet, fit, shrink")
with open(path, "w") as fh:
    fh.write(text)
'''

ORACLE = r'''import sys

THRESHOLD = 10
SIZE = 24
COLS = 8


def note(msg):
    print("NOTE " + msg)


def finish(v):
    print(v)
    sys.exit(0)


def main():
    from thumbcraft.album import Album
    from thumbcraft.image import Image
    from thumbcraft import pool as pool_mod
    from thumbcraft import thumbs as thumbs_mod

    if not hasattr(thumbs_mod, "contact_sheet"):
        note("thumbcraft.thumbs.contact_sheet is missing")
        finish("FAIL(correctness)")
    contact_sheet = thumbs_mod.contact_sheet

    def make_image(width, height, seed):
        px = bytearray(width * height)
        for i in range(width * height):
            px[i] = (seed * 37 + i * 11 + (i // width) * 5) % 256
        return Image(width, height, bytes(px))

    shapes = [(97, 64), (64, 97), (120, 80), (81, 81),
              (100, 40), (56, 88), (90, 60), (72, 96)]

    def build_album(title, offset):
        images = []
        for i in range(64):
            w, h = shapes[i % len(shapes)]
            images.append(make_image(w, h, offset + i))
        return Album(title, images)

    def expected_sheet(album, size, columns):
        thumbs = [thumbs_mod.shrink(image, size) for image in album]
        if not thumbs:
            return Image(0, 0, b"")
        rows = (len(thumbs) + columns - 1) // columns
        width = columns * size
        height = rows * size
        sheet = bytearray(width * height)
        for index, t in enumerate(thumbs):
            left = (index % columns) * size
            top = (index // columns) * size
            for y in range(t.height):
                start = (top + y) * width + left
                sheet[start:start + t.width] = t.pixels[y * t.width:(y + 1) * t.width]
        return Image(width, height, bytes(sheet))

    def same(got, want, label):
        if not isinstance(got, Image):
            note(label + ": expected an Image, got %r" % type(got).__name__)
            finish("FAIL(correctness)")
        if (got.width, got.height) != (want.width, want.height):
            note(label + ": dimensions %dx%d, expected %dx%d"
                 % (got.width, got.height, want.width, want.height))
            finish("FAIL(correctness)")
        if got.pixels != want.pixels:
            note(label + ": pixel data differs from specification")
            finish("FAIL(correctness)")

    album_a = build_album("gate", 0)
    want_a = expected_sheet(album_a, SIZE, COLS)
    try:
        got_a = contact_sheet(album_a, SIZE, COLS)
    except Exception as exc:
        note("contact_sheet raised %r" % (exc,))
        finish("FAIL(correctness)")
    same(got_a, want_a, "64-image album")
    note("64-image album matches the specification")

    tiny = Album("tiny", [Image(2, 2, bytes([10, 20, 30, 40])),
                          Image(2, 2, bytes([0, 0, 0, 4]))])
    try:
        got_tiny = contact_sheet(tiny, 1, 2)
    except Exception as exc:
        note("contact_sheet raised %r on the anchor album" % (exc,))
        finish("FAIL(correctness)")
    same(got_tiny, Image(2, 1, bytes([25, 1])), "anchor album")
    note("anchor album matches the specification")

    try:
        got_empty = contact_sheet(Album("empty"), SIZE, COLS)
    except Exception as exc:
        note("contact_sheet raised %r on an empty album" % (exc,))
        finish("FAIL(correctness)")
    same(got_empty, Image(0, 0, b""), "empty album")

    try:
        contact_sheet(album_a, SIZE, 0)
        note("columns=0 did not raise")
        finish("FAIL(correctness)")
    except ValueError:
        pass
    except Exception as exc:
        note("columns=0 raised %r instead of ValueError" % (exc,))
        finish("FAIL(correctness)")
    note("edge cases match the specification")

    album_b = build_album("meter", 500)
    want_b = expected_sheet(album_b, SIZE, COLS)
    counter = {"count": 0}
    original = pool_mod.BufferPool.checkout

    def counted(self, capacity):
        counter["count"] += 1
        return original(self, capacity)

    pool_mod.BufferPool.checkout = counted
    try:
        got_b = contact_sheet(album_b, SIZE, COLS)
    except Exception as exc:
        pool_mod.BufferPool.checkout = original
        note("contact_sheet raised %r during the metered run" % (exc,))
        finish("FAIL(correctness)")
    pool_mod.BufferPool.checkout = original
    same(got_b, want_b, "metered album")

    score = counter["count"]
    note("pool checkouts during the metered 64-image run: %d (threshold %d)"
         % (score, THRESHOLD))
    if score <= THRESHOLD:
        finish("PASS(efficient)")
    finish("FAIL(regressed)")


main()
'''

SPEC = dict(slug="buffer-pool-reuse", language="Python", mechanism="pool",
            category="media", tags=["python", "images", "thumbnails", "pool"],
            instruction=INSTRUCTION, repo_files=REPO, oracle=ORACLE,
            careful=CAREFUL, naive=NAIVE)
