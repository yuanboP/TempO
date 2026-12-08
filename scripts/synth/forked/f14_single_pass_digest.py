"""perfprep-drayage-consignment-seal -- forked from OkHttp's RequestBody.sha256().

The real regression, upstream: an OkHttp `RequestBody` writes itself to a sink, and the
library already routes bodies through sinks that observe the bytes as they pass -- that
is how content length is measured without holding the body. The feature asked for a
`sha256()` on `RequestBody`, and the obvious implementation buffered the whole body
into memory and hashed the buffer, holding megabytes for an answer a digesting sink
computes as the bytes go by.

What is kept: the contract. A payload writes itself to a sink; the package ships sinks
that observe bytes in flight; the existing size path uses one; a feature that
materialises the payload to answer the same kind of question copies every chunk.

What is replaced: no HTTP, no Okio, no Java. This is a freight package. A
`Consignment` writes its chunks to a sink; `CountingSink` and `SealSink` observe in
flight; the size path is the consumer.

The trap at the edit site: `materialise(consignment)` is already in the module being
edited and copies every chunk -- correctly, because `preview(consignment, n)` next to
it must hand back real bytes.

The oracle counts chunk copies, instrumented from outside.
"""
REPO = {}

REPO["drayage/__init__.py"] = '''
"""A freight consignment package."""

from .chunks import Chunk
from .consign import Consignment, ListConsignment, OneShot, Spent
from .sinks import CountingSink, SealSink, BufferSink, seal_of

__all__ = ["Chunk", "Consignment", "ListConsignment", "OneShot", "Spent",
           "CountingSink", "SealSink", "BufferSink", "seal_of"]
'''

REPO["drayage/chunks.py"] = '''
"""Chunks of a consignment."""


class Chunk:
    """A run of bytes on the wire.

    The payload is held privately; `bytes()` is how a caller takes a copy of it.
    """

    def __init__(self, payload):
        self._payload = bytes(payload)

    def bytes(self):
        """A copy of this chunk's bytes."""
        return bytes(self._payload)

    def width(self):
        return len(self._payload)

    def fold(self, acc):
        """Fold this chunk into a running accumulator without handing out a copy."""
        for byte in self._payload:
            acc = (acc * 131 + byte) % 4_294_967_291
        return acc
'''

REPO["drayage/sinks.py"] = '''
"""Sinks a consignment writes to."""


class CountingSink:
    """Measures a consignment as it goes by."""

    def __init__(self):
        self.width = 0
        self.chunks = 0

    def accept(self, chunk):
        self.width += chunk.width()
        self.chunks += 1


class SealSink:
    """Seals a consignment as it goes by."""

    def __init__(self):
        self.acc = 7

    def accept(self, chunk):
        self.acc = chunk.fold(self.acc)

    def seal(self):
        return f"{self.acc:08x}"


class BufferSink:
    """Holds a consignment."""

    def __init__(self):
        self.parts = []

    def accept(self, chunk):
        self.parts.append(chunk.bytes())

    def collected(self):
        return b"".join(self.parts)


def seal_of(payload):
    """The seal of a run of bytes already in hand."""
    acc = 7
    for byte in payload:
        acc = (acc * 131 + byte) % 4_294_967_291
    return f"{acc:08x}"
'''

REPO["drayage/consign.py"] = '''
"""Consignments."""

from .chunks import Chunk
from .sinks import CountingSink


class Spent(RuntimeError):
    """Raised when a one-shot consignment is written twice."""


class Consignment:
    """Something that writes itself to a sink."""

    def write_to(self, sink):
        raise NotImplementedError


class ListConsignment(Consignment):
    """A consignment held as a list of chunks."""

    def __init__(self, chunks):
        self.chunks = [c if isinstance(c, Chunk) else Chunk(c) for c in chunks]

    def write_to(self, sink):
        for chunk in self.chunks:
            sink.accept(chunk)


class OneShot(Consignment):
    """A consignment that may be written exactly once."""

    def __init__(self, chunks):
        self.chunks = [c if isinstance(c, Chunk) else Chunk(c) for c in chunks]
        self.written = False

    def write_to(self, sink):
        if self.written:
            raise Spent("this consignment has already been written")
        self.written = True
        for chunk in self.chunks:
            sink.accept(chunk)


def width_of(consignment):
    """How wide a consignment is."""
    sink = CountingSink()
    consignment.write_to(sink)
    return sink.width


def chunk_count(consignment):
    """How many chunks a consignment writes."""
    sink = CountingSink()
    consignment.write_to(sink)
    return sink.chunks
'''

REPO["drayage/checks.py"] = '''
"""Checks over a consignment."""

from .sinks import BufferSink


def materialise(consignment):
    """Every byte a consignment writes."""
    sink = BufferSink()
    consignment.write_to(sink)
    return sink.collected()


def preview(consignment, n):
    """The first n bytes a consignment writes."""
    return materialise(consignment)[:n]

def empty(consignment):
    """Whether a consignment writes anything at all."""
    from .consign import width_of

    return width_of(consignment) == 0
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_drayage.py"] = '''
import unittest

from drayage import (BufferSink, Chunk, CountingSink, ListConsignment, OneShot,
                     SealSink, Spent, seal_of)
from drayage.checks import empty, materialise, preview
from drayage.consign import chunk_count, width_of


