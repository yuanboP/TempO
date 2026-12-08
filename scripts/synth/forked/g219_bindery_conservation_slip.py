"""Benchmark task: bindery-conservation-slip.

Forked contract (not vocabulary) from a real regression: a fold over an entire
collection is computed once and memoised for its consumer; a new per-item feature
reaches the same fold through a single-item convenience helper and therefore walks
the whole collection once per item.
"""

# ---------------------------------------------------------------- repo files

MODEL_PY = '''"""Physical description of a bound volume."""

from dataclasses import dataclass, field


CONDITIONS = ("sound", "foxed", "torn", "wormed")


@dataclass(frozen=True)
class Leaf:
    """A single leaf (two pages) inside a gathering."""

    leaf_id: str
    condition: str = "sound"

    def __post_init__(self):
        if self.condition not in CONDITIONS:
            raise ValueError("unknown condition: %s" % self.condition)


@dataclass(frozen=True)
class Gathering:
    """A folded and sewn group of leaves, identified by its signature."""

    signature: str
    leaves: tuple = ()

    @property
    def bulk(self):
        return len(self.leaves)


@dataclass(frozen=True)
class Volume:
    """A shelfmarked volume: an ordered run of gatherings."""

    shelfmark: str
    gatherings: tuple = ()
    binding: str = "quarter calf"

    @property
    def leaf_count(self):
        return sum(g.bulk for g in self.gatherings)


def make_volume(shelfmark, gatherings, binding="quarter calf"):
    return Volume(shelfmark=shelfmark, gatherings=tuple(gatherings), binding=binding)


def make_gathering(signature, leaves):
    return Gathering(signature=signature, leaves=tuple(leaves))
'''

COLLATION_PY = '''"""Folio arithmetic.

Placing a leaf on a folio is not a property of the leaf: it depends on every
gathering sewn in front of it, so the whole volume is walked in sewing order.
"""

from .model import Volume


def fold_folios(volume):
    """Walk a volume in sewing order and place every leaf on a folio.

    Returns a mapping of leaf id -> folio number, numbered from 1 across the
    whole volume. Cancels (leaves recorded as torn out) still occupy a folio,
    which is why the walk cannot be short-circuited per gathering.
    """
    if not isinstance(volume, Volume):
        raise TypeError("fold_folios expects a Volume")
    folios = {}
    folio = 0
    for gathering in volume.gatherings:
        for leaf in gathering.leaves:
            folio += 1
            if leaf.leaf_id in folios:
                raise ValueError("leaf %s sewn twice" % leaf.leaf_id)
            folios[leaf.leaf_id] = folio
    return folios


def gathering_span(folios, gathering):
    """First and last folio occupied by a gathering, or None if it is empty."""
    numbers = [folios[leaf.leaf_id] for leaf in gathering.leaves if leaf.leaf_id in folios]
    if not numbers:
        return None
    return (min(numbers), max(numbers))


def signature_at(volume, folio_number):
    """Signature of the gathering holding a given folio number."""
    seen = 0
    for gathering in volume.gatherings:
        seen += gathering.bulk
        if folio_number <= seen:
            return gathering.signature
    return None
'''

PRESS_PY = '''"""The press: the bench a binder works a volume at."""

from . import collation


class Press:
    """Working bench for one binder.

    A press holds the volumes currently opened on it and the folio index each
    of them was collated to.
    """

    def __init__(self, bench="north"):
        self.bench = bench
        self._folios = {}
        self._opened = []

    def open(self, volume):
        if volume.shelfmark not in self._opened:
            self._opened.append(volume.shelfmark)
        return volume

    def folio_index(self, volume):
        """Folio index for a volume opened on this press."""
        key = volume.shelfmark
        index = self._folios.get(key)
        if index is None:
            index = collation.fold_folios(volume)
            self._folios[key] = index
        return index

    def release(self, volume):
        self._folios.pop(volume.shelfmark, None)
        if volume.shelfmark in self._opened:
            self._opened.remove(volume.shelfmark)

    @property
    def opened(self):
        return tuple(self._opened)
'''

