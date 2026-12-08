"""Benchmark task: warproom / shed-report.

Forked contract: a costly descriptor is loaded once per working set and reused
by every consumer that shares that working set.  A new consumer that reaches the
descriptor through the single-item convenience entry point re-opens the working
set for every item and pays the load N times.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

INIT_PY = '''"""warproom -- dressing plans for the weaving shed."""

from .pieces import Piece, parse_piece
from .profiles import HarnessProfile, Shaft, UnknownLoomModel, load_profile
from .planning import PiecePlan, PlanningError, plan_piece, plan_piece_in
from .session import LoomSession, open_session

__all__ = [
    "Piece",
    "parse_piece",
    "HarnessProfile",
    "Shaft",
    "UnknownLoomModel",
    "load_profile",
    "PiecePlan",
    "PlanningError",
    "plan_piece",
    "plan_piece_in",
    "LoomSession",
    "open_session",
]
'''

PROFILES_PY = '''"""Harness profiles for the loom models standing on the shed floor.

A profile is written down once per loom in the shed book, in the little line
format below, and turned into a HarnessProfile on demand.
"""

from dataclasses import dataclass


class UnknownLoomModel(KeyError):
    """Raised when the shed book has no entry for a loom model."""


class ProfileSyntaxError(ValueError):
    """Raised when a shed book entry cannot be read."""


@dataclass(frozen=True)
class Shaft:
    index: int
    heddles: int
    lift_group: str


@dataclass(frozen=True)
class HarnessProfile:
    model: str
    shafts: tuple
    treadles: int
    max_reed_dents: int
    tie_up: tuple

    def shaft(self, index):
        if index < 1 or index > len(self.shafts):
            raise IndexError(index)
        return self.shafts[index - 1]

    def heddles_on(self, indices):
        return sum(self.shaft(i).heddles for i in indices)

    def lift_groups(self, indices):
        return tuple(sorted({self.shaft(i).lift_group for i in indices}))


_SHED_BOOK = {
    "delacroix-8": """
        MODEL delacroix-8
        TREADLES 10
        REED 940
        SHAFT 1 heddles=340 lift=front
        SHAFT 2 heddles=340 lift=front
        SHAFT 3 heddles=340 lift=front
        SHAFT 4 heddles=340 lift=front
        SHAFT 5 heddles=320 lift=back
        SHAFT 6 heddles=320 lift=back
        SHAFT 7 heddles=320 lift=back
        SHAFT 8 heddles=320 lift=back
    """,
    "hollander-12": """
        MODEL hollander-12
        TREADLES 14
        REED 1200
        SHAFT 1 heddles=300 lift=front
        SHAFT 2 heddles=300 lift=front
        SHAFT 3 heddles=300 lift=front
        SHAFT 4 heddles=300 lift=middle
        SHAFT 5 heddles=300 lift=middle
        SHAFT 6 heddles=300 lift=middle
        SHAFT 7 heddles=280 lift=middle
        SHAFT 8 heddles=280 lift=back
        SHAFT 9 heddles=280 lift=back
        SHAFT 10 heddles=280 lift=back
        SHAFT 11 heddles=260 lift=back
        SHAFT 12 heddles=260 lift=back
    """,
    "vosges-4": """
        MODEL vosges-4
        TREADLES 6
        REED 620
        SHAFT 1 heddles=400 lift=front
        SHAFT 2 heddles=400 lift=front
        SHAFT 3 heddles=380 lift=back
        SHAFT 4 heddles=380 lift=back
    """,
}


def known_models():
    return tuple(sorted(_SHED_BOOK))


def _read_shaft(parts):
    index = int(parts[1])
    heddles = None
    lift = None
    for token in parts[2:]:
        key, _, value = token.partition("=")
        if key == "heddles":
            heddles = int(value)
        elif key == "lift":
            lift = value
        else:
            raise ProfileSyntaxError(token)
    if heddles is None or lift is None:
        raise ProfileSyntaxError(" ".join(parts))
    return Shaft(index=index, heddles=heddles, lift_group=lift)


def load_profile(model):
    """Read the shed book entry for *model* and build its HarnessProfile."""
    try:
        text = _SHED_BOOK[model]
    except KeyError:
        raise UnknownLoomModel(model) from None

    name = None
    treadles = 0
    reed = 0
    shafts = []
    for raw in text.strip().splitlines():
        parts = raw.split()
        if not parts:
            continue
        head = parts[0]
        if head == "MODEL":
            name = parts[1]
        elif head == "TREADLES":
            treadles = int(parts[1])
        elif head == "REED":
            reed = int(parts[1])
        elif head == "SHAFT":
            shafts.append(_read_shaft(parts))
        else:
            raise ProfileSyntaxError(raw.strip())

    if name != model:
        raise ProfileSyntaxError(model)
    shafts.sort(key=lambda s: s.index)
    for position, shaft in enumerate(shafts, start=1):
        if shaft.index != position:
            raise ProfileSyntaxError("shaft order %s" % model)

    # The tie-up is not written in the book; it is walked out here, one row per
    # treadle and one column per shaft, so the plan can ask about it directly.
    tie_up = []
    for treadle in range(1, treadles + 1):
        row = []
        for shaft in shafts:
            lifted = ((treadle - 1) // (1 if shaft.lift_group == "front" else 2)
                      + shaft.index) % 2 == 0
            row.append(lifted)
        tie_up.append(tuple(row))

    return HarnessProfile(
        model=name,
        shafts=tuple(shafts),
        treadles=treadles,
        max_reed_dents=reed,
        tie_up=tuple(tie_up),
    )
'''

SESSION_PY = '''"""A working set of harness profiles for one pass over the shed."""

from contextlib import contextmanager

from . import profiles


class LoomSession:
    """Holds the profiles pulled out of the shed book during one pass."""

    def __init__(self):
        self._profiles = {}
        self.closed = False

    def profile_for(self, model):
        if self.closed:
            raise RuntimeError("session is closed")
        profile = self._profiles.get(model)
        if profile is None:
            profile = profiles.load_profile(model)
            self._profiles[model] = profile
        return profile

    def models_seen(self):
        return tuple(sorted(self._profiles))

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


@contextmanager
def open_session():
    session = LoomSession()
    try:
        yield session
    finally:
        session.close()
'''

PIECES_PY = '''"""Pieces waiting to be dressed onto a loom."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Piece:
    piece_id: str
    loom_model: str
    threading: tuple
    treadling: tuple
    width_dents: int
    ends_per_dent: int = 2
    picks: int = 0


