"""perfprep-scriptorial-watch-batch -- forked from Apollo iOS's watcher cache fallback.

The real regression, upstream: an Apollo watcher answers from the normalised store the
client already maintains and only goes to the server when the store cannot serve the
query; the existing watch path does exactly that. The feature added a fallback mode for
watchers and the obvious implementation fetched from the server first and consulted the
store afterwards, so every watch cost a round trip the store could have answered.

What is kept: the contract. The store already holds normalised records, answering from
it is free, the server is the expensive path, an existing consumer asks the store first,
and a feature that asks the server per item pays a round trip per item.

What is replaced: no GraphQL, no Apollo, no Swift. This is a manuscript-catalogue
package. A `Store` holds normalised entries; the reading-room path serves from it and
only calls the `Repository` for what the store lacks.

The trap at the edit site: `fetch(repository, shelfmark)` is already in the module being
edited and always calls the repository -- correctly, it is the refresh primitive and its
whole job is to bypass the store.

The oracle counts repository calls, instrumented from outside.
"""
REPO = {}

REPO["scriptorial/__init__.py"] = '''
"""A manuscript-catalogue package."""

from .store import Store, Repository, NotHeld

__all__ = ["Store", "Repository", "NotHeld"]
'''

REPO["scriptorial/store.py"] = '''
"""The normalised store and the repository behind it."""


class NotHeld(KeyError):
    """Raised for a shelfmark nothing holds."""


class Repository:
    """The remote repository. Every call is a journey."""

    def __init__(self, entries=None):
        self.entries = dict(entries or {})
        self.calls = 0

    def get(self, shelfmark):
        self.calls += 1
        try:
            return dict(self.entries[shelfmark])
        except KeyError:
            raise NotHeld(shelfmark) from None

    def holds(self, shelfmark):
        return shelfmark in self.entries


class Store:
    """Normalised entries the catalogue already has."""

    def __init__(self, repository, entries=None):
        self.repository = repository
        self.entries = {k: dict(v) for k, v in (entries or {}).items()}

    def cached(self, shelfmark):
        """What the store holds for a shelfmark, or None."""
        got = self.entries.get(shelfmark)
        return dict(got) if got is not None else None

    def put(self, shelfmark, entry):
        self.entries[shelfmark] = dict(entry)
        return entry

    def shelfmarks(self):
        return list(self.entries)

    def __len__(self):
        return len(self.entries)
'''

REPO["scriptorial/readingroom.py"] = '''
"""The reading-room path."""

from .store import NotHeld


def serve(store, shelfmark):
    """One entry: the store first, the repository only if it must."""
    got = store.cached(shelfmark)
    if got is not None:
        return got
    fresh = store.repository.get(shelfmark)
    store.put(shelfmark, fresh)
    return fresh


def serve_all(store, shelfmarks):
    """A reading list, served the same way."""
    out = []
    for shelfmark in shelfmarks:
        try:
            out.append(serve(store, shelfmark))
        except NotHeld:
            continue
    return out


def held_locally(store, shelfmarks):
    """Which of these the store can already answer, in the order given."""
    return [s for s in shelfmarks if store.cached(s) is not None]
'''

REPO["scriptorial/watch.py"] = '''
"""Watching a shelfmark for changes."""

from .store import NotHeld


def fetch(repository, shelfmark):
    """The repository's current entry, whatever any store holds."""
    return repository.get(shelfmark)


def changed(store, shelfmark):
    """Whether the repository disagrees with what the store holds."""
    held = store.cached(shelfmark)
    if held is None:
        return True
    return fetch(store.repository, shelfmark) != held


def watch(store, shelfmark):
    """The entry a watcher would report now."""
    fresh = fetch(store.repository, shelfmark)
    store.put(shelfmark, fresh)
    return fresh
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_scriptorial.py"] = '''
import unittest

from scriptorial import NotHeld, Repository, Store
from scriptorial.readingroom import held_locally, serve, serve_all
from scriptorial.watch import changed, fetch, watch

ENTRIES = {"MS.1": {"title": "Hours", "leaves": 120},
           "MS.2": {"title": "Psalter", "leaves": 88},
           "MS.3": {"title": "Bestiary", "leaves": 40}}


def repository():
    return Repository(ENTRIES)


def store(repo=None, warm=("MS.1", "MS.2")):
    repo = repo or repository()
    return Store(repo, {k: ENTRIES[k] for k in warm})


class TestRepository(unittest.TestCase):
    def test_get(self):
        self.assertEqual(repository().get("MS.2")["leaves"], 88)

    def test_not_held(self):
        with self.assertRaises(NotHeld):
            repository().get("MS.9")


class TestStore(unittest.TestCase):
    def test_cached(self):
        self.assertEqual(store().cached("MS.1")["title"], "Hours")
        self.assertIsNone(store().cached("MS.3"))

    def test_put_and_len(self):
        s = store()
        s.put("MS.3", ENTRIES["MS.3"])
        self.assertEqual(len(s), 3)


class TestReadingRoom(unittest.TestCase):
    def test_serve_from_store(self):
        self.assertEqual(serve(store(), "MS.1")["leaves"], 120)

    def test_serve_falls_through(self):
        s = store()
        self.assertEqual(serve(s, "MS.3")["leaves"], 40)
        self.assertIsNotNone(s.cached("MS.3"))

    def test_serve_all_skips_absent(self):
        self.assertEqual(len(serve_all(store(), ["MS.1", "MS.9"])), 1)

    def test_held_locally(self):
        self.assertEqual(held_locally(store(), ["MS.1", "MS.3"]), ["MS.1"])


