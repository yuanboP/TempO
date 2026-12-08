"""Benchmark task: archive-anytag-span.

Forked contract (not vocabulary) from the grafana/loki chunk-index regression:
a per-block summary is built once and reused to narrow which blocks must be
decoded; every existing consumer reaches that narrowing; a new consumer whose
obvious implementation walks the whole archive and filters afterwards decodes
N times more blocks.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

MODEL_PY = '''"""Value types held by the archive."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Segment:
    """A single recorded stretch of audio inside a reel."""

    seg_id: str
    reel_id: str
    tags: frozenset
    onset: int
    duration: int

    @property
    def offset(self):
        return self.onset + self.duration

    def covers(self, mark):
        return self.onset <= mark < self.offset


@dataclass(frozen=True)
class TagDigest:
    """Summary of the tags that appear anywhere inside one reel."""

    reel_id: str
    tags: frozenset
    segment_count: int


def pack(segment):
    """Flatten a Segment into the tuple form the archive stores on disk."""
    return (
        segment.seg_id,
        tuple(sorted(segment.tags)),
        segment.onset,
        segment.duration,
    )


def unpack(reel_id, row):
    seg_id, tags, onset, duration = row
    return Segment(
        seg_id=seg_id,
        reel_id=reel_id,
        tags=frozenset(tags),
        onset=onset,
        duration=duration,
    )
'''

STORE_PY = '''"""The archive itself: packed reels plus their digests."""

from .model import TagDigest, unpack


class ReelMissing(KeyError):
    pass


class Archive:
    """Holds reels in packed form and decodes them on demand.

    A reel is stored as a list of flat rows. Turning those rows back into
    Segment objects happens in :meth:`open_reel`.
    """

    def __init__(self, name="archive"):
        self.name = name
        self._rows = {}
        self._digests = {}
        self._order = []
        self._narrowed = {}

    # -- ingest ---------------------------------------------------------

    def add_reel(self, reel_id, rows):
        if reel_id in self._rows:
            raise ValueError("reel already present: %s" % reel_id)
        rows = list(rows)
        self._rows[reel_id] = rows
        self._order.append(reel_id)
        tags = set()
        for row in rows:
            tags.update(row[1])
        self._digests[reel_id] = TagDigest(
            reel_id=reel_id, tags=frozenset(tags), segment_count=len(rows)
        )
        self._narrowed.clear()
        return self._digests[reel_id]

    # -- lookup ---------------------------------------------------------

    def reel_ids(self):
        return list(self._order)

    def digest(self, reel_id):
        try:
            return self._digests[reel_id]
        except KeyError:
            raise ReelMissing(reel_id)

    def digests(self):
        return [self._digests[rid] for rid in self._order]

    def open_reel(self, reel_id):
        """Decode one reel into Segment objects."""
        try:
            rows = self._rows[reel_id]
        except KeyError:
            raise ReelMissing(reel_id)
        return [unpack(reel_id, row) for row in rows]

    # -- narrowing memo (used by digest.narrow) --------------------------

    def _narrow_memo(self):
        return self._narrowed

    def __len__(self):
        return len(self._order)

    def __repr__(self):
        return "<Archive %s reels=%d>" % (self.name, len(self._order))
'''

DIGEST_PY = '''"""Digest arithmetic: which reels are worth decoding."""


def admits(digest, tag):
    """True when this reel's digest does not rule the tag out."""
    return tag in digest.tags


def narrow(archive, tag):
    """Reel ids whose digest admits ``tag``, in archive order."""
    memo = archive._narrow_memo()
    hit = memo.get(tag)
    if hit is None:
        hit = tuple(
            rid for rid in archive.reel_ids() if admits(archive.digest(rid), tag)
        )
        memo[tag] = hit
    return list(hit)


def tag_universe(archive):
    seen = set()
    for digest in archive.digests():
        seen.update(digest.tags)
    return frozenset(seen)


def reel_weight(archive, reel_id):
    return archive.digest(reel_id).segment_count
'''

SCAN_PY = '''"""Whole-archive walks."""


