"""perfprep-scriptorium-absorb-runs -- forked from arrow-rs's delta dictionaries.

The real regression, upstream: the Arrow IPC writer can emit a *delta* dictionary batch
carrying only the values a batch adds, because the reader keeps the dictionary it has
already been given. The existing streaming writer does that. The feature asked for
dictionary support on a new path, and the obvious implementation re-emitted the whole
dictionary for every batch -- correct output, and quadratic work over a stream.

What is kept: the contract. A dictionary is kept across batches and can be extended by
the values a batch adds; an existing path extends; a feature that rebuilds from
everything seen so far pays the sum of the prefixes instead of the total.

What is replaced: no Arrow, no IPC, no Rust. This is a typesetting package. A `Font`
keeps the glyphs it has been given and can absorb the new glyphs of a run; the paging
path absorbs.

The trap at the edit site: `cast(runs)` is already in the module being edited and builds
a font from scratch -- correctly, it is the standalone caster and has no font to extend.

The oracle counts code assignments, instrumented from outside.
"""
REPO = {}

REPO["scriptorium/__init__.py"] = '''
"""A typesetting package."""

from .font import Font, UnknownGlyph

__all__ = ["Font", "UnknownGlyph"]
'''

REPO["scriptorium/font.py"] = '''
"""Fonts and their glyph dictionaries."""


class UnknownGlyph(KeyError):
    """Raised for a glyph a font has not been given."""


class Font:
    """The glyphs a font has been given, each with the code it was assigned."""

    def __init__(self, name="text"):
        self.name = name
        self.codes = {}
        self.glyphs = []

    def assign(self, glyph):
        """Assign a code to a glyph the font has not seen."""
        code = len(self.glyphs)
        self.codes[glyph] = code
        self.glyphs.append(glyph)
        return code

    def absorb(self, run):
        """Take in whatever glyphs of a run the font does not already carry."""
        for glyph in run:
            if glyph not in self.codes:
                self.assign(glyph)
        return self

    def code(self, glyph):
        try:
            return self.codes[glyph]
        except KeyError:
            raise UnknownGlyph(glyph) from None

    def carries(self, glyph):
        return glyph in self.codes

    def __len__(self):
        return len(self.glyphs)


def cast_font(runs, name="text"):
    """A font carrying every glyph of every run, in first-seen order."""
    font = Font(name)
    for run in runs:
        font.absorb(run)
    return font
'''

REPO["scriptorium/paging.py"] = '''
"""The paging path."""

from .font import Font


def set_pages(runs):
    """Set a document: one font, extended run by run, and the coded runs."""
    font = Font()
    pages = []
    for run in runs:
        font.absorb(run)
        pages.append([font.code(g) for g in run])
    return font, pages


def glyph_count(runs):
    """How many distinct glyphs a document needs."""
    font = Font()
    for run in runs:
        font.absorb(run)
    return len(font)
'''

REPO["scriptorium/proof.py"] = '''
"""Proofing a run before it is set."""

from .font import cast_font


def cast(runs):
    """A font for these runs alone."""
    return cast_font(runs, "proof")


def coded(font, run):
    """A run, in the codes a font assigns it."""
    return [font.code(glyph) for glyph in run]


def missing(font, run):
    """Which glyphs of a run a font does not carry, in first-seen order."""
    out = []
    for glyph in run:
        if not font.carries(glyph) and glyph not in out:
            out.append(glyph)
    return out
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_scriptorium.py"] = '''
import unittest

from scriptorium import Font, UnknownGlyph
from scriptorium.font import cast_font
from scriptorium.paging import glyph_count, set_pages
from scriptorium.proof import cast, coded, missing

RUNS = [["a", "b", "a"], ["b", "c"], ["d"]]


class TestFont(unittest.TestCase):
    def test_absorb_assigns_once(self):
        font = Font().absorb(["a", "b", "a"])
        self.assertEqual(len(font), 2)
        self.assertEqual(font.code("a"), 0)

    def test_absorb_is_incremental(self):
        font = Font().absorb(["a"]).absorb(["a", "b"])
        self.assertEqual(font.glyphs, ["a", "b"])

    def test_unknown(self):
        with self.assertRaises(UnknownGlyph):
            Font().code("z")

    def test_cast_font(self):
        self.assertEqual(cast_font(RUNS).glyphs, ["a", "b", "c", "d"])


