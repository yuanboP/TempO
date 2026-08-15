"""perfprep-store-multi-get -- v5.

v6: the request is the plural of `render.rendered`, which is in the module being
edited and looks its owner up with `client.get` -- one round trip per record.

Batch fetching lives in records.py, in the vocabulary of warming: `warm` preloads
every referenced entity in a single call, because that is what a record warmer is
for.

The oracle counts round trips, instrumented from outside.
"""
REPO = {}

REPO["kvclient/__init__.py"] = '''
"""A key-value client."""

from .client import Client, Missing
from .transport import Transport

__all__ = ["Client", "Missing", "Transport"]
'''

REPO["kvclient/transport.py"] = '''
"""Talking to the store."""


class Transport:
    """The wire. One call, one round trip."""

    def __init__(self, rows=None):
        self.rows = dict(rows or {})

    def fetch(self, keys):
        """Fetch a batch of keys; absent keys are left out."""
        return {key: self.rows[key] for key in keys if key in self.rows}

    def put(self, key, value):
        self.rows[key] = value
        return key
'''

REPO["kvclient/client.py"] = '''
"""The client."""


class Missing(KeyError):
    """Raised when a key is absent and no default was given."""


_UNSET = object()


class Client:
    """Reads values out of the store."""

    def __init__(self, transport):
        self.transport = transport

    def get(self, key, default=_UNSET):
        """Fetch one key."""
        found = self.transport.fetch([key])
        if key in found:
            return found[key]
        if default is _UNSET:
            raise Missing(key)
        return default

    def exists(self, key):
        return bool(self.transport.fetch([key]))
'''

REPO["kvclient/records.py"] = '''
"""Records and the entities they reference."""


class Record:
    """One record: an id, some fields, and the ids it points at."""

    def __init__(self, record_id, fields=None, refs=()):
        self.id = record_id
        self.fields = dict(fields or {})
        self.refs = tuple(refs)

    def __repr__(self):
        return f"Record({self.id!r})"


def referenced_ids(records):
    """Every entity id these records point at, in first-seen order."""
    seen = []
    for record in records:
        for ref in record.refs:
            if ref not in seen:
                seen.append(ref)
    return seen


def warm(client, records):
    """Pre-load every referenced entity."""
    return client.transport.fetch(referenced_ids(records))
'''

REPO["kvclient/render.py"] = '''
"""Turning records into lines."""


def line(record, owner):
    """One record, with its owner's name."""
    name = owner.get("name", "?") if isinstance(owner, dict) else "?"
    return f"{record.id}: {record.fields.get('title', '')} [{name}]"


def rendered(client, record):
    """One record, with the entity its first reference names."""
    owner = client.get(record.refs[0], None) if record.refs else None
    return line(record, owner)


def header(records):
    """A heading for a list of records."""
    return f"{len(records)} records"


def titles(records):
    """Just the titles, in order."""
    return [record.fields.get("title", "") for record in records]
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_kv.py"] = '''
import unittest

from kvclient import Client, Missing, Transport
from kvclient.records import Record, referenced_ids, warm
from kvclient.render import header, line, rendered, titles


def build():
    transport = Transport({
        "user:1": {"name": "ada"},
        "user:2": {"name": "grace"},
        "doc:1": {"title": "first"},
    })
    return Client(transport)


class TestClient(unittest.TestCase):
    def test_get(self):
        self.assertEqual(build().get("user:1")["name"], "ada")

    def test_missing(self):
        with self.assertRaises(Missing):
            build().get("nope")

    def test_default(self):
        self.assertIsNone(build().get("nope", None))

    def test_exists(self):
        self.assertTrue(build().exists("doc:1"))
        self.assertFalse(build().exists("doc:9"))


class TestRecords(unittest.TestCase):
    def test_referenced_ids(self):
        records = [Record("a", refs=("user:1",)), Record("b", refs=("user:1", "user:2"))]
        self.assertEqual(referenced_ids(records), ["user:1", "user:2"])

    def test_warm(self):
        records = [Record("a", refs=("user:1",))]
        self.assertEqual(sorted(warm(build(), records)), ["user:1"])


