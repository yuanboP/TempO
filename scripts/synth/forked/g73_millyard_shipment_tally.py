"""Benchmark task: millyard shipment tally.

Forked contract (from rust-lang/regex): a compiled artefact is built once and
reused; a plausible new feature reaches the same artefact through a convenience
helper that rebuilds it per item.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""millyard -- grading rules for a hardwood yard."""

from .inventory import Board, Bundle, make_boards
from .bands import Band, DEFAULT_BANDS
from .bench import Bench
from . import rules, grading

__all__ = [
    "Board",
    "Bundle",
    "make_boards",
    "Band",
    "DEFAULT_BANDS",
    "Bench",
    "rules",
    "grading",
]
'''

RULES_PY = '''"""The little rule text the yard writes grade bands in.

A rule is a sequence of comparisons joined by ``and``, with ``or`` separating
alternatives::

    clear and dry and long
    species in [poplar,pine] or wane = heavy

Short words such as ``dry`` stand in for a comparison and are spelled out
before the rule is read.
"""


class RuleError(ValueError):
    """Raised when a rule cannot be read."""


ALIASES = {
    "dry": "moisture <= 19",
    "green": "moisture > 19",
    "clear": "knots = 0",
    "sound": "wane != heavy",
    "long": "length_ft >= 12",
    "short": "length_ft < 12",
    "boxy": "wane = none",
}

_MAX_PASSES = 4

_OPS = ("<=", ">=", "!=", "=", "<", ">")

_BREAKS = "[]<>=!"


def _expand(source):
    text = source
    for _ in range(_MAX_PASSES):
        words = []
        touched = False
        for word in text.split():
            spelled = ALIASES.get(word.lower())
            if spelled is None:
                words.append(word)
            else:
                words.extend(spelled.split())
                touched = True
        text = " ".join(words)
        if not touched:
            break
    else:
        raise RuleError("rule text does not settle: %r" % source)
    return text


def _scan(text):
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        if ch == "[":
            close = text.find("]", i)
            if close < 0:
                raise RuleError("unclosed list in %r" % text)
            tokens.append(text[i:close + 1])
            i = close + 1
            continue
        for op in _OPS:
            if text.startswith(op, i):
                tokens.append(op)
                i += len(op)
                break
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in _BREAKS:
                j += 1
            if j == i:
                raise RuleError("stray character %r in %r" % (ch, text))
            tokens.append(text[i:j])
            i = j
    if not tokens:
        raise RuleError("empty rule text: %r" % text)
    return tokens


def _value(token):
    if token.startswith("[") and token.endswith("]"):
        inner = token[1:-1]
        parts = [p.strip().lower() for p in inner.split(",") if p.strip()]
        if not parts:
            raise RuleError("empty list %r" % token)
        return tuple(parts)
    try:
        return float(token)
    except ValueError:
        return token.lower()


def _parse(tokens):
    groups = []
    group = []
    i = 0
    while i < len(tokens):
        word = tokens[i].lower()
        if word == "or":
            if not group:
                raise RuleError("nothing before 'or'")
            groups.append(group)
            group = []
            i += 1
            continue
        if word == "and":
            if not group:
                raise RuleError("nothing before 'and'")
            i += 1
            continue
        if i + 2 >= len(tokens):
            raise RuleError("half a comparison at %r" % (tokens[i:],))
        field = tokens[i]
        op = tokens[i + 1].lower()
        if op not in _OPS and op != "in":
            raise RuleError("unknown comparison %r" % op)
        group.append((field, op, _value(tokens[i + 2])))
        i += 3
    if not group:
        raise RuleError("nothing after 'or'")
    groups.append(group)
    return groups


def _read(board, field):
    try:
        return getattr(board, field)
    except AttributeError:
        raise RuleError("boards have no %r" % field) from None


def _numeric(left, right):
    try:
        return float(left), float(right)
    except (TypeError, ValueError):
        raise RuleError("cannot weigh %r against %r" % (left, right)) from None


def _same(left, right):
    if isinstance(right, float):
        try:
            return float(left) == right
        except (TypeError, ValueError):
            return False
    return str(left).lower() == right


def _test(field, op, value):
    if op == "in":
        wanted = value if isinstance(value, tuple) else (str(value),)

        def run_in(board):
            return str(_read(board, field)).lower() in wanted

        return run_in
    if op == "=":

        def run_eq(board):
            return _same(_read(board, field), value)

        return run_eq
    if op == "!=":

        def run_ne(board):
            return not _same(_read(board, field), value)

        return run_ne

    if op == "<":
        pick = lambda a, b: a < b
    elif op == "<=":
        pick = lambda a, b: a <= b
    elif op == ">":
        pick = lambda a, b: a > b
    else:
        pick = lambda a, b: a >= b

    def run_cmp(board):
        left, right = _numeric(_read(board, field), value)
        return pick(left, right)

    return run_cmp


