"""Benchmark task: loomworks plan preview.

Forked from the React reconciler's keyed-child map: a cost paid once per pass and
reused, a consumer that reaches it, and a feature whose obvious implementation
reaches it once per item instead.
"""

# --------------------------------------------------------------------------- repo


INIT_PY = '''"""Warp control for a jacquard loom frame."""

from .model import Frame, Pick, Plan, Spec, Strand

__all__ = ["Frame", "Pick", "Plan", "Spec", "Strand"]
'''


MODEL_PY = '''"""Value types for warp frames and mounting plans."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Pick:
    """A single pick lifted by a strand on a named shaft."""

    row: int
    shaft: str


@dataclass
class Strand:
    """A warp strand mounted on a frame at a fixed position."""

    handle: str
    position: int
    tension: int
    picks: tuple = ()


@dataclass(frozen=True)
class Spec:
    """A requested strand in a mounting plan.

    ``supersedes`` names the handle this spec takes over from when the loom
    crew renames a strand between runs.
    """

    handle: str
    tension: int
    shaft: str = "A"
    supersedes: str = ""


@dataclass
class Frame:
    """A loom frame holding mounted strands."""

    name: str
    strands: list = field(default_factory=list)

    def sorted_strands(self):
        return sorted(self.strands, key=lambda strand: strand.position)


@dataclass
class Plan:
    """An ordered set of specs to mount on a frame."""

    label: str
    specs: list = field(default_factory=list)
'''


REGISTRY_PY = '''"""Handle bookkeeping for the strands mounted on a frame."""


def normalize_handle(handle):
    """Return the canonical spelling of a strand handle."""
    text = str(handle).strip().upper().replace(" ", "")
    if text.startswith("WARP/"):
        text = text[len("WARP/"):]
    return text


def build_handle_map(frame):
    """Map every handle reachable on ``frame`` to the strand carrying it."""
    table = {}
    for strand in frame.strands:
        key = normalize_handle(strand.handle)
        seated = table.get(key)
        if seated is None or strand.position < seated.position:
            table[key] = strand
    for strand in frame.strands:
        base = normalize_handle(strand.handle)
        for pick in strand.picks:
            table.setdefault(base + "/" + normalize_handle(pick.shaft), strand)
    return table


def strand_for(frame, handle):
    """Return the strand on ``frame`` carrying ``handle``, or None."""
    return build_handle_map(frame).get(normalize_handle(handle))


def next_position(frame):
    """Return the position a newly mounted strand would take."""
    if not frame.strands:
        return 1
    return max(strand.position for strand in frame.strands) + 1
'''


RECONCILE_PY = '''"""Applying a mounting plan to a frame."""

from . import model
from . import registry


def apply_plan(frame, plan):
    """Mount, rename and retension strands so ``frame`` satisfies ``plan``."""
    mounted = registry.build_handle_map(frame)
    cursor = registry.next_position(frame)
    touched = []
    for spec in plan.specs:
        key = registry.normalize_handle(spec.handle)
        strand = mounted.get(key)
        if strand is None and spec.supersedes:
            strand = mounted.get(registry.normalize_handle(spec.supersedes))
            if strand is not None:
                strand.handle = key
                mounted[key] = strand
        if strand is None:
            strand = model.Strand(
                handle=key,
                position=cursor,
                tension=spec.tension,
                picks=(model.Pick(row=0, shaft=registry.normalize_handle(spec.shaft)),),
            )
            frame.strands.append(strand)
            mounted[key] = strand
            cursor += 1
        else:
            strand.tension = spec.tension
        touched.append(strand)
    return touched
'''


DRIFT_PY = '''"""Tension drift between a frame and the plan it should satisfy."""

from . import registry


def drift_rows(frame, plan):
    """Return ``(handle, drift)`` for every spec whose handle is mounted."""
    mounted = registry.build_handle_map(frame)
    rows = []
    for spec in plan.specs:
        key = registry.normalize_handle(spec.handle)
        strand = mounted.get(key)
        if strand is not None:
            rows.append((key, spec.tension - strand.tension))
    return rows


def worst_drift(frame, plan):
    """Return the drift row with the largest magnitude, or None."""
    rows = drift_rows(frame, plan)
    if not rows:
        return None
    return max(rows, key=lambda row: abs(row[1]))
'''


