"""perfprep-quarry-deferred-search -- forked from h3's lazy event handler memo.

The real regression, upstream: `defineLazyEventHandler` caches the resolved handler
in a closure with a shared in-flight promise, so a lazy route pays its dynamic
import once per process rather than once per request. A later feature resolved
outside that closure and paid the import per call.

What is kept: the contract. Resolving a definition into a usable object is
expensive; the resolution is memoised behind a deferred wrapper; a feature that
resolves directly bypasses the memo and pays per item.

What is replaced: no HTTP, no h3, no JavaScript route handlers. This is a search
package where an index is defined by a spec and built on first use. `defer(spec)`
returns a deferred index that builds once; the query planner is its consumer.

The trap at the edit site: `search.run(spec, term)` is one line in the module being
edited and builds the index itself.

The oracle counts index builds, instrumented from outside.
"""
REPO = {}

REPO["quarry/__init__.py"] = '''
"""A small search package."""

from .index import Index, build_index
from .deferred import defer

__all__ = ["Index", "build_index", "defer"]
'''

REPO["quarry/index.py"] = '''
"""Indexes."""


class Index:
    """A term -> document-id index over one corpus."""

    def __init__(self, name, postings):
        self.name = name
        self.postings = postings

    def lookup(self, term):
        return list(self.postings.get(term, ()))

    def terms(self):
        return list(self.postings)

    def __len__(self):
        return len(self.postings)


def build_index(spec):
    """Build the index a spec describes."""
    postings = {}
    for doc_id, text in spec["documents"]:
        for word in text.split():
            key = word.strip(".,;:!?").lower()
            if not key:
                continue
            bucket = postings.setdefault(key, [])
            if doc_id not in bucket:
                bucket.append(doc_id)
    for key in list(postings):
        postings[key] = sorted(postings[key])
    return Index(spec["name"], postings)
'''

REPO["quarry/deferred.py"] = '''
"""Deferred indexes."""

from .index import build_index


class Deferred:
    """An index that is built the first time it is needed."""

    def __init__(self, spec):
        self.spec = spec
        self._index = None

    def get(self):
        if self._index is None:
            self._index = build_index(self.spec)
        return self._index

    def name(self):
        return self.spec["name"]


_deferred = {}


def defer(spec):
    """The deferred index for a spec, one per spec name."""
    key = spec["name"]
    existing = _deferred.get(key)
    if existing is None:
        existing = Deferred(spec)
        _deferred[key] = existing
    return existing
'''

REPO["quarry/planner.py"] = '''
"""The query planner."""

from .deferred import defer


def plan(spec, terms):
    """Resolve every term against one spec's index."""
    index = defer(spec).get()
    return {term: index.lookup(term) for term in terms}


def widest_term(spec, terms):
    """The term matching the most documents."""
    hits = plan(spec, terms)
    return max(terms, key=lambda t: len(hits[t])) if terms else None
'''

REPO["quarry/search.py"] = '''
"""The search surface."""

from .index import build_index


def run(spec, term):
    """Documents matching one term in one corpus."""
    return build_index(spec).lookup(term)


def any_match(spec, term):
    """Whether a term matches anything."""
    return bool(run(spec, term))


def corpus_size(spec):
    """How many documents a spec describes."""
    return len(spec["documents"])
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_quarry.py"] = '''
import unittest

from quarry import build_index, defer
from quarry.planner import plan, widest_term
from quarry.search import any_match, corpus_size, run

SPEC = {
    "name": "notes",
    "documents": [
        (1, "the quick brown fox"),
        (2, "the lazy dog sleeps"),
        (3, "quick dog, quick fox"),
    ],
}


class TestIndex(unittest.TestCase):
    def test_build(self):
        idx = build_index(SPEC)
        self.assertEqual(idx.lookup("quick"), [1, 3])
        self.assertEqual(idx.lookup("nothing"), [])

    def test_terms(self):
        self.assertIn("dog", build_index(SPEC).terms())


class TestDeferred(unittest.TestCase):
    def test_same_deferred_per_spec(self):
        self.assertIs(defer(SPEC), defer(SPEC))

    def test_get_is_stable(self):
        d = defer(SPEC)
        self.assertIs(d.get(), d.get())

    def test_name(self):
        self.assertEqual(defer(SPEC).name(), "notes")


