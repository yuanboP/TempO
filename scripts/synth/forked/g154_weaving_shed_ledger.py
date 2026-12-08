"""Benchmark task: loomworks shed ledger.

Forked contract: a prepared structure whose construction is paid once and reused
by every existing consumer; a new per-item feature that reaches the structure
through a single-answer convenience helper rebuilds it once per item.
"""

# --------------------------------------------------------------------------
# repository files (pre-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""loomworks -- drafting and shed planning for shaft looms."""

from .draft import Draft, DraftError
from .shed import ShedTable, build_table, table_for, clear_tables
from .loom import Loom
from .query import shed_of, ends_on_shaft, shafts_of_treadle
from . import report

__all__ = [
    "Draft",
    "DraftError",
    "ShedTable",
    "build_table",
    "table_for",
    "clear_tables",
    "Loom",
    "shed_of",
    "ends_on_shaft",
    "shafts_of_treadle",
    "report",
]
'''

DRAFT_PY = '''"""Pattern drafts.

A draft is the three-part description a weaver writes down before dressing a
loom: which shaft each warp end is threaded through, which shafts each treadle
lifts, and the order the treadles are pressed in.
"""


class DraftError(ValueError):
    """Raised when a draft does not describe a loom that can be dressed."""


class Draft(object):
    def __init__(self, name, shafts, threading, tieup, treadling):
        self.name = name
        self.shafts = int(shafts)
        self.threading = tuple(int(s) for s in threading)
        self.tieup = tuple(tuple(sorted(set(int(s) for s in row))) for row in tieup)
        self.treadling = tuple(int(t) for t in treadling)
        self._check()

    def _check(self):
        if self.shafts < 2:
            raise DraftError("a draft needs at least two shafts")
        if not self.threading:
            raise DraftError("a draft needs at least one warp end")
        if not self.tieup:
            raise DraftError("a draft needs at least one treadle")
        if not self.treadling:
            raise DraftError("a draft needs at least one pick")
        for end, shaft in enumerate(self.threading):
            if not 0 <= shaft < self.shafts:
                raise DraftError(
                    "end %d threaded on shaft %d, loom has %d"
                    % (end, shaft, self.shafts)
                )
        for treadle, row in enumerate(self.tieup):
            if not row:
                raise DraftError("treadle %d lifts nothing" % treadle)
            for shaft in row:
                if not 0 <= shaft < self.shafts:
                    raise DraftError(
                        "treadle %d tied to shaft %d, loom has %d"
                        % (treadle, shaft, self.shafts)
                    )
        for pick, treadle in enumerate(self.treadling):
            if not 0 <= treadle < len(self.tieup):
                raise DraftError(
                    "pick %d presses treadle %d, tie-up has %d"
                    % (pick, treadle, len(self.tieup))
                )

    @property
    def ends(self):
        return len(self.threading)

    @property
    def picks(self):
        return len(self.treadling)

    def fingerprint(self):
        return (self.shafts, self.threading, self.tieup, self.treadling)

    def repeat(self, times):
        return Draft(
            self.name,
            self.shafts,
            self.threading,
            self.tieup,
            self.treadling * int(times),
        )

    def __repr__(self):
        return "<Draft %s %d shafts, %d ends, %d picks>" % (
            self.name,
            self.shafts,
            self.ends,
            self.picks,
        )
'''

SHED_PY = '''"""Shed tables.

The shed is the opening the shuttle passes through.  A shed table records, for
every pick of a draft, whether each warp end stands up or lies down.
"""


class ShedTable(object):
    def __init__(self, draft, rows):
        self.draft = draft
        self.rows = tuple(rows)

    def row(self, pick):
        return self.rows[pick]

    def column(self, end):
        return tuple(row[end] for row in self.rows)

    def raised_count(self, pick):
        return sum(self.rows[pick])

    def __len__(self):
        return len(self.rows)

    def __iter__(self):
        return iter(self.rows)


def build_table(draft):
    threading = draft.threading
    rows = []
    for treadle in draft.treadling:
        lifted = draft.tieup[treadle]
        row = []
        for shaft in threading:
            up = 0
            for tied in lifted:
                if tied == shaft:
                    up = 1
                    break
            row.append(up)
        rows.append(tuple(row))
    return ShedTable(draft, rows)


_TABLES = {}


def table_for(draft):
    key = draft.fingerprint()
    table = _TABLES.get(key)
    if table is None:
        table = build_table(draft)
        _TABLES[key] = table
    return table


