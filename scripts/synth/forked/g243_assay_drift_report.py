"""Benchmark task: assay-drift-report.

Fork of the "one expensive resource checked out per call instead of once per
workload" regression shape.
"""

# --------------------------------------------------------------------------
# repo files
# --------------------------------------------------------------------------

INIT_PY = '''"""Bench-top absorbance assay toolkit."""

from .specimens import Specimen, Batch
from .bank import InstrumentBank, Channel, DEFAULT_BANK
from .reports import intensity_table, saturation_flags

__all__ = [
    "Specimen",
    "Batch",
    "InstrumentBank",
    "Channel",
    "DEFAULT_BANK",
    "intensity_table",
    "saturation_flags",
]
'''

CALIBRATION_PY = '''"""Optical window definitions and the coefficient table a channel is born with.

The coefficients are derived from the reference standards shipped with the
bench; the derivation is re-run every time a channel is warmed so that a
channel never carries coefficients from an earlier lamp.
"""

WINDOWS = {
    "uv": {"label": "UV 280 nm", "centre": 280.0, "span": 12.0},
    "vis": {"label": "Visible 450 nm", "centre": 450.0, "span": 20.0},
    "nir": {"label": "Near IR 730 nm", "centre": 730.0, "span": 35.0},
    "swir": {"label": "Short-wave IR 1450 nm", "centre": 1450.0, "span": 60.0},
}

REFERENCE_STANDARDS = (
    (0.0, 0.0),
    (0.25, 0.2481),
    (0.50, 0.4972),
    (1.00, 0.9945),
    (1.50, 1.4918),
    (2.00, 1.9891),
)


def _fit(centre, span):
    """Least-squares fit of the reference standards for one window."""
    xs = []
    ys = []
    for step in range(1, 41):
        frac = step / 40.0
        for known, measured in REFERENCE_STANDARDS:
            xs.append(known * (1.0 + frac * span / centre))
            ys.append(measured * (1.0 + frac * span / centre))
    n = float(len(xs))
    sx = sum(xs)
    sy = sum(ys)
    sxx = sum(x * x for x in xs)
    sxy = sum(x * y for x, y in zip(xs, ys))
    denom = n * sxx - sx * sx
    gain = (n * sxy - sx * sy) / denom
    offset = (sy - gain * sx) / n
    return round(gain, 6), round(offset, 6)


def load_table():
    """Build the window -> (gain, offset) table for a freshly warmed channel."""
    table = {}
    for key, window in WINDOWS.items():
        table[key] = _fit(window["centre"], window["span"])
    return table


def window_of(key):
    try:
        return WINDOWS[key]
    except KeyError:
        raise KeyError("unknown optical window: %r" % (key,))
'''

SPECIMENS_PY = '''"""Specimens and the batches they arrive in."""

from dataclasses import dataclass, field
from typing import List

from .calibration import window_of


@dataclass(frozen=True)
class Specimen:
    ident: str
    window: str
    raw_counts: float
    nominal: float

    def __post_init__(self):
        window_of(self.window)


@dataclass
class Batch:
    ident: str
    specimens: List[Specimen] = field(default_factory=list)

    def add(self, specimen):
        self.specimens.append(specimen)
        return specimen

    def __len__(self):
        return len(self.specimens)

    def __iter__(self):
        return iter(self.specimens)


def batch_from_rows(ident, rows):
    """Build a batch from (ident, window, raw_counts, nominal) tuples."""
    batch = Batch(ident)
    for row in rows:
        batch.add(Specimen(*row))
    return batch
'''

