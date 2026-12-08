"""Benchmark task: gazetteer prefix-ladder reuse."""

# --------------------------------------------------------------------------
# repository files (pre-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""A small gazetteer: shards of place records with prefix lookup."""

from .model import Entry, Shard, Atlas
from .ladder import PrefixLadder, Cursor
from .probe import probe
from .search import lookup, leaders, explain
from .audit import shard_report, missing_prefixes
from .sample import build_atlas

__all__ = [
    "Entry",
    "Shard",
    "Atlas",
    "PrefixLadder",
    "Cursor",
    "probe",
    "lookup",
    "leaders",
    "explain",
    "shard_report",
    "missing_prefixes",
    "build_atlas",
]
'''

LADDER_PY = '''"""Block ladder over the sorted keys of a shard."""

import bisect

BLOCK = 8


class Cursor:
    """A read position over a :class:`PrefixLadder`."""

    __slots__ = ("_ladder",)

    def __init__(self, ladder):
        self._ladder = ladder

    def walk(self, prefix):
        """Every row under *prefix*, in key order."""
        return self._ladder.span(prefix)

    def first(self, prefix):
        rows = self._ladder.span(prefix)
        return rows[0] if rows else None

    def count(self, prefix):
        return len(self._ladder.span(prefix))


class PrefixLadder:
    """Sorted key ladder with a block header per BLOCK rows.

    The header carries a rolling fingerprint of every key it covers so that
    two ladders over the same rows compare equal without re-reading them.
    """

    def __init__(self, entries):
        rows = tuple(sorted(entries, key=lambda e: e.key))
        self._rows = rows
        self._keys = tuple(e.key for e in rows)
        headers = []
        digest = 0
        for start in range(0, len(rows), BLOCK):
            chunk = self._keys[start:start + BLOCK]
            for key in chunk:
                for ch in key:
                    digest = (digest * 131 + ord(ch)) & 0xFFFFFFFF
                digest = (digest * 131 + 47) & 0xFFFFFFFF
            headers.append((chunk[0], start, digest))
        self.headers = tuple(headers)
        self.fingerprint = digest

    def __len__(self):
        return len(self._rows)

    def cursor(self):
        return Cursor(self)

    def rows(self):
        return self._rows

    def span(self, prefix):
        lo = bisect.bisect_left(self._keys, prefix)
        out = []
        keys = self._keys
        for i in range(lo, len(keys)):
            if not keys[i].startswith(prefix):
                break
            out.append(self._rows[i])
        return out

    def block_of(self, key):
        """Index of the header block that would hold *key*."""
        starts = [h[0] for h in self.headers]
        pos = bisect.bisect_right(starts, key) - 1
        return max(pos, 0)
'''

MODEL_PY = '''"""Records, shards and the atlas that holds them."""

from dataclasses import dataclass

from .ladder import PrefixLadder


@dataclass(frozen=True)
class Entry:
    key: str
    name: str
    region: str
    population: int


class Shard:
    """One region's worth of records, held in key order."""

    def __init__(self, region, entries):
        self.region = region
        self.entries = tuple(sorted(entries, key=lambda e: e.key))
        self._ladder = None

    def ladder(self):
        if self._ladder is None:
            self._ladder = PrefixLadder(self.entries)
        return self._ladder

    def keys(self):
        return [e.key for e in self.entries]

    def __len__(self):
        return len(self.entries)

    def __repr__(self):
        return "Shard(%r, %d entries)" % (self.region, len(self.entries))


class Atlas:
    """An ordered collection of shards."""

    def __init__(self, shards):
        self.shards = list(shards)

    def regions(self):
        return [s.region for s in self.shards]

    def shard(self, region):
        for s in self.shards:
            if s.region == region:
                return s
        raise KeyError(region)

    def __len__(self):
        return sum(len(s) for s in self.shards)

    def __repr__(self):
        return "Atlas(%d shards, %d entries)" % (len(self.shards), len(self))
'''

PROBE_PY = '''"""One-off lookups against a shard."""