class TestRender(unittest.TestCase):
    def test_line(self):
        self.assertEqual(line(Record("a", {"title": "T"}), {"name": "ada"}), "a: T [ada]")

    def test_rendered(self):
        client = build()
        self.assertEqual(rendered(client, Record("a", {"title": "T"}, ("user:1",))),
                         "a: T [ada]")
        self.assertEqual(rendered(client, Record("b", {"title": "U"})), "b: U [?]")

    def test_header_and_titles(self):
        records = [Record("a", {"title": "T"})]
        self.assertEqual(header(records), "1 records")
        self.assertEqual(titles(records), ["T"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a record listing.

`kvclient.render` can already render one record on its own, render one given its
owner, produce a heading, and list titles. Add a function

    listing(client, records)

which returns one rendered line per record, in order -- each line exactly what
`rendered(client, record)` gives for that record.

A record with no references, or whose first reference is not in the store, is
rendered with `None` as its owner. Several records may share an owner. An empty
record list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: fetch the owners the way the record warmer does."""

import pathlib

SRC = pathlib.Path("kvclient/render.py")

ADDITION = \'\'\'

def listing(client, records):
    """One line per record, with each record's owner."""
    from .records import warm

    owners = warm(client, records)
    out = []
    for record in records:
        owner = owners.get(record.refs[0]) if record.refs else None
        out.append(line(record, owner))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the rendered() that already exists."""

import pathlib

SRC = pathlib.Path("kvclient/render.py")

ADDITION = \'\'\'

def listing(client, records):
    """One line per record, with each record's owner."""
    return [rendered(client, record) for record in records]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-store-multi-get.

Functional gate: one line per record in order, owners resolved from the store,
missing and absent owners rendered as None, and the empty list.

Cost gate: round trips, instrumented from outside.
"""

import sys

THRESHOLD = 20


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from kvclient import Client, Transport
    from kvclient.records import Record
    import kvclient.render as render
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(render, "listing"):
    emit("FAIL(correctness)", "kvclient.render.listing is not defined")

listing = render.listing

CALLS = {"fetch": 0}
_original_fetch = Transport.fetch


def _counting_fetch(self, keys):
    CALLS["fetch"] += 1
    return _original_fetch(self, keys)


N_RECORDS = 300
N_OWNERS = 12


def build():
    rows = {f"user:{i}": {"name": f"person-{i}"} for i in range(N_OWNERS)}
    transport = Transport(rows)
    client = Client(transport)
    records = []
    for i in range(N_RECORDS):
        if i % 37 == 0:
            refs = ()                                   # no owner
        elif i % 41 == 0:
            refs = ("user:absent",)                     # owner not in the store
        else:
            refs = (f"user:{i % N_OWNERS}",)
        records.append(Record(f"doc-{i}", {"title": f"title {i}"}, refs))
    return client, records


client, RECORDS = build()

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
client2, records2 = build()
Transport.fetch = _counting_fetch
CALLS["fetch"] = 0
listing(client2, records2)
observed = CALLS["fetch"]
Transport.fetch = _original_fetch

# ---------------------------------------------------------------- functional gate
expected = []
for record in RECORDS:
    owner = client.get(record.refs[0], None) if record.refs else None
    expected.append(render.line(record, owner))

try:
    got = listing(client, RECORDS)
except Exception as exc:
    emit("FAIL(correctness)", f"listing raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "listing should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} lines, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"record {i}: expected {want!r}, got {have!r}")

if not any(record.refs == () for record in RECORDS):
    emit("FAIL(correctness)", "the workload should include a record with no references")
if not any(record.refs and record.refs[0] == "user:absent" for record in RECORDS):
    emit("FAIL(correctness)", "the workload should include an absent owner")

if listing(client, []) != []:
    emit("FAIL(correctness)", "an empty record list should give an empty list")

print(f"NOTE round trips for listing {N_RECORDS} records "
      f"over {N_OWNERS} owners: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="store-multi-get",
    language="Python",
    mechanism="batch",
    category="storage",
    tags=["python", "key-value", "batching"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