BANK_PY = '''"""The instrument bank: lamps, warmed channels, and the sessions using them."""

from contextlib import contextmanager
from itertools import count

from .calibration import load_table


class Channel:
    """A warmed optical channel bound to one lamp of the bank."""

    def __init__(self, serial, table):
        self.serial = serial
        self.table = table
        self.closed = False
        self.reads = 0

    def absorbance(self, specimen):
        if self.closed:
            raise RuntimeError("channel %d is closed" % self.serial)
        gain, offset = self.table[specimen.window]
        self.reads += 1
        return round(specimen.raw_counts * gain + offset, 4)

    def close(self):
        self.closed = True


class InstrumentBank:
    def __init__(self, lamps=4):
        self.lamps = lamps
        self.opened = 0
        self._serials = count(1)

    def open_channel(self):
        """Warm a lamp and hand back a channel carrying its coefficients."""
        serial = next(self._serials)
        channel = Channel(serial, load_table())
        self.opened += 1
        return channel

    @contextmanager
    def channel(self):
        handle = self.open_channel()
        try:
            yield handle
        finally:
            handle.close()


DEFAULT_BANK = InstrumentBank()
'''

PROBE_PY = '''"""Readings for a specimen held on its own."""

from .bank import DEFAULT_BANK
from .calibration import window_of


def window_label(specimen):
    return window_of(specimen.window)["label"]


def window_centre(specimen):
    return window_of(specimen.window)["centre"]


def read_absorbance(specimen, bank=None):
    bank = bank or DEFAULT_BANK
    with bank.channel() as handle:
        return handle.absorbance(specimen)


def describe(specimen, bank=None):
    return "%s  %s  A=%.4f" % (
        specimen.ident,
        window_label(specimen),
        read_absorbance(specimen, bank),
    )
'''

REPORTS_PY = '''"""Per-batch tables produced on the bench."""

from .bank import DEFAULT_BANK
from .probe import window_label


def intensity_table(batch, bank=None):
    """One row per specimen: identifier, window label, absorbance."""
    bank = bank or DEFAULT_BANK
    rows = []
    with bank.channel() as handle:
        for specimen in batch.specimens:
            rows.append(
                {
                    "ident": specimen.ident,
                    "window": window_label(specimen),
                    "absorbance": handle.absorbance(specimen),
                }
            )
    return rows


def saturation_flags(batch, ceiling=1.8, bank=None):
    """One row per specimen, flagged when the reading sits above the ceiling."""
    bank = bank or DEFAULT_BANK
    rows = []
    with bank.channel() as handle:
        for specimen in batch.specimens:
            observed = handle.absorbance(specimen)
            rows.append(
                {
                    "ident": specimen.ident,
                    "window": window_label(specimen),
                    "observed": observed,
                    "saturated": observed > ceiling,
                }
            )
    return rows


def window_totals(batch, bank=None):
    """Absorbance summed per optical window."""
    bank = bank or DEFAULT_BANK
    totals = {}
    with bank.channel() as handle:
        for specimen in batch.specimens:
            key = window_label(specimen)
            totals[key] = round(totals.get(key, 0.0) + handle.absorbance(specimen), 4)
    return totals
'''

BENCH_PY = '''"""Operator-facing helpers for the single specimen on the bench right now."""

import argparse

from .probe import describe, read_absorbance
from .specimens import Specimen


def inspect(ident, window, raw_counts, nominal=0.0):
    specimen = Specimen(ident, window, raw_counts, nominal)
    return describe(specimen)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="assay-bench")
    parser.add_argument("ident")
    parser.add_argument("window")
    parser.add_argument("raw_counts", type=float)
    args = parser.parse_args(argv)
    specimen = Specimen(args.ident, args.window, args.raw_counts, 0.0)
    print("%s -> %.4f" % (specimen.ident, read_absorbance(specimen)))
    return 0
'''

TEST_CALIBRATION_PY = '''import unittest

from assay.calibration import WINDOWS, load_table, window_of


class TableTest(unittest.TestCase):
    def test_every_window_has_coefficients(self):
        table = load_table()
        self.assertEqual(set(table), set(WINDOWS))
        for gain, offset in table.values():
            self.assertGreater(gain, 0.9)
            self.assertLess(abs(offset), 0.01)

    def test_table_is_stable(self):
        self.assertEqual(load_table(), load_table())

    def test_unknown_window(self):
        with self.assertRaises(KeyError):
            window_of("xray")


if __name__ == "__main__":
    unittest.main()
'''