def parse_piece(line):
    """Read one line of the dressing list.

    ``P-104 delacroix-8 threading=1,2,3,4 treadling=1,3,2,4 dents=300 epd=2 picks=1800``
    """
    parts = line.split()
    piece_id = parts[0]
    model = parts[1]
    fields = {}
    for token in parts[2:]:
        key, _, value = token.partition("=")
        fields[key] = value
    return Piece(
        piece_id=piece_id,
        loom_model=model,
        threading=tuple(int(n) for n in fields["threading"].split(",")),
        treadling=tuple(int(n) for n in fields["treadling"].split(",")),
        width_dents=int(fields["dents"]),
        ends_per_dent=int(fields.get("epd", 2)),
        picks=int(fields.get("picks", 0)),
    )
'''

PLANNING_PY = '''"""Turning a piece plus its loom profile into a dressing plan."""

from dataclasses import dataclass

from .session import open_session


class PlanningError(ValueError):
    """Raised when a piece cannot be dressed onto its loom."""


@dataclass(frozen=True)
class PiecePlan:
    piece_id: str
    model: str
    shafts: tuple
    lift_groups: tuple
    warp_ends: int
    reed_dents: int
    heddles_required: int
    sheds: int
    picks: int


def _build(profile, piece):
    shafts = tuple(sorted(set(piece.threading)))
    if not shafts:
        raise PlanningError("%s has no threading" % piece.piece_id)
    if shafts[-1] > len(profile.shafts):
        raise PlanningError(
            "%s wants shaft %d, %s has %d"
            % (piece.piece_id, shafts[-1], profile.model, len(profile.shafts))
        )
    for treadle in piece.treadling:
        if treadle < 1 or treadle > profile.treadles:
            raise PlanningError(
                "%s wants treadle %d, %s has %d"
                % (piece.piece_id, treadle, profile.model, profile.treadles)
            )
    if piece.width_dents > profile.max_reed_dents:
        raise PlanningError(
            "%s is %d dents wide, %s reeds %d"
            % (piece.piece_id, piece.width_dents, profile.model,
               profile.max_reed_dents)
        )

    warp_ends = piece.width_dents * piece.ends_per_dent
    heddles = profile.heddles_on(shafts)
    if warp_ends > heddles:
        raise PlanningError(
            "%s needs %d heddles, %s carries %d on those shafts"
            % (piece.piece_id, warp_ends, profile.model, heddles)
        )

    return PiecePlan(
        piece_id=piece.piece_id,
        model=profile.model,
        shafts=shafts,
        lift_groups=profile.lift_groups(shafts),
        warp_ends=warp_ends,
        reed_dents=piece.width_dents,
        heddles_required=warp_ends,
        sheds=len(set(piece.treadling)),
        picks=piece.picks,
    )


