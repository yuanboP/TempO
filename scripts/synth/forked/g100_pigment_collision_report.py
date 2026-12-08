"""Benchmark task: pigment bench collision report."""

SWATCH_PY = r'''
"""Swatch records handled by the matching bench."""

from dataclasses import dataclass

BAND_COUNT = 12


@dataclass(frozen=True)
class Swatch:
    """A measured pigment sample.

    ``bands`` holds one reflectance reading per spectrometer band and
    ``gloss`` is the sheen reading in tenths of a gloss unit.
    """

    code: str
    name: str
    bands: tuple
    gloss: int = 0

    def __post_init__(self):
        if len(self.bands) != BAND_COUNT:
            raise ValueError("a swatch needs %d band readings" % BAND_COUNT)
        if any(reading < 0 for reading in self.bands):
            raise ValueError("band readings are never negative")


def make_swatch(code, name, bands, gloss=0):
    """Build a swatch, coercing the readings to a tuple of floats."""
    return Swatch(code=code, name=name, bands=tuple(float(b) for b in bands), gloss=int(gloss))
'''

NORMALIZE_PY = r'''
"""Reduce raw spectrometer readings to a bench signature."""

from .swatch import BAND_COUNT

ILLUMINANT = (
    1.04, 0.98, 1.11, 0.93, 1.07, 1.00,
    0.96, 1.13, 0.89, 1.02, 1.08, 0.95,
)

SMOOTHING_PASSES = 3
BUCKET_WIDTH = 6
GLOSS_STEP = 10


def _under_illuminant(bands):
    return [bands[index] * ILLUMINANT[index] for index in range(BAND_COUNT)]


def _smooth(curve):
    for _ in range(SMOOTHING_PASSES):
        curve = [
            (curve[index - 1] + curve[index] + curve[index] + curve[(index + 1) % BAND_COUNT]) / 4.0
            for index in range(BAND_COUNT)
        ]
    return curve


def spectral_signature(swatch):
    """The bench signature of one swatch.

    Two swatches carry the same signature when their reflectance curves
    have the same shape and their sheen falls in the same step, whatever
    the absolute brightness of the readings.
    """
    curve = _under_illuminant(swatch.bands)
    weight = sum(curve)
    if weight <= 0.0:
        weight = 1.0
    curve = _smooth([reading / weight for reading in curve])
    buckets = tuple(int(reading * 10000.0) // BUCKET_WIDTH for reading in curve)
    return (buckets, swatch.gloss // GLOSS_STEP)


def signature_table(swatches):
    """Signature of every swatch in ``swatches``, keyed by code."""
    return {swatch.code: spectral_signature(swatch) for swatch in swatches}
'''

COMPARE_PY = r'''
"""Bench comparisons between two swatches."""

from .normalize import spectral_signature


def matches(left, right):
    """True when the bench reads both swatches as the same shade."""
    return spectral_signature(left) == spectral_signature(right)


def sheen_gap(left, right):
    """Absolute difference in sheen between two swatches."""
    return abs(left.gloss - right.gloss)
'''

DEDUPE_PY = r'''
"""Trim repeated shades out of a tray of swatches."""

from .normalize import signature_table


def unique_swatches(swatches):
    """The first swatch of every distinct shade, in tray order."""
    table = signature_table(swatches)
    seen = set()
    kept = []
    for swatch in swatches:
        signature = table[swatch.code]
        if signature in seen:
            continue
        seen.add(signature)
        kept.append(swatch)
    return kept


def repeated_codes(swatches):
    """Codes of swatches whose shade already appeared earlier in the tray."""
    table = signature_table(swatches)
    seen = set()
    repeats = []
    for swatch in swatches:
        signature = table[swatch.code]
        if signature in seen:
            repeats.append(swatch.code)
        else:
            seen.add(signature)
    return repeats
'''

GROUPS_PY = r'''
"""Bundle a tray of swatches by the shade the bench reads."""

from .normalize import signature_table


def group_by_shade(swatches):
    """Map every distinct signature to the codes that carry it."""
    table = signature_table(swatches)
    groups = {}
    for swatch in swatches:
        groups.setdefault(table[swatch.code], []).append(swatch.code)
    return groups


def shade_count(swatches):
    """How many distinct shades a tray holds."""
    return len(set(signature_table(swatches).values()))
'''

INTAKE_PY = r'''
"""Intake desk: what the mixing bench sends up against the shade book."""

from .compare import matches
from .normalize import signature_table


def confirm_replacement(recorded, proposed):
    """True when a proposed swatch may stand in for a recorded one."""
    return matches(recorded, proposed)


def partition_batch(book, batch):
    """Split ``batch`` codes into those the book already holds and the rest."""
    shelved = set(signature_table(book).values())
    table = signature_table(batch)
    known = []
    fresh = []
    for swatch in batch:
        if table[swatch.code] in shelved:
            known.append(swatch.code)
        else:
            fresh.append(swatch.code)
    return known, fresh


def batch_shades(batch):
    """The distinct signatures carried by an incoming batch."""
    return set(signature_table(batch).values())
'''