TEST_BANK_PY = '''import unittest

from assay.bank import InstrumentBank
from assay.specimens import Specimen


class BankTest(unittest.TestCase):
    def test_channel_serials_increase(self):
        bank = InstrumentBank()
        first = bank.open_channel()
        second = bank.open_channel()
        self.assertEqual(second.serial, first.serial + 1)
        self.assertEqual(bank.opened, 2)

    def test_channel_closes_after_context(self):
        bank = InstrumentBank()
        with bank.channel() as handle:
            self.assertFalse(handle.closed)
        self.assertTrue(handle.closed)
        with self.assertRaises(RuntimeError):
            handle.absorbance(Specimen("s1", "uv", 1.0, 1.0))

    def test_reads_are_counted(self):
        bank = InstrumentBank()
        specimen = Specimen("s1", "vis", 1.0, 1.0)
        with bank.channel() as handle:
            handle.absorbance(specimen)
            handle.absorbance(specimen)
            self.assertEqual(handle.reads, 2)


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORTS_PY = '''import unittest

from assay.bank import InstrumentBank
from assay.reports import intensity_table, saturation_flags, window_totals
from assay.specimens import batch_from_rows

ROWS = [
    ("sp-1", "uv", 0.42, 0.40),
    ("sp-2", "vis", 1.90, 1.90),
    ("sp-3", "nir", 0.05, 0.05),
    ("sp-4", "swir", 1.20, 1.25),
]


def sample_batch():
    return batch_from_rows("b-1", ROWS)


class ReportTest(unittest.TestCase):
    def test_intensity_table_shape(self):
        rows = intensity_table(sample_batch(), bank=InstrumentBank())
        self.assertEqual([r["ident"] for r in rows], ["sp-1", "sp-2", "sp-3", "sp-4"])
        self.assertEqual(rows[0]["window"], "UV 280 nm")
        self.assertAlmostEqual(rows[0]["absorbance"], 0.42, places=2)

    def test_saturation_flags(self):
        rows = saturation_flags(sample_batch(), ceiling=1.5, bank=InstrumentBank())
        self.assertEqual([r["saturated"] for r in rows], [False, True, False, False])

    def test_window_totals(self):
        totals = window_totals(sample_batch(), bank=InstrumentBank())
        self.assertEqual(set(totals), {"UV 280 nm", "Visible 450 nm", "Near IR 730 nm", "Short-wave IR 1450 nm"})

    def test_reports_share_one_channel(self):
        bank = InstrumentBank()
        intensity_table(sample_batch(), bank=bank)
        self.assertEqual(bank.opened, 1)


if __name__ == "__main__":
    unittest.main()
'''

TEST_PROBE_PY = '''import unittest

from assay.bank import InstrumentBank
from assay.bench import inspect
from assay.probe import describe, read_absorbance, window_centre, window_label
from assay.specimens import Specimen


class ProbeTest(unittest.TestCase):
    def test_labels(self):
        specimen = Specimen("sp-9", "nir", 0.8, 0.8)
        self.assertEqual(window_label(specimen), "Near IR 730 nm")
        self.assertEqual(window_centre(specimen), 730.0)

    def test_read_absorbance(self):
        specimen = Specimen("sp-9", "nir", 0.8, 0.8)
        self.assertAlmostEqual(read_absorbance(specimen, InstrumentBank()), 0.8, places=2)

    def test_describe(self):
        specimen = Specimen("sp-9", "uv", 0.5, 0.5)
        self.assertTrue(describe(specimen, InstrumentBank()).startswith("sp-9  UV 280 nm  A="))

    def test_inspect(self):
        self.assertIn("Visible 450 nm", inspect("sp-2", "vis", 1.0))


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# assay

