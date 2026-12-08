"""Benchmark task: loomworks / floating-selvedge cloth render."""

# ---------------------------------------------------------------- repo files

INIT = '''"""loomworks -- drafting and cloth simulation for multi-shaft floor looms."""

from .draft import Draft
from .compiler import ShedProgram, compile_shed
from .weave import weave_cloth, pick_row, face_counts
from .reed import Reed

__all__ = [
    "Draft",
    "ShedProgram",
    "compile_shed",
    "weave_cloth",
    "pick_row",
    "face_counts",
    "Reed",
]
'''

COMPILER = '''"""Turns a draft\'s threading and tie-up into a shed for every treadle."""


class ShedProgram:
    """The lifted/sunk state of every warp end, one row per treadle."""

    __slots__ = ("ends", "rows")

    def __init__(self, ends, rows):
        self.ends = ends
        self.rows = rows

    def row(self, treadle):
        if treadle < 0 or treadle >= len(self.rows):
            raise ValueError("treadle %r is not tied up" % (treadle,))
        return self.rows[treadle]

    def __len__(self):
        return len(self.rows)

    def __repr__(self):
        return "<ShedProgram %d treadles x %d ends>" % (len(self.rows), self.ends)


def compile_shed(draft):
    """Resolve the tie-up against the threading, end by end."""
    threading = draft.threading
    rows = []
    for lifted in draft.tie_up:
        row = []
        for shaft in threading:
            row.append(shaft in lifted)
        rows.append(tuple(row))
    return ShedProgram(len(threading), tuple(rows))
'''

DRAFT = '''"""The draft: threading, tie-up and treadling for one length of cloth."""

from . import compiler


class Draft:
    """A weaving draft.

    ``threading`` gives the shaft each warp end is heddled on, front to back.
    ``tie_up`` gives, for each treadle, the shafts that treadle raises.
    ``treadling`` gives the treadle pressed for each pick, in weaving order.
    """

    def __init__(self, name, threading, tie_up, treadling, shafts=None):
        self.name = name
        self.threading = tuple(threading)
        self.tie_up = tuple(frozenset(t) for t in tie_up)
        self.treadling = tuple(treadling)
        if shafts is None:
            shafts = max(self.threading) + 1 if self.threading else 0
        self.shafts = shafts
        self._program = None

    def shed(self):
        if self._program is None:
            self._program = compiler.compile_shed(self)
        return self._program

    def ends(self):
        return len(self.threading)

    def picks(self):
        return len(self.treadling)

    def treadles(self):
        return len(self.tie_up)

    def with_floating_selvedge(self, lifted):
        """A draft carrying one extra edge end on each side of the warp.

        The edge ends sit on a shaft of their own, tied to every treadle when
        ``lifted`` is true and to none of them otherwise.
        """
        shaft = self.shafts
        threading = (shaft,) + self.threading + (shaft,)
        if lifted:
            tie_up = tuple(t | {shaft} for t in self.tie_up)
        else:
            tie_up = self.tie_up
        return Draft(self.name, threading, tie_up, self.treadling, shafts=shaft + 1)

    def rethreaded(self, threading):
        """The same tie-up and treadling over a different threading."""
        return Draft(self.name, threading, self.tie_up, self.treadling)

    def retreadled(self, treadling):
        """The same threading and tie-up woven in a different order."""
        return Draft(self.name, self.threading, self.tie_up, treadling,
                     shafts=self.shafts)

    def __repr__(self):
        return "<Draft %r %d ends x %d picks on %d shafts>" % (
            self.name, self.ends(), self.picks(), self.shafts)
'''

WEAVE = '''"""Cloth simulation: which warp ends ride above the weft on each pick."""


def weave_cloth(draft):
    """One row per pick, True where the warp end is lifted."""
    program = draft.shed()
    return [program.row(treadle) for treadle in draft.treadling]


def pick_row(draft, index):
    """The lifted-end row for a single pick of ``draft``."""
    return draft.shed().row(draft.treadling[index])


def face_counts(draft):
    """How many picks each warp end spends on the face of the cloth."""
    program = draft.shed()
    counts = [0] * draft.ends()
    for treadle in draft.treadling:
        row = program.row(treadle)
        for end, up in enumerate(row):
            if up:
                counts[end] += 1
    return tuple(counts)
'''