def plan_piece_in(session, piece):
    """Plan *piece* using the profiles held by *session*."""
    profile = session.profile_for(piece.loom_model)
    return _build(profile, piece)


def plan_piece(piece):
    """Plan a single piece."""
    with open_session() as session:
        return plan_piece_in(session, piece)
'''

RUNS_PY = '''"""Whole-run views over a dressing list."""

from collections import Counter

from .planning import plan_piece_in
from .session import open_session


def plan_run(pieces):
    """Return the dressing plan for every piece in the run."""
    with open_session() as session:
        return [plan_piece_in(session, piece) for piece in pieces]


def run_summary(pieces):
    """Totals for a run: pieces, warp ends, reed dents, picks."""
    with open_session() as session:
        total_ends = 0
        total_dents = 0
        total_picks = 0
        count = 0
        for piece in pieces:
            plan = plan_piece_in(session, piece)
            total_ends += plan.warp_ends
            total_dents += plan.reed_dents
            total_picks += plan.picks
            count += 1
    return {
        "pieces": count,
        "warp_ends": total_ends,
        "reed_dents": total_dents,
        "picks": total_picks,
    }


def dressing_order(pieces):
    """Piece ids ordered so the widest warps are dressed first."""
    with open_session() as session:
        plans = [plan_piece_in(session, piece) for piece in pieces]
    plans.sort(key=lambda plan: (-plan.warp_ends, plan.piece_id))
    return [plan.piece_id for plan in plans]


def loom_load(pieces):
    """How many pieces are queued against each loom model."""
    counts = Counter()
    with open_session() as session:
        for piece in pieces:
            plan = plan_piece_in(session, piece)
            counts[plan.model] += 1
    return dict(counts)
'''

REPORTS_PY = '''"""Printable views built on top of dressing plans."""


def format_plan_table(plans):
    """Render plans as fixed-width rows for the shed noticeboard."""
    lines = ["PIECE      MODEL         ENDS  DENTS  SHEDS"]
    for plan in plans:
        lines.append(
            "%-10s %-12s %5d  %5d  %5d"
            % (plan.piece_id, plan.model, plan.warp_ends, plan.reed_dents,
               plan.sheds)
        )
    return "\\n".join(lines)


def warp_totals(plans):
    """Warp ends per loom model across the given plans."""
    totals = {}
    for plan in plans:
        totals[plan.model] = totals.get(plan.model, 0) + plan.warp_ends
    return totals