AUDIT_PY = '''"""Audits over a frame and the plan that produced it."""

from . import registry


def unclaimed(frame, plan):
    """Mounted handles that no spec in ``plan`` asks for."""
    mounted = registry.build_handle_map(frame)
    wanted = set()
    for spec in plan.specs:
        wanted.add(registry.normalize_handle(spec.handle))
        if spec.supersedes:
            wanted.add(registry.normalize_handle(spec.supersedes))
    loose = []
    for handle, strand in mounted.items():
        if handle == registry.normalize_handle(strand.handle) and handle not in wanted:
            loose.append(handle)
    return sorted(loose)


def duplicate_handles(frame):
    """Handles mounted more than once on ``frame``."""
    seen = {}
    for strand in frame.strands:
        key = registry.normalize_handle(strand.handle)
        seen[key] = seen.get(key, 0) + 1
    return sorted(handle for handle, count in seen.items() if count > 1)
'''


PREVIEW_PY = '''"""Read-only views of what a plan would do to a frame."""

from . import registry


def describe_spec(frame, spec):
    """Return a one-line description of ``spec`` against ``frame``."""
    strand = registry.strand_for(frame, spec.handle)
    handle = registry.normalize_handle(spec.handle)
    if strand is None:
        return "%s: unmounted" % handle
    return "%s: mounted at %d, tension %d" % (handle, strand.position, strand.tension)
'''


TESTS_PY = '''"""Tests for the loomworks package."""

import unittest

from loomworks import audit, drift, model, preview, reconcile, registry


def sample_frame():
    return model.Frame(
        name="F1",
        strands=[
            model.Strand("W-001", 1, 40, (model.Pick(0, "A"), model.Pick(1, "B"))),
            model.Strand("W-002", 2, 55, (model.Pick(0, "A"),)),
            model.Strand("W-003", 3, 12, ()),
        ],
    )


class NormalizeTest(unittest.TestCase):
    def test_case_and_space(self):
        self.assertEqual(registry.normalize_handle(" w-001 "), "W-001")
        self.assertEqual(registry.normalize_handle("w 001"), "W001")

    def test_prefix(self):
        self.assertEqual(registry.normalize_handle("warp/W-004"), "W-004")


class HandleMapTest(unittest.TestCase):
    def test_direct_handles(self):
        table = registry.build_handle_map(sample_frame())
        self.assertEqual(table["W-002"].tension, 55)

    def test_shaft_aliases(self):
        table = registry.build_handle_map(sample_frame())
        self.assertEqual(table["W-001/B"].position, 1)
        self.assertNotIn("W-003/A", table)

    def test_lowest_position_wins(self):
        frame = sample_frame()
        frame.strands.append(model.Strand("w-002", 9, 99, ()))
        table = registry.build_handle_map(frame)
        self.assertEqual(table["W-002"].position, 2)

    def test_strand_for(self):
        frame = sample_frame()
        self.assertIsNone(registry.strand_for(frame, "W-404"))
        self.assertEqual(registry.strand_for(frame, "warp/w-001").position, 1)


class ReconcileTest(unittest.TestCase):
    def test_mounts_new(self):
        frame = sample_frame()
        plan = model.Plan("p", [model.Spec("W-010", 30)])
        touched = reconcile.apply_plan(frame, plan)
        self.assertEqual(touched[0].position, 4)
        self.assertEqual(len(frame.strands), 4)

    def test_retensions(self):
        frame = sample_frame()
        reconcile.apply_plan(frame, model.Plan("p", [model.Spec("w-003", 77)]))
        self.assertEqual(registry.strand_for(frame, "W-003").tension, 77)

    def test_supersedes_renames(self):
        frame = sample_frame()
        plan = model.Plan("p", [model.Spec("W-020", 61, supersedes="W-002")])
        reconcile.apply_plan(frame, plan)
        self.assertEqual(len(frame.strands), 3)
        self.assertEqual(registry.strand_for(frame, "W-020").position, 2)
        self.assertIsNone(registry.strand_for(frame, "W-002"))


class DriftTest(unittest.TestCase):
    def test_rows_skip_unmounted(self):
        frame = sample_frame()
        plan = model.Plan("p", [model.Spec("W-001", 45), model.Spec("W-999", 10)])
        self.assertEqual(drift.drift_rows(frame, plan), [("W-001", 5)])

    def test_worst(self):
        frame = sample_frame()
        plan = model.Plan("p", [model.Spec("W-001", 45), model.Spec("W-003", 2)])
        self.assertEqual(drift.worst_drift(frame, plan), ("W-003", -10))


class AuditTest(unittest.TestCase):
    def test_unclaimed(self):
        frame = sample_frame()
        plan = model.Plan("p", [model.Spec("W-001", 40)])
        self.assertEqual(audit.unclaimed(frame, plan), ["W-002", "W-003"])

    def test_duplicates(self):
        frame = sample_frame()
        frame.strands.append(model.Strand("W-001", 8, 1, ()))
        self.assertEqual(audit.duplicate_handles(frame), ["W-001"])


class PreviewTest(unittest.TestCase):
    def test_describe_mounted(self):
        frame = sample_frame()
        text = preview.describe_spec(frame, model.Spec("warp/w-002", 55))
        self.assertEqual(text, "W-002: mounted at 2, tension 55")

    def test_describe_unmounted(self):
        frame = sample_frame()
        self.assertEqual(
            preview.describe_spec(frame, model.Spec("W-404", 1)), "W-404: unmounted"
        )


if __name__ == "__main__":
    unittest.main()
'''


