"""perfprep-worker-pool-reuse -- v5.

`ImageService.resize(upload, size)` reads as one operation. It checks a decoder out
of the pool, decodes, scales and gives the decoder back, and a checkout taken while
every decoder is busy allocates a new one.

`session()` holds one decoder across a block of work, and convert.py -- the format
pipeline -- is what it is for.

The feature goes in thumbnails.py, which knows the service through `resize`.

The oracle counts checkouts, instrumented from outside.
"""
REPO = {}

REPO["imgsvc/__init__.py"] = '''
"""An image service."""

from .service import ImageService
from .pool import Decoder, DecoderPool, Raster

__all__ = ["ImageService", "Decoder", "DecoderPool", "Raster"]
'''

REPO["imgsvc/pool.py"] = '''
"""Decoders and the pool that holds them."""


class Raster:
    """A decoded image."""

    def __init__(self, width, height, seed=0):
        self.width = width
        self.height = height
        self.seed = seed

    def __eq__(self, other):
        return (isinstance(other, Raster) and self.width == other.width
                and self.height == other.height and self.seed == other.seed)

    def __repr__(self):
        return f"Raster({self.width}x{self.height})"


class Decoder:
    """Decodes uploads and scales the decoded raster."""

    def __init__(self, index):
        self.index = index
        self.scratch = [0] * 64
        self.decodes = 0

    def decode(self, upload):
        """Decode an upload into a raster."""
        self.decodes += 1
        return Raster(upload["width"], upload["height"], upload["seed"])

    def scale(self, raster, size):
        """Scale a raster to a square of the given size."""
        return Raster(size, size, raster.seed)


class DecoderPool:
    """A pool of decoders."""

    def __init__(self, size=2):
        self.idle = [Decoder(i) for i in range(size)]
        self.busy = []
        self.allocated = size

    def checkout(self):
        """Take a decoder, allocating one if none is idle."""
        if self.idle:
            decoder = self.idle.pop()
        else:
            self.allocated += 1
            decoder = Decoder(self.allocated)
        self.busy.append(decoder)
        return decoder

    def give_back(self, decoder):
        if decoder in self.busy:
            self.busy.remove(decoder)
        self.idle.append(decoder)


class Lease:
    """A decoder held for a block of work."""

    def __init__(self, pool):
        self.pool = pool
        self.decoder = None

    def __enter__(self):
        self.decoder = self.pool.checkout()
        return self.decoder

    def __exit__(self, *exc):
        self.pool.give_back(self.decoder)
        return False
'''

REPO["imgsvc/service.py"] = '''
"""The service."""

from .pool import DecoderPool, Lease


class ImageService:
    """Decodes and scales uploads."""

    def __init__(self, pool=None):
        self.pool = pool or DecoderPool()

    def resize(self, upload, size):
        """Decode an upload and scale it to one size."""
        decoder = self.pool.checkout()
        try:
            return decoder.scale(decoder.decode(upload), size)
        finally:
            self.pool.give_back(decoder)

    def session(self):
        """Hold one decoder for a block of work."""
        return Lease(self.pool)

    def dimensions(self, upload):
        """The size an upload decodes to."""
        with self.session() as decoder:
            raster = decoder.decode(upload)
            return (raster.width, raster.height)
'''

REPO["imgsvc/convert.py"] = '''
"""The format pipeline."""


def to_formats(service, upload, formats):
    """Decode once and emit one raster per format."""
    with service.session() as decoder:
        raster = decoder.decode(upload)
        return {name: decoder.scale(raster, size) for name, size in formats}


def preview(service, upload):
    """The one preview size the pipeline emits."""
    return to_formats(service, upload, [("preview", 320)])["preview"]
'''

REPO["imgsvc/thumbnails.py"] = '''
"""Thumbnails."""


def name_for(size):
    """The file name a thumbnail size gets."""
    return f"thumb-{size}.png"


def largest(sizes):
    """The biggest size in a set."""
    return max(sizes)


def is_square(raster):
    return raster.width == raster.height
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_service.py"] = '''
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
'''

INSTRUCTION = """
Add a thumbnail sheet.

`imgsvc.thumbnails` can already name a thumbnail file, pick the largest size in a
set and check that a raster is square. Add a function

    sheet(service, upload, sizes)

which returns a dict mapping each thumbnail file name, as `name_for` gives it, to
the raster of the upload scaled to that size.

Every size in the input gets an entry, and the raster for a size must equal what
`service.resize(upload, size)` returns for it. A repeated size contributes one
entry. An empty size list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: hold one decoder for the whole sheet."""

import pathlib

SRC = pathlib.Path("imgsvc/thumbnails.py")

ADDITION = \'\'\'

def sheet(service, upload, sizes):
    """Every requested thumbnail of one upload."""
    out = {}
    if not sizes:
        return out
    with service.session() as decoder:
        raster = decoder.decode(upload)
        for size in sizes:
            out[name_for(size)] = decoder.scale(raster, size)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: one size, one resize."""

import pathlib

SRC = pathlib.Path("imgsvc/thumbnails.py")

ADDITION = \'\'\'

def sheet(service, upload, sizes):
    """Every requested thumbnail of one upload."""
    return {name_for(size): service.resize(upload, size) for size in sizes}
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-worker-pool-reuse.

Functional gate: one entry per distinct size, named by name_for, each raster equal
to what resize gives; repeated sizes; the empty list.

Cost gate: pool checkouts, instrumented from outside.
"""

import sys

THRESHOLD = 8


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from imgsvc import DecoderPool, ImageService
    import imgsvc.thumbnails as thumbnails
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(thumbnails, "sheet"):
    emit("FAIL(correctness)", "imgsvc.thumbnails.sheet is not defined")

sheet = thumbnails.sheet

CALLS = {"checkout": 0}
_original_checkout = DecoderPool.checkout


def _counting_checkout(self):
    CALLS["checkout"] += 1
    return _original_checkout(self)


UPLOAD = {"width": 4000, "height": 3000, "seed": 11}
SIZES = [16, 24, 32, 48, 64, 96, 128, 192, 256, 320, 384, 512, 640, 768,
         1024, 1280, 1536, 2048, 16, 64]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
service2 = ImageService(DecoderPool(size=2))
DecoderPool.checkout = _counting_checkout
CALLS["checkout"] = 0
sheet(service2, UPLOAD, SIZES)
observed = CALLS["checkout"]
DecoderPool.checkout = _original_checkout

# ---------------------------------------------------------------- functional gate
service = ImageService()
try:
    got = sheet(service, UPLOAD, SIZES)
except Exception as exc:
    emit("FAIL(correctness)", f"sheet raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "sheet should return a dict")

distinct = []
for size in SIZES:
    if size not in distinct:
        distinct.append(size)
if set(got) != {thumbnails.name_for(size) for size in distinct}:
    emit("FAIL(correctness)", f"expected {len(distinct)} named entries, got {len(got)}")

reference = ImageService()
for size in distinct:
    want = reference.resize(UPLOAD, size)
    have = got[thumbnails.name_for(size)]
    if have != want:
        emit("FAIL(correctness)", f"size {size}: expected {want!r}, got {have!r}")

if sheet(ImageService(), UPLOAD, []) != {}:
    emit("FAIL(correctness)", "an empty size list should give an empty dict")

print(f"NOTE pool checkouts for a sheet of {len(SIZES)} sizes: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="worker-pool-reuse",
    language="Python",
    mechanism="pool",
    category="media-processing",
    tags=["python", "images", "pooling"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