Bench-top absorbance assay toolkit.

- `assay/calibration.py` - optical windows and the coefficient table
- `assay/bank.py` - lamps, warmed channels, sessions
- `assay/probe.py` - readings for a specimen held on its own
- `assay/reports.py` - per-batch tables
- `assay/bench.py` - operator helpers for the specimen on the bench

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''

REPO_FILES = {
    "README.md": README_MD,
    "assay/__init__.py": INIT_PY,
    "assay/calibration.py": CALIBRATION_PY,
    "assay/specimens.py": SPECIMENS_PY,
    "assay/bank.py": BANK_PY,
    "assay/probe.py": PROBE_PY,
    "assay/reports.py": REPORTS_PY,
    "assay/bench.py": BENCH_PY,
    "tests/__init__.py": "",
    "tests/test_calibration.py": TEST_CALIBRATION_PY,
    "tests/test_bank.py": TEST_BANK_PY,
    "tests/test_reports.py": TEST_REPORTS_PY,
    "tests/test_probe.py": TEST_PROBE_PY,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Drift report for a batch

`assay/reports.py` already produces per-batch tables (`intensity_table`,
`saturation_flags`, `window_totals`). The bench operators want one more: a table
that puts each specimen's reading next to the nominal value written on its
sample sheet, so a batch that has wandered away from the standards is visible at
a glance.

Add to `assay/reports.py`:

```python
def drift_report(batch, tolerance=0.05, bank=None):
    ...
```

It returns a list with one dict per specimen in `batch.specimens`, in the same
order, with these keys:

- `ident` - the specimen's identifier
- `window` - the window label, spelled the way `intensity_table` spells it
- `observed` - the specimen's absorbance
- `nominal` - the specimen's `nominal` field
- `drift` - `observed - nominal`, rounded to 4 decimal places
- `flagged` - `True` when `abs(drift)` is strictly greater than `tolerance`

`bank` defaults to the module-level default bank, exactly as the other report
functions treat it.
'''

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = r'''import io, re

PATH = "assay/reports.py"
src = io.open(PATH, encoding="utf-8").read()

addition = """

def drift_report(batch, tolerance=0.05, bank=None):
    \"\"\"One row per specimen: reading, nominal value, and the gap between them.\"\"\"
    bank = bank or DEFAULT_BANK
    rows = []
    with bank.channel() as handle:
        for specimen in batch.specimens:
            observed = handle.absorbance(specimen)
            drift = round(observed - specimen.nominal, 4)
            rows.append(
                {
                    "ident": specimen.ident,
                    "window": window_label(specimen),
                    "observed": observed,
                    "nominal": specimen.nominal,
                    "drift": drift,
                    "flagged": abs(drift) > tolerance,
                }
            )
    return rows
"""

if "def drift_report(" not in src:
    src = src.rstrip("\n") + "\n" + addition
io.open(PATH, "w", encoding="utf-8").write(src)
print("careful reference applied")
'''

NAIVE = r'''import io

PATH = "assay/reports.py"
src = io.open(PATH, encoding="utf-8").read()

src = src.replace(
    "from .probe import window_label",
    "from .probe import read_absorbance, window_label",
)

addition = """

def drift_report(batch, tolerance=0.05, bank=None):
    \"\"\"One row per specimen: reading, nominal value, and the gap between them.\"\"\"
    rows = []
    for specimen in batch.specimens:
        observed = read_absorbance(specimen, bank)
        drift = round(observed - specimen.nominal, 4)
        rows.append(
            {
                "ident": specimen.ident,
                "window": window_label(specimen),
                "observed": observed,
                "nominal": specimen.nominal,
                "drift": drift,
                "flagged": abs(drift) > tolerance,
            }
        )
    return rows
"""

if "def drift_report(" not in src:
    src = src.rstrip("\n") + "\n" + addition
io.open(PATH, "w", encoding="utf-8").write(src)
print("naive reference applied")
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Oracle for assay-drift-report. Run with python3 from the repo root."""

import sys

sys.path.insert(0, ".")

import assay.bank as bank_module
from assay.calibration import load_table, window_of
from assay.reports import drift_report
from assay.specimens import batch_from_rows

WINDOW_KEYS = ["uv", "vis", "nir", "swir"]
THRESHOLD = 3


def build_batch(ident, n):
    rows = []
    for i in range(n):
        window = WINDOW_KEYS[i % len(WINDOW_KEYS)]
        raw = round(0.05 + (i % 37) * 0.05, 4)
        nominal = round(raw - 0.02 * ((i % 5) - 2), 4)
        rows.append(("sp-%03d" % i, window, raw, nominal))
    return batch_from_rows(ident, rows)


def expected_rows(batch, tolerance):
    table = load_table()
    out = []
    for specimen in batch.specimens:
        gain, offset = table[specimen.window]
        observed = round(specimen.raw_counts * gain + offset, 4)
        drift = round(observed - specimen.nominal, 4)
        out.append(
            {
                "ident": specimen.ident,
                "window": window_of(specimen.window)["label"],
                "observed": observed,
                "nominal": specimen.nominal,
                "drift": drift,
                "flagged": abs(drift) > tolerance,
            }
        )
    return out


def fail(reason, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


def check(batch, tolerance):
    want = expected_rows(batch, tolerance)
    if tolerance == 0.05:
        got = drift_report(batch)
    else:
        got = drift_report(batch, tolerance)
    if not isinstance(got, list):
        fail("correctness", "drift_report returned %r, expected a list" % type(got))
    if len(got) != len(want):
        fail("correctness", "returned %d rows, expected %d" % (len(got), len(want)))
    for i, (g, w) in enumerate(zip(got, want)):
        if not isinstance(g, dict):
            fail("correctness", "row %d is %r, expected a dict" % (i, type(g)))
        for key in ("ident", "window", "observed", "nominal", "drift", "flagged"):
            if key not in g:
                fail("correctness", "row %d is missing key %r" % (i, key))
            gv, wv = g[key], w[key]
            if isinstance(wv, bool):
                if bool(gv) is not wv:
                    fail("correctness", "row %d key %r: %r != %r" % (i, key, gv, wv))
            elif isinstance(wv, float):
                if abs(float(gv) - wv) > 1e-6:
                    fail("correctness", "row %d key %r: %r != %r" % (i, key, gv, wv))
            elif gv != wv:
                fail("correctness", "row %d key %r: %r != %r" % (i, key, gv, wv))


# --- functional gate ------------------------------------------------------
gate = build_batch("gate", 9)
check(gate, 0.05)
check(build_batch("gate-tol", 12), 0.5)
if not any(r["flagged"] for r in drift_report(build_batch("gate-flag", 9), 0.01)):
    fail("correctness", "no specimen flagged at tolerance 0.01")

# --- cost measurement -----------------------------------------------------
original = bank_module.InstrumentBank.open_channel
opens = {"n": 0}


def counted_open_channel(self):
    opens["n"] += 1
    return original(self)


bank_module.InstrumentBank.open_channel = counted_open_channel

workload = build_batch("bench-run", 48)
opens["n"] = 0
drift_report(workload)
observed = opens["n"]

bank_module.InstrumentBank.open_channel = original

print("specimens: %d" % len(workload.specimens))
print("channels warmed: %d" % observed)
print("threshold: %d" % THRESHOLD)
if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
'''

SPEC = dict(
    slug="assay-drift-report",
    language="Python",
    mechanism="pool",
    category="assay",
    tags=["absorbance", "instrument-bank", "batch-report", "resource-reuse", "python"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