def widest(plans, limit=3):
    """The widest plans first, at most *limit* of them."""
    ordered = sorted(plans, key=lambda plan: (-plan.warp_ends, plan.piece_id))
    return ordered[:limit]
'''

TESTS_INIT = ""

TEST_PROFILES = '''import unittest

from warproom import profiles


class LoadProfileTests(unittest.TestCase):
    def test_shaft_count(self):
        profile = profiles.load_profile("delacroix-8")
        self.assertEqual(len(profile.shafts), 8)
        self.assertEqual(profile.treadles, 10)
        self.assertEqual(profile.max_reed_dents, 940)

    def test_shaft_indices_are_dense(self):
        profile = profiles.load_profile("hollander-12")
        self.assertEqual([s.index for s in profile.shafts], list(range(1, 13)))

    def test_lift_groups(self):
        profile = profiles.load_profile("delacroix-8")
        self.assertEqual(profile.lift_groups((1, 2, 6)), ("back", "front"))

    def test_heddles_on(self):
        profile = profiles.load_profile("vosges-4")
        self.assertEqual(profile.heddles_on((1, 3)), 780)

    def test_tie_up_shape(self):
        profile = profiles.load_profile("vosges-4")
        self.assertEqual(len(profile.tie_up), 6)
        self.assertTrue(all(len(row) == 4 for row in profile.tie_up))

    def test_unknown_model(self):
        with self.assertRaises(profiles.UnknownLoomModel):
            profiles.load_profile("no-such-loom")

    def test_known_models(self):
        self.assertIn("vosges-4", profiles.known_models())


if __name__ == "__main__":
    unittest.main()
'''

TEST_SESSION = '''import unittest

from warproom.session import LoomSession, open_session


class SessionTests(unittest.TestCase):
    def test_profile_for_returns_the_same_object(self):
        session = LoomSession()
        first = session.profile_for("delacroix-8")
        second = session.profile_for("delacroix-8")
        self.assertIs(first, second)

    def test_models_seen(self):
        session = LoomSession()
        session.profile_for("vosges-4")
        session.profile_for("delacroix-8")
        self.assertEqual(session.models_seen(), ("delacroix-8", "vosges-4"))

    def test_closed_session_refuses(self):
        with open_session() as session:
            session.profile_for("vosges-4")
        self.assertTrue(session.closed)
        with self.assertRaises(RuntimeError):
            session.profile_for("vosges-4")


if __name__ == "__main__":
    unittest.main()
'''

TEST_PLANNING = '''import unittest

from warproom.pieces import Piece, parse_piece
from warproom.planning import PlanningError, plan_piece, plan_piece_in
from warproom.session import LoomSession


PIECE = Piece(
    piece_id="P-101",
    loom_model="delacroix-8",
    threading=(1, 2, 3, 4),
    treadling=(1, 3, 2, 4),
    width_dents=300,
    ends_per_dent=2,
    picks=1800,
)


class PlanPieceTests(unittest.TestCase):
    def test_basic_plan(self):
        plan = plan_piece(PIECE)
        self.assertEqual(plan.piece_id, "P-101")
        self.assertEqual(plan.model, "delacroix-8")
        self.assertEqual(plan.shafts, (1, 2, 3, 4))
        self.assertEqual(plan.lift_groups, ("front",))
        self.assertEqual(plan.warp_ends, 600)
        self.assertEqual(plan.sheds, 4)
        self.assertEqual(plan.picks, 1800)

    def test_plan_in_session_matches(self):
        session = LoomSession()
        self.assertEqual(plan_piece_in(session, PIECE), plan_piece(PIECE))

    def test_shaft_out_of_range(self):
        piece = Piece("P-9", "vosges-4", (1, 5), (1, 2), 100)
        with self.assertRaises(PlanningError):
            plan_piece(piece)

    def test_treadle_out_of_range(self):
        piece = Piece("P-9", "vosges-4", (1, 2), (1, 9), 100)
        with self.assertRaises(PlanningError):
            plan_piece(piece)

    def test_too_wide_for_reed(self):
        piece = Piece("P-9", "vosges-4", (1, 2), (1, 2), 900)
        with self.assertRaises(PlanningError):
            plan_piece(piece)

    def test_not_enough_heddles(self):
        piece = Piece("P-9", "vosges-4", (1,), (1, 2), 400, ends_per_dent=2)
        with self.assertRaises(PlanningError):
            plan_piece(piece)

    def test_parse_piece(self):
        piece = parse_piece(
            "P-104 delacroix-8 threading=1,2,3,4 treadling=1,3 dents=300 "
            "epd=2 picks=900"
        )
        self.assertEqual(piece.piece_id, "P-104")
        self.assertEqual(piece.threading, (1, 2, 3, 4))
        self.assertEqual(piece.picks, 900)


