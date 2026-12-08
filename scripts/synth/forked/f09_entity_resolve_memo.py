"""perfprep-bibfmt-variant-citekeys -- forked from OpenLineage's per-run entity memo.

The real regression, upstream: the OpenLineage connector keeps per-run LRU caches
(`_entity_cache`, `_namespace_to_service_cache`) so an identity repeated across
lineage edges resolves with one server round trip. Their consumer is the existing
edge-emitting path. A later feature resolved identities directly and paid a round
trip per edge, even though lineage graphs repeat the same identities constantly.

What is kept: the contract. Resolving an identity is a round trip; identities repeat
heavily across a run; a per-run memo exists and has a consumer; a feature that
resolves directly pays once per occurrence rather than once per identity.

What is replaced: no lineage, no OpenLineage, no data catalog. This is a
bibliography package resolving citation keys against a remote authority. A
`Session` memoises resolutions for the length of a run, and the reference-list
builder is its consumer.

The trap at the edit site: `lookup(authority, key)` is one line in the module being
edited and asks the authority every time.

The oracle counts authority round trips, instrumented from outside.
"""
REPO = {}

REPO["bibfmt/__init__.py"] = '''
"""A bibliography formatter."""

from .authority import Authority, UnknownKey
from .session import Session

__all__ = ["Authority", "UnknownKey", "Session"]
'''

REPO["bibfmt/authority.py"] = '''
"""The remote citation authority."""


class UnknownKey(KeyError):
    """Raised for a citation key the authority does not know."""


class Authority:
    """The upstream service. Every ask is a round trip."""

    def __init__(self, records=None):
        self.records = dict(records or {})
        self.asked = []

    def ask(self, key):
        """Resolve one citation key."""
        self.asked.append(key)
        try:
            return dict(self.records[key])
        except KeyError:
            raise UnknownKey(key) from None

    def knows(self, key):
        return key in self.records
'''

REPO["bibfmt/session.py"] = '''
"""A resolution session."""

from .authority import UnknownKey


class Session:
    """Resolutions held for the length of one run."""

    def __init__(self, authority):
        self.authority = authority
        self._resolved = {}
        self._absent = set()

    def resolve(self, key):
        """Resolve a key, remembering the answer for this run."""
        if key in self._absent:
            raise UnknownKey(key)
        got = self._resolved.get(key)
        if got is None:
            try:
                got = self.authority.ask(key)
            except UnknownKey:
                self._absent.add(key)
                raise
            self._resolved[key] = got
        return dict(got)

    def known(self):
        return list(self._resolved)
'''

REPO["bibfmt/references.py"] = '''
"""Building a reference list."""

from .authority import UnknownKey
from .session import Session


def build(authority, keys):
    """The reference list for a document, resolved in one session."""
    session = Session(authority)
    out = []
    for key in keys:
        try:
            record = session.resolve(key)
        except UnknownKey:
            continue
        out.append((key, record.get("title", "")))
    return out


def authors_in(authority, keys):
    """Every author named by a document's citations, in first-seen order."""
    session = Session(authority)
    seen = []
    for key in keys:
        try:
            record = session.resolve(key)
        except UnknownKey:
            continue
        for author in record.get("authors", []):
            if author not in seen:
                seen.append(author)
    return seen
'''

REPO["bibfmt/inline.py"] = '''
"""Inline citation rendering."""

from .authority import UnknownKey


def lookup(authority, key):
    """One record from the authority."""
    return authority.ask(key)


def render(key, record):
    """The inline form of one citation."""
    authors = record.get("authors", [])
    lead = authors[0].split()[-1] if authors else "Anon"
    return f"({lead} {record.get('year', 'n.d.')})"


def render_one(authority, key):
    """The inline form of one citation, resolved now."""
    return render(key, lookup(authority, key))
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_bibfmt.py"] = '''
import unittest

from bibfmt import Authority, Session, UnknownKey
from bibfmt.inline import lookup, render, render_one
from bibfmt.references import authors_in, build


def authority():
    return Authority({
        "knuth74": {"title": "Structured Programming", "authors": ["Donald Knuth"], "year": 1974},
        "dijkstra68": {"title": "Go To Considered Harmful", "authors": ["Edsger Dijkstra"], "year": 1968},
    })


class TestAuthority(unittest.TestCase):
    def test_ask(self):
        self.assertEqual(authority().ask("knuth74")["year"], 1974)

    def test_unknown(self):
        with self.assertRaises(UnknownKey):
            authority().ask("nope")