INIT_PY = r'''
"""Spectral bookkeeping for a pigment matching bench."""

from .swatch import Swatch, make_swatch, BAND_COUNT
from .normalize import spectral_signature, signature_table
from .compare import matches, sheen_gap
from .dedupe import unique_swatches, repeated_codes
from .groups import group_by_shade, shade_count

__all__ = [
    "Swatch",
    "make_swatch",
    "BAND_COUNT",
    "spectral_signature",
    "signature_table",
    "matches",
    "sheen_gap",
    "unique_swatches",
    "repeated_codes",
    "group_by_shade",
    "shade_count",
]
'''

TESTS_PY = r'''
"""Bench tests."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pigment import (
    BAND_COUNT,
    Swatch,
    group_by_shade,
    make_swatch,
    matches,
    repeated_codes,
    shade_count,
    sheen_gap,
    signature_table,
    spectral_signature,
    unique_swatches,
)
from pigment.intake import batch_shades, confirm_replacement, partition_batch

BASE = (12.0, 30.0, 44.0, 18.0, 9.0, 51.0, 27.0, 33.0, 6.0, 40.0, 22.0, 15.0)
OTHER = (60.0, 4.0, 11.0, 47.0, 38.0, 2.0, 19.0, 9.0, 55.0, 13.0, 31.0, 26.0)


def scaled(bands, factor):
    return tuple(reading * factor for reading in bands)


class SwatchTests(unittest.TestCase):
    def test_band_count_is_checked(self):
        with self.assertRaises(ValueError):
            Swatch(code="X", name="short", bands=(1.0, 2.0))

    def test_negative_readings_rejected(self):
        with self.assertRaises(ValueError):
            make_swatch("X", "bad", (-1.0,) + BASE[1:])

    def test_make_swatch_coerces(self):
        swatch = make_swatch("A1", "ochre", [int(v) for v in BASE], gloss=25)
        self.assertEqual(len(swatch.bands), BAND_COUNT)
        self.assertEqual(swatch.gloss, 25)


class SignatureTests(unittest.TestCase):
    def test_brightness_does_not_change_the_shade(self):
        dim = make_swatch("A1", "ochre", BASE, gloss=22)
        bright = make_swatch("A2", "ochre bright", scaled(BASE, 2.0), gloss=27)
        self.assertEqual(spectral_signature(dim), spectral_signature(bright))

    def test_different_curves_read_differently(self):
        left = make_swatch("A1", "ochre", BASE, gloss=22)
        right = make_swatch("B1", "slate", OTHER, gloss=22)
        self.assertNotEqual(spectral_signature(left), spectral_signature(right))

    def test_sheen_step_separates(self):
        low = make_swatch("A1", "ochre", BASE, gloss=8)
        high = make_swatch("A2", "ochre satin", BASE, gloss=44)
        self.assertNotEqual(spectral_signature(low), spectral_signature(high))

    def test_table_is_keyed_by_code(self):
        swatches = [
            make_swatch("A1", "ochre", BASE, gloss=22),
            make_swatch("B1", "slate", OTHER, gloss=22),
        ]
        table = signature_table(swatches)
        self.assertEqual(sorted(table), ["A1", "B1"])
        self.assertEqual(table["A1"], spectral_signature(swatches[0]))


class CompareTests(unittest.TestCase):
    def test_matches_ignores_brightness(self):
        left = make_swatch("A1", "ochre", BASE, gloss=22)
        right = make_swatch("A2", "ochre bright", scaled(BASE, 0.5), gloss=25)
        self.assertTrue(matches(left, right))

    def test_matches_rejects_other_curves(self):
        left = make_swatch("A1", "ochre", BASE, gloss=22)
        right = make_swatch("B1", "slate", OTHER, gloss=22)
        self.assertFalse(matches(left, right))

    def test_sheen_gap(self):
        left = make_swatch("A1", "ochre", BASE, gloss=22)
        right = make_swatch("A2", "ochre satin", BASE, gloss=45)
        self.assertEqual(sheen_gap(left, right), 23)


class TrayTests(unittest.TestCase):
    def setUp(self):
        self.tray = [
            make_swatch("A1", "ochre", BASE, gloss=22),
            make_swatch("B1", "slate", OTHER, gloss=22),
            make_swatch("A2", "ochre bright", scaled(BASE, 2.0), gloss=27),
            make_swatch("B2", "slate satin", OTHER, gloss=48),
        ]

    def test_unique_swatches_keeps_first(self):
        self.assertEqual([s.code for s in unique_swatches(self.tray)], ["A1", "B1", "B2"])

    def test_repeated_codes(self):
        self.assertEqual(repeated_codes(self.tray), ["A2"])

    def test_group_by_shade(self):
        groups = group_by_shade(self.tray)
        self.assertEqual(sorted(groups.values()), [["A1", "A2"], ["B1"], ["B2"]])

    def test_shade_count(self):
        self.assertEqual(shade_count(self.tray), 3)


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.book = [
            make_swatch("K1", "ochre", BASE, gloss=22),
            make_swatch("K2", "slate", OTHER, gloss=48),
        ]
        self.batch = [
            make_swatch("N1", "ochre bright", scaled(BASE, 2.0), gloss=27),
            make_swatch("N2", "slate matte", OTHER, gloss=12),
        ]

    def test_confirm_replacement(self):
        self.assertTrue(confirm_replacement(self.book[0], self.batch[0]))
        self.assertFalse(confirm_replacement(self.book[1], self.batch[1]))

    def test_partition_batch(self):
        known, fresh = partition_batch(self.book, self.batch)
        self.assertEqual(known, ["N1"])
        self.assertEqual(fresh, ["N2"])

    def test_batch_shades(self):
        self.assertEqual(len(batch_shades(self.batch)), 2)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = r'''