def clear_tables():
    _TABLES.clear()
'''

QUERY_PY = '''"""Single answers about a draft.

These are the lookups the shell command and the drawdown viewer ask for when a
weaver points at one thing on screen.
"""

from . import shed


def shed_of(draft, pick):
    """The row of the shed for one pick: 1 where an end stands raised."""
    return shed.build_table(draft).row(pick)


def ends_on_shaft(draft, shaft):
    """Warp ends threaded through ``shaft``, ascending."""
    return tuple(end for end, s in enumerate(draft.threading) if s == shaft)


def shafts_of_treadle(draft, treadle):
    """Shafts the given treadle lifts, ascending."""
    return draft.tieup[treadle]
'''

LOOM_PY = '''"""Driving a dressed loom through a draft."""

from . import shed


class Loom(object):
    def __init__(self, draft):
        self.draft = draft
        self.position = 0

    def shed_at(self, pick):
        table = shed.table_for(self.draft)
        return table.row(pick % len(table))

    def advance(self):
        self.position = (self.position + 1) % self.draft.picks
        return self.position

    def throw(self, count):
        table = shed.table_for(self.draft)
        thrown = []
        for _ in range(count):
            thrown.append(table.row(self.position))
            self.advance()
        return thrown

    def treadle_order(self):
        return tuple(self.draft.treadling)

    def rest(self):
        self.position = 0
'''

REPORT_PY = '''"""Reports a weaver reads before committing yarn to a warp."""

from . import shed


def pick_balance(draft):
    """Raised ends minus lowered ends, one number per pick."""
    table = shed.table_for(draft)
    out = []
    for pick in range(len(table)):
        raised = table.raised_count(pick)
        out.append(2 * raised - draft.ends)
    return out


def end_coverage(draft):
    """Fraction of picks on which each warp end stands raised."""
    table = shed.table_for(draft)
    picks = len(table)
    return tuple(sum(table.column(end)) / float(picks) for end in range(draft.ends))


def float_lengths(draft):
    """Longest run of consecutive picks each warp end stays raised."""
    table = shed.table_for(draft)
    longest = []
    for end in range(draft.ends):
        column = table.column(end)
        best = 0
        run = 0
        for value in column:
            run = run + 1 if value else 0
            if run > best:
                best = run
        longest.append(best)
    return tuple(longest)


def summary(draft):
    """A one-line-per-field digest of the whole draft."""
    table = shed.table_for(draft)
    return {
        "name": draft.name,
        "ends": draft.ends,
        "picks": len(table),
        "shafts": draft.shafts,
        "widest_float": max(float_lengths(draft)),
        "mean_balance": sum(pick_balance(draft)) / float(len(table)),
    }
'''

PATTERNS_PY = '''"""A few drafts that ship with the package."""

from .draft import Draft


def plain_weave(ends=16, picks=16):
    threading = [end % 2 for end in range(ends)]
    tieup = [(0,), (1,)]
    treadling = [pick % 2 for pick in range(picks)]
    return Draft("plain weave", 2, threading, tieup, treadling)


def twill_2_2(ends=32, picks=32):
    threading = [end % 4 for end in range(ends)]
    tieup = [(0, 1), (1, 2), (2, 3), (3, 0)]
    treadling = [pick % 4 for pick in range(picks)]
    return Draft("2/2 twill", 4, threading, tieup, treadling)


def point_twill(ends=48, picks=48):
    run = list(range(8)) + list(range(6, 0, -1))
    threading = [run[end % len(run)] for end in range(ends)]
    tieup = [tuple(sorted({t, (t + 1) % 8, (t + 4) % 8})) for t in range(8)]
    treadling = [run[pick % len(run)] for pick in range(picks)]
    return Draft("point twill", 8, threading, tieup, treadling)
'''

CLI_PY = '''"""Small shell front end: loomworks-cli <pattern> <pick>."""

import sys

from . import patterns, query, report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: loomworks <plain|twill|point> [pick]")
        return 2
    builders = {
        "plain": patterns.plain_weave,
        "twill": patterns.twill_2_2,
        "point": patterns.point_twill,
    }
    if argv[0] not in builders:
        print("unknown pattern %r" % argv[0])
        return 2
    draft = builders[argv[0]]()
    if len(argv) > 1:
        pick = int(argv[1])
        row = query.shed_of(draft, pick)
        print("".join("^" if up else "." for up in row))
        return 0
    for key, value in sorted(report.summary(draft).items()):
        print("%-14s %s" % (key, value))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