ANALYSIS = '''"""Reports a weaver runs over a draft before dressing the loom."""

from .weave import weave_cloth


def float_lengths(draft):
    """The longest run of consecutive picks each warp end stays lifted."""
    program = draft.shed()
    best = [0] * draft.ends()
    run = [0] * draft.ends()
    for treadle in draft.treadling:
        row = program.row(treadle)
        for end, up in enumerate(row):
            if up:
                run[end] += 1
                if run[end] > best[end]:
                    best[end] = run[end]
            else:
                run[end] = 0
    return tuple(best)


def selvedge_takeup(draft):
    """Edge-end lifts over the whole cloth, with the selvedges down and up."""
    totals = []
    for state in (False, True):
        edged = draft.with_floating_selvedge(state)
        program = edged.shed()
        lifts = 0
        for treadle in edged.treadling:
            row = program.row(treadle)
            lifts += int(row[0]) + int(row[-1])
        totals.append(lifts)
    return tuple(totals)


def balance(draft):
    """Fraction of the cloth that is warp-faced, pick by pick."""
    rows = weave_cloth(draft)
    ends = draft.ends()
    return tuple(sum(1 for up in row if up) / ends for row in rows)


def sett_hint(draft, reed):
    """Finished width in inches for the draft sleyed through ``reed``."""
    return reed.width(draft.ends())
'''

REED = '''"""Reed and sley: how warp ends are grouped into dents."""


class Reed:
    def __init__(self, dents_per_inch, ends_per_dent=2):
        if dents_per_inch <= 0:
            raise ValueError("dents_per_inch must be positive")
        if ends_per_dent <= 0:
            raise ValueError("ends_per_dent must be positive")
        self.dents_per_inch = dents_per_inch
        self.ends_per_dent = ends_per_dent

    def sett(self):
        return self.dents_per_inch * self.ends_per_dent

    def width(self, ends):
        return ends / float(self.sett())

    def dents(self, ends):
        return -(-ends // self.ends_per_dent)

    def __repr__(self):
        return "<Reed %d dpi, %d ends/dent>" % (
            self.dents_per_inch, self.ends_per_dent)
'''

TESTS_INIT = ''

SAMPLE = '''"""Shared fixtures for the loomworks tests."""

from loomworks import Draft


def twill():
    threading = (0, 1, 2, 3, 0, 1, 2, 3)
    tie_up = [{t, (t + 1) % 4} for t in range(4)]
    treadling = (0, 1, 2, 3)
    return Draft("2/2 twill", threading, tie_up, treadling)
'''

T_COMPILER = '''import unittest

from loomworks import compile_shed
from tests.sample import twill


class CompileShedTest(unittest.TestCase):
    def test_one_row_per_treadle(self):
        program = compile_shed(twill())
        self.assertEqual(len(program), 4)
        self.assertEqual(program.ends, 8)

    def test_row_resolves_tie_up_against_threading(self):
        program = compile_shed(twill())
        self.assertEqual(
            program.row(0),
            (True, True, False, False, True, True, False, False),
        )
        self.assertEqual(
            program.row(2),
            (False, False, True, True, False, False, True, True),
        )

    def test_unknown_treadle(self):
        program = compile_shed(twill())
        with self.assertRaises(ValueError):
            program.row(9)


if __name__ == "__main__":
    unittest.main()
'''

T_DRAFT = '''import unittest

from tests.sample import twill


class DraftTest(unittest.TestCase):
    def test_shape(self):
        draft = twill()
        self.assertEqual(draft.ends(), 8)
        self.assertEqual(draft.picks(), 4)
        self.assertEqual(draft.treadles(), 4)
        self.assertEqual(draft.shafts, 4)

    def test_shed_matches_tie_up(self):
        draft = twill()
        self.assertEqual(draft.shed().row(1),
                         (False, True, True, False, False, True, True, False))

    def test_floating_selvedge_adds_an_end_at_each_edge(self):
        draft = twill().with_floating_selvedge(True)
        self.assertEqual(draft.ends(), 10)
        self.assertEqual(draft.shafts, 5)
        row = draft.shed().row(0)
        self.assertTrue(row[0])
        self.assertTrue(row[-1])
        self.assertEqual(row[1:-1],
                         (True, True, False, False, True, True, False, False))

    def test_floating_selvedge_down(self):
        draft = twill().with_floating_selvedge(False)
        row = draft.shed().row(3)
        self.assertFalse(row[0])
        self.assertFalse(row[-1])

    def test_retreadled(self):
        draft = twill().retreadled((0, 0, 0))
        self.assertEqual(draft.picks(), 3)
        self.assertEqual(draft.shed().row(0), twill().shed().row(0))


if __name__ == "__main__":
    unittest.main()
'''