def _build(groups):
    plan = [[_test(field, op, value) for field, op, value in group]
            for group in groups]

    def run(board):
        for group in plan:
            for test in group:
                if not test(board):
                    break
            else:
                return True
        return False

    return run


class Program:
    """A rule read out of its text and ready to be put to boards."""

    def __init__(self, source):
        self.source = source
        self.text = _expand(source)
        self.groups = _parse(_scan(self.text))
        self.fields = tuple(sorted({f for g in self.groups for f, _, _ in g}))
        self._run = _build(self.groups)

    def run(self, board):
        return self._run(board)

    def __repr__(self):
        return "Program(%r)" % (self.source,)


def compile_source(source):
    return Program(source)


def accepts(source, board):
    """Whether the rule text takes the board."""
    return compile_source(source).run(board)
'''

BENCH_PY = '''"""The bench a grader works at while a job is open."""

from . import rules


class Bench:
    """Holds the rules the yard is working with right now."""

    def __init__(self, sources=()):
        self._programs = {}
        for source in sources:
            self.program_for(source)

    def program_for(self, source):
        program = self._programs.get(source)
        if program is None:
            program = rules.compile_source(source)
            self._programs[source] = program
        return program

    def fields_of(self, source):
        return self.program_for(source).fields

    def forget(self, source):
        self._programs.pop(source, None)

    def loaded(self):
        return tuple(sorted(self._programs))

    def __len__(self):
        return len(self._programs)