## Collision report at the intake desk

The intake desk in `pigment/intake.py` handles the trays the mixing bench sends
up against the shade book. Right now it can say *which* incoming codes the book
already holds, but the bench keeps asking the follow-up question by hand: which
book entry is the incoming swatch colliding with?

Add `collision_report(book, batch)` to `pigment/intake.py`.

Behaviour:

- `book` and `batch` are sequences of `Swatch`. Codes are unique within each.
- Return a list of `(batch_code, book_code)` pairs.
- Emit one pair for every batch swatch the bench reads as the same shade as some
  book entry.
- When several book entries carry that shade, pair with the one that appears
  earliest in `book`.
- Batch swatches that collide with nothing are left out entirely.
- The returned list follows `batch` order.
- An empty `book` or an empty `batch` yields `[]`.

Example:

```python
book = [make_swatch("K1", "ochre", BASE, gloss=22),
        make_swatch("K2", "ochre twin", scaled(BASE, 2.0), gloss=26),
        make_swatch("K3", "slate", OTHER, gloss=48)]
batch = [make_swatch("N1", "gorse", GORSE, gloss=5),
         make_swatch("N2", "ochre dim", scaled(BASE, 0.5), gloss=20)]

collision_report(book, batch) == [("N2", "K1")]
```
'''

CAREFUL = r'''
import os

PATH = os.path.join("pigment", "intake.py")

ADDITION = """

def collision_report(book, batch):
    \"\"\"Pairs of (batch code, earliest book code) reading as the same shade.\"\"\"
    book_table = signature_table(book)
    first_holder = {}
    for entry in book:
        first_holder.setdefault(book_table[entry.code], entry.code)
    batch_table = signature_table(batch)
    report = []
    for incoming in batch:
        holder = first_holder.get(batch_table[incoming.code])
        if holder is not None:
            report.append((incoming.code, holder))
    return report
"""

with open(PATH) as handle:
    source = handle.read()

if "def collision_report" not in source:
    source = source.rstrip() + "\n\n" + ADDITION.lstrip("\n")

with open(PATH, "w") as handle:
    handle.write(source)

print("applied careful reference to " + PATH)
'''

NAIVE = r'''
import os

PATH = os.path.join("pigment", "intake.py")

ADDITION = """

def collision_report(book, batch):
    \"\"\"Pairs of (batch code, earliest book code) reading as the same shade.\"\"\"
    report = []
    for incoming in batch:
        for entry in book:
            if matches(entry, incoming):
                report.append((incoming.code, entry.code))
                break
    return report
"""

with open(PATH) as handle:
    source = handle.read()

if "def collision_report" not in source:
    source = source.rstrip() + "\n\n" + ADDITION.lstrip("\n")

with open(PATH, "w") as handle:
    handle.write(source)

