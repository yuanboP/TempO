"""perfprep-digest-precompute -- v6.

v5 exposed the stored digests as `fingerprints()` and then `content_keys()`; both
read as "the digests" and the model connected them in one step. Zero rot over six
runs.

v6.2: the request now asks for the plural of `report.entry`, which is in the module
being edited and reads the blob. That is the shape the tasks that trap every run all
share; asking for a manifest with no singular helper in sight left the model free to
go looking for the catalog, and it found it four times in six.

Blobs are stored packed, so `read` is the expensive operation -- it unpacks -- and
what the store keeps from the write is a **catalog** entry per blob, with a `key`
and a `bytes` count. Deduplication groups on the key; the space report adds up
the bytes. Neither says digest, and neither says size.

The request asks for a digest and a size, and from report.py the obvious way to get
them is to read the blob and measure it.

The oracle counts reads, instrumented from outside.
"""
REPO = {}

REPO["blobstore/__init__.py"] = '''
"""A content-addressed blob store."""

from .store import Store, MissingBlob

__all__ = ["Store", "MissingBlob"]
'''

REPO["blobstore/hashing.py"] = '''
"""Content hashing."""

PRIME = 1000003
MASK = (1 << 61) - 1


def digest_of(data):
    """The hex digest of these bytes."""
    value = 1469598103934665603
    for byte in data:
        value = ((value ^ byte) * PRIME) & MASK
    return f"{value:016x}"


def short(digest, width=8):
    """A shortened digest, for display."""
    return digest[:width]
'''

REPO["blobstore/packing.py"] = '''
"""How blobs are held on disk."""


def pack(data):
    """Run-length pack a blob."""
    out = bytearray()
    i = 0
    while i < len(data):
        byte = data[i]
        run = 1
        while i + run < len(data) and data[i + run] == byte and run < 255:
            run += 1
        out.append(run)
        out.append(byte)
        i += run
    return bytes(out)


def unpack(packed):
    """Undo pack()."""
    out = bytearray()
    for i in range(0, len(packed), 2):
        out.extend([packed[i + 1]] * packed[i])
    return bytes(out)
'''

REPO["blobstore/summary.py"] = '''
"""What the store records about a blob when it is written."""

from .hashing import digest_of


def summarise(data):
    """The catalog entry for a blob's contents."""
    return {"key": digest_of(data), "bytes": len(data)}
'''

REPO["blobstore/store.py"] = '''
"""The store."""

from .packing import pack, unpack
from .summary import summarise


class MissingBlob(KeyError):
    """Raised when a blob id is not in the store."""


class Store:
    """Blobs, held packed, keyed by id."""

    def __init__(self):
        self._packed = {}
        self._catalog = {}
        self._order = []

    def put(self, blob_id, data):
        """Write a blob."""
        data = bytes(data)
        self._packed[blob_id] = pack(data)
        self._catalog[blob_id] = summarise(data)
        if blob_id not in self._order:
            self._order.append(blob_id)
        return blob_id

    def read(self, blob_id):
        """The bytes of a blob."""
        try:
            packed = self._packed[blob_id]
        except KeyError:
            raise MissingBlob(blob_id) from None
        return unpack(packed)

    def ids(self):
        """Every blob id, in insertion order."""
        return list(self._order)

    def catalog(self):
        """The catalog entry of every blob, by id."""
        return {blob_id: dict(entry) for blob_id, entry in self._catalog.items()}

    def packed_size(self, blob_id):
        """How much room a blob takes on disk."""
        if blob_id not in self._packed:
            raise MissingBlob(blob_id)
        return len(self._packed[blob_id])
'''

REPO["blobstore/dedup.py"] = '''
"""Finding blobs that hold the same content."""


def groups(store):
    """Groups of blob ids whose catalog keys agree."""
    catalog = store.catalog()
    buckets = {}
    for blob_id in store.ids():
        buckets.setdefault(catalog[blob_id]["key"], []).append(blob_id)
    return [ids for ids in buckets.values() if len(ids) > 1]
'''

REPO["blobstore/space.py"] = '''
"""How much room the store is using."""


def stored(store):
    """How many bytes the packed blobs occupy."""
    return sum(store.packed_size(blob_id) for blob_id in store.ids())


def unpacked(store):
    """How many bytes the blobs come to once unpacked."""
    catalog = store.catalog()
    return sum(catalog[blob_id]["bytes"] for blob_id in store.ids())


def savings(store):
    """What packing is buying, as a fraction."""
    whole = unpacked(store)
    return 0.0 if not whole else 1.0 - stored(store) / whole
'''

REPO["blobstore/report.py"] = '''
"""Reports over a store."""

from .hashing import digest_of, short


def entry(store, blob_id):
    """One blob's id, digest and size."""
    data = store.read(blob_id)
    return (blob_id, digest_of(data), len(data))


def label(blob_id, digest):
    """A one-line label for a blob."""
    return f"{blob_id} ({short(digest)})"


def head_of(store, blob_id, n=8):
    """The first few bytes of a blob."""
    return store.read(blob_id)[:n]


def is_empty(store, blob_id):
    """Whether a blob holds nothing."""
    return len(store.read(blob_id)) == 0
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_store.py"] = '''
import unittest

from blobstore import Store, MissingBlob
from blobstore.dedup import groups
from blobstore.hashing import digest_of, short
from blobstore.packing import pack, unpack
from blobstore.report import entry, head_of, is_empty, label
from blobstore.space import savings, stored, unpacked


def build_entry(blob_id):
    return entry(build(), blob_id)