LOOKUP_PY = '''"""Single-answer queries used by the shelf terminal."""

from . import collation


def position_of(volume, leaf_id):
    """Folio number a named leaf sits on, or None if it is not in the volume."""
    return collation.fold_folios(volume).get(leaf_id)


def leaf_in_volume(volume, leaf_id):
    """True when a named leaf is sewn into the volume."""
    return position_of(volume, leaf_id) is not None


def leaf_by_id(volume, leaf_id):
    """The Leaf object with a given id, or None."""
    for gathering in volume.gatherings:
        for leaf in gathering.leaves:
            if leaf.leaf_id == leaf_id:
                return leaf
    return None
'''

REPORTS_PY = '''"""Paperwork produced at the press."""

from . import collation


def spine_label(press, volume):
    """Short label pasted on the spine."""
    folios = press.folio_index(volume)
    return "%s (%d ff.)" % (volume.shelfmark, len(folios))


def binding_slip(press, volume):
    """Slip that travels with a volume through the bindery."""
    folios = press.folio_index(volume)
    rows = []
    for gathering in volume.gatherings:
        span = collation.gathering_span(folios, gathering)
        rows.append(
            {
                "signature": gathering.signature,
                "bulk": gathering.bulk,
                "span": span,
            }
        )
    return {
        "shelfmark": volume.shelfmark,
        "binding": volume.binding,
        "gatherings": rows,
    }


def shelf_report(press, volume):
    """One line per gathering, for the shelf list."""
    folios = press.folio_index(volume)
    lines = []
    for gathering in volume.gatherings:
        span = collation.gathering_span(folios, gathering)
        if span is None:
            lines.append("%s blank" % gathering.signature)
        else:
            lines.append("%s ff. %d-%d" % (gathering.signature, span[0], span[1]))
    return lines


def folio_run(press, volume, signature):
    """Every folio number belonging to one signature, in order."""
    folios = press.folio_index(volume)
    for gathering in volume.gatherings:
        if gathering.signature == signature:
            return [folios[leaf.leaf_id] for leaf in gathering.leaves]
    return []
'''

TERMINAL_PY = '''"""Reading-room terminal: answers one question at a time."""

from . import lookup


def answer(volume, question):
    """Answer a single reader question about a volume."""
    kind, _, argument = question.partition(":")
    kind = kind.strip()
    argument = argument.strip()
    if kind == "folio":
        folio = lookup.position_of(volume, argument)
        if folio is None:
            return "not in %s" % volume.shelfmark
        return "f. %d" % folio
    if kind == "present":
        return "yes" if lookup.leaf_in_volume(volume, argument) else "no"
    if kind == "binding":
        return volume.binding
    return "no such question"
'''

INIT_PY = '''"""bindery -- collation and paperwork for a hand bindery."""

from .model import Leaf, Gathering, Volume, make_volume, make_gathering
from .press import Press
from . import collation, lookup, reports, terminal

__all__ = [
    "Leaf",
    "Gathering",
    "Volume",
    "make_volume",
    "make_gathering",
    "Press",
    "collation",
    "lookup",
    "reports",
    "terminal",
]
'''