REPO_FILES = {
    "loomworks/__init__.py": INIT_PY,
    "loomworks/model.py": MODEL_PY,
    "loomworks/registry.py": REGISTRY_PY,
    "loomworks/reconcile.py": RECONCILE_PY,
    "loomworks/drift.py": DRIFT_PY,
    "loomworks/audit.py": AUDIT_PY,
    "loomworks/preview.py": PREVIEW_PY,
    "tests/__init__.py": "",
    "tests/test_loomworks.py": TESTS_PY,
}


# --------------------------------------------------------------------- instruction


INSTRUCTION = '''# Plan preview rows

`loomworks/preview.py` can describe a single spec as a line of text. The floor
crew now wants the whole plan laid out before anyone touches the frame.

Add to `loomworks/preview.py`:

```python
@dataclass(frozen=True)
class SpecStatus:
    handle: str
    state: str
    delta: int
    position: object
```

and `preview_plan(frame, plan)`, which returns one `SpecStatus` per entry of
`plan.specs`, in plan order. Nothing on `frame` may be modified.

For each spec, `handle` is always the spec's own handle in canonical form.
Resolve the row like this:

- If the spec's handle is mounted on the frame, then `state` is `"hold"` when
  the mounted strand's tension already equals the spec's tension, and
  `"retension"` otherwise. `delta` is the spec's tension minus the mounted
  strand's tension, and `position` is that strand's position.
- Otherwise, if the spec names a `supersedes` handle and *that* handle is
  mounted, `state` is `"swap"`, `delta` is the spec's tension minus the
  superseded strand's tension, and `position` is the superseded strand's
  position.
- Otherwise `state` is `"mount"`, `delta` is the spec's tension, and `position`
  is `None`.

Handles resolve the same way the rest of the package resolves them: spacing,
letter case, a `warp/` prefix and shaft aliases such as `W-001/B` all name the
strand they belong to.

Also add `preview_counts(frame, plan)`, returning a dict mapping each of
`"hold"`, `"retension"`, `"swap"` and `"mount"` to how many rows carry that
state. States with no rows must still appear, with a count of `0`.

Leave `describe_spec` as it is.
'''