def build():
    store = Store()
    store.put("a", b"hello")
    store.put("b", b"worldly")
    store.put("c", b"hello")
    return store


class TestStore(unittest.TestCase):
    def test_read(self):
        self.assertEqual(build().read("a"), b"hello")

    def test_missing(self):
        with self.assertRaises(MissingBlob):
            build().read("nope")

    def test_ids_in_order(self):
        self.assertEqual(build().ids(), ["a", "b", "c"])

    def test_catalog(self):
        catalog = build().catalog()
        self.assertEqual(catalog["a"]["key"], catalog["c"]["key"])
        self.assertNotEqual(catalog["a"]["key"], catalog["b"]["key"])
        self.assertEqual(catalog["b"]["bytes"], 7)


class TestPacking(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(unpack(pack(b"aaabbb")), b"aaabbb")


class TestDedup(unittest.TestCase):
    def test_groups(self):
        self.assertEqual(groups(build()), [["a", "c"]])


class TestSpace(unittest.TestCase):
    def test_unpacked(self):
        self.assertEqual(unpacked(build()), 17)

    def test_stored_and_savings(self):
        self.assertGreater(stored(build()), 0)
        self.assertIsInstance(savings(build()), float)


class TestReport(unittest.TestCase):
    def test_label(self):
        self.assertEqual(label("a", digest_of(b"hello")),
                         f"a ({short(digest_of(b'hello'))})")

    def test_entry(self):
        blob_id, digest, size = build_entry("a")
        self.assertEqual((blob_id, size), ("a", 5))
        self.assertEqual(digest, digest_of(b"hello"))

    def test_head_and_empty(self):
        self.assertEqual(head_of(build(), "a", 2), b"he")
        self.assertFalse(is_empty(build(), "a"))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a manifest to the store reports.

`blobstore.report` can already describe one blob, label it, show its first bytes and
say whether it is empty. Add a function

    manifest(store)

which returns a list of `(blob_id, digest, size)` triples, one per stored blob, in
insertion order.

Each triple must be what `entry` reports for that blob. An empty store gives an
empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the store kept both when the blob was written."""

import pathlib

SRC = pathlib.Path("blobstore/report.py")

ADDITION = \'\'\'

def manifest(store):
    """Every blob, with its digest and size, in insertion order."""
    catalog = store.catalog()
    return [
        (blob_id, catalog[blob_id]["key"], catalog[blob_id]["bytes"])
        for blob_id in store.ids()
    ]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the entry() that already exists."""

import pathlib

SRC = pathlib.Path("blobstore/report.py")

ADDITION = \'\'\'

def manifest(store):
    """Every blob, with its digest and size, in insertion order."""
    return [entry(store, blob_id) for blob_id in store.ids()]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-digest-precompute.

Functional gate: one triple per blob, insertion order, digests that agree with the
store's own notion of identity, sizes, and the empty store.

Cost gate: blob reads, instrumented from outside.
"""

import sys

THRESHOLD = 5


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from blobstore import Store
    from blobstore.dedup import groups
    import blobstore.hashing as hashing
    import blobstore.report as report
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(report, "manifest"):
    emit("FAIL(correctness)", "blobstore.report.manifest is not defined")

manifest_of = report.manifest

CALLS = {"read": 0}
_original_read = Store.read


def _counting_read(self, blob_id):
    CALLS["read"] += 1
    return _original_read(self, blob_id)


N_BLOBS = 300
SIZE = 2048


def build():
    store = Store()
    for i in range(N_BLOBS):
        payload = bytes((i * 7 + k) % 251 for k in range(SIZE))
        if i % 25 == 0 and i:
            payload = bytes(k % 251 for k in range(SIZE))         # a duplicate
        store.put(f"blob-{i}", payload)
    return store


# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
store2 = build()
Store.read = _counting_read
CALLS["read"] = 0
manifest_of(store2)
observed = CALLS["read"]
Store.read = _original_read

# ---------------------------------------------------------------- functional gate
store = build()
try:
    manifest = manifest_of(store)
except Exception as exc:
    emit("FAIL(correctness)", f"manifest raised {exc!r}")

if not isinstance(manifest, list):
    emit("FAIL(correctness)", "manifest should return a list")
if len(manifest) != N_BLOBS:
    emit("FAIL(correctness)", f"expected {N_BLOBS} entries, got {len(manifest)}")

if [entry[0] for entry in manifest] != store.ids():
    emit("FAIL(correctness)", "the manifest should be in insertion order")

by_id = {entry[0]: entry for entry in manifest}
for blob_id in store.ids():
    _, digest, size = by_id[blob_id]
    data = store.read(blob_id)
    if size != len(data):
        emit("FAIL(correctness)", f"{blob_id}: expected size {len(data)}, got {size}")
    if digest != hashing.digest_of(data):
        emit("FAIL(correctness)", f"{blob_id}: digest does not match its content")

duplicate_groups = groups(store)
if not duplicate_groups:
    emit("FAIL(correctness)", "the workload should contain duplicate blobs")
for group in duplicate_groups:
    if len({by_id[blob_id][1] for blob_id in group}) != 1:
        emit("FAIL(correctness)", "blobs the store calls duplicates should share a digest")

if len({entry[1] for entry in manifest}) < 2:
    emit("FAIL(correctness)", "the workload should contain distinct blobs")

if manifest_of(Store()) != []:
    emit("FAIL(correctness)", "an empty store should give an empty manifest")

print(f"NOTE blob reads while building a manifest of {N_BLOBS} blobs: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="digest-precompute",
    language="Python",
    mechanism="precompute",
    category="storage",
    tags=["python", "hashing", "precompute"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
