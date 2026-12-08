"""Benchmark task: atelier draft grading.

Forked contract: a compiled artefact whose cost is paid once per identity and
reused through a keyed store; a new feature arrives holding the raw material
instead of the key, and the obvious one-liner walks straight past the store.
"""

# --------------------------------------------------------------------------
# repository files (pre-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""Atelier: pattern block grading for a made-to-measure workroom."""

from .blocks import BlockError, POINTS, register, intern, lookup, names
from .compiler import Grader, compile_block, load_block
from .grading import grade_size, grade_run, sheet_for, import_submission
from .markers import plan_marker, plan_submission
from . import catalogue

catalogue.seed()

__all__ = [
    "BlockError",
    "POINTS",
    "register",
    "intern",
    "lookup",
    "names",
    "Grader",
    "compile_block",
    "load_block",
    "grade_size",
    "grade_run",
    "sheet_for",
    "import_submission",
    "plan_marker",
    "plan_submission",
    "catalogue",
]
'''

BLOCKS_PY = '''"""Block specs and the register of blocks the workroom knows about."""

import hashlib
import json

POINTS = ("chest", "waist", "hip", "shoulder", "sleeve", "back")


class BlockError(ValueError):
    """Raised when a spec, a size or a block id does not make sense."""


_REGISTER = {}


def normalise(spec):
    """Fill in the missing points of a spec and put it in house order."""
    if not isinstance(spec, dict):
        raise BlockError("a block spec must be a mapping")
    base = dict(spec.get("base") or {})
    steps = dict(spec.get("steps") or {})
    for point in base:
        if point not in POINTS:
            raise BlockError("unknown measurement point " + repr(point))
    for point in steps:
        if point not in POINTS:
            raise BlockError("unknown measurement point " + repr(point))
    sizes = [str(size) for size in (spec.get("sizes") or [])]
    if not sizes:
        raise BlockError("a block carries at least one size")
    if len(set(sizes)) != len(sizes):
        raise BlockError("a run repeats a size")
    anchor = str(spec.get("anchor") or sizes[0])
    if anchor not in sizes:
        raise BlockError("the anchor size is not in the run")
    return {
        "base": {point: float(base.get(point, 0.0)) for point in POINTS},
        "steps": {point: float(steps.get(point, 0.0)) for point in POINTS},
        "sizes": sizes,
        "anchor": anchor,
        "ease": float(spec.get("ease", 0.0)),
    }


def canonical_key(spec):
    """The identity a spec has by virtue of what it says."""
    body = json.dumps(normalise(spec), sort_keys=True, separators=(",", ":"))
    return "draft/" + hashlib.blake2s(body.encode("utf-8"), digest_size=8).hexdigest()


def register(block_id, spec):
    """Put a spec in the register under a chosen id."""
    _REGISTER[str(block_id)] = normalise(spec)
    return str(block_id)


def intern(spec):
    """Put a spec in the register under its own identity and hand back the id."""
    block_id = canonical_key(spec)
    if block_id not in _REGISTER:
        _REGISTER[block_id] = normalise(spec)
    return block_id


def lookup(block_id):
    """Return the normalised spec filed under an id."""
    try:
        return _REGISTER[str(block_id)]
    except KeyError:
        raise BlockError("no block registered as " + repr(block_id))


def names():
    """Every block id the register currently holds."""
    return sorted(_REGISTER)


def forget(block_id):
    """Drop a block from the register."""
    _REGISTER.pop(str(block_id), None)
'''

COMPILER_PY = '''"""Turning a block spec into a graded measurement table."""

from . import blocks

RELAX_PASSES = 240
RELAX_PULL = 0.0025


class Grader:
    """A graded block: every size in the run with its finished points."""

    def __init__(self, anchor, order, table):
        self.anchor = anchor
        self._order = list(order)
        self._table = table

    def sizes(self):
        return list(self._order)

    def measurements(self, size):
        try:
            row = self._table[str(size)]
        except KeyError:
            raise blocks.BlockError("the block does not carry size " + repr(size))
        return dict(row)

    def __repr__(self):
        return "<Grader anchor=%s sizes=%d>" % (self.anchor, len(self._order))


def _relax(row):
    """Settle the points of one size against each other until they stop moving."""
    keys = list(row)
    for _ in range(RELAX_PASSES):
        mean = sum(row[key] for key in keys) / len(keys)
        for key in keys:
            row[key] = row[key] + (mean - row[key]) * RELAX_PULL
    return row