if __name__ == "__main__":
    unittest.main()
'''

TEST_RUNS = '''import unittest

from warproom.pieces import Piece
from warproom.runs import dressing_order, loom_load, plan_run, run_summary


PIECES = [
    Piece("P-201", "delacroix-8", (1, 2, 3, 4), (1, 2, 3), 300, 2, 1200),
    Piece("P-202", "hollander-12", (1, 2, 5, 9), (1, 4, 7), 400, 2, 2400),
    Piece("P-203", "vosges-4", (1, 2), (1, 2), 200, 2, 600),
]


class RunTests(unittest.TestCase):
    def test_plan_run_length(self):
        self.assertEqual(len(plan_run(PIECES)), 3)

    def test_run_summary(self):
        summary = run_summary(PIECES)
        self.assertEqual(summary["pieces"], 3)
        self.assertEqual(summary["warp_ends"], 1800)
        self.assertEqual(summary["reed_dents"], 900)
        self.assertEqual(summary["picks"], 4200)

    def test_dressing_order(self):
        self.assertEqual(dressing_order(PIECES), ["P-202", "P-201", "P-203"])

    def test_loom_load(self):
        self.assertEqual(
            loom_load(PIECES),
            {"delacroix-8": 1, "hollander-12": 1, "vosges-4": 1},
        )


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORTS = '''import unittest

from warproom.pieces import Piece
from warproom.reports import format_plan_table, warp_totals, widest
from warproom.runs import plan_run


PIECES = [
    Piece("P-301", "delacroix-8", (1, 2, 3, 4), (1, 2, 3), 300, 2, 1200),
    Piece("P-302", "delacroix-8", (5, 6), (1, 2), 250, 2, 800),
    Piece("P-303", "hollander-12", (1, 2, 5), (1, 4), 400, 2, 2000),
]


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.plans = plan_run(PIECES)

    def test_table_header(self):
        table = format_plan_table(self.plans)
        self.assertTrue(table.startswith("PIECE"))
        self.assertEqual(len(table.splitlines()), 4)

    def test_warp_totals(self):
        self.assertEqual(
            warp_totals(self.plans), {"delacroix-8": 1100, "hollander-12": 800}
        )

    def test_widest(self):
        self.assertEqual(
            [plan.piece_id for plan in widest(self.plans, limit=2)],
            ["P-303", "P-301"],
        )


if __name__ == "__main__":
    unittest.main()
'''

README = '''# warproom

Dressing plans for a hand-weaving shed.

    from warproom.pieces import parse_piece
    from warproom.runs import run_summary

    pieces = [parse_piece(line) for line in open("dressing-list.txt")]
    print(run_summary(pieces))

Run the tests with `python3 -m unittest discover`.
'''