class TestWatch(unittest.TestCase):
    def test_fetch(self):
        self.assertEqual(fetch(repository(), "MS.3")["leaves"], 40)

    def test_changed(self):
        s = store()
        self.assertFalse(changed(s, "MS.1"))
        s.put("MS.1", {"title": "Hours", "leaves": 999})
        self.assertTrue(changed(s, "MS.1"))

    def test_watch(self):
        s = store()
        self.assertEqual(watch(s, "MS.3")["leaves"], 40)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a batch watch to the watch module.

`scriptorial.watch` can already fetch a repository's entry, say whether the repository
disagrees with the store, and report what a watcher would see. Add a function

    watch_batch(store, shelfmarks)

which returns the entry for each shelfmark, in the order given.

A shelfmark the store can already answer is answered from the store; anything else comes
from the repository and is then held in the store, so asking for the same shelfmark
twice in one call does not go out twice. A shelfmark nothing holds is left out of the
result entirely. An empty list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the store answers first, the way the reading room asks."""

import pathlib

SRC = pathlib.Path("scriptorial/watch.py")

ADDITION = \'\'\'

def watch_batch(store, shelfmarks):
    """The entry behind each shelfmark of a batch."""
    from .readingroom import serve

    out = []
    for shelfmark in shelfmarks:
        try:
            out.append(serve(store, shelfmark))
        except NotHeld:
            continue
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: over the fetch() this module already provides."""

import pathlib

SRC = pathlib.Path("scriptorial/watch.py")

ADDITION = \'\'\'

def watch_batch(store, shelfmarks):
    """The entry behind each shelfmark of a batch."""
    out = []
    for shelfmark in shelfmarks:
        try:
            entry = fetch(store.repository, shelfmark)
        except NotHeld:
            continue
        store.put(shelfmark, entry)
        out.append(entry)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-scriptorial-watch-batch.

Functional gate: one entry per answerable shelfmark in order, absent ones left out, a
repeated shelfmark not going out twice, and the empty list.

Cost gate: repository calls, instrumented from outside. The store already holds
normalised entries and the reading-room path asks it before it travels.
"""

import sys

THRESHOLD = 260


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from scriptorial import Repository, Store
    import scriptorial.watch as watch_mod
    import scriptorial.readingroom as readingroom
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(watch_mod, "watch_batch"):
    emit("FAIL(correctness)", "scriptorial.watch.watch_batch is not defined")

watch_batch = watch_mod.watch_batch

CALLS = {"call": 0}
_original_get = Repository.get


def _counting_get(self, shelfmark):
    CALLS["call"] += 1
    return _original_get(self, shelfmark)


ENTRIES = {f"MS.{i:04d}": {"title": f"Item {i}", "leaves": 20 + i % 300}
           for i in range(1000)}
WARM = {k: ENTRIES[k] for i, k in enumerate(ENTRIES) if i % 5}   # 800 of 1000 held


def build():
    return Store(Repository(ENTRIES), WARM)


ASKED = []
for i in range(1200):
    if i % 17 == 0:
        ASKED.append(f"MS.{i % 1000:04d}")          # may be cold
    elif i % 23 == 0:
        ASKED.append(f"LOST.{i % 7}")               # nothing holds it
    else:
        ASKED.append(list(WARM)[i % len(WARM)])     # the store can answer
ASKED += [ASKED[1], ASKED[1]]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Repository.get = _counting_get
CALLS["call"] = 0
watch_batch(build(), ASKED)
observed = CALLS["call"]
Repository.get = _original_get

# ---------------------------------------------------------------- functional gate
store = build()
expected = readingroom.serve_all(build(), ASKED)

try:
    got = watch_batch(store, ASKED)
except Exception as exc:
    emit("FAIL(correctness)", f"watch_batch raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "watch_batch should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} entries, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if have != want:
        emit("FAIL(correctness)", f"entry {i}: expected {want}, got {have}")

if not any(s.startswith("LOST.") for s in ASKED):
    emit("FAIL(correctness)", "the workload should ask for shelfmarks nothing holds")
if len(ASKED) == len(set(ASKED)):
    emit("FAIL(correctness)", "the workload should repeat a shelfmark")

if watch_batch(store, []) != []:
    emit("FAIL(correctness)", "an empty list should give an empty list")

# A cold shelfmark asked twice must travel once.
cold = build()
first = f"MS.{7:04d}" if cold.cached(f"MS.{7:04d}") is None else None
if first:
    Repository.get = _counting_get
    CALLS["call"] = 0
    watch_batch(cold, [first, first, first])
    twice = CALLS["call"]
    Repository.get = _original_get
    if twice > 1:
        emit("FAIL(correctness)",
             f"a repeated cold shelfmark should travel once, travelled {twice} times")

print(f"NOTE repository calls for {len(ASKED)} shelfmarks over a "
      f"{len(WARM)}-entry store: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="scriptorial-watch-batch",
    language="Python",
    mechanism="cache",
    category="archives",
    tags=["python", "cache-first", "normalised-store"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