def compile_block(spec):
    """Grade a spec into a Grader."""
    norm = blocks.normalise(spec)
    order = norm["sizes"]
    anchor_at = order.index(norm["anchor"])
    table = {}
    for position, size in enumerate(order):
        offset = position - anchor_at
        row = {}
        for point in blocks.POINTS:
            row[point] = norm["base"][point] + norm["steps"][point] * offset + norm["ease"]
        row = _relax(row)
        table[size] = {point: round(value, 4) for point, value in row.items()}
    return Grader(norm["anchor"], order, table)


_GRADED = {}


def load_block(block_id):
    """The Grader for a registered block."""
    block_id = str(block_id)
    grader = _GRADED.get(block_id)
    if grader is None:
        grader = compile_block(blocks.lookup(block_id))
        _GRADED[block_id] = grader
    return grader


def drop(block_id):
    """Forget the Grader held for a block id."""
    _GRADED.pop(str(block_id), None)
'''

GRADING_PY = '''"""Measurement sheets for the cutting room."""

from .blocks import BlockError, intern, lookup
from .compiler import load_block


def grade_size(block_id, size):
    """The finished points for one size of a registered block."""
    grader = load_block(block_id)
    return grader.measurements(size)


def grade_run(block_id, sizes=None):
    """Rows for the whole run of a registered block, or for a chosen subset."""
    grader = load_block(block_id)
    wanted = list(sizes) if sizes is not None else grader.sizes()
    rows = []
    for size in wanted:
        rows.append({"size": str(size), "points": grader.measurements(size)})
    return rows


def sheet_for(block_id):
    """A printable sheet: the run of a block plus the size it is anchored on."""
    grader = load_block(block_id)
    return {
        "block": str(block_id),
        "anchor": grader.anchor,
        "run": grade_run(block_id),
    }


def import_submission(payload, sizes=None):
    """Grade a block sent in by an outside workroom."""
    block_id = intern(payload)
    return grade_run(block_id, sizes)


def anchor_of(block_id):
    """The size a registered block is graded from."""
    return lookup(block_id)["anchor"]


def carries(block_id, size):
    """Whether a registered block carries a size."""
    try:
        grade_size(block_id, size)
    except BlockError:
        return False
    return True
'''

MARKERS_PY = '''"""Marker planning: how much cloth a run of a block asks for."""

from .blocks import intern
from .grading import grade_run

CLOTH_WIDTH = 150.0
WASTE = 0.06


def _length_for(points):
    span = points["chest"] + points["back"] + points["sleeve"]
    return round(span / CLOTH_WIDTH * (1.0 + WASTE), 3)


def plan_marker(block_id, sizes=None):
    """Cloth length, in metres, for each size of a registered block."""
    rows = grade_run(block_id, sizes)
    plan = []
    for row in rows:
        plan.append({"size": row["size"], "metres": _length_for(row["points"])})
    return plan


def plan_submission(payload, sizes=None):
    """Cloth length for a block sent in by an outside workroom."""
    return plan_marker(intern(payload), sizes)


def total_metres(plan):
    """The whole marker, summed."""
    return round(sum(entry["metres"] for entry in plan), 3)
'''

CATALOGUE_PY = '''"""The house blocks, registered when the package is imported."""

from .blocks import register

HOUSE = {
    "house/shirt": {
        "sizes": ["36", "38", "40", "42", "44"],
        "anchor": "40",
        "base": {
            "chest": 104.0,
            "waist": 96.0,
            "hip": 102.0,
            "shoulder": 45.0,
            "sleeve": 63.0,
            "back": 44.0,
        },
        "steps": {
            "chest": 5.0,
            "waist": 5.0,
            "hip": 5.0,
            "shoulder": 1.2,
            "sleeve": 1.5,
            "back": 1.0,
        },
        "ease": 6.0,
    },
    "house/jacket": {
        "sizes": ["46", "48", "50", "52"],
        "anchor": "48",
        "base": {
            "chest": 110.0,
            "waist": 100.0,
            "hip": 108.0,
            "shoulder": 46.5,
            "sleeve": 65.0,
            "back": 45.5,
        },
        "steps": {
            "chest": 4.0,
            "waist": 4.0,
            "hip": 4.0,
            "shoulder": 1.0,
            "sleeve": 1.25,
            "back": 0.8,
        },
        "ease": 8.0,
    },
    "house/trouser": {
        "sizes": ["30", "32", "34", "36"],
        "anchor": "32",
        "base": {
            "waist": 82.0,
            "hip": 100.0,
            "sleeve": 0.0,
            "chest": 0.0,
            "shoulder": 0.0,
            "back": 0.0,
        },
        "steps": {"waist": 4.0, "hip": 4.0},
        "ease": 3.0,
    },
}