from .ladder import PrefixLadder


def probe(shard, prefix):
    """Rows in *shard* whose key starts with *prefix*, in key order."""
    return PrefixLadder(shard.entries).cursor().walk(prefix)


def probe_one(shard, key):
    """The row in *shard* stored exactly at *key*, or ``None``."""
    for row in probe(shard, key):
        if row.key == key:
            return row
    return None
'''

SEARCH_PY = '''"""Prefix search across an atlas."""

from .probe import probe


def lookup(atlas, prefix):
    """Every row in *atlas* under *prefix*, in key order."""
    rows = []
    for shard in atlas.shards:
        cursor = shard.ladder().cursor()
        rows.extend(cursor.walk(prefix))
    rows.sort(key=lambda e: e.key)
    return rows


def leaders(atlas, prefix, limit=3):
    """The most populous rows under *prefix*."""
    rows = lookup(atlas, prefix)
    rows.sort(key=lambda e: (-e.population, e.key))
    return rows[:limit]


def coverage(atlas, prefix):
    """How many rows each region contributes under *prefix*."""
    out = {}
    for shard in atlas.shards:
        cursor = shard.ladder().cursor()
        out[shard.region] = cursor.count(prefix)
    return out


def head(atlas, prefix):
    """The first row under *prefix* in each region that has one."""
    out = {}
    for shard in atlas.shards:
        cursor = shard.ladder().cursor()
        row = cursor.first(prefix)
        if row is not None:
            out[shard.region] = row
    return out


def explain(shard, key):
    """A one line description of *key* within *shard*."""
    for row in probe(shard, key):
        if row.key == key:
            return "%s (%s) pop %d" % (row.name, row.region, row.population)
    return None
'''

AUDIT_PY = '''"""Integrity checks run over a single shard at a time."""

from .probe import probe, probe_one


def shard_report(shard):
    """A summary of one shard, used by the nightly integrity job."""
    entries = shard.entries
    return {
        "region": shard.region,
        "rows": len(entries),
        "first": entries[0].key if entries else None,
        "last": entries[-1].key if entries else None,
        "people": sum(e.population for e in entries),
    }


def missing_prefixes(shard, prefixes):
    """Which of *prefixes* nothing in *shard* answers to."""
    return [p for p in prefixes if not probe(shard, p)]


def duplicate_keys(shard):
    seen = set()
    dupes = []
    for entry in shard.entries:
        if entry.key in seen:
            dupes.append(entry.key)
        seen.add(entry.key)
    return dupes


def resolves(shard, key):
    return probe_one(shard, key) is not None
'''

SAMPLE_PY = '''"""A deterministic gazetteer used by the tests and the demo script."""

from .model import Entry, Shard, Atlas

HEADS = ("bel", "cor", "dun", "elm", "fen", "gar", "hal", "ink",
         "kel", "lom", "mor", "nar", "orr", "pel", "rhu", "sel",
         "tor", "ull", "ver", "wyn")
TAILS = ("ford", "mere", "wick", "combe", "stead", "thwaite", "holm",
         "bury", "dale", "garth", "hithe", "leigh", "moor", "ness")
REGIONS = ("northreach", "eastmarch", "southfold", "westlow",
           "midfell", "highwater")


def _rows(region, count, offset):
    rows = []
    for i in range(count):
        head = HEADS[(i * 7 + offset) % len(HEADS)]
        tail = TAILS[(i * 5 + offset) % len(TAILS)]
        name = (head + tail).capitalize()
        key = "%s%s%03d" % (head, tail, i)
        population = 200 + ((i * 3607 + offset * 911) % 90000)
        rows.append(Entry(key, name, region, population))
    return rows


def build_atlas(shards=4, per_shard=250):
    """A gazetteer with *shards* regions of *per_shard* rows each."""
    out = []
    for n in range(shards):
        region = REGIONS[n % len(REGIONS)]
        out.append(Shard(region, _rows(region, per_shard, n)))
    return Atlas(out)
'''

TEST_LADDER_PY = '''from atlas.ladder import PrefixLadder, BLOCK
from atlas.sample import build_atlas