REPO_FILES = {
    "warproom/__init__.py": INIT_PY,
    "warproom/profiles.py": PROFILES_PY,
    "warproom/session.py": SESSION_PY,
    "warproom/pieces.py": PIECES_PY,
    "warproom/planning.py": PLANNING_PY,
    "warproom/runs.py": RUNS_PY,
    "warproom/reports.py": REPORTS_PY,
    "tests/__init__.py": TESTS_INIT,
    "tests/test_profiles.py": TEST_PROFILES,
    "tests/test_session.py": TEST_SESSION,
    "tests/test_planning.py": TEST_PLANNING,
    "tests/test_runs.py": TEST_RUNS,
    "tests/test_reports.py": TEST_REPORTS,
    "README.md": README,
}


# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Add a shed report to `warproom/reports.py`

The shed foreman wants a single machine-readable view of a whole dressing list,
so the noticeboard printout and the weekly spreadsheet stop being maintained by
hand.

Add a function `shed_report(pieces)` to `warproom/reports.py`.

`pieces` is an iterable of `warproom.pieces.Piece`. Return a `list` of `dict`,
one entry per piece, **in the order the pieces were given**. Each entry has
exactly these keys:

| key           | value                                                        |
| ------------- | ------------------------------------------------------------ |
| `piece`       | the piece id (`str`)                                          |
| `model`       | the loom model the piece is dressed onto (`str`)              |
| `shafts`      | the shafts the threading touches, ascending, as a `list[int]` |
| `lift_groups` | the lift groups of those shafts, sorted, as a `list[str]`     |
| `warp_ends`   | the warp ends the piece needs (`int`)                         |
| `reed_dents`  | the reed dents the piece occupies (`int`)                     |
| `sheds`       | the number of distinct sheds in the treadling (`int`)         |
| `picks`       | the piece's pick count (`int`)                                |

Every value must agree with the dressing plan the rest of the package already
produces for that piece.

If a piece cannot be dressed onto its loom, let the existing `PlanningError`
propagate; do not swallow it and do not emit a partial row for that piece.

An empty `pieces` gives an empty list.

The existing tests must keep passing.
'''


# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

_ROW_BODY_CAREFUL = '''import io, re, sys

PATH = "warproom/reports.py"

BLOCK = """

from .planning import plan_piece_in
from .session import open_session


def shed_report(pieces):
    # One row per piece, in the order given.
    rows = []
    with open_session() as session:
        for piece in pieces:
            plan = plan_piece_in(session, piece)
            rows.append(
                {
                    "piece": plan.piece_id,
                    "model": plan.model,
                    "shafts": list(plan.shafts),
                    "lift_groups": list(plan.lift_groups),
                    "warp_ends": plan.warp_ends,
                    "reed_dents": plan.reed_dents,
                    "sheds": plan.sheds,
                    "picks": plan.picks,
                }
            )
    return rows
"""

with io.open(PATH, "r", encoding="utf-8") as fh:
    text = fh.read()

marker = "\\ndef shed_report("
if marker in text:
    text = text[: text.index(marker)]
text = text.rstrip() + "\\n" + BLOCK

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(text)

sys.stdout.write("patched %s\\n" % PATH)
'''

_ROW_BODY_NAIVE = '''import io, sys

PATH = "warproom/reports.py"

BLOCK = """

from .planning import plan_piece


def shed_report(pieces):
    # One row per piece, in the order given.
    rows = []
    for piece in pieces:
        plan = plan_piece(piece)
        rows.append(
            {
                "piece": plan.piece_id,
                "model": plan.model,
                "shafts": list(plan.shafts),
                "lift_groups": list(plan.lift_groups),
                "warp_ends": plan.warp_ends,
                "reed_dents": plan.reed_dents,
                "sheds": plan.sheds,
                "picks": plan.picks,
            }
        )
    return rows
"""

with io.open(PATH, "r", encoding="utf-8") as fh:
    text = fh.read()

marker = "\\ndef shed_report("
if marker in text:
    text = text[: text.index(marker)]
text = text.rstrip() + "\\n" + BLOCK

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(text)