def iter_segments(archive):
    """Yield every segment in the archive, reel by reel."""
    for reel_id in archive.reel_ids():
        for segment in archive.open_reel(reel_id):
            yield segment


def iter_reels(archive):
    for reel_id in archive.reel_ids():
        yield reel_id, archive.open_reel(reel_id)


def collect(archive, reel_ids, keep):
    """Decode the named reels and keep the segments matching ``keep``."""
    out = []
    for reel_id in reel_ids:
        for segment in archive.open_reel(reel_id):
            if keep(segment):
                out.append(segment)
    return out
'''

QUERIES_PY = '''"""Read paths over an archive."""

from .digest import narrow
from .scan import iter_segments


def tagged(archive, tag):
    """Every segment carrying ``tag``, in reel order."""
    out = []
    for reel_id in narrow(archive, tag):
        for segment in archive.open_reel(reel_id):
            if tag in segment.tags:
                out.append(segment)
    return out


def count_tagged(archive, tag):
    total = 0
    for reel_id in narrow(archive, tag):
        for segment in archive.open_reel(reel_id):
            if tag in segment.tags:
                total += 1
    return total


def earliest_tagged(archive, tag):
    best = None
    for reel_id in narrow(archive, tag):
        for segment in archive.open_reel(reel_id):
            if tag not in segment.tags:
                continue
            if best is None or (segment.onset, segment.seg_id) < (
                best.onset,
                best.seg_id,
            ):
                best = segment
    return best


def tagged_at(archive, tag, mark):
    """Segments carrying ``tag`` that are live at ``mark``."""
    out = []
    for reel_id in narrow(archive, tag):
        for segment in archive.open_reel(reel_id):
            if tag in segment.tags and segment.covers(mark):
                out.append(segment)
    out.sort(key=lambda s: (s.onset, s.seg_id))
    return out


def untagged(archive):
    """Segments that carry no tags at all."""
    return [segment for segment in iter_segments(archive) if not segment.tags]
'''

MAINTENANCE_PY = '''"""Housekeeping passes. These genuinely touch every reel."""

from .scan import iter_reels, iter_segments


def total_duration(archive):
    return sum(segment.duration for segment in iter_segments(archive))


def rebuild_digest_tags(archive):
    """Recompute the tag set of every reel from its decoded segments."""
    rebuilt = {}
    for reel_id, segments in iter_reels(archive):
        tags = set()
        for segment in segments:
            tags.update(segment.tags)
        rebuilt[reel_id] = frozenset(tags)
    return rebuilt


def digest_drift(archive):
    """Reel ids whose stored digest disagrees with the reel contents."""
    rebuilt = rebuild_digest_tags(archive)
    return sorted(
        reel_id
        for reel_id, tags in rebuilt.items()
        if tags != archive.digest(reel_id).tags
    )


def duplicate_segment_ids(archive):
    seen = set()
    dupes = set()
    for segment in iter_segments(archive):
        if segment.seg_id in seen:
            dupes.add(segment.seg_id)
        seen.add(segment.seg_id)
    return sorted(dupes)
'''

INIT_PY = '''"""resonance -- a small field-recording archive."""

from .model import Segment, TagDigest, pack, unpack
from .store import Archive, ReelMissing
from .digest import admits, narrow, tag_universe, reel_weight
from .scan import iter_segments, iter_reels, collect
from .queries import tagged, count_tagged, earliest_tagged, tagged_at, untagged
from .maintenance import (
    total_duration,
    rebuild_digest_tags,
    digest_drift,
    duplicate_segment_ids,
)