TESTS_PY = '''import unittest

from bindery import Press, make_gathering, make_volume
from bindery.model import Leaf
from bindery import collation, lookup, reports, terminal


def sample_volume():
    a = make_gathering("A", [Leaf("a1"), Leaf("a2", "foxed"), Leaf("a3")])
    b = make_gathering("B", [Leaf("b1"), Leaf("b2")])
    c = make_gathering("C", [Leaf("c1", "torn")])
    return make_volume("MS 4", [a, b, c], binding="limp vellum")


class CollationTests(unittest.TestCase):
    def test_folios_run_across_the_whole_volume(self):
        folios = collation.fold_folios(sample_volume())
        self.assertEqual(folios["a1"], 1)
        self.assertEqual(folios["b1"], 4)
        self.assertEqual(folios["c1"], 6)

    def test_gathering_span(self):
        volume = sample_volume()
        folios = collation.fold_folios(volume)
        self.assertEqual(collation.gathering_span(folios, volume.gatherings[1]), (4, 5))

    def test_empty_gathering_has_no_span(self):
        folios = {}
        self.assertIsNone(collation.gathering_span(folios, make_gathering("Z", [])))

    def test_signature_at(self):
        volume = sample_volume()
        self.assertEqual(collation.signature_at(volume, 1), "A")
        self.assertEqual(collation.signature_at(volume, 5), "B")
        self.assertIsNone(collation.signature_at(volume, 99))

    def test_duplicate_leaf_is_rejected(self):
        volume = make_volume("MS 5", [make_gathering("A", [Leaf("x"), Leaf("x")])])
        with self.assertRaises(ValueError):
            collation.fold_folios(volume)


class PressTests(unittest.TestCase):
    def test_folio_index_matches_a_direct_collation(self):
        volume = sample_volume()
        press = Press()
        self.assertEqual(press.folio_index(volume), collation.fold_folios(volume))

    def test_open_and_release(self):
        volume = sample_volume()
        press = Press()
        press.open(volume)
        self.assertEqual(press.opened, ("MS 4",))
        press.release(volume)
        self.assertEqual(press.opened, ())


class LookupTests(unittest.TestCase):
    def test_position_of(self):
        self.assertEqual(lookup.position_of(sample_volume(), "b2"), 5)

    def test_missing_leaf(self):
        self.assertIsNone(lookup.position_of(sample_volume(), "zz"))
        self.assertFalse(lookup.leaf_in_volume(sample_volume(), "zz"))

    def test_leaf_by_id(self):
        self.assertEqual(lookup.leaf_by_id(sample_volume(), "a2").condition, "foxed")


class ReportTests(unittest.TestCase):
    def test_spine_label(self):
        self.assertEqual(reports.spine_label(Press(), sample_volume()), "MS 4 (6 ff.)")

    def test_binding_slip(self):
        slip = reports.binding_slip(Press(), sample_volume())
        self.assertEqual(slip["binding"], "limp vellum")
        self.assertEqual(slip["gatherings"][0]["span"], (1, 3))

    def test_shelf_report(self):
        lines = reports.shelf_report(Press(), sample_volume())
        self.assertEqual(lines[2], "C ff. 6-6")

    def test_folio_run(self):
        self.assertEqual(reports.folio_run(Press(), sample_volume(), "B"), [4, 5])
        self.assertEqual(reports.folio_run(Press(), sample_volume(), "Q"), [])


class TerminalTests(unittest.TestCase):
    def test_questions(self):
        volume = sample_volume()
        self.assertEqual(terminal.answer(volume, "folio: b1"), "f. 4")
        self.assertEqual(terminal.answer(volume, "present: c1"), "yes")
        self.assertEqual(terminal.answer(volume, "present: zz"), "no")
        self.assertEqual(terminal.answer(volume, "binding:"), "limp vellum")
        self.assertEqual(terminal.answer(volume, "weight:"), "no such question")


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# bindery

Collation and paperwork for a hand bindery.

A `Volume` is an ordered run of `Gathering` objects, each holding `Leaf` objects.
Folio numbers run from 1 across the whole volume, so they are produced by
`collation.fold_folios`. A `Press` is the bench a binder works at; paperwork in
`reports` is written against a press, one-off reader questions in `terminal` are
answered through `lookup`.

Run the tests with:

    python3 -m unittest discover -s tests -t .
'''

REPO_FILES = {
    "bindery/__init__.py": INIT_PY,
    "bindery/model.py": MODEL_PY,
    "bindery/collation.py": COLLATION_PY,
    "bindery/press.py": PRESS_PY,
    "bindery/lookup.py": LOOKUP_PY,
    "bindery/reports.py": REPORTS_PY,
    "bindery/terminal.py": TERMINAL_PY,
    "tests/__init__.py": "",
    "tests/test_bindery.py": TESTS_PY,
    "README.md": README_MD,
}

# ---------------------------------------------------------------- instruction