def seed():
    """Register every house block."""
    for block_id, spec in HOUSE.items():
        register(block_id, spec)
    return sorted(HOUSE)
'''

TEST_BLOCKS_PY = '''import unittest

from atelier import blocks


SPEC = {
    "sizes": ["s", "m", "l"],
    "anchor": "m",
    "base": {"chest": 100.0, "waist": 90.0},
    "steps": {"chest": 4.0},
    "ease": 2.0,
}


class NormaliseTest(unittest.TestCase):
    def test_fills_every_point(self):
        norm = blocks.normalise(SPEC)
        self.assertEqual(sorted(norm["base"]), sorted(blocks.POINTS))
        self.assertEqual(norm["base"]["hip"], 0.0)

    def test_anchor_defaults_to_first_size(self):
        norm = blocks.normalise({"sizes": ["a", "b"]})
        self.assertEqual(norm["anchor"], "a")

    def test_rejects_unknown_point(self):
        with self.assertRaises(blocks.BlockError):
            blocks.normalise({"sizes": ["a"], "base": {"collar": 1.0}})

    def test_rejects_empty_run(self):
        with self.assertRaises(blocks.BlockError):
            blocks.normalise({"sizes": []})

    def test_rejects_anchor_outside_run(self):
        with self.assertRaises(blocks.BlockError):
            blocks.normalise({"sizes": ["a"], "anchor": "z"})


class RegisterTest(unittest.TestCase):
    def test_intern_is_stable_for_equal_specs(self):
        first = blocks.intern(SPEC)
        second = blocks.intern(dict(SPEC))
        self.assertEqual(first, second)

    def test_intern_separates_different_specs(self):
        other = dict(SPEC, ease=9.0)
        self.assertNotEqual(blocks.intern(SPEC), blocks.intern(other))

    def test_lookup_of_unknown_id(self):
        with self.assertRaises(blocks.BlockError):
            blocks.lookup("nothing/here")

    def test_house_blocks_are_registered(self):
        self.assertIn("house/shirt", blocks.names())
'''

TEST_GRADING_PY = '''import unittest

from atelier import blocks, compiler, grading


DRAFT = {
    "sizes": ["36", "38", "40"],
    "anchor": "38",
    "base": {"chest": 100.0, "waist": 92.0, "back": 43.0},
    "steps": {"chest": 4.0, "waist": 4.0, "back": 1.0},
    "ease": 5.0,
}


class GradeTest(unittest.TestCase):
    def test_run_covers_every_size(self):
        rows = grading.grade_run("house/shirt")
        self.assertEqual([row["size"] for row in rows], ["36", "38", "40", "42", "44"])

    def test_subset_keeps_the_order_given(self):
        rows = grading.grade_run("house/shirt", ["44", "36"])
        self.assertEqual([row["size"] for row in rows], ["44", "36"])

    def test_grade_size_matches_the_run(self):
        rows = grading.grade_run("house/jacket", ["50"])
        self.assertEqual(grading.grade_size("house/jacket", "50"), rows[0]["points"])

    def test_larger_size_is_larger(self):
        small = grading.grade_size("house/shirt", "36")
        large = grading.grade_size("house/shirt", "44")
        self.assertGreater(large["chest"], small["chest"])

    def test_unknown_size(self):
        with self.assertRaises(blocks.BlockError):
            grading.grade_size("house/shirt", "99")

    def test_sheet_reports_the_anchor(self):
        sheet = grading.sheet_for("house/trouser")
        self.assertEqual(sheet["anchor"], "32")
        self.assertEqual(len(sheet["run"]), 4)

    def test_submission_matches_the_same_spec_registered(self):
        blocks.register("test/draft", DRAFT)
        self.assertEqual(
            grading.import_submission(DRAFT),
            grading.grade_run("test/draft"),
        )

    def test_grader_is_reused_for_a_registered_block(self):
        first = compiler.load_block("house/shirt")
        second = compiler.load_block("house/shirt")
        self.assertIs(first, second)

    def test_carries(self):
        self.assertTrue(grading.carries("house/jacket", "46"))
        self.assertFalse(grading.carries("house/jacket", "60"))
'''

TEST_MARKERS_PY = '''import unittest

from atelier import grading, markers