'''

BANDS_PY = '''"""Grade bands the yard sells under."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Band:
    name: str
    rule: str
    price_per_ft: float


DEFAULT_BANDS = (
    Band("select", "clear and dry and long", 6.40),
    Band("shop", "knots <= 2 and dry and length_ft >= 8", 4.15),
    Band("utility", "knots <= 6 and sound", 2.70),
    Band("pallet", "species in [poplar,pine] or wane = heavy", 1.05),
)


def band_named(name, bands=DEFAULT_BANDS):
    for band in bands:
        if band.name == name:
            return band
    raise KeyError(name)
'''

INVENTORY_PY = '''"""Boards and the bundles they arrive in."""

from dataclasses import dataclass
from typing import Tuple

SPECIES = ("oak", "ash", "pine", "poplar", "maple")
WANE = ("none", "light", "heavy")


@dataclass(frozen=True)
class Board:
    tag: str
    species: str
    moisture: int
    knots: int
    length_ft: int
    wane: str


@dataclass(frozen=True)
class Bundle:
    ticket: str
    boards: Tuple[Board, ...]

    def __len__(self):
        return len(self.boards)


def make_boards(count, seed=20240917):
    """A repeatable stack of boards, the way the yard's sample data reads."""
    boards = []
    state = seed
    for i in range(count):
        state = (state * 1103515245 + 12345) % (1 << 31)
        a = state >> 5
        state = (state * 1103515245 + 12345) % (1 << 31)
        b = state >> 5
        boards.append(
            Board(
                tag="B%04d" % i,
                species=SPECIES[a % len(SPECIES)],
                moisture=8 + (a // 7) % 27,
                knots=(b // 3) % 10,
                length_ft=6 + (b // 11) % 11,
                wane=WANE[(a + b) % len(WANE)],
            )
        )
    return boards


def make_bundle(ticket, count, seed=20240917):
    return Bundle(ticket=ticket, boards=tuple(make_boards(count, seed)))
'''

GRADING_PY = '''"""Putting bands to boards."""

from . import rules


def grade_bundle(bench, band, bundle):
    """The boards in the bundle the band takes."""
    program = bench.program_for(band.rule)
    return [board for board in bundle.boards if program.run(board)]


def reject_list(bench, band, boards):
    """The boards the band passes on."""
    program = bench.program_for(band.rule)
    return [board for board in boards if not program.run(board)]


def band_counts(bench, bands, boards):
    """How many boards each band would take, counted band by band."""
    counts = {}
    for band in bands:
        program = bench.program_for(band.rule)
        counts[band.name] = sum(1 for board in boards if program.run(board))
    return counts


def value_of(bench, band, boards):
    """What the boards the band takes are worth."""
    program = bench.program_for(band.rule)
    total = sum(board.length_ft * band.price_per_ft
                for board in boards if program.run(board))
    return round(total, 2)


def explain(band, board):
    """A line for the day sheet about one band and one board."""
    verdict = "takes" if rules.accepts(band.rule, board) else "passes on"
    return "%s %s %s" % (band.name, verdict, board.tag)
'''

TEST_RULES_PY = '''from millyard import rules
from millyard.inventory import Board

DRY_OAK = Board("T1", "oak", 12, 0, 14, "none")
GREEN_PINE = Board("T2", "pine", 28, 7, 8, "heavy")


def test_alias_is_spelled_out():
    assert rules._expand("clear and dry") == "knots = 0 and moisture <= 19"


def test_simple_rule():
    assert rules.accepts("knots = 0", DRY_OAK)
    assert not rules.accepts("knots = 0", GREEN_PINE)


def test_or_alternatives():
    assert rules.accepts("species = pine or species = oak", DRY_OAK)
    assert rules.accepts("species = pine or species = oak", GREEN_PINE)
    assert not rules.accepts("species = maple or species = ash", DRY_OAK)


def test_list_membership():
    assert rules.accepts("species in [poplar,pine]", GREEN_PINE)
    assert not rules.accepts("species in [poplar,pine]", DRY_OAK)


def test_comparisons():
    assert rules.accepts("length_ft >= 12 and moisture < 19", DRY_OAK)
    assert not rules.accepts("length_ft >= 12", GREEN_PINE)
    assert rules.accepts("wane != heavy", DRY_OAK)


def test_program_reports_fields():
    program = rules.compile_source("clear and long")
    assert program.fields == ("knots", "length_ft")
    assert program.run(DRY_OAK)


def test_bad_rules():
    for bad in ["", "and knots = 0", "knots ~ 0", "species in [oak"]:
        try:
            rules.compile_source(bad)
        except rules.RuleError:
            continue
        raise AssertionError("expected RuleError for %r" % bad)
'''

TEST_GRADING_PY = '''from millyard import grading
from millyard.bands import DEFAULT_BANDS, band_named
from millyard.bench import Bench
from millyard.inventory import Board, make_boards, make_bundle

SELECT = band_named("select")
UTILITY = band_named("utility")

NICE = Board("N1", "oak", 11, 0, 14, "none")
ROUGH = Board("R1", "pine", 31, 8, 7, "heavy")


def test_grade_bundle_picks_matching_boards():
    bundle = make_bundle("TK1", 40)
    taken = grading.grade_bundle(Bench(), SELECT, bundle)
    assert all(b.knots == 0 and b.moisture <= 19 and b.length_ft >= 12
               for b in taken)


def test_reject_list_is_the_rest():
    boards = make_boards(40)
    bench = Bench()
    taken = [b for b in boards if bench.program_for(SELECT.rule).run(b)]
    left = grading.reject_list(bench, SELECT, boards)
    assert len(taken) + len(left) == len(boards)


def test_band_counts_cover_every_band():
    boards = make_boards(60)
    counts = grading.band_counts(Bench(), DEFAULT_BANDS, boards)
    assert set(counts) == {b.name for b in DEFAULT_BANDS}
    assert all(0 <= v <= len(boards) for v in counts.values())


def test_value_of():
    assert grading.value_of(Bench(), SELECT, [NICE]) == round(14 * 6.40, 2)
    assert grading.value_of(Bench(), SELECT, [ROUGH]) == 0


def test_explain():
    assert grading.explain(SELECT, NICE) == "select takes N1"
    assert grading.explain(SELECT, ROUGH) == "select passes on R1"
    assert grading.explain(UTILITY, NICE) == "utility takes N1"
'''

TEST_BENCH_PY = '''from millyard.bench import Bench


def test_bench_hands_back_the_same_program():
    bench = Bench()
    first = bench.program_for("clear and dry")
    second = bench.program_for("clear and dry")
    assert first is second


def test_bench_reports_what_it_holds():
    bench = Bench(["clear", "long"])
    assert bench.loaded() == ("clear", "long")
    assert len(bench) == 2
    bench.forget("clear")
    assert bench.loaded() == ("long",)


def test_fields_of():
    assert Bench().fields_of("clear and long") == ("knots", "length_ft")
'''


REPO_FILES = {
    "millyard/__init__.py": INIT_PY,
    "millyard/rules.py": RULES_PY,
    "millyard/bench.py": BENCH_PY,
    "millyard/bands.py": BANDS_PY,
    "millyard/inventory.py": INVENTORY_PY,
    "millyard/grading.py": GRADING_PY,
    "tests/test_rules.py": TEST_RULES_PY,
    "tests/test_grading.py": TEST_GRADING_PY,
    "tests/test_bench.py": TEST_BENCH_PY,
}


# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """## Shipment tally

When a truck is loaded the office wants one line per board saying which grade
band that board is going out under, so the bill of lading can be written
straight off the stack.

Add `tally_shipment(bench, bands, boards)` to `millyard/grading.py`.

It returns a list with one entry per board, in the order the boards were
handed in. Each entry is a `(tag, band_name)` pair where `band_name` is the
name of the first band in `bands` whose rule takes the board, or `None` when
no band takes it.

Bands are read in the order they are given: a board is reported under the
first band that takes it, even where a later band would take it as well. An
empty `bands` gives every board a `None`; an empty `boards` gives an empty
list.
"""


# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = '''import pathlib

ADDITION = """

def tally_shipment(bench, bands, boards):
    # one line per board for the bill of lading
    ready = [(band.name, bench.program_for(band.rule)) for band in bands]
    tally = []
    for board in boards:
        landed = None
        for name, program in ready:
            if program.run(board):
                landed = name
                break
        tally.append((board.tag, landed))
    return tally
"""

path = pathlib.Path("millyard/grading.py")
text = path.read_text()
if "def tally_shipment" not in text:
    path.write_text(text.rstrip("\\n") + "\\n" + ADDITION)
'''

NAIVE = '''import pathlib

ADDITION = """

def tally_shipment(bench, bands, boards):
    # one line per board for the bill of lading
    tally = []
    for board in boards:
        landed = None
        for band in bands:
            if rules.accepts(band.rule, board):
                landed = band.name
                break
        tally.append((board.tag, landed))
    return tally
"""

path = pathlib.Path("millyard/grading.py")
text = path.read_text()
if "def tally_shipment" not in text:
    path.write_text(text.rstrip("\\n") + "\\n" + ADDITION)
'''


# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''"""Grading script for the millyard shipment tally task.

Run with ``python3 oracle.py`` from the repository root.
"""

import sys

sys.path.insert(0, ".")

BOARD_COUNT = 60


def fail(reason, detail=""):
    print("FAIL(%s)%s" % (reason, (": " + detail) if detail else ""))
    return 1


def main():
    from millyard import rules, grading
    from millyard.bands import Band, DEFAULT_BANDS
    from millyard.bench import Bench
    from millyard.inventory import make_boards

    tally = getattr(grading, "tally_shipment", None)
    if not callable(tally):
        return fail("correctness", "millyard.grading.tally_shipment is missing")

    bands = DEFAULT_BANDS
    boards = make_boards(BOARD_COUNT)

    def wanted(band_list, board_list):
        out = []
        for board in board_list:
            landed = None
            for band in band_list:
                if rules.accepts(band.rule, board):
                    landed = band.name
                    break
            out.append((board.tag, landed))
        return out

    cases = [
        (bands, boards),
        (bands, []),
        ((), boards[:5]),
        (tuple(reversed(bands)), boards[:20]),
        ((Band("only", "green and knots >= 3", 1.0),), boards[:20]),
    ]

    for band_list, board_list in cases:
        try:
            got = tally(Bench(), band_list, board_list)
        except Exception as exc:  # noqa: BLE001
            return fail("correctness", "%s: %s" % (type(exc).__name__, exc))
        try:
            got = [tuple(entry) for entry in got]
        except Exception:  # noqa: BLE001
            return fail("correctness", "result is not a list of pairs")
        expect = wanted(band_list, board_list)
        if got != expect:
            for i, (g, e) in enumerate(zip(got, expect)):
                if g != e:
                    return fail("correctness",
                                "entry %d was %r, wanted %r" % (i, g, e))
            return fail("correctness",
                        "got %d entries, wanted %d" % (len(got), len(expect)))

    # ---- cost of the first run of the workload, measured from outside ----
    built = [0]
    original = rules.Program.__init__

    def counting_init(self, *args, **kwargs):
        built[0] += 1
        return original(self, *args, **kwargs)

    rules.Program.__init__ = counting_init
    try:
        tally(Bench(), bands, boards)
    except Exception as exc:  # noqa: BLE001
        return fail("correctness", "%s: %s" % (type(exc).__name__, exc))
    finally:
        rules.Program.__init__ = original

    threshold = 3 * len(bands)
    print("programs built on first tally of %d boards across %d bands: %d"
          % (len(boards), len(bands), built[0]))
    print("threshold: <= %d" % threshold)
    if built[0] <= threshold:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''


SPEC = dict(
    slug="millyard-shipment-tally",
    language="Python",
    mechanism="cache",
    category="millyard",
    tags=["timber", "grading", "rules", "compiled-predicate", "reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