INSTRUCTION = """## Conservation slips

The conservation studio wants the damaged leaves of a volume pulled out onto a
slip so a binder can find them at the bench without reading the whole volume.

Add `conservation_slip(press, volume)` to `bindery/reports.py`.

It returns a **list of dicts**, one entry per gathering that contains at least
one leaf whose condition is not `"sound"`, in sewing order. Gatherings whose
leaves are all sound are left out entirely. Each entry is:

```python
{
    "signature": <the gathering signature>,
    "flagged": [
        {"leaf": <leaf id>, "folio": <folio number>, "condition": <condition>},
        ...
    ],
}
```

`flagged` is ordered by ascending folio number. `folio` is the folio number the
leaf sits on within the volume, the same number the rest of the paperwork
reports.

If the volume has no damaged leaves at all, return an empty list.

Example, for a volume `MS 4` sewn as `A(a1 sound, a2 foxed, a3 sound)`,
`B(b1 sound, b2 sound)`, `C(c1 torn)`:

```python
[
    {"signature": "A", "flagged": [{"leaf": "a2", "folio": 2, "condition": "foxed"}]},
    {"signature": "C", "flagged": [{"leaf": "c1", "folio": 6, "condition": "torn"}]},
]
```

The existing tests must keep passing.
"""

# ---------------------------------------------------------------- references

CAREFUL = '''"""Apply the careful reference implementation of conservation_slip."""

import io
import os

TARGET = os.path.join("bindery", "reports.py")

ADDITION = \'\'\'

def conservation_slip(press, volume):
    """Damaged leaves of a volume, gathered by signature."""
    folios = press.folio_index(volume)
    slips = []
    for gathering in volume.gatherings:
        flagged = []
        for leaf in gathering.leaves:
            if leaf.condition == "sound":
                continue
            flagged.append(
                {
                    "leaf": leaf.leaf_id,
                    "folio": folios.get(leaf.leaf_id),
                    "condition": leaf.condition,
                }
            )
        if not flagged:
            continue
        flagged.sort(key=lambda row: row["folio"])
        slips.append({"signature": gathering.signature, "flagged": flagged})
    return slips
\'\'\'

with io.open(TARGET, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def conservation_slip" not in source:
    source = source.rstrip("\\n") + "\\n" + ADDITION.lstrip("\\n")
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)

print("careful reference applied to %s" % TARGET)
'''

NAIVE = '''"""Apply the naive reference implementation of conservation_slip."""

import io
import os

TARGET = os.path.join("bindery", "reports.py")

ADDITION = \'\'\'

def conservation_slip(press, volume):
    """Damaged leaves of a volume, gathered by signature."""
    press.open(volume)
    slips = []
    for gathering in volume.gatherings:
        flagged = []
        for leaf in gathering.leaves:
            if leaf.condition == "sound":
                continue
            flagged.append(
                {
                    "leaf": leaf.leaf_id,
                    "folio": lookup.position_of(volume, leaf.leaf_id),
                    "condition": leaf.condition,
                }
            )
        if not flagged:
            continue
        flagged.sort(key=lambda row: row["folio"])
        slips.append({"signature": gathering.signature, "flagged": flagged})
    return slips
\'\'\'

with io.open(TARGET, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def conservation_slip" not in source:
    source = source.replace(
        "from . import collation",
        "from . import collation\\nfrom . import lookup",
        1,
    )
    source = source.rstrip("\\n") + "\\n" + ADDITION.lstrip("\\n")
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)

print("naive reference applied to %s" % TARGET)
'''

# ---------------------------------------------------------------- oracle