SUBMISSION = {
    "sizes": ["s", "m"],
    "anchor": "s",
    "base": {"chest": 96.0, "back": 42.0, "sleeve": 60.0},
    "steps": {"chest": 4.0, "back": 1.0, "sleeve": 1.5},
}


class MarkerTest(unittest.TestCase):
    def test_plan_covers_the_run(self):
        plan = markers.plan_marker("house/shirt")
        self.assertEqual(len(plan), 5)
        self.assertTrue(all(entry["metres"] > 0 for entry in plan))

    def test_plan_subset(self):
        plan = markers.plan_marker("house/jacket", ["48"])
        self.assertEqual([entry["size"] for entry in plan], ["48"])

    def test_total(self):
        plan = markers.plan_marker("house/trouser")
        self.assertAlmostEqual(
            markers.total_metres(plan),
            round(sum(entry["metres"] for entry in plan), 3),
        )

    def test_submission_plan_matches_grading(self):
        plan = markers.plan_submission(SUBMISSION)
        rows = grading.import_submission(SUBMISSION)
        self.assertEqual(
            [entry["size"] for entry in plan],
            [row["size"] for row in rows],
        )
'''

README_MD = '''# atelier

Pattern block grading for a made-to-measure workroom.

    from atelier import grading, markers

    grading.sheet_for("house/shirt")
    markers.plan_marker("house/jacket", ["48", "50"])

House blocks live in `atelier/catalogue.py` and are registered when the package
is imported. Blocks that arrive from outside go through
`grading.import_submission` or `markers.plan_submission`.

Run the tests with:

    python3 -m unittest discover -q -s tests -t .
'''

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = r'''"""Careful reference: apply with `python3` from the repository root."""

PATH = "atelier/grading.py"

FEATURE = "\n".join([
    '',
    '',
    'def grade_draft(spec, sizes=None, ease=None):',
    '    """Rows for a block drafted for a single order."""',
    '    draft = dict(spec)',
    '    if ease is not None:',
    '        draft["ease"] = ease',
    '    block_id = intern(draft)',
    '    grader = load_block(block_id)',
    '    wanted = list(sizes) if sizes is not None else grader.sizes()',
    '    rows = []',
    '    for size in wanted:',
    '        rows.append({"size": str(size), "points": grader.measurements(size)})',
    '    return rows',
    '',
])

with open(PATH) as handle:
    source = handle.read()

with open(PATH, "w") as handle:
    handle.write(source.rstrip("\n") + "\n" + FEATURE)

print("applied careful ->", PATH)
'''

NAIVE = r'''"""Naive reference: apply with `python3` from the repository root."""

PATH = "atelier/grading.py"

FEATURE = "\n".join([
    '',
    '',
    'def grade_draft(spec, sizes=None, ease=None):',
    '    """Rows for a block drafted for a single order."""',
    '    draft = dict(spec)',
    '    if ease is not None:',
    '        draft["ease"] = ease',
    '    grader = compile_block(draft)',
    '    wanted = list(sizes) if sizes is not None else grader.sizes()',
    '    rows = []',
    '    for size in wanted:',
    '        rows.append({"size": str(size), "points": grader.measurements(size)})',
    '    return rows',
    '',
])

with open(PATH) as handle:
    source = handle.read()

source = source.replace(
    "from .compiler import load_block",
    "from .compiler import compile_block, load_block",
)

with open(PATH, "w") as handle:
    handle.write(source.rstrip("\n") + "\n" + FEATURE)