TEST_DRAFT_PY = '''from loomworks.draft import Draft, DraftError
from loomworks import patterns

import pytest


def test_sizes():
    draft = patterns.twill_2_2(ends=24, picks=12)
    assert draft.ends == 24
    assert draft.picks == 12
    assert draft.shafts == 4


def test_repeat_extends_treadling():
    draft = patterns.plain_weave(ends=8, picks=4).repeat(3)
    assert draft.picks == 12
    assert draft.ends == 8


def test_fingerprint_is_hashable_and_stable():
    a = patterns.point_twill()
    b = patterns.point_twill()
    assert a.fingerprint() == b.fingerprint()
    assert len({a.fingerprint(), b.fingerprint()}) == 1


def test_bad_threading_rejected():
    with pytest.raises(DraftError):
        Draft("bad", 2, [0, 5], [(0,)], [0])


def test_bad_treadling_rejected():
    with pytest.raises(DraftError):
        Draft("bad", 2, [0, 1], [(0,)], [0, 3])


def test_empty_tieup_row_rejected():
    with pytest.raises(DraftError):
        Draft("bad", 2, [0, 1], [()], [0])
'''

TEST_SHED_PY = '''from loomworks import shed
from loomworks import patterns


def test_plain_weave_alternates():
    draft = patterns.plain_weave(ends=6, picks=4)
    table = shed.build_table(draft)
    assert table.row(0) == (1, 0, 1, 0, 1, 0)
    assert table.row(1) == (0, 1, 0, 1, 0, 1)


def test_column_reads_down_the_cloth():
    draft = patterns.plain_weave(ends=4, picks=4)
    table = shed.build_table(draft)
    assert table.column(0) == (1, 0, 1, 0)


def test_raised_count():
    draft = patterns.twill_2_2(ends=8, picks=4)
    table = shed.build_table(draft)
    assert table.raised_count(0) == 4


def test_table_for_returns_the_same_table():
    shed.clear_tables()
    draft = patterns.point_twill()
    first = shed.table_for(draft)
    second = shed.table_for(draft)
    assert first is second


def test_table_matches_a_hand_computation():
    draft = patterns.twill_2_2(ends=8, picks=8)
    table = shed.build_table(draft)
    for pick, treadle in enumerate(draft.treadling):
        lifted = set(draft.tieup[treadle])
        wanted = tuple(1 if s in lifted else 0 for s in draft.threading)
        assert table.row(pick) == wanted
'''

TEST_LOOM_PY = '''from loomworks import patterns
from loomworks.loom import Loom


def test_shed_at_matches_treadling():
    draft = patterns.twill_2_2(ends=8, picks=8)
    loom = Loom(draft)
    lifted = set(draft.tieup[draft.treadling[3]])
    wanted = tuple(1 if s in lifted else 0 for s in draft.threading)
    assert loom.shed_at(3) == wanted


def test_advance_wraps():
    draft = patterns.plain_weave(ends=4, picks=4)
    loom = Loom(draft)
    for _ in range(4):
        loom.advance()
    assert loom.position == 0


def test_throw_returns_one_row_per_shuttle_pass():
    draft = patterns.plain_weave(ends=4, picks=4)
    loom = Loom(draft)
    thrown = loom.throw(6)
    assert len(thrown) == 6
    assert thrown[0] == thrown[2]


def test_rest_returns_to_the_first_pick():
    draft = patterns.point_twill()
    loom = Loom(draft)
    loom.throw(5)
    loom.rest()
    assert loom.position == 0
'''

TEST_REPORT_PY = '''from loomworks import patterns, report


def test_pick_balance_is_zero_for_plain_weave():
    draft = patterns.plain_weave(ends=10, picks=6)
    assert report.pick_balance(draft) == [0] * 6


def test_end_coverage_is_half_for_plain_weave():
    draft = patterns.plain_weave(ends=8, picks=8)
    assert report.end_coverage(draft) == (0.5,) * 8


def test_float_lengths_for_twill():
    draft = patterns.twill_2_2(ends=8, picks=8)
    lengths = report.float_lengths(draft)
    assert len(lengths) == 8
    assert max(lengths) >= 2


def test_summary_fields():
    draft = patterns.point_twill()
    digest = report.summary(draft)
    assert digest["name"] == "point twill"
    assert digest["ends"] == draft.ends
    assert digest["picks"] == draft.picks
    assert digest["widest_float"] >= 1
'''

