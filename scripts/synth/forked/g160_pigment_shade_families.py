"""Benchmark task: pigment lab shade families.

Forked contract: a per-collection setup cost that is paid once and reused by every
sibling call site; a plausible new feature whose obvious implementation reaches the
same machinery one item at a time and pays the setup per item.
"""

# --------------------------------------------------------------------------- repo

MODEL_PY = '''"""Swatch records for the pigment bench."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Swatch:
    """A mixed swatch: a bench code and the pigment parts that make it."""

    code: str
    pigments: Tuple[Tuple[str, int], ...]

    def total_parts(self):
        return sum(parts for _, parts in self.pigments)


def parse_swatch(code, spec):
    """Read a bench slip such as ``ochre:3 + bone:1`` into a Swatch."""
    pigments = []
    for chunk in spec.split("+"):
        name, _, parts = chunk.strip().partition(":")
        pigments.append((name.strip(), int(parts) if parts.strip() else 1))
    return Swatch(code, tuple(pigments))
'''

SPECTRA_PY = '''"""Reflectance tables and illuminant compilation."""

BANDS = 8

PIGMENTS = {
    "bone": (88, 90, 91, 92, 92, 91, 90, 88),
    "ochre": (18, 26, 44, 68, 82, 86, 84, 79),
    "madder": (22, 20, 19, 24, 41, 70, 88, 90),
    "verditer": (34, 58, 82, 88, 71, 40, 26, 21),
    "smalt": (72, 84, 66, 38, 24, 19, 18, 20),
    "umber": (20, 24, 29, 34, 38, 40, 41, 39),
    "orpiment": (16, 22, 40, 74, 90, 92, 90, 86),
    "lampblack": (7, 7, 8, 8, 9, 9, 9, 8),
    "vermilion": (19, 18, 20, 30, 58, 84, 90, 88),
    "malachite": (30, 52, 79, 84, 62, 33, 24, 22),
}

ILLUMINANTS = {
    "north-window": (54, 62, 71, 78, 80, 76, 68, 59),
    "tungsten": (18, 24, 33, 46, 62, 79, 92, 99),
    "overcast": (61, 70, 77, 81, 80, 74, 65, 55),
    "candle": (11, 15, 22, 34, 52, 74, 95, 104),
}


def compile_lightbank(illuminant):
    """Fold an illuminant emission curve into normalised per-band weights.

    Neighbouring bands bleed into one another, so every band is resolved against
    the whole curve rather than against its own reading alone.
    """
    curve = ILLUMINANTS[illuminant]
    bank = []
    for i, emitted in enumerate(curve):
        spread = 0.0
        for j, neighbour in enumerate(curve):
            spread += neighbour / (1.0 + abs(i - j) ** 1.5)
        bank.append(emitted * spread)
    total = sum(bank) or 1.0
    return tuple(weight / total for weight in bank)
'''

MATCH_PY = '''"""Rendering swatches under an illuminant."""

from . import spectra
from .spectra import BANDS, PIGMENTS


def _project(swatch, bank):
    """Reduce one swatch to (peak band, value, chroma) under a compiled bank."""
    parts = swatch.total_parts() or 1
    mix = [0.0] * BANDS
    for name, weight in swatch.pigments:
        reflectance = PIGMENTS[name]
        share = weight / parts
        for i in range(BANDS):
            mix[i] += reflectance[i] * share
    lit = [mix[i] * bank[i] for i in range(BANDS)]
    peak = max(range(BANDS), key=lambda i: lit[i])
    trough = min(range(BANDS), key=lambda i: lit[i])
    value = round(sum(lit) / 100.0, 6)
    chroma = round((lit[peak] - lit[trough]) / 10.0, 6)
    return (peak, value, chroma)


def render_batch(swatches, illuminant):
    """Readings for a run of swatches, keyed by bench code."""
    bank = spectra.compile_lightbank(illuminant)
    return {swatch.code: _project(swatch, bank) for swatch in swatches}


def render_one(swatch, illuminant):
    """Reading for a single swatch."""
    return render_batch([swatch], illuminant)[swatch.code]
'''