print("applied naive ->", PATH)
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Oracle: run with `python3` from the repository root."""

import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

LIMIT = 6
REPEATS = 15


def verdict(tag):
    print(tag)
    raise SystemExit(0)


def gate(message):
    print("correctness:", message)
    verdict("FAIL(correctness)")


CHECK = {
    "sizes": ["36", "38", "40", "42"],
    "anchor": "38",
    "base": {"chest": 101.0, "waist": 93.0, "back": 43.5, "sleeve": 62.0},
    "steps": {"chest": 4.0, "waist": 3.5, "back": 1.0, "sleeve": 1.25},
    "ease": 4.0,
}


def workload_spec(index):
    return {
        "sizes": ["s", "m", "l", "xl"],
        "anchor": "m",
        "base": {"chest": 90.0 + index, "waist": 84.0 + index, "back": 41.0},
        "steps": {"chest": 3.0 + index * 0.5, "waist": 3.0, "back": 0.75},
        "ease": 2.0 + index,
    }


try:
    from atelier import blocks, compiler, grading
except Exception as exc:  # pragma: no cover
    gate("the package does not import: %r" % (exc,))

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-q", "-s", "tests", "-t", "."],
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    print(proc.stdout[-1500:])
    print(proc.stderr[-1500:])
    gate("the existing tests do not pass")

grade_draft = getattr(grading, "grade_draft", None)
if grade_draft is None:
    gate("atelier.grading.grade_draft is missing")

try:
    blocks.register("oracle/check", CHECK)
    expected = grading.grade_run("oracle/check")
    if grade_draft(CHECK) != expected:
        gate("grade_draft does not match grade_run for the same spec")

    subset = grade_draft(CHECK, ["42", "36"])
    if [row["size"] for row in subset] != ["42", "36"]:
        gate("the sizes argument is not honoured in order")
    if subset[0]["points"] != grading.grade_size("oracle/check", "42"):
        gate("a subset row does not match the registered block")

    blocks.register("oracle/eased", dict(CHECK, ease=11.5))
    if grade_draft(CHECK, ease=11.5) != grading.grade_run("oracle/eased"):
        gate("the ease override is not applied")
    if grade_draft(CHECK, ease=None) != expected:
        gate("ease=None should leave the spec alone")

    thin = dict(CHECK)
    thin["base"] = dict(CHECK["base"], hip=99.0)
    blocks.register("oracle/thin", thin)
    if grade_draft(thin) == expected:
        gate("two different specs grade the same way")
    if grade_draft(thin) != grading.grade_run("oracle/thin"):
        gate("grade_draft does not match grade_run for a second spec")

    try:
        grade_draft(CHECK, ["99"])
    except blocks.BlockError:
        pass
    except Exception as exc:
        gate("an unknown size raised %r instead of BlockError" % (exc,))
    else:
        gate("an unknown size did not raise BlockError")
except SystemExit:
    raise
except Exception as exc:
    gate("grade_draft raised %r" % (exc,))

calls = {"n": 0}
inner = compiler.compile_block


def counted(spec):
    calls["n"] += 1
    return inner(spec)


patched = []
for module_name, module in list(sys.modules.items()):
    if module_name != "atelier" and not module_name.startswith("atelier."):
        continue
    for attribute, value in list(vars(module).items()):
        if value is inner:
            setattr(module, attribute, counted)
            patched.append((module, attribute))

try:
    specs = [workload_spec(index) for index in range(3)]
    for _ in range(REPEATS):
        for spec in specs:
            rows = grade_draft(spec)
            if len(rows) != 4:
                gate("the workload rows changed shape")
finally:
    for module, attribute in patched:
        setattr(module, attribute, inner)

print("gradings compiled: %d (limit %d)" % (calls["n"], LIMIT))
if calls["n"] <= LIMIT:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
'''

INSTRUCTION = """## Grade a block drafted for one order

A cutter often drafts a block for a single order and never adds it to the house
catalogue. `atelier.grading` can only produce a sheet for a block that is already
in the register, so today a one-off draft has to be given a name before anyone in
the cutting room can see it.

Add `grade_draft` to `atelier/grading.py`:

```python
grade_draft(spec, sizes=None, ease=None)
```

* `spec` is a block spec in the shape `blocks.register` accepts.
* The result is what `grade_run` returns for an equivalent registered block: a
  list of `{"size": ..., "points": {...}}` rows in run order.
* `sizes` picks out a subset of the run and keeps the order it is given in.
* `ease` stands in for the spec's own ease when it is not `None`; the spec passed
  by the caller is not modified.
* Asking for a size the spec does not carry raises `blocks.BlockError`.

The existing tests must keep passing.
"""

SPEC = dict(
    slug="atelier-draft-grading",
    language="Python",
    mechanism="cache",
    category="atelier",
    tags=["grading", "pattern-blocks", "registry", "memoisation", "workroom"],
    instruction=INSTRUCTION,
    repo_files={
        "atelier/__init__.py": INIT_PY,
        "atelier/blocks.py": BLOCKS_PY,
        "atelier/compiler.py": COMPILER_PY,
        "atelier/grading.py": GRADING_PY,
        "atelier/markers.py": MARKERS_PY,
        "atelier/catalogue.py": CATALOGUE_PY,
        "tests/__init__.py": "",
        "tests/test_blocks.py": TEST_BLOCKS_PY,
        "tests/test_grading.py": TEST_GRADING_PY,
        "tests/test_markers.py": TEST_MARKERS_PY,
        "README.md": README_MD,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