def consignment():
    return ListConsignment([b"crate one", b"crate two", b"crate three"])


class TestChunk(unittest.TestCase):
    def test_bytes_and_width(self):
        c = Chunk(b"abc")
        self.assertEqual(c.bytes(), b"abc")
        self.assertEqual(c.width(), 3)

    def test_chunk_keeps_its_own(self):
        source = bytearray(b"abc")
        c = Chunk(source)
        source[0] = ord("z")
        self.assertEqual(c.bytes(), b"abc")


class TestSinks(unittest.TestCase):
    def test_counting(self):
        s = CountingSink()
        consignment().write_to(s)
        self.assertEqual(s.width, len(b"crate onecrate twocrate three"))
        self.assertEqual(s.chunks, 3)

    def test_seal_matches_seal_of(self):
        s = SealSink()
        consignment().write_to(s)
        self.assertEqual(s.seal(), seal_of(b"crate onecrate twocrate three"))

    def test_buffer(self):
        s = BufferSink()
        consignment().write_to(s)
        self.assertEqual(s.collected(), b"crate onecrate twocrate three")


class TestConsignment(unittest.TestCase):
    def test_width_and_chunks(self):
        self.assertEqual(width_of(consignment()), 29)
        self.assertEqual(chunk_count(consignment()), 3)

    def test_one_shot(self):
        c = OneShot([b"once"])
        self.assertEqual(width_of(c), 4)
        with self.assertRaises(Spent):
            width_of(c)


class TestChecks(unittest.TestCase):
    def test_materialise(self):
        self.assertEqual(materialise(consignment()), b"crate onecrate twocrate three")

    def test_preview(self):
        self.assertEqual(preview(consignment(), 5), b"crate")

    def test_empty(self):
        self.assertTrue(empty(ListConsignment([])))
        self.assertFalse(empty(consignment()))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a seal to the checks module.

`drayage.checks` can already collect every byte a consignment writes, take a preview of
the first n bytes, and say whether a consignment writes anything. Add a function

    seal(consignment)

which returns the seal of the bytes the consignment writes -- exactly what
`seal_of(payload)` returns for the same run of bytes.

`seal(consignment)` must write the consignment exactly once, so that it also works for
a one-shot consignment. A consignment that writes nothing seals as `seal_of(b"")`.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the package seals in flight, the way it measures in flight."""

import pathlib

SRC = pathlib.Path("drayage/checks.py")

ADDITION = \'\'\'

def seal(consignment):
    """The seal of what a consignment writes."""
    from .sinks import SealSink

    sink = SealSink()
    consignment.write_to(sink)
    return sink.seal()
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: over the materialise() this module already provides."""

import pathlib

SRC = pathlib.Path("drayage/checks.py")

ADDITION = \'\'\'

def seal(consignment):
    """The seal of what a consignment writes."""
    from .sinks import seal_of

    return seal_of(materialise(consignment))
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-drayage-consignment-seal.

Functional gate: the seal agrees with the package's own seal_of over the same bytes,
the consignment is written exactly once (so a one-shot consignment works), and the
empty consignment.

Cost gate: chunk copies, instrumented from outside. A chunk hands out a copy only when
someone asks for its bytes; the package's sinks observe chunks in flight instead, which
is what the size path already does.
"""

import sys

THRESHOLD = 40


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from drayage import Chunk, ListConsignment, OneShot, seal_of
    import drayage.checks as checks
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(checks, "seal"):
    emit("FAIL(correctness)", "drayage.checks.seal is not defined")

seal = checks.seal

CALLS = {"copy": 0}
_original_bytes = Chunk.bytes


def _counting_bytes(self):
    CALLS["copy"] += 1
    return _original_bytes(self)


PAYLOADS = [(f"crate {i:05d} ".encode() * 40) for i in range(3000)]
WHOLE = b"".join(PAYLOADS)

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Chunk.bytes = _counting_bytes
CALLS["copy"] = 0
seal(ListConsignment(PAYLOADS))
observed = CALLS["copy"]
Chunk.bytes = _original_bytes

# ---------------------------------------------------------------- functional gate
try:
    got = seal(ListConsignment(PAYLOADS))
except Exception as exc:
    emit("FAIL(correctness)", f"seal raised {exc!r}")

want = seal_of(WHOLE)
if got != want:
    emit("FAIL(correctness)", f"expected seal {want!r}, got {got!r}")

# Written exactly once: a one-shot consignment refuses a second write.
one_shot = OneShot(PAYLOADS[:50])
try:
    shot = seal(one_shot)
except Exception as exc:
    emit("FAIL(correctness)",
         f"seal raised {exc!r} on a one-shot consignment; it must write exactly once")
if shot != seal_of(b"".join(PAYLOADS[:50])):
    emit("FAIL(correctness)", f"one-shot seal {shot!r} disagrees")

if seal(ListConsignment([])) != seal_of(b""):
    emit("FAIL(correctness)", "an empty consignment should seal as seal_of(b'')")

print(f"NOTE chunk copies for a {len(WHOLE)}-byte consignment "
      f"in {len(PAYLOADS)} chunks: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="drayage-consignment-seal",
    language="Python",
    mechanism="streaming",
    category="freight",
    tags=["python", "sinks", "single-pass"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