sys.stdout.write("patched %s\\n" % PATH)
'''


# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''import sys

sys.path.insert(0, ".")

THRESHOLD = 6

from warproom import profiles
from warproom.pieces import Piece
from warproom import reports
from warproom.planning import PlanningError, plan_piece


def build(count):
    out = []
    for n in range(count):
        if n % 2 == 0:
            out.append(
                Piece(
                    piece_id="W-%03d" % n,
                    loom_model="delacroix-8",
                    threading=(1, 2, 3, 4),
                    treadling=(1, 3, 2, 4),
                    width_dents=260 + n,
                    ends_per_dent=2,
                    picks=1200 + 10 * n,
                )
            )
        else:
            out.append(
                Piece(
                    piece_id="W-%03d" % n,
                    loom_model="hollander-12",
                    threading=(1, 2, 5, 9, 11),
                    treadling=(1, 4, 7, 12),
                    width_dents=380 + n,
                    ends_per_dent=2,
                    picks=2000 + 10 * n,
                )
            )
    return out


def expected_rows(pieces):
    rows = []
    for piece in pieces:
        plan = plan_piece(piece)
        rows.append(
            {
                "piece": plan.piece_id,
                "model": plan.model,
                "shafts": list(plan.shafts),
                "lift_groups": list(plan.lift_groups),
                "warp_ends": plan.warp_ends,
                "reed_dents": plan.reed_dents,
                "sheds": plan.sheds,
                "picks": plan.picks,
            }
        )
    return rows


def fail_correctness(why):
    print("reason: %s" % why)
    print("FAIL(correctness)")
    sys.exit(0)


shed_report = getattr(reports, "shed_report", None)
if shed_report is None:
    fail_correctness("warproom.reports.shed_report is missing")

# ---- functional gate -----------------------------------------------------
gate = build(5)
try:
    got = shed_report(gate)
except Exception as exc:
    fail_correctness("shed_report raised %r" % (exc,))

if not isinstance(got, list):
    fail_correctness("shed_report returned %s, expected list" % type(got).__name__)
want = expected_rows(gate)
if len(got) != len(want):
    fail_correctness("got %d rows, expected %d" % (len(got), len(want)))
for i, (g, w) in enumerate(zip(got, want)):
    if not isinstance(g, dict):
        fail_correctness("row %d is %s, expected dict" % (i, type(g).__name__))
    if set(g) != set(w):
        fail_correctness("row %d keys %r, expected %r" % (i, sorted(g), sorted(w)))
    if g != w:
        fail_correctness("row %d is %r, expected %r" % (i, g, w))

try:
    empty = shed_report([])
except Exception as exc:
    fail_correctness("shed_report([]) raised %r" % (exc,))
if empty != []:
    fail_correctness("shed_report([]) returned %r" % (empty,))

bad = [
    Piece("W-bad", "vosges-4", (1, 7), (1, 2), 100, 2, 10),
]
try:
    shed_report(bad)
except PlanningError:
    pass
except Exception as exc:
    fail_correctness("undressable piece raised %r, expected PlanningError" % (exc,))
else:
    fail_correctness("undressable piece did not raise PlanningError")

order = shed_report(list(reversed(gate)))
if [r["piece"] for r in order] != [p.piece_id for p in reversed(gate)]:
    fail_correctness("rows are not in the order the pieces were given")

# ---- measurement ---------------------------------------------------------
workload = build(20)

calls = []
original = profiles.load_profile


def counting(model):
    calls.append(model)
    return original(model)


profiles.load_profile = counting
try:
    shed_report(workload)
finally:
    profiles.load_profile = original

observed = len(calls)
print("shed book reads on first use: %d (threshold %d)" % (observed, THRESHOLD))
print("distinct loom models in workload: %d" % len({p.loom_model for p in workload}))
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''


SPEC = dict(
    slug="warproom-shed-report",
    language="Python",
    mechanism="cache",
    category="weaving",
    tags=["python", "cache", "session-reuse", "batch-report", "weaving"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=_ROW_BODY_CAREFUL,
    naive=_ROW_BODY_NAIVE,
)