FAMILIES_PY = '''"""Shade families -- how swatches are grouped for the sample book."""

from .match import render_one

VALUE_EDGES = (0.18, 0.34, 0.52, 0.71)


def shade_key(reading):
    """The grouping key a reading falls into."""
    peak, value, chroma = reading
    band = sum(1 for edge in VALUE_EDGES if value >= edge)
    tone = "neutral" if chroma < 0.6 else "chromatic"
    return (band, peak, tone)


def family_label(key):
    """Printed name of a family key, e.g. ``V2-B5-chromatic``."""
    band, peak, tone = key
    return "V%d-B%d-%s" % (band, peak, tone)


def family_of(swatch, illuminant):
    """Family label for one swatch, as printed on the bench-side lookup card."""
    return family_label(shade_key(render_one(swatch, illuminant)))
'''

REPORT_PY = '''"""Printed output for the sample book."""

from .families import family_label, shade_key
from .match import render_batch


def sample_book(swatches, illuminant):
    """One row per swatch: code, family label, value."""
    rendered = render_batch(swatches, illuminant)
    rows = []
    for swatch in swatches:
        reading = rendered[swatch.code]
        rows.append((swatch.code, family_label(shade_key(reading)), reading[1]))
    return rows


def value_ladder(swatches, illuminant, steps=5):
    """Bench codes bucketed into ``steps`` equal slices of the value range."""
    rendered = render_batch(swatches, illuminant)
    if not rendered:
        return [[] for _ in range(steps)]
    values = [reading[1] for reading in rendered.values()]
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    ladder = [[] for _ in range(steps)]
    for swatch in swatches:
        slot = int((rendered[swatch.code][1] - lo) / span * steps)
        ladder[min(slot, steps - 1)].append(swatch.code)
    return [sorted(slot) for slot in ladder]
'''

SORT_PY = '''"""Orderings and comparisons over a run of swatches."""

from .match import render_batch


def by_value(swatches, illuminant):
    """Swatches ordered light to dark, ties broken by bench code."""
    rendered = render_batch(swatches, illuminant)
    return sorted(swatches, key=lambda s: (rendered[s.code][1], s.code))


def drift(swatches, from_illuminant, to_illuminant):
    """How far each swatch shifts in value between two illuminants."""
    before = render_batch(swatches, from_illuminant)
    after = render_batch(swatches, to_illuminant)
    return {
        swatch.code: round(after[swatch.code][1] - before[swatch.code][1], 6)
        for swatch in swatches
    }
'''

CATALOG_PY = '''"""Deterministic bench runs used by the tests and the demo book."""

from .model import Swatch
from .spectra import PIGMENTS

NAMES = tuple(sorted(PIGMENTS))


def sample_run(count, seed=7):
    """A reproducible run of ``count`` mixed swatches."""
    swatches = []
    state = seed
    for i in range(count):
        state = (state * 1103515245 + 12345) % 2147483648
        first = NAMES[state % len(NAMES)]
        second = NAMES[(state // 17) % len(NAMES)]
        parts_a = 1 + (state // 3) % 9
        parts_b = 1 + (state // 29) % 9
        if first == second:
            pigments = ((first, parts_a),)
        else:
            pigments = ((first, parts_a), (second, parts_b))
        swatches.append(Swatch("S%04d" % i, pigments))
    return swatches
'''

INIT_PY = '''"""palette -- bench tooling for a pigment matching lab."""

from .model import Swatch, parse_swatch

__all__ = ["Swatch", "parse_swatch"]
'''