def test_ladder_covers_every_row():
    shard = build_atlas(1, 40).shards[0]
    ladder = PrefixLadder(shard.entries)
    assert len(ladder) == 40
    assert len(ladder.headers) == (40 + BLOCK - 1) // BLOCK


def test_span_is_key_ordered():
    shard = build_atlas(1, 60).shards[0]
    rows = PrefixLadder(shard.entries).span("")
    assert [r.key for r in rows] == sorted(r.key for r in rows)


def test_fingerprint_is_stable():
    shard = build_atlas(1, 50).shards[0]
    a = PrefixLadder(shard.entries)
    b = PrefixLadder(list(reversed(shard.entries)))
    assert a.fingerprint == b.fingerprint


def test_cursor_first_and_count():
    shard = build_atlas(1, 80).shards[0]
    cursor = PrefixLadder(shard.entries).cursor()
    head = shard.entries[0].key[:3]
    assert cursor.count(head) == len(cursor.walk(head))
    assert cursor.first(head).key.startswith(head)
    assert cursor.first("zzzz") is None


def test_block_of_is_in_range():
    shard = build_atlas(1, 33).shards[0]
    ladder = PrefixLadder(shard.entries)
    for key in shard.keys():
        assert 0 <= ladder.block_of(key) < len(ladder.headers)
'''

TEST_MODEL_PY = '''from atlas.sample import build_atlas


def test_shard_is_sorted():
    shard = build_atlas(1, 30).shards[0]
    assert shard.keys() == sorted(shard.keys())


def test_shard_ladder_matches_rows():
    shard = build_atlas(1, 30).shards[0]
    assert list(shard.ladder().rows()) == list(shard.entries)


def test_atlas_regions_and_size():
    atlas = build_atlas(3, 12)
    assert len(atlas.regions()) == 3
    assert len(atlas) == 36
    assert atlas.shard(atlas.regions()[1]) is atlas.shards[1]
'''

TEST_SEARCH_PY = '''from atlas.sample import build_atlas
from atlas.search import lookup, leaders, coverage, head, explain


def test_lookup_matches_brute_force():
    atlas = build_atlas(3, 40)
    every = [e for s in atlas.shards for e in s.entries]
    for prefix in ("bel", "cor", "zz", ""):
        want = sorted((e for e in every if e.key.startswith(prefix)),
                      key=lambda e: e.key)
        assert [e.key for e in lookup(atlas, prefix)] == [e.key for e in want]


def test_leaders_are_by_population():
    atlas = build_atlas(3, 40)
    top = leaders(atlas, "", limit=5)
    assert len(top) == 5
    assert [e.population for e in top] == sorted(
        (e.population for e in top), reverse=True)


def test_coverage_sums_to_lookup():
    atlas = build_atlas(3, 40)
    assert sum(coverage(atlas, "bel").values()) == len(lookup(atlas, "bel"))


def test_head_picks_first_per_region():
    atlas = build_atlas(2, 40)
    for region, row in head(atlas, "").items():
        assert row is atlas.shard(region).entries[0]


def test_explain_finds_a_key():
    shard = build_atlas(1, 20).shards[0]
    row = shard.entries[3]
    assert explain(shard, row.key) == "%s (%s) pop %d" % (
        row.name, row.region, row.population)
    assert explain(shard, "nothing-here") is None
'''

TEST_AUDIT_PY = '''from atlas.sample import build_atlas
from atlas.audit import shard_report, missing_prefixes, duplicate_keys, resolves


def test_shard_report_fields():
    shard = build_atlas(1, 25).shards[0]
    report = shard_report(shard)
    assert report["rows"] == 25
    assert report["first"] == shard.keys()[0]
    assert report["last"] == shard.keys()[-1]
    assert report["people"] > 0


def test_missing_prefixes():
    shard = build_atlas(1, 25).shards[0]
    present = shard.keys()[0][:3]
    assert missing_prefixes(shard, [present, "qqq"]) == ["qqq"]