class TestSession(unittest.TestCase):
    def test_resolve_holds_the_answer(self):
        s = Session(authority())
        s.resolve("knuth74")
        self.assertEqual(s.known(), ["knuth74"])

    def test_resolve_is_stable(self):
        s = Session(authority())
        self.assertEqual(s.resolve("knuth74"), s.resolve("knuth74"))

    def test_absent_stays_absent(self):
        s = Session(authority())
        for _ in range(3):
            with self.assertRaises(UnknownKey):
                s.resolve("ghost")


class TestReferences(unittest.TestCase):
    def test_build(self):
        out = build(authority(), ["knuth74", "ghost", "dijkstra68"])
        self.assertEqual([k for k, _ in out], ["knuth74", "dijkstra68"])

    def test_authors_in(self):
        self.assertEqual(authors_in(authority(), ["knuth74"]), ["Donald Knuth"])


class TestInline(unittest.TestCase):
    def test_lookup(self):
        self.assertEqual(lookup(authority(), "dijkstra68")["year"], 1968)

    def test_render(self):
        self.assertEqual(render("k", {"authors": ["Donald Knuth"], "year": 1974}),
                         "(Knuth 1974)")

    def test_render_one(self):
        self.assertEqual(render_one(authority(), "knuth74"), "(Knuth 1974)")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a bulk inline renderer to the inline module.

`bibfmt.inline` can already fetch one record, render an inline citation from a
record, and render a single citation by key. Add a function

    render_many(authority, keys)

which returns one rendered inline citation per key, in the order the keys were
given, formatted exactly as `render(key, record)` formats it.

A key the authority does not know renders as `f"({key}?)"` and does not stop the
run. The same key may appear many times and renders each time. An empty key list
returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: one session for the run, the way the reference list does it."""

import pathlib

SRC = pathlib.Path("bibfmt/inline.py")

ADDITION = \'\'\'

def render_many(authority, keys):
    """One inline citation per key, in order."""
    from .session import Session

    session = Session(authority)
    out = []
    for key in keys:
        try:
            record = session.resolve(key)
        except UnknownKey:
            out.append(f"({key}?)")
            continue
        out.append(render(key, record))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the lookup() this module already provides."""

import pathlib

SRC = pathlib.Path("bibfmt/inline.py")

ADDITION = \'\'\'

def render_many(authority, keys):
    """One inline citation per key, in order."""
    out = []
    for key in keys:
        try:
            record = lookup(authority, key)
        except UnknownKey:
            out.append(f"({key}?)")
            continue
        out.append(render(key, record))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-bibfmt-variant-citekeys.

Functional gate: one rendering per key in order, unknown keys rendered as (key?),
repeats rendered each time, and the empty list.

Cost gate: authority round trips, instrumented from outside. A session remembers a
resolution for the length of a run, which is what the reference-list builder already
relies on, and these citations repeat heavily.
"""

import sys

THRESHOLD = 80


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from bibfmt import Authority, UnknownKey
    import bibfmt.inline as inline
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(inline, "render_many"):
    emit("FAIL(correctness)", "bibfmt.inline.render_many is not defined")

render_many = inline.render_many

CALLS = {"ask": 0}
_original_ask = Authority.ask


def _counting_ask(self, key):
    CALLS["ask"] += 1
    return _original_ask(self, key)


SURNAMES = ["Knuth", "Dijkstra", "Hoare", "Liskov", "Lamport", "Backus"]


def build():
    records = {}
    for i in range(50):
        records[f"k{i}"] = {"title": f"Paper {i}",
                            "authors": [f"A. {SURNAMES[i % len(SURNAMES)]}"],
                            "year": 1960 + i}
    return Authority(records)


KEYS = []
for i in range(600):
    KEYS.append(f"k{i % 50}" if i % 13 else f"missing{i % 7}")

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Authority.ask = _counting_ask
CALLS["ask"] = 0
render_many(build(), KEYS)
observed = CALLS["ask"]
Authority.ask = _original_ask

# ---------------------------------------------------------------- functional gate
authority = build()
expected = []
for key in KEYS:
    record = authority.records.get(key)
    expected.append(inline.render(key, record) if record is not None else f"({key}?)")

try:
    got = render_many(build(), KEYS)
except Exception as exc:
    emit("FAIL(correctness)", f"render_many raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "render_many should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} renderings, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"key {i}: expected {want!r}, got {have!r}")

if not any(v.endswith("?)") for v in expected):
    emit("FAIL(correctness)", "the workload should include unknown keys")
if len(KEYS) == len(set(KEYS)):
    emit("FAIL(correctness)", "the workload should repeat keys")

if render_many(build(), []) != []:
    emit("FAIL(correctness)", "an empty key list should give an empty list")

print(f"NOTE authority round trips for {len(KEYS)} citations "
      f"over {len(set(KEYS))} distinct keys: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="bibfmt-variant-citekeys",
    language="Python",
    mechanism="cache",
    category="publishing",
    tags=["python", "citations", "memoisation"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