TESTS_PY = '''import unittest

from palette import parse_swatch
from palette.catalog import sample_run
from palette.families import family_label, family_of, shade_key
from palette.match import render_batch, render_one
from palette.report import sample_book, value_ladder
from palette.sort import by_value, drift
from palette.spectra import BANDS, compile_lightbank


class SpectraTests(unittest.TestCase):
    def test_bank_is_normalised(self):
        bank = compile_lightbank("north-window")
        self.assertEqual(len(bank), BANDS)
        self.assertAlmostEqual(sum(bank), 1.0, places=9)

    def test_illuminants_differ(self):
        self.assertNotEqual(
            compile_lightbank("north-window"), compile_lightbank("candle")
        )


class MatchTests(unittest.TestCase):
    def test_parse_and_render(self):
        swatch = parse_swatch("A1", "ochre:3 + bone:1")
        self.assertEqual(swatch.total_parts(), 4)
        reading = render_one(swatch, "north-window")
        self.assertEqual(len(reading), 3)

    def test_batch_matches_single(self):
        run = sample_run(12)
        rendered = render_batch(run, "tungsten")
        for swatch in run:
            self.assertEqual(rendered[swatch.code], render_one(swatch, "tungsten"))

    def test_empty_batch(self):
        self.assertEqual(render_batch([], "overcast"), {})


class FamilyTests(unittest.TestCase):
    def test_key_and_label_agree(self):
        run = sample_run(20)
        rendered = render_batch(run, "overcast")
        for swatch in run:
            key = shade_key(rendered[swatch.code])
            self.assertEqual(family_label(key), family_of(swatch, "overcast"))

    def test_label_shape(self):
        self.assertEqual(family_label((2, 5, "neutral")), "V2-B5-neutral")


class ReportTests(unittest.TestCase):
    def test_sample_book_rows(self):
        run = sample_run(9)
        rows = sample_book(run, "north-window")
        self.assertEqual([row[0] for row in rows], [s.code for s in run])

    def test_value_ladder_covers_everything(self):
        run = sample_run(30)
        ladder = value_ladder(run, "candle", steps=4)
        flat = [code for slot in ladder for code in slot]
        self.assertEqual(sorted(flat), sorted(s.code for s in run))

    def test_value_ladder_empty(self):
        self.assertEqual(value_ladder([], "candle", steps=3), [[], [], []])


class SortTests(unittest.TestCase):
    def test_by_value_is_monotonic(self):
        run = sample_run(25)
        ordered = by_value(run, "tungsten")
        rendered = render_batch(run, "tungsten")
        values = [rendered[s.code][1] for s in ordered]
        self.assertEqual(values, sorted(values))

    def test_drift_is_signed(self):
        run = sample_run(15)
        shifts = drift(run, "candle", "north-window")
        self.assertEqual(len(shifts), len(run))
        self.assertTrue(any(abs(v) > 0 for v in shifts.values()))


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES = {
    "palette/__init__.py": INIT_PY,
    "palette/model.py": MODEL_PY,
    "palette/spectra.py": SPECTRA_PY,
    "palette/match.py": MATCH_PY,
    "palette/families.py": FAMILIES_PY,
    "palette/report.py": REPORT_PY,
    "palette/sort.py": SORT_PY,
    "palette/catalog.py": CATALOG_PY,
    "tests/__init__.py": "",
    "tests/test_palette.py": TESTS_PY,
}

# -------------------------------------------------------------------- instruction

INSTRUCTION = """## Group a run of swatches into shade families

The sample book prints one row per swatch, but the bench also wants the run
collapsed into the families it actually contains, so a mixer can see at a glance
which codes are interchangeable under a given light.

Add to `palette/families.py`:

```python
def shade_families(swatches, illuminant):
    ...
```

Behaviour:

- Every swatch belongs to exactly one family, decided by `shade_key` applied to
  that swatch's reading under `illuminant`.
- The return value is a list of `(label, codes)` pairs, where `label` is
  `family_label` of the family's key and `codes` is the list of bench codes in
  that family, sorted ascending.
- The pairs are ordered by `label` ascending.
- An empty run gives an empty list.
- A family label that no swatch falls into does not appear.

For a run of `S0001` and `S0002` that share a key and `S0003` that does not, the
result looks like `[("V1-B4-chromatic", ["S0003"]), ("V2-B6-chromatic",
["S0001", "S0002"])]`.
"""

# ------------------------------------------------------------------- references

CAREFUL = '''"""Apply the careful reference implementation of shade_families."""

import io
import os

PATH = os.path.join("palette", "families.py")

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

source = source.replace(
    "from .match import render_one",
    "from .match import render_batch, render_one",
)

source += \'\'\'