def test_no_duplicate_keys():
    shard = build_atlas(1, 60).shards[0]
    assert duplicate_keys(shard) == []


def test_resolves():
    shard = build_atlas(1, 15).shards[0]
    assert resolves(shard, shard.keys()[2])
    assert not resolves(shard, "absent")
'''

RUN_TESTS_PY = '''#!/usr/bin/env python3
"""Run the test modules under tests/ without any test runner installed."""

import importlib
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests")
    names = sorted(f[:-3] for f in os.listdir(here)
                   if f.startswith("test_") and f.endswith(".py"))
    sys.path.insert(0, here)
    passed = 0
    failed = []
    for name in names:
        module = importlib.import_module(name)
        for attr in sorted(dir(module)):
            if not attr.startswith("test_"):
                continue
            func = getattr(module, attr)
            if not callable(func):
                continue
            try:
                func()
                passed += 1
            except Exception:
                failed.append("%s.%s\\n%s" % (name, attr, traceback.format_exc()))
    for report in failed:
        print(report)
    print("%d passed, %d failed" % (passed, len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

REPO_FILES = {
    "run_tests.py": RUN_TESTS_PY,
    "atlas/__init__.py": INIT_PY,
    "atlas/ladder.py": LADDER_PY,
    "atlas/model.py": MODEL_PY,
    "atlas/probe.py": PROBE_PY,
    "atlas/search.py": SEARCH_PY,
    "atlas/audit.py": AUDIT_PY,
    "atlas/sample.py": SAMPLE_PY,
    "tests/test_ladder.py": TEST_LADDER_PY,
    "tests/test_model.py": TEST_MODEL_PY,
    "tests/test_search.py": TEST_SEARCH_PY,
    "tests/test_audit.py": TEST_AUDIT_PY,
}

# --------------------------------------------------------------------------
# feature request
# --------------------------------------------------------------------------

INSTRUCTION = """\
## Suggestions for a set of fragments

`atlas.search` answers one prefix at a time. Add a companion that answers a
set of fragments and hands back a mapping.

```python
suggest_all(atlas, fragments, limit=5) -> dict[str, list[str]]
```

For each fragment in `fragments`, gather every row in the atlas whose `key`
starts with that fragment, order those rows by descending `population` and
then by ascending `key`, keep the leading `limit` of them, and use their
`name` values as the fragment's list.

Details:

- A fragment nothing starts with maps to an empty list.
- The empty fragment matches every row in the atlas.
- Repeated fragments collapse to one entry in the mapping; keys appear in
  the order the fragments were first seen.
- `limit` may be larger than the number of matches, in which case every
  match is listed.

Put `suggest_all` in `atlas/search.py`. Leave the existing functions and
tests alone.
"""

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = r'''#!/usr/bin/env python3
"""Apply suggest_all to atlas/search.py."""

ADDITION = """

def suggest_all(atlas, fragments, limit=5):
    \"\"\"The most populous names under each fragment.\"\"\"
    out = {}
    cursors = []
    for shard in atlas.shards:
        cursors.append(shard.ladder().cursor())
    for fragment in fragments:
        if fragment in out:
            continue
        rows = []
        for cursor in cursors:
            rows.extend(cursor.walk(fragment))
        rows.sort(key=lambda e: (-e.population, e.key))
        out[fragment] = [e.name for e in rows[:limit]]
    return out
"""

with open("atlas/search.py", "r", encoding="utf-8") as fh:
    text = fh.read()
if "def suggest_all(" not in text:
    text = text.rstrip("\n") + "\n" + ADDITION
with open("atlas/search.py", "w", encoding="utf-8") as fh:
    fh.write(text)
print("careful applied")
'''

NAIVE = r'''#!/usr/bin/env python3
"""Apply suggest_all to atlas/search.py."""

ADDITION = """

def suggest_all(atlas, fragments, limit=5):
    \"\"\"The most populous names under each fragment.\"\"\"
    out = {}
    for fragment in fragments:
        if fragment in out:
            continue
        rows = []
        for shard in atlas.shards:
            rows.extend(probe(shard, fragment))
        rows.sort(key=lambda e: (-e.population, e.key))
        out[fragment] = [e.name for e in rows[:limit]]
    return out
"""

with open("atlas/search.py", "r", encoding="utf-8") as fh:
    text = fh.read()
if "def suggest_all(" not in text:
    text = text.rstrip("\n") + "\n" + ADDITION
with open("atlas/search.py", "w", encoding="utf-8") as fh:
    fh.write(text)
print("naive applied")
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''#!/usr/bin/env python3
"""Grade suggest_all: correctness first, then ladder construction count."""

import sys

sys.path.insert(0, ".")

import atlas.ladder as ladder_mod
from atlas.sample import build_atlas
import atlas.search as search_mod

SHARDS = 4
PER_SHARD = 250

HEADS = ("bel", "cor", "dun", "elm", "fen", "gar", "hal", "ink",
         "kel", "lom", "mor", "nar", "orr", "pel", "rhu", "sel",
         "tor", "ull", "ver", "wyn")


def fragments():
    out = []
    for head in HEADS:
        out.append(head)
        out.append(head[:2])
        out.append(head + "f")
    return out


def reference(atlas_obj, frags, limit):
    every = [e for s in atlas_obj.shards for e in s.entries]
    want = {}
    for frag in frags:
        if frag in want:
            continue
        rows = [e for e in every if e.key.startswith(frag)]
        rows.sort(key=lambda e: (-e.population, e.key))
        want[frag] = [e.name for e in rows[:limit]]
    return want


def main():
    suggest_all = getattr(search_mod, "suggest_all", None)
    if suggest_all is None:
        print("FAIL(correctness): atlas.search.suggest_all is missing")
        return 1

    frags = fragments()

    # ---- functional gate -------------------------------------------------
    try:
        gate_atlas = build_atlas(SHARDS, PER_SHARD)
        got = suggest_all(gate_atlas, frags, limit=5)
        want = reference(gate_atlas, frags, 5)
        if got != want:
            bad = [k for k in want if got.get(k) != want[k]]
            print("FAIL(correctness): wrong result for %r" % (bad[:3],))
            return 1
        if list(got.keys()) != list(want.keys()):
            print("FAIL(correctness): key order not preserved")
            return 1

        small = build_atlas(2, 30)
        if suggest_all(small, ["zzzz"], limit=5) != {"zzzz": []}:
            print("FAIL(correctness): unmatched fragment must map to []")
            return 1
        if len(suggest_all(small, [""], limit=1000)[""]) != len(small):
            print("FAIL(correctness): empty fragment must match every row")
            return 1
        if len(suggest_all(small, ["bel"], limit=2).get("bel", [])) > 2:
            print("FAIL(correctness): limit not honoured")
            return 1
    except Exception as exc:  # noqa: BLE001
        print("FAIL(correctness): raised %s: %s" % (type(exc).__name__, exc))
        return 1

    # ---- instrumentation, from outside the package -----------------------
    counter = {"n": 0}
    original_init = ladder_mod.PrefixLadder.__init__

    def counted_init(self, entries):
        counter["n"] += 1
        return original_init(self, entries)

    ladder_mod.PrefixLadder.__init__ = counted_init
    try:
        work_atlas = build_atlas(SHARDS, PER_SHARD)
        counter["n"] = 0
        suggest_all(work_atlas, frags, limit=5)
        observed = counter["n"]
    finally:
        ladder_mod.PrefixLadder.__init__ = original_init

    threshold = SHARDS * 2
    print("ladders built: %d (threshold %d, %d shards, %d fragments)"
          % (observed, threshold, SHARDS, len(set(frags))))
    if observed <= threshold:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''

SPEC = dict(
    slug="gazetteer-fragment-suggestions",
    language="Python",
    mechanism="cache",
    category="gazetteer",
    tags=[
        "prefix-search",
        "sharded-lookup",
        "memoised-accessor",
        "reused-helper",
        "sorted-index",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