print("applied naive reference to " + PATH)
'''

ORACLE = r'''
"""Grade pigment/intake.py:collision_report."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pigment.swatch import make_swatch
from pigment import normalize as normalize_module

BASE = (12.0, 30.0, 44.0, 18.0, 9.0, 51.0, 27.0, 33.0, 6.0, 40.0, 22.0, 15.0)
OTHER = (60.0, 4.0, 11.0, 47.0, 38.0, 2.0, 19.0, 9.0, 55.0, 13.0, 31.0, 26.0)
THIRD = (3.0, 7.0, 61.0, 5.0, 24.0, 12.0, 44.0, 2.0, 17.0, 8.0, 36.0, 50.0)


def scaled(bands, factor):
    return tuple(reading * factor for reading in bands)


def fail(reason, detail):
    print("detail: " + detail)
    print("FAIL(" + reason + ")")
    sys.exit(1)


try:
    from pigment.intake import collision_report
except Exception as error:
    fail("correctness", "collision_report is not importable from pigment.intake: %r" % (error,))


def check(label, book, batch, expected):
    try:
        observed = collision_report(book, batch)
    except Exception as error:
        fail("correctness", "%s raised %r" % (label, error))
    if list(observed) != expected:
        fail("correctness", "%s gave %r, expected %r" % (label, observed, expected))


book = [
    make_swatch("K1", "ochre", BASE, gloss=22),
    make_swatch("K2", "ochre twin", scaled(BASE, 2.0), gloss=26),
    make_swatch("K3", "slate", OTHER, gloss=48),
    make_swatch("K4", "gorse", THIRD, gloss=4),
]
batch = [
    make_swatch("N1", "slate matte", OTHER, gloss=12),
    make_swatch("N2", "ochre dim", scaled(BASE, 0.5), gloss=20),
    make_swatch("N3", "gorse bright", scaled(THIRD, 4.0), gloss=8),
    make_swatch("N4", "ochre wash", scaled(BASE, 8.0), gloss=29),
    make_swatch("N5", "slate deep", scaled(OTHER, 0.25), gloss=44),
]

check("empty book", [], batch, [])
check("empty batch", book, [], [])
check("no collisions", [book[2]], [batch[1]], [])
check(
    "mixed batch",
    book,
    batch,
    [("N2", "K1"), ("N3", "K4"), ("N4", "K1"), ("N5", "K3")],
)
check("single pair", [book[1]], [batch[1]], [("N2", "K2")])

original = normalize_module.spectral_signature
counter = {"calls": 0}


def counted(swatch):
    counter["calls"] += 1
    return original(swatch)


for module_name in list(sys.modules):
    if module_name == "pigment" or module_name.startswith("pigment."):
        module = sys.modules[module_name]
        for attribute, value in list(vars(module).items()):
            if value is original:
                setattr(module, attribute, counted)

BOOK_SIZE = 180
BATCH_SIZE = 180
COLLIDERS = 12


def spread(seed):
    return tuple(1.0 + ((seed * (index + 3) * 37) % 97) for index in range(12))


load_book = [make_swatch("BK%03d" % index, "book %d" % index, spread(index + 1), gloss=20)
             for index in range(BOOK_SIZE)]
load_batch = []
for index in range(BATCH_SIZE):
    if index % (BATCH_SIZE // COLLIDERS) == 0:
        twin = load_book[BOOK_SIZE - 1 - (index % 7)]
        load_batch.append(make_swatch("BT%03d" % index, "twin %d" % index,
                                      scaled(twin.bands, 2.0), gloss=twin.gloss + 3))
    else:
        load_batch.append(make_swatch("BT%03d" % index, "batch %d" % index,
                                      spread(index + 5000), gloss=20))

result = collision_report(load_book, load_batch)
observed = counter["calls"]

for module_name in list(sys.modules):
    if module_name == "pigment" or module_name.startswith("pigment."):
        module = sys.modules[module_name]
        for attribute, value in list(vars(module).items()):
            if value is counted:
                setattr(module, attribute, original)

if len(result) < COLLIDERS:
    fail("correctness", "workload expected at least %d collisions, got %d" % (COLLIDERS, len(result)))

threshold = 3 * (BOOK_SIZE + BATCH_SIZE)
print("signature evaluations: %d" % observed)
print("threshold: %d" % threshold)

if observed <= threshold:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

SPEC = dict(
    slug="pigment-collision-report",
    language="Python",
    mechanism="index",
    category="pigment",
    tags=["python", "spectral", "signature", "index", "intake", "quadratic"],
    instruction=INSTRUCTION.strip() + "\n",
    repo_files={
        "pigment/__init__.py": INIT_PY.lstrip("\n"),
        "pigment/swatch.py": SWATCH_PY.lstrip("\n"),
        "pigment/normalize.py": NORMALIZE_PY.lstrip("\n"),
        "pigment/compare.py": COMPARE_PY.lstrip("\n"),
        "pigment/dedupe.py": DEDUPE_PY.lstrip("\n"),
        "pigment/groups.py": GROUPS_PY.lstrip("\n"),
        "pigment/intake.py": INTAKE_PY.lstrip("\n"),
        "tests/__init__.py": "",
        "tests/test_pigment.py": TESTS_PY.lstrip("\n"),
    },
    oracle=ORACLE.lstrip("\n"),
    careful=CAREFUL.lstrip("\n"),
    naive=NAIVE.lstrip("\n"),
)