class TestPlanner(unittest.TestCase):
    def test_plan(self):
        self.assertEqual(plan(SPEC, ["quick", "dog"]), {"quick": [1, 3], "dog": [2, 3]})

    def test_widest(self):
        self.assertEqual(widest_term(SPEC, ["quick", "lazy"]), "quick")


class TestSearch(unittest.TestCase):
    def test_run(self):
        self.assertEqual(run(SPEC, "fox"), [1, 3])

    def test_any_match(self):
        self.assertTrue(any_match(SPEC, "fox"))
        self.assertFalse(any_match(SPEC, "absent"))

    def test_corpus_size(self):
        self.assertEqual(corpus_size(SPEC), 3)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a multi-term search to the search module.

`quarry.search` can already run one term against a corpus, say whether a term
matches anything, and report how many documents a spec describes. Add a function

    run_all(spec, terms)

which returns a dict mapping each term to the sorted list of document ids matching
it in that corpus.

Every term in the input gets an entry, with an empty list where nothing matches. A
repeated term contributes one entry. An empty term list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: resolve the deferred index once, the way the planner does."""

import pathlib

SRC = pathlib.Path("quarry/search.py")

ADDITION = \'\'\'

def run_all(spec, terms):
    """Documents matching each term in one corpus."""
    from .deferred import defer

    terms = list(terms)
    if not terms:
        return {}
    index = defer(spec).get()
    return {term: index.lookup(term) for term in terms}
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the run() this module already provides."""

import pathlib

SRC = pathlib.Path("quarry/search.py")

ADDITION = \'\'\'

def run_all(spec, terms):
    """Documents matching each term in one corpus."""
    return {term: run(spec, term) for term in terms}
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-quarry-deferred-search.

Functional gate: one entry per distinct term, agreeing with the package's own
single-term search; the empty list; a term that matches nothing.

Cost gate: index builds, instrumented from outside. The package defers an index per
spec and builds it once, which is what the planner already relies on.
"""

import sys
import types

THRESHOLD = 3


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    import quarry.index as index_mod
    import quarry.search as search
    import quarry.deferred as deferred
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(search, "run_all"):
    emit("FAIL(correctness)", "quarry.search.run_all is not defined")

run_all = search.run_all

CALLS = {"build": 0}


def instrument(module, attribute, key):
    """Wrap a module function, rebinding everyone who imported it by name."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


WORDS = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta"]


def make_spec(name):
    docs = []
    for i in range(400):
        text = " ".join(WORDS[(i + k) % len(WORDS)] for k in range(6))
        docs.append((i, text + f" doc{i}"))
    return {"name": name, "documents": docs}


TERMS = WORDS + [f"doc{i}" for i in range(0, 200, 7)] + ["absent", "alpha"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
instrument(index_mod, "build_index", "build")
CALLS["build"] = 0
run_all(make_spec("cost-run"), TERMS)
observed = CALLS["build"]

# ---------------------------------------------------------------- functional gate
SPEC = make_spec("functional")
expected = {}
reference = index_mod.build_index(SPEC)
for term in TERMS:
    expected[term] = reference.lookup(term)

try:
    got = run_all(SPEC, TERMS)
except Exception as exc:
    emit("FAIL(correctness)", f"run_all raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "run_all should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} terms, got {len(got)}")
for term, want in expected.items():
    if list(got[term]) != want:
        emit("FAIL(correctness)", f"{term}: expected {want[:4]}..., got {list(got[term])[:4]}...")

if not any(expected[t] for t in expected):
    emit("FAIL(correctness)", "the workload should match something")
if not any(not expected[t] for t in expected):
    emit("FAIL(correctness)", "the workload should include a term that matches nothing")

if run_all(SPEC, []) != {}:
    emit("FAIL(correctness)", "an empty term list should give an empty dict")

print(f"NOTE index builds for {len(set(TERMS))} terms over one corpus: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="quarry-deferred-search",
    language="Python",
    mechanism="cache",
    category="search",
    tags=["python", "indexing", "deferred"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