class TestPaging(unittest.TestCase):
    def test_set_pages(self):
        font, pages = set_pages(RUNS)
        self.assertEqual(pages[0], [0, 1, 0])
        self.assertEqual(pages[1], [1, 2])
        self.assertEqual(len(font), 4)

    def test_glyph_count(self):
        self.assertEqual(glyph_count(RUNS), 4)


class TestProof(unittest.TestCase):
    def test_cast(self):
        self.assertEqual(cast(RUNS).name, "proof")
        self.assertEqual(len(cast(RUNS)), 4)

    def test_coded(self):
        self.assertEqual(coded(cast(RUNS), ["c", "a"]), [2, 0])

    def test_missing(self):
        self.assertEqual(missing(Font().absorb(["a"]), ["a", "b", "b"]), ["b"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a run proofer to the proof module.

`scriptorium.proof` can already cast a font for a set of runs, code a run against a
font, and list the glyphs of a run a font lacks. Add a function

    proof_runs(runs)

which walks the runs in order and returns a list holding, for each run, that run coded
against a font carrying every glyph seen up to and including that run.

Codes are assigned in first-seen order across the whole document, exactly as
`cast_font(runs)` assigns them. An empty run list returns an empty list; an empty run
codes to an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the font is extended run by run, the way paging does it."""

import pathlib

SRC = pathlib.Path("scriptorium/proof.py")

ADDITION = \'\'\'

def proof_runs(runs):
    """Each run, coded against the font as it stands when that run is reached."""
    from .font import Font

    font = Font("proof")
    out = []
    for run in runs:
        font.absorb(run)
        out.append(coded(font, run))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: over the cast() this module already provides."""

import pathlib

SRC = pathlib.Path("scriptorium/proof.py")

ADDITION = \'\'\'

def proof_runs(runs):
    """Each run, coded against the font as it stands when that run is reached."""
    out = []
    for i, run in enumerate(runs):
        font = cast(runs[:i + 1])
        out.append(coded(font, run))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-scriptorium-absorb-runs.

Functional gate: each run coded against the font as it stands at that point, codes in
document-wide first-seen order, the empty run, and the empty document.

Cost gate: code assignments, instrumented from outside. A font keeps the glyphs it has
been given and absorbs only what a run adds, which is what the paging path already does.
"""

import sys

THRESHOLD = 4000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from scriptorium import Font
    from scriptorium.font import cast_font
    import scriptorium.proof as proof
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(proof, "proof_runs"):
    emit("FAIL(correctness)", "scriptorium.proof.proof_runs is not defined")

proof_runs = proof.proof_runs

CALLS = {"assign": 0}
_original_assign = Font.assign


def _counting_assign(self, glyph):
    CALLS["assign"] += 1
    return _original_assign(self, glyph)


ALPHABET = [chr(0x0250 + i) for i in range(600)]
RUNS = []
for i in range(400):
    if i % 53 == 0:
        RUNS.append([])
        continue
    RUNS.append([ALPHABET[(i * 7 + j) % len(ALPHABET)] for j in range(1 + i % 9)])

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Font.assign = _counting_assign
CALLS["assign"] = 0
proof_runs(RUNS)
observed = CALLS["assign"]
Font.assign = _original_assign

# ---------------------------------------------------------------- functional gate
expected = []
running = Font("expected")
for run in RUNS:
    running.absorb(run)
    expected.append([running.code(g) for g in run])

try:
    got = proof_runs(RUNS)
except Exception as exc:
    emit("FAIL(correctness)", f"proof_runs raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "proof_runs should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} runs, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if list(have) != want:
        emit("FAIL(correctness)", f"run {i}: expected {want}, got {list(have)}")

# The codes must be the document-wide ones, not per-run ones.
if cast_font(RUNS).glyphs != running.glyphs:
    emit("FAIL(correctness)", "the expectation disagrees with the package's own caster")
if not any(run == [] for run in RUNS):
    emit("FAIL(correctness)", "the workload should include an empty run")

if proof_runs([]) != []:
    emit("FAIL(correctness)", "an empty document should give an empty list")

print(f"NOTE code assignments over {len(RUNS)} runs "
      f"carrying {len(running)} distinct glyphs: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="scriptorium-absorb-runs",
    language="Python",
    mechanism="delta",
    category="typesetting",
    tags=["python", "dictionary", "incremental"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