def shade_families(swatches, illuminant):
    """Collapse a run of swatches into the families it contains."""
    readings = render_batch(swatches, illuminant)
    grouped = {}
    for swatch in swatches:
        key = shade_key(readings[swatch.code])
        grouped.setdefault(key, []).append(swatch.code)
    families = []
    for key, codes in grouped.items():
        families.append((family_label(key), sorted(codes)))
    families.sort(key=lambda pair: pair[0])
    return families
\'\'\'

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied careful -> " + PATH)
'''

NAIVE = '''"""Apply the naive reference implementation of shade_families."""

import io
import os

PATH = os.path.join("palette", "families.py")

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

source += \'\'\'

def shade_families(swatches, illuminant):
    """Collapse a run of swatches into the families it contains."""
    grouped = {}
    for swatch in swatches:
        key = shade_key(render_one(swatch, illuminant))
        grouped.setdefault(key, []).append(swatch.code)
    families = [(family_label(key), sorted(codes)) for key, codes in grouped.items()]
    families.sort(key=lambda pair: pair[0])
    return families
\'\'\'

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied naive -> " + PATH)
'''

# ----------------------------------------------------------------------- oracle

ORACLE = '''"""Grade a candidate implementation of palette.families.shade_families."""

import sys

sys.path.insert(0, ".")

WORKLOAD = 320
THRESHOLD = 4


def fail(kind, detail):
    print(detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    from palette import spectra
    from palette.catalog import sample_run
    from palette.families import family_label, shade_key
    from palette.match import render_batch
    import palette.families as families
except Exception as exc:  # pragma: no cover
    fail("correctness", "import error: %r" % (exc,))

shade_families = getattr(families, "shade_families", None)
if not callable(shade_families):
    fail("correctness", "palette.families.shade_families is missing")


def expected(swatches, illuminant):
    readings = render_batch(swatches, illuminant)
    grouped = {}
    for swatch in swatches:
        grouped.setdefault(shade_key(readings[swatch.code]), []).append(swatch.code)
    pairs = [(family_label(key), sorted(codes)) for key, codes in grouped.items()]
    pairs.sort(key=lambda pair: pair[0])
    return pairs


def normalise(value):
    try:
        return [(str(label), list(codes)) for label, codes in value]
    except Exception as exc:
        fail("correctness", "result is not a list of (label, codes) pairs: %r" % (exc,))


# ---- functional gate ------------------------------------------------------
for illuminant in ("north-window", "tungsten", "overcast", "candle"):
    for size in (0, 1, 5, 40, 91):
        run = sample_run(size, seed=size + 3)
        want = expected(run, illuminant)
        try:
            got = normalise(shade_families(run, illuminant))
        except Exception as exc:
            fail("correctness", "raised on %s/%d: %r" % (illuminant, size, exc))
        if got != want:
            fail(
                "correctness",
                "wrong grouping for %s/%d\\n  expected %r\\n  got      %r"
                % (illuminant, size, want[:3], got[:3]),
            )
        codes = sorted(code for _, group in got for code in group)
        if codes != sorted(s.code for s in run):
            fail("correctness", "swatches lost or duplicated on %s/%d" % (illuminant, size))

# ---- measurement ----------------------------------------------------------
calls = {"n": 0}
original = spectra.compile_lightbank


def counted(*args, **kwargs):
    calls["n"] += 1
    return original(*args, **kwargs)


spectra.compile_lightbank = counted

run = sample_run(WORKLOAD, seed=1)
calls["n"] = 0
try:
    result = normalise(shade_families(run, "north-window"))
finally:
    spectra.compile_lightbank = original

observed = calls["n"]

if sorted(code for _, group in result for code in group) != sorted(s.code for s in run):
    fail("correctness", "workload result does not cover the run")

print("workload swatches: %d" % WORKLOAD)
print("compile_lightbank calls: %d (threshold <= %d)" % (observed, THRESHOLD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
    raise SystemExit(0)

print("FAIL(regressed)")
raise SystemExit(1)
'''

SPEC = dict(
    slug="pigment-shade-families",
    language="Python",
    mechanism="batch",
    category="pigment",
    tags=[
        "pigment",
        "colour-matching",
        "grouping",
        "batch-reuse",
        "per-item-setup",
        "quadratic-regression",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