ORACLE = '''"""Grade a candidate conservation_slip implementation.

Run from the repository root:  python3 oracle.py
"""

import sys

sys.path.insert(0, ".")

THRESHOLD = 3


def fail(reason, detail):
    print(detail)
    print("FAIL(%s)" % reason)
    sys.exit(0)


try:
    import bindery
    from bindery import collation as C
    from bindery import reports as R
    from bindery.model import Leaf
    from bindery.model import make_gathering, make_volume
    from bindery.press import Press
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

slip_fn = getattr(R, "conservation_slip", None)
if slip_fn is None:
    slip_fn = getattr(bindery, "conservation_slip", None)
if slip_fn is None:
    fail("correctness", "conservation_slip not found in bindery.reports")


def build(signature_specs, shelfmark):
    gatherings = []
    for signature, leaves in signature_specs:
        gatherings.append(make_gathering(signature, [Leaf(i, c) for i, c in leaves]))
    return make_volume(shelfmark, gatherings)


# ---- functional gate -------------------------------------------------------

small = build(
    [
        ("A", [("a1", "sound"), ("a2", "foxed"), ("a3", "sound")]),
        ("B", [("b1", "sound"), ("b2", "sound")]),
        ("C", [("c1", "torn")]),
    ],
    "MS 4",
)
expected = [
    {"signature": "A", "flagged": [{"leaf": "a2", "folio": 2, "condition": "foxed"}]},
    {"signature": "C", "flagged": [{"leaf": "c1", "folio": 6, "condition": "torn"}]},
]
try:
    got = slip_fn(Press(), small)
except Exception as exc:
    fail("correctness", "raised on a small volume: %r" % (exc,))
if got != expected:
    fail("correctness", "small volume: expected %r, got %r" % (expected, got))

clean = build([("A", [("a1", "sound"), ("a2", "sound")])], "MS 7")
try:
    got = slip_fn(Press(), clean)
except Exception as exc:
    fail("correctness", "raised on a sound volume: %r" % (exc,))
if got != []:
    fail("correctness", "sound volume: expected [], got %r" % (got,))

mixed = build(
    [
        ("A", [("a1", "wormed"), ("a2", "torn"), ("a3", "sound")]),
        ("B", [("b1", "sound")]),
        ("C", [("c1", "sound"), ("c2", "foxed")]),
    ],
    "MS 9",
)
expected = [
    {
        "signature": "A",
        "flagged": [
            {"leaf": "a1", "folio": 1, "condition": "wormed"},
            {"leaf": "a2", "folio": 2, "condition": "torn"},
        ],
    },
    {"signature": "C", "flagged": [{"leaf": "c2", "folio": 6, "condition": "foxed"}]},
]
try:
    got = slip_fn(Press(), mixed)
except Exception as exc:
    fail("correctness", "raised on a mixed volume: %r" % (exc,))
if got != expected:
    fail("correctness", "mixed volume: expected %r, got %r" % (expected, got))

# ---- instrumented workload -------------------------------------------------

calls = {"n": 0}
original = C.fold_folios


def counted(volume):
    calls["n"] += 1
    return original(volume)


C.fold_folios = counted

specs = []
for g in range(14):
    leaves = []
    for i in range(9):
        state = "foxed" if (g + i) % 2 == 0 else "sound"
        leaves.append(("g%02dl%d" % (g, i), state))
    specs.append(("S%02d" % g, leaves))
big = build(specs, "MS 100")

press = Press()
try:
    result = slip_fn(press, big)
except Exception as exc:
    C.fold_folios = original
    fail("correctness", "raised on the studio volume: %r" % (exc,))

C.fold_folios = original

reference = original(big)
want = []
for gathering in big.gatherings:
    flagged = [
        {
            "leaf": leaf.leaf_id,
            "folio": reference[leaf.leaf_id],
            "condition": leaf.condition,
        }
        for leaf in gathering.leaves
        if leaf.condition != "sound"
    ]
    if flagged:
        want.append({"signature": gathering.signature, "flagged": flagged})
if result != want:
    fail("correctness", "studio volume: %d entries expected, got %r" % (len(want), result))

observed = calls["n"]
print("volume: %d gatherings, %d leaves, %d damaged"
      % (len(big.gatherings), big.leaf_count,
         sum(len(entry["flagged"]) for entry in want)))
print("observed collation.fold_folios calls: %d" % observed)
print("threshold: <= %d" % THRESHOLD)
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

# ---------------------------------------------------------------- spec

SPEC = dict(
    slug="bindery-conservation-slip",
    language="Python",
    mechanism="cache",
    category="bindery",
    tags=[
        "cache",
        "memoisation",
        "reuse",
        "hidden-cost",
        "collation",
        "per-item-loop",
        "convenience-helper",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