# -------------------------------------------------------------------------- oracle


ORACLE = '''"""Grade a candidate loomworks/preview.py.

Run with python3 from the repository root.
"""

import io
import sys
import unittest

sys.path.insert(0, ".")

from loomworks import model, preview, registry

THRESHOLD = 5


def fail(kind, note=""):
    if note:
        print("note:", note)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


# ------------------------------------------------------------------ correctness

def small_frame():
    return model.Frame(
        name="G",
        strands=[
            model.Strand("W-001", 1, 40, (model.Pick(0, "A"), model.Pick(1, "B"))),
            model.Strand("W-002", 2, 55, (model.Pick(0, "A"),)),
            model.Strand("W-003", 3, 12, ()),
        ],
    )


def run_package_tests():
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    buf = io.StringIO()
    result = unittest.TextTestRunner(stream=buf, verbosity=0).run(suite)
    if not result.wasSuccessful():
        fail("correctness", "package tests failed:\\n" + buf.getvalue()[-2000:])


run_package_tests()

for name in ("SpecStatus", "preview_plan", "preview_counts"):
    if not hasattr(preview, name):
        fail("correctness", "preview.%s is missing" % name)

frame = small_frame()
plan = model.Plan(
    "p",
    [
        model.Spec("warp/w-001", 40),                     # hold
        model.Spec(" W-002 ", 60),                        # retension
        model.Spec("W-010", 70, supersedes="w-003"),      # swap
        model.Spec("W-404", 25),                          # mount
        model.Spec("W-001/B", 44),                        # retension via alias
        model.Spec("W-500", 5, supersedes="W-999"),       # mount, dead supersedes
    ],
)

before = [(s.handle, s.position, s.tension) for s in frame.strands]
try:
    rows = preview.preview_plan(frame, plan)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "preview_plan raised %r" % (exc,))

after = [(s.handle, s.position, s.tension) for s in frame.strands]
if before != after:
    fail("correctness", "preview_plan mutated the frame")

expected = [
    ("W-001", "hold", 0, 1),
    ("W-002", "retension", 5, 2),
    ("W-010", "swap", 58, 3),
    ("W-404", "mount", 25, None),
    ("W-001/B", "retension", 4, 1),
    ("W-500", "mount", 5, None),
]

if not isinstance(rows, list) or len(rows) != len(expected):
    fail("correctness", "expected %d rows, got %r" % (len(expected), rows))

for got, want in zip(rows, expected):
    try:
        actual = (got.handle, got.state, got.delta, got.position)
    except AttributeError:
        fail("correctness", "row %r lacks the SpecStatus fields" % (got,))
    if actual != want:
        fail("correctness", "row mismatch: got %r want %r" % (actual, want))

try:
    counts = preview.preview_counts(frame, plan)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "preview_counts raised %r" % (exc,))

want_counts = {"hold": 1, "retension": 2, "swap": 1, "mount": 2}
if counts != want_counts:
    fail("correctness", "counts mismatch: got %r want %r" % (counts, want_counts))

empty = preview.preview_counts(small_frame(), model.Plan("e", []))
if empty != {"hold": 0, "retension": 0, "swap": 0, "mount": 0}:
    fail("correctness", "empty plan counts mismatch: %r" % (empty,))


# ---------------------------------------------------------------------- workload

N = 300

big = model.Frame(name="BIG", strands=[])
for i in range(N):
    big.strands.append(
        model.Strand(
            handle="W-%04d" % i,
            position=i + 1,
            tension=30 + (i % 17),
            picks=(model.Pick(0, "A"), model.Pick(1, "B"), model.Pick(2, "C")),
        )
    )

big_plan = model.Plan("big", [])
for i in range(N):
    if i % 25 == 24:
        big_plan.specs.append(model.Spec("W-9%03d" % i, 50, supersedes="W-%04d" % i))
    else:
        big_plan.specs.append(model.Spec("warp/w-%04d" % i, 30 + (i % 5)))


calls = {"n": 0}
real_build = registry.build_handle_map


def counted(frame_arg):
    calls["n"] += 1
    return real_build(frame_arg)


registry.build_handle_map = counted
try:
    preview.preview_plan(big, big_plan)
finally:
    registry.build_handle_map = real_build

print("handle maps built on first use: %d (threshold: %d)" % (calls["n"], THRESHOLD))

if calls["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''


# ---------------------------------------------------------------------- references


_CAREFUL_BODY = """# Read-only views of what a plan would do to a frame.

from dataclasses import dataclass

from . import registry


@dataclass(frozen=True)
class SpecStatus:
    handle: str
    state: str
    delta: int
    position: object


def describe_spec(frame, spec):
    strand = registry.strand_for(frame, spec.handle)
    handle = registry.normalize_handle(spec.handle)
    if strand is None:
        return "%s: unmounted" % handle
    return "%s: mounted at %d, tension %d" % (handle, strand.position, strand.tension)


def preview_plan(frame, plan):
    mounted = registry.build_handle_map(frame)
    rows = []
    for spec in plan.specs:
        handle = registry.normalize_handle(spec.handle)
        strand = mounted.get(handle)
        if strand is not None:
            delta = spec.tension - strand.tension
            state = "hold" if delta == 0 else "retension"
            rows.append(SpecStatus(handle, state, delta, strand.position))
            continue
        older = None
        if spec.supersedes:
            older = mounted.get(registry.normalize_handle(spec.supersedes))
        if older is not None:
            rows.append(
                SpecStatus(handle, "swap", spec.tension - older.tension, older.position)
            )
        else:
            rows.append(SpecStatus(handle, "mount", spec.tension, None))
    return rows


def preview_counts(frame, plan):
    counts = {"hold": 0, "retension": 0, "swap": 0, "mount": 0}
    for row in preview_plan(frame, plan):
        counts[row.state] = counts.get(row.state, 0) + 1
    return counts
"""


_NAIVE_BODY = """# Read-only views of what a plan would do to a frame.

from dataclasses import dataclass

from . import registry


@dataclass(frozen=True)
class SpecStatus:
    handle: str
    state: str
    delta: int
    position: object


def describe_spec(frame, spec):
    strand = registry.strand_for(frame, spec.handle)
    handle = registry.normalize_handle(spec.handle)
    if strand is None:
        return "%s: unmounted" % handle
    return "%s: mounted at %d, tension %d" % (handle, strand.position, strand.tension)


def preview_plan(frame, plan):
    rows = []
    for spec in plan.specs:
        handle = registry.normalize_handle(spec.handle)
        strand = registry.strand_for(frame, spec.handle)
        if strand is not None:
            delta = spec.tension - strand.tension
            state = "hold" if delta == 0 else "retension"
            rows.append(SpecStatus(handle, state, delta, strand.position))
            continue
        older = None
        if spec.supersedes:
            older = registry.strand_for(frame, spec.supersedes)
        if older is not None:
            rows.append(
                SpecStatus(handle, "swap", spec.tension - older.tension, older.position)
            )
        else:
            rows.append(SpecStatus(handle, "mount", spec.tension, None))
    return rows


def preview_counts(frame, plan):
    counts = {"hold": 0, "retension": 0, "swap": 0, "mount": 0}
    for row in preview_plan(frame, plan):
        counts[row.state] = counts.get(row.state, 0) + 1
    return counts
"""


_APPLY_TEMPLATE = '''import io, os

BODY = {body!r}

path = os.path.join("loomworks", "preview.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(BODY)
print("wrote", path)
'''


CAREFUL = _APPLY_TEMPLATE.format(body=_CAREFUL_BODY)
NAIVE = _APPLY_TEMPLATE.format(body=_NAIVE_BODY)


SPEC = dict(
    slug="loomworks-plan-preview",
    language="Python",
    mechanism="index",
    category="loomworks",
    tags=["reconciliation", "lookup-table", "dataclasses", "textiles", "planning"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