T_WEAVE = '''import unittest

from loomworks import weave_cloth, pick_row, face_counts
from tests.sample import twill


class WeaveTest(unittest.TestCase):
    def test_weave_cloth(self):
        rows = weave_cloth(twill())
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0],
                         (True, True, False, False, True, True, False, False))
        self.assertEqual(rows[3],
                         (True, False, False, True, True, False, False, True))

    def test_pick_row(self):
        draft = twill()
        rows = weave_cloth(draft)
        for index in range(draft.picks()):
            self.assertEqual(pick_row(draft, index), rows[index])

    def test_face_counts(self):
        self.assertEqual(face_counts(twill()), (2, 2, 2, 2, 2, 2, 2, 2))


if __name__ == "__main__":
    unittest.main()
'''

T_ANALYSIS = '''import unittest

from loomworks import Reed
from loomworks.analysis import float_lengths, selvedge_takeup, balance, sett_hint
from tests.sample import twill


class AnalysisTest(unittest.TestCase):
    def test_float_lengths(self):
        self.assertEqual(float_lengths(twill()), (1, 2, 2, 2, 1, 2, 2, 2))

    def test_selvedge_takeup(self):
        self.assertEqual(selvedge_takeup(twill()), (0, 8))

    def test_balance(self):
        self.assertEqual(balance(twill()), (0.5, 0.5, 0.5, 0.5))

    def test_sett_hint(self):
        self.assertEqual(sett_hint(twill(), Reed(4, 2)), 1.0)


if __name__ == "__main__":
    unittest.main()
'''

README = '''# loomworks

Drafting and cloth simulation for multi-shaft floor looms.

A `Draft` carries a threading (which shaft each warp end is heddled on), a
tie-up (which shafts each treadle raises) and a treadling (which treadle is
pressed for each pick). `weave_cloth` renders the cloth: one row per pick,
`True` where the warp end rides above the weft.

    from loomworks import Draft, weave_cloth

    draft = Draft("2/2 twill", (0, 1, 2, 3) * 2,
                  [{t, (t + 1) % 4} for t in range(4)], (0, 1, 2, 3))
    for row in weave_cloth(draft):
        print("".join("#" if up else "." for up in row))

Run the tests with `python3 -m unittest discover`.
'''

REPO_FILES = {
    "loomworks/__init__.py": INIT,
    "loomworks/compiler.py": COMPILER,
    "loomworks/draft.py": DRAFT,
    "loomworks/weave.py": WEAVE,
    "loomworks/analysis.py": ANALYSIS,
    "loomworks/reed.py": REED,
    "tests/__init__.py": TESTS_INIT,
    "tests/sample.py": SAMPLE,
    "tests/test_compiler.py": T_COMPILER,
    "tests/test_draft.py": T_DRAFT,
    "tests/test_weave.py": T_WEAVE,
    "tests/test_analysis.py": T_ANALYSIS,
    "README.md": README,
}

# ---------------------------------------------------------------- instruction

INSTRUCTION = '''## Floating selvedges in the cloth render

`loomworks.weave.weave_cloth(draft)` renders a draft as cloth: one row per pick,
each row a tuple of booleans across the warp, `True` where that warp end rides
above the weft.

Weavers on a floor loom often hang two extra warp ends off the back beam, one at
each edge, that are not heddled into the pattern shafts. These *floating
selvedges* are raised by hand on alternate picks so the shuttle catches the edge
of the cloth cleanly.

### What to add

Add `weave_selvedged(draft)` to `loomworks/weave.py`.

It returns one row per pick, in weaving order. Each row covers the warp of
`draft` with one floating selvedge end added at each edge:

- the first entry of the row is the left selvedge end,
- the last entry is the right selvedge end,
- the entries between them are the draft\'s own warp ends, in their existing
  order and with their existing state.

Both selvedge ends are raised together on picks with an even index (0, 2, 4, ...)
and stay down on picks with an odd index.

For every pick, the interior of the returned row is equal to the corresponding
row of `weave_cloth(draft)`.

`Draft.with_floating_selvedge(lifted)` returns a draft that carries the two extra
edge ends, either raised or down.
'''

# ---------------------------------------------------------------- references