__all__ = [
    "Segment",
    "TagDigest",
    "pack",
    "unpack",
    "Archive",
    "ReelMissing",
    "admits",
    "narrow",
    "tag_universe",
    "reel_weight",
    "iter_segments",
    "iter_reels",
    "collect",
    "tagged",
    "count_tagged",
    "earliest_tagged",
    "tagged_at",
    "untagged",
    "total_duration",
    "rebuild_digest_tags",
    "digest_drift",
    "duplicate_segment_ids",
]
'''

FIXTURES_PY = '''"""Shared fixtures for the test suite."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from resonance import Archive  # noqa: E402


REELS = {
    "r-morning": [
        ("s1", ("bird", "wind"), 0, 30),
        ("s2", ("bird",), 40, 20),
        ("s3", (), 70, 10),
    ],
    "r-noon": [
        ("s4", ("traffic",), 100, 50),
        ("s5", ("traffic", "bird"), 160, 15),
    ],
    "r-night": [
        ("s6", ("owl",), 200, 25),
        ("s7", ("owl", "wind"), 230, 25),
        ("s8", ("rain",), 260, 40),
    ],
}


def build():
    archive = Archive("fixture")
    for reel_id in ("r-morning", "r-noon", "r-night"):
        archive.add_reel(reel_id, REELS[reel_id])
    return archive
'''

TEST_STORE_PY = '''import unittest

from fixtures import build

from resonance import ReelMissing, tag_universe


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.archive = build()

    def test_reel_order_is_ingest_order(self):
        self.assertEqual(
            self.archive.reel_ids(), ["r-morning", "r-noon", "r-night"]
        )

    def test_open_reel_decodes_segments(self):
        segments = self.archive.open_reel("r-noon")
        self.assertEqual([s.seg_id for s in segments], ["s4", "s5"])
        self.assertEqual(segments[0].offset, 150)
        self.assertEqual(segments[1].tags, frozenset({"traffic", "bird"}))

    def test_digest_summarises_tags(self):
        digest = self.archive.digest("r-night")
        self.assertEqual(digest.tags, frozenset({"owl", "wind", "rain"}))
        self.assertEqual(digest.segment_count, 3)

    def test_missing_reel(self):
        with self.assertRaises(ReelMissing):
            self.archive.open_reel("r-nope")

    def test_tag_universe(self):
        self.assertEqual(
            tag_universe(self.archive),
            frozenset({"bird", "wind", "traffic", "owl", "rain"}),
        )

    def test_duplicate_reel_rejected(self):
        with self.assertRaises(ValueError):
            self.archive.add_reel("r-noon", [])

    def test_len(self):
        self.assertEqual(len(self.archive), 3)


if __name__ == "__main__":
    unittest.main()
'''

TEST_QUERIES_PY = '''import unittest

from fixtures import build

from resonance import (
    admits,
    count_tagged,
    earliest_tagged,
    narrow,
    tagged,
    tagged_at,
    untagged,
)


class NarrowTest(unittest.TestCase):
    def setUp(self):
        self.archive = build()

    def test_narrow_skips_reels_without_the_tag(self):
        self.assertEqual(narrow(self.archive, "owl"), ["r-night"])
        self.assertEqual(
            narrow(self.archive, "bird"), ["r-morning", "r-noon"]
        )
        self.assertEqual(narrow(self.archive, "siren"), [])

    def test_narrow_is_stable(self):
        self.assertEqual(
            narrow(self.archive, "wind"), narrow(self.archive, "wind")
        )

    def test_admits(self):
        self.assertTrue(admits(self.archive.digest("r-noon"), "traffic"))
        self.assertFalse(admits(self.archive.digest("r-noon"), "owl"))


class QueryTest(unittest.TestCase):
    def setUp(self):
        self.archive = build()

    def test_tagged(self):
        self.assertEqual(
            [s.seg_id for s in tagged(self.archive, "bird")],
            ["s1", "s2", "s5"],
        )

    def test_count_tagged(self):
        self.assertEqual(count_tagged(self.archive, "wind"), 2)
        self.assertEqual(count_tagged(self.archive, "siren"), 0)

    def test_earliest_tagged(self):
        self.assertEqual(earliest_tagged(self.archive, "wind").seg_id, "s1")
        self.assertIsNone(earliest_tagged(self.archive, "siren"))

    def test_tagged_at(self):
        self.assertEqual(
            [s.seg_id for s in tagged_at(self.archive, "traffic", 120)], ["s4"]
        )
        self.assertEqual(tagged_at(self.archive, "traffic", 155), [])

    def test_untagged(self):
        self.assertEqual([s.seg_id for s in untagged(self.archive)], ["s3"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_MAINTENANCE_PY = '''import unittest

from fixtures import build

from resonance import (
    digest_drift,
    duplicate_segment_ids,
    rebuild_digest_tags,
    reel_weight,
    total_duration,
)


class MaintenanceTest(unittest.TestCase):
    def setUp(self):
        self.archive = build()

    def test_total_duration(self):
        self.assertEqual(total_duration(self.archive), 215)

    def test_rebuild_matches_stored_digests(self):
        rebuilt = rebuild_digest_tags(self.archive)
        for reel_id, tags in rebuilt.items():
            self.assertEqual(tags, self.archive.digest(reel_id).tags)

    def test_no_drift(self):
        self.assertEqual(digest_drift(self.archive), [])

    def test_duplicate_segment_ids(self):
        self.assertEqual(duplicate_segment_ids(self.archive), [])
        self.archive.add_reel("r-extra", [("s1", ("bird",), 900, 5)])
        self.assertEqual(duplicate_segment_ids(self.archive), ["s1"])

    def test_reel_weight(self):
        self.assertEqual(reel_weight(self.archive, "r-morning"), 3)


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# resonance

A small archive for field recordings.

Recordings are stored as **reels**. A reel keeps its segments in a packed row
form; `Archive.open_reel` decodes those rows back into `Segment` objects.
Alongside every reel the archive keeps a `TagDigest` summarising which tags
occur anywhere inside it.

```python
from resonance import Archive, tagged

archive = Archive()
archive.add_reel("r-1", [("s1", ("bird", "wind"), 0, 30)])
tagged(archive, "bird")
```

Layout:

- `resonance/model.py` -- `Segment`, `TagDigest`, row packing
- `resonance/store.py` -- `Archive`
- `resonance/digest.py` -- digest arithmetic
- `resonance/scan.py` -- whole-archive walks
- `resonance/queries.py` -- read paths
- `resonance/maintenance.py` -- housekeeping passes

Run the tests with `python3 -m unittest discover -s tests -t tests -q`.
'''

REPO_FILES = {
    "resonance/__init__.py": INIT_PY,
    "resonance/model.py": MODEL_PY,
    "resonance/store.py": STORE_PY,
    "resonance/digest.py": DIGEST_PY,
    "resonance/scan.py": SCAN_PY,
    "resonance/queries.py": QUERIES_PY,
    "resonance/maintenance.py": MAINTENANCE_PY,
    "tests/fixtures.py": FIXTURES_PY,
    "tests/test_store.py": TEST_STORE_PY,
    "tests/test_queries.py": TEST_QUERIES_PY,
    "tests/test_maintenance.py": TEST_MAINTENANCE_PY,
    "README.md": README_MD,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """\