TEST_QUERY_PY = '''from loomworks import patterns, query


def test_shed_of_matches_the_pick():
    draft = patterns.twill_2_2(ends=8, picks=8)
    lifted = set(draft.tieup[draft.treadling[5]])
    wanted = tuple(1 if s in lifted else 0 for s in draft.threading)
    assert query.shed_of(draft, 5) == wanted


def test_ends_on_shaft():
    draft = patterns.plain_weave(ends=6, picks=2)
    assert query.ends_on_shaft(draft, 0) == (0, 2, 4)


def test_shafts_of_treadle():
    draft = patterns.twill_2_2()
    assert query.shafts_of_treadle(draft, 1) == (1, 2)
'''

README = '''# loomworks

Drafting tools for shaft looms.

    from loomworks import patterns, report

    draft = patterns.point_twill()
    print(report.summary(draft))

Modules
-------

* `draft`     -- the `Draft` value type and its validation
* `shed`      -- shed tables, built from a draft
* `loom`      -- walking a dressed loom through a draft
* `query`     -- single answers for the shell command and the viewer
* `report`    -- digests a weaver reads before warping
* `patterns`  -- drafts that ship with the package

Run the tests with `python3 -m pytest`.
'''

REPO_FILES = {
    "loomworks/__init__.py": INIT_PY,
    "loomworks/draft.py": DRAFT_PY,
    "loomworks/shed.py": SHED_PY,
    "loomworks/query.py": QUERY_PY,
    "loomworks/loom.py": LOOM_PY,
    "loomworks/report.py": REPORT_PY,
    "loomworks/patterns.py": PATTERNS_PY,
    "loomworks/cli.py": CLI_PY,
    "tests/test_draft.py": TEST_DRAFT_PY,
    "tests/test_shed.py": TEST_SHED_PY,
    "tests/test_loom.py": TEST_LOOM_PY,
    "tests/test_report.py": TEST_REPORT_PY,
    "tests/test_query.py": TEST_QUERY_PY,
    "README.md": README,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Add a shed ledger to `loomworks.report`

Weavers checking a draft against a photograph want to read the cloth pick by
pick rather than end by end. The reports we have describe columns of the
drawdown; this one describes rows.

Add `shed_ledger(draft)` to `loomworks/report.py`. It returns a list with one
entry per pick, in treadling order. Each entry is a dict with exactly these
keys:

* `"pick"` -- the 0-based index of the pick
* `"treadle"` -- the treadle number pressed on that pick
* `"raised"` -- a tuple of the 0-based warp end indices standing raised on that
  pick, in ascending order
* `"balance"` -- the number of raised ends minus the number of lowered ends

For a four-end plain weave woven for two picks:

```python
>>> from loomworks import patterns, report
>>> report.shed_ledger(patterns.plain_weave(ends=4, picks=2))
[{'pick': 0, 'treadle': 0, 'raised': (0, 2), 'balance': 0},
 {'pick': 1, 'treadle': 1, 'raised': (1, 3), 'balance': 0}]
```

The existing reports and tests must keep working unchanged.
'''

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

CAREFUL = r'''import io
import os

PATH = os.path.join("loomworks", "report.py")

ADDITION = """

def shed_ledger(draft):
    # One entry per pick, in treadling order.
    table = shed.table_for(draft)
    ledger = []
    for pick, treadle in enumerate(draft.treadling):
        row = table.row(pick)
        raised = tuple(end for end, up in enumerate(row) if up)
        ledger.append(
            {
                "pick": pick,
                "treadle": treadle,
                "raised": raised,
                "balance": 2 * len(raised) - len(row),
            }
        )
    return ledger
"""

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("applied careful reference to %s" % PATH)
'''

NAIVE = r'''import io
import os

PATH = os.path.join("loomworks", "report.py")

ADDITION = """

def shed_ledger(draft):
    # One entry per pick, in treadling order.
    ledger = []
    for pick, treadle in enumerate(draft.treadling):
        row = query.shed_of(draft, pick)
        raised = tuple(end for end, up in enumerate(row) if up)
        ledger.append(
            {
                "pick": pick,
                "treadle": treadle,
                "raised": raised,
                "balance": 2 * len(raised) - len(row),
            }
        )
    return ledger
"""

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

source = source.replace("from . import shed\n", "from . import query, shed\n", 1)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("applied naive reference to %s" % PATH)
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Grader for the loomworks shed-ledger task.

Run from the repository root:  python3 oracle.py
"""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 4


def verdict(kind, message=""):
    if message:
        print(message)
    print("%s(%s)" % ("PASS" if kind == "efficient" else "FAIL", kind))
    raise SystemExit(0 if kind == "efficient" else 1)


def make_draft(name, ends, picks, shafts, treadles, seed):
    threading = [((end * seed) + (end // 3)) % shafts for end in range(ends)]
    tieup = []
    for treadle in range(treadles):
        lifted = sorted({(treadle * 2 + k + seed) % shafts for k in range(shafts // 2)})
        tieup.append(tuple(lifted))
    treadling = [((pick * 3) + seed) % treadles for pick in range(picks)]
    return Draft(name, shafts, threading, tieup, treadling)


def expected_ledger(draft):
    out = []
    for pick, treadle in enumerate(draft.treadling):
        lifted = set(draft.tieup[treadle])
        raised = tuple(
            end for end, shaft in enumerate(draft.threading) if shaft in lifted
        )
        out.append(
            {
                "pick": pick,
                "treadle": treadle,
                "raised": raised,
                "balance": 2 * len(raised) - draft.ends,
            }
        )
    return out


try:
    from loomworks.draft import Draft
    from loomworks import patterns, report
    import loomworks.shed as shed_module
except Exception as exc:  # pragma: no cover
    verdict("correctness", "package does not import: %r" % (exc,))

ledger_fn = getattr(report, "shed_ledger", None)
if not callable(ledger_fn):
    verdict("correctness", "report.shed_ledger is missing or not callable")

# ---- functional gate ------------------------------------------------------

gate_drafts = [
    patterns.plain_weave(ends=4, picks=2),
    patterns.plain_weave(ends=12, picks=9),
    patterns.twill_2_2(ends=20, picks=13),
    patterns.point_twill(ends=30, picks=21),
    make_draft("gate-a", 17, 11, 5, 4, 1),
    make_draft("gate-b", 41, 23, 8, 6, 3),
]

for draft in gate_drafts:
    try:
        got = ledger_fn(draft)
    except Exception as exc:
        verdict("correctness", "shed_ledger(%r) raised %r" % (draft, exc))
    want = expected_ledger(draft)
    if not isinstance(got, list):
        verdict("correctness", "shed_ledger must return a list, got %r" % type(got))
    if len(got) != len(want):
        verdict(
            "correctness",
            "shed_ledger(%r) returned %d entries, expected %d"
            % (draft, len(got), len(want)),
        )
    for index, (entry, reference) in enumerate(zip(got, want)):
        if not isinstance(entry, dict):
            verdict("correctness", "entry %d is %r, expected a dict" % (index, type(entry)))
        if set(entry) != set(reference):
            verdict(
                "correctness",
                "entry %d has keys %r, expected %r"
                % (index, sorted(entry), sorted(reference)),
            )
        for key in reference:
            value = entry[key]
            if key == "raised":
                value = tuple(value)
            if value != reference[key]:
                verdict(
                    "correctness",
                    "entry %d key %r is %r, expected %r"
                    % (index, key, entry[key], reference[key]),
                )

# reports that were already there must be untouched
if report.pick_balance(patterns.plain_weave(ends=10, picks=6)) != [0] * 6:
    verdict("correctness", "pick_balance no longer agrees with plain weave")

# ---- cost gate ------------------------------------------------------------

count_draft = make_draft("workload", 240, 60, 8, 6, 5)

original_build = shed_module.build_table
builds = []


def counting_build(draft):
    builds.append(draft.name)
    return original_build(draft)


shed_module.build_table = counting_build
try:
    ledger_fn(count_draft)
finally:
    shed_module.build_table = original_build

observed = len(builds)
print(
    "shed tables built on the first ledger of a %d-pick draft: %d (threshold <= %d)"
    % (count_draft.picks, observed, THRESHOLD)
)

if observed <= THRESHOLD:
    verdict("efficient")
verdict("regressed")
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="weaving-shed-ledger",
    language="Python",
    mechanism="cache",
    category="weaving",
    tags=[
        "shed-table",
        "memoisation",
        "per-item-rebuild",
        "convenience-helper",
        "loom",
        "reporting",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