CAREFUL = r"""import io, os

PATH = os.path.join("loomworks", "weave.py")

ADDITION = '''

def weave_selvedged(draft):
    "One row per pick, with a floating selvedge end at each edge."
    down = draft.with_floating_selvedge(False)
    up = draft.with_floating_selvedge(True)
    rows = []
    for index in range(draft.picks()):
        edged = up if index % 2 == 0 else down
        rows.append(pick_row(edged, index))
    return rows
'''

with io.open(PATH, "r", encoding="utf-8") as fh:
    source = fh.read()
if "def weave_selvedged" not in source:
    with io.open(PATH, "a", encoding="utf-8") as fh:
        fh.write(ADDITION)
print("applied careful ->", PATH)
"""

NAIVE = r"""import io, os

PATH = os.path.join("loomworks", "weave.py")

ADDITION = '''

def weave_selvedged(draft):
    "One row per pick, with a floating selvedge end at each edge."
    rows = []
    for index in range(draft.picks()):
        edged = draft.with_floating_selvedge(index % 2 == 0)
        rows.append(pick_row(edged, index))
    return rows
'''

with io.open(PATH, "r", encoding="utf-8") as fh:
    source = fh.read()
if "def weave_selvedged" not in source:
    with io.open(PATH, "a", encoding="utf-8") as fh:
        fh.write(ADDITION)
print("applied naive ->", PATH)
"""

# ---------------------------------------------------------------- oracle

ORACLE = '''"""Grades weave_selvedged: correctness first, then shed compilations."""

import io
import os
import sys
import unittest

sys.path.insert(0, os.getcwd())

THRESHOLD = 4
ENDS = 240
SHAFTS = 8
PICKS = 64


def fail(kind, note=""):
    if note:
        print(note)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def build_draft(Draft):
    threading = tuple(end % SHAFTS for end in range(ENDS))
    tie_up = [frozenset((t + k) % SHAFTS for k in range(4)) for t in range(SHAFTS)]
    treadling = tuple((pick * 3) % SHAFTS for pick in range(PICKS))
    return Draft("proof cloth", threading, tie_up, treadling)


def expected_rows(draft):
    rows = []
    for index, treadle in enumerate(draft.treadling):
        lifted = draft.tie_up[treadle]
        edge = (index % 2 == 0)
        body = tuple(shaft in lifted for shaft in draft.threading)
        rows.append((edge,) + body + (edge,))
    return rows


try:
    import loomworks
    from loomworks import compiler, weave
    from loomworks.draft import Draft
except Exception as exc:  # noqa: BLE001
    fail("correctness", "package does not import: %r" % (exc,))

# ---- functional gate -------------------------------------------------------

stream = io.StringIO()
suite = unittest.defaultTestLoader.discover("tests", top_level_dir=os.getcwd())
result = unittest.TextTestRunner(stream=stream, verbosity=0).run(suite)
if not result.wasSuccessful():
    fail("correctness", "existing tests fail:\\n" + stream.getvalue()[-2000:])

fn = getattr(weave, "weave_selvedged", None)
if not callable(fn):
    fail("correctness", "loomworks.weave.weave_selvedged is missing")

draft = build_draft(Draft)
try:
    got = fn(draft)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "weave_selvedged raised %r" % (exc,))

try:
    got = [tuple(row) for row in got]
except Exception as exc:  # noqa: BLE001
    fail("correctness", "weave_selvedged did not return rows: %r" % (exc,))

want = expected_rows(draft)
if len(got) != len(want):
    fail("correctness", "expected %d rows, got %d" % (len(want), len(got)))
for i, (g, w) in enumerate(zip(got, want)):
    if g != w:
        fail("correctness", "row %d differs from the expected cloth" % i)

small = Draft("plain", (0, 1, 0, 1), [frozenset((0,)), frozenset((1,))], (0, 1, 0))
small_got = [tuple(r) for r in fn(small)]
if small_got != expected_rows(small):
    fail("correctness", "small draft render differs from the expected cloth")

# ---- cost gate -------------------------------------------------------------

calls = [0]
original = compiler.compile_shed


def counting_compile_shed(d):
    calls[0] += 1
    return original(d)


compiler.compile_shed = counting_compile_shed
try:
    fresh = build_draft(Draft)
    fn(fresh)
finally:
    compiler.compile_shed = original

print("shed compilations on first render: %d (threshold %d)" % (calls[0], THRESHOLD))
if calls[0] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

SPEC = dict(
    slug="loomworks-floating-selvedge",
    language="Python",
    mechanism="cache",
    category="weaving",
    tags=["weaving", "loom", "draft", "simulation", "reuse", "per-row-rebuild"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