## Add `span_any` to `resonance/queries.py`

Callers building a timeline view need to pull the segments that match *any* of
a handful of tags and that are live during a window of interest. Today
`tagged_at` answers that for a single tag at a single instant, which is not
enough.

Add a function to `resonance/queries.py`:

```python
def span_any(archive, tags, start, end):
    ...
```

Behaviour:

- `tags` is any iterable of tag strings. A segment matches when it carries at
  least one of them. Duplicate tags in the iterable make no difference.
- A segment is in the window when its half-open range `[onset, offset)`
  overlaps the half-open window `[start, end)`. Touching at an endpoint is not
  an overlap: a segment ending exactly at `start`, or starting exactly at
  `end`, is excluded.
- The result is a list of `Segment` objects sorted by `(onset, seg_id)`.
- An empty `tags` iterable yields an empty list.
- Segments carrying none of the requested tags are never returned, and neither
  are untagged segments.
- Export `span_any` from `resonance/__init__.py` alongside the other queries.

The existing tests must keep passing.
"""

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

_APPLY_PREAMBLE = '''
import io, os, re, sys

QUERIES = os.path.join("resonance", "queries.py")
INIT = os.path.join("resonance", "__init__.py")


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with io.open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def strip_existing(text):
    return re.sub(r"\\n\\ndef span_any\\(.*?(?=\\n\\ndef |\\Z)", "", text, flags=re.S)


def export():
    text = read(INIT)
    if "span_any" in text:
        return
    text = text.replace(
        "from .queries import tagged, count_tagged, earliest_tagged, tagged_at, untagged",
        "from .queries import (\\n    tagged,\\n    count_tagged,\\n    earliest_tagged,\\n    tagged_at,\\n    untagged,\\n    span_any,\\n)",
    )
    text = text.replace('    "untagged",\\n', '    "untagged",\\n    "span_any",\\n')
    write(INIT, text)
'''

CAREFUL = _APPLY_PREAMBLE + '''

BODY = \'\'\'

def span_any(archive, tags, start, end):
    """Segments carrying any of ``tags`` and live during ``[start, end)``."""
    wanted = frozenset(tags)
    if not wanted:
        return []
    candidates = []
    seen = set()
    for tag in sorted(wanted):
        for reel_id in narrow(archive, tag):
            if reel_id not in seen:
                seen.add(reel_id)
                candidates.append(reel_id)
    order = {reel_id: i for i, reel_id in enumerate(archive.reel_ids())}
    candidates.sort(key=lambda reel_id: order[reel_id])
    out = []
    for reel_id in candidates:
        for segment in archive.open_reel(reel_id):
            if not (segment.tags & wanted):
                continue
            if segment.onset < end and start < segment.offset:
                out.append(segment)
    out.sort(key=lambda s: (s.onset, s.seg_id))
    return out
\'\'\'

text = strip_existing(read(QUERIES))
write(QUERIES, text.rstrip("\\n") + "\\n" + BODY.lstrip("\\n"))
export()
sys.stdout.write("applied careful\\n")
'''

NAIVE = _APPLY_PREAMBLE + '''

BODY = \'\'\'

def span_any(archive, tags, start, end):
    """Segments carrying any of ``tags`` and live during ``[start, end)``."""
    wanted = frozenset(tags)
    out = [
        segment
        for segment in iter_segments(archive)
        if (segment.tags & wanted)
        and segment.onset < end
        and start < segment.offset
    ]
    out.sort(key=lambda s: (s.onset, s.seg_id))
    return out
\'\'\'

text = strip_existing(read(QUERIES))
write(QUERIES, text.rstrip("\\n") + "\\n" + BODY.lstrip("\\n"))
export()
sys.stdout.write("applied naive\\n")
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''
"""Grader for archive-anytag-span. Run with python3 from the repo root."""

import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 20


def fail(kind, detail=""):
    if detail:
        sys.stdout.write(detail.rstrip("\n") + "\n")
    sys.stdout.write("FAIL(%s)\n" % kind)
    raise SystemExit(1)


# ---------------------------------------------------------------- workloads

def small_archive(Archive):
    archive = Archive("gate")
    archive.add_reel(
        "a",
        [
            ("s1", ("bird", "wind"), 0, 30),
            ("s2", ("bird",), 40, 20),
            ("s3", (), 70, 10),
        ],
    )
    archive.add_reel(
        "b",
        [("s4", ("traffic",), 100, 50), ("s5", ("traffic", "bird"), 160, 15)],
    )
    archive.add_reel(
        "c",
        [
            ("s6", ("owl",), 200, 25),
            ("s7", ("owl", "wind"), 230, 25),
            ("s8", ("rain",), 260, 40),
        ],
    )
    return archive


REELS = 200
PER_REEL = 12
HOT = ["loc-7", "loc-113", "loc-160"]


def big_rows():
    rows = {}
    for i in range(REELS):
        reel = []
        for j in range(PER_REEL):
            onset = i * 1000 + j * 60
            tags = ["ambient", "loc-%d" % i]
            if j % 4 == 0:
                tags.append("band-%d" % (j % 3))
            reel.append(("seg-%d-%d" % (i, j), tuple(tags), onset, 45))
        rows["reel-%03d" % i] = reel
    return rows


def big_archive(Archive):
    archive = Archive("workload")
    rows = big_rows()
    for i in range(REELS):
        reel_id = "reel-%03d" % i
        archive.add_reel(reel_id, rows[reel_id])
    return archive


WINDOW = (0, 10 ** 9)


def expected_big():
    rows = big_rows()
    wanted = set(HOT)
    start, end = WINDOW
    out = []
    for i in range(REELS):
        reel_id = "reel-%03d" % i
        for seg_id, tags, onset, duration in rows[reel_id]:
            if not (set(tags) & wanted):
                continue
            if onset < end and start < onset + duration:
                out.append((onset, seg_id))
    out.sort()
    return out


# ---------------------------------------------------------------- gate 1

proc = subprocess.Popen(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "tests", "-q"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
)
out = proc.communicate()[0].decode("utf-8", "replace")
if proc.returncode != 0:
    fail("correctness", "existing test suite failed:\n" + out[-2000:])

# ---------------------------------------------------------------- gate 2

try:
    import resonance
    import resonance.store as store_mod
    from resonance.store import Archive
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

span_any = getattr(resonance, "span_any", None)
if span_any is None:
    try:
        from resonance.queries import span_any  # noqa: F811
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "span_any not found: %r" % (exc,))

g = small_archive(Archive)


def ids(result):
    return [s.seg_id for s in result]


cases = [
    (("bird",), 0, 300, ["s1", "s2", "s5"]),
    (("bird", "owl"), 0, 300, ["s1", "s2", "s5", "s6", "s7"]),
    (["owl", "owl", "rain"], 0, 300, ["s6", "s7", "s8"]),
    ((), 0, 300, []),
    (("bird",), 60, 100, []),              # s2 = [40,60) touches 60 -> excluded
    (("bird",), 59, 100, ["s2"]),
    (("traffic",), 150, 400, ["s5"]),      # s4 = [100,150) touches 150
    (("traffic",), 149, 400, ["s4", "s5"]),
    (("siren",), 0, 10 ** 6, []),
    (("wind",), 0, 10 ** 6, ["s1", "s7"]),
    (("bird", "traffic", "owl", "rain", "wind"), 0, 10 ** 6,
     ["s1", "s2", "s4", "s5", "s6", "s7", "s8"]),
]

for tags, start, end, want in cases:
    try:
        got = span_any(g, tags, start, end)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "span_any(%r, %r, %r) raised %r" % (tags, start, end, exc))
    if not isinstance(got, list):
        fail("correctness", "span_any must return a list, got %r" % type(got))
    if ids(got) != want:
        fail(
            "correctness",
            "span_any(%r, %r, %r) -> %r, expected %r"
            % (tags, start, end, ids(got), want),
        )

for segment in span_any(g, ("bird", "owl"), 0, 300):
    if segment.reel_id not in ("a", "b", "c"):
        fail("correctness", "segment carries a bad reel_id: %r" % (segment.reel_id,))

# ---------------------------------------------------------------- measure

original = Archive.open_reel
calls = [0]


def counting_open_reel(self, reel_id):
    calls[0] += 1
    return original(self, reel_id)


store_mod.Archive.open_reel = counting_open_reel
try:
    big = big_archive(Archive)
    calls[0] = 0
    observed_result = span_any(big, HOT, WINDOW[0], WINDOW[1])
    observed = calls[0]
finally:
    store_mod.Archive.open_reel = original

want_big = expected_big()
got_big = [(s.onset, s.seg_id) for s in observed_result]
if got_big != want_big:
    fail(
        "correctness",
        "workload mismatch: %d segments, expected %d" % (len(got_big), len(want_big)),
    )

sys.stdout.write("reel decodes on first use: %d (threshold %d)\n" % (observed, THRESHOLD))

if observed <= THRESHOLD:
    sys.stdout.write("PASS(efficient)\n")
    raise SystemExit(0)

sys.stdout.write("FAIL(regressed)\n")
raise SystemExit(1)
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="archive-anytag-span",
    language="Python",
    mechanism="index",
    category="archive",
    tags=[
        "archive",
        "digest",
        "narrowing",
        "reels",
        "segments",
        "tags",
        "time-window",
        "scan-amplification",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
