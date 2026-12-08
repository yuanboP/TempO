"""Benchmark task: assay-per-interval-certification.

Forked contract (nodejs/node stream buffer reuse):
  a compiled artefact is paid for once and reused through a memo held by a
  long-lived object; a new per-item feature reaches the same artefact through a
  convenience helper that recompiles it every item.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

REPO_FILES = {}

REPO_FILES["assay/__init__.py"] = '''"""Drill-core assay certification."""

from .model import Batch, Deposit, GradeStop, Interval, Verdict
from .lab import Lab
from .certification import Certifier
from .screening import screen_batch
from .reporting import deposit_summary, method_table
from .preview import preview_cutoffs

__all__ = [
    "Batch",
    "Deposit",
    "GradeStop",
    "Interval",
    "Verdict",
    "Lab",
    "Certifier",
    "screen_batch",
    "deposit_summary",
    "method_table",
    "preview_cutoffs",
]
'''

REPO_FILES["assay/errors.py"] = '''"""Exceptions raised by the assay package."""


class AssayError(Exception):
    """Base class for assay errors."""


class UnknownDeposit(AssayError):
    """Raised when a deposit id is not registered with the lab."""

    def __init__(self, deposit_id):
        super().__init__("no deposit registered as %r" % (deposit_id,))
        self.deposit_id = deposit_id


class EmptyBatch(AssayError):
    """Raised when a batch carries no intervals."""
'''

REPO_FILES["assay/model.py"] = '''"""Record types passed around the assay package."""

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class GradeStop:
    """One control point of a deposit grade curve."""

    depth_m: float
    cutoff_ppm: float
    tolerance_ppm: float


@dataclass(frozen=True)
class Deposit:
    """A registered ore body and the assay channels logged against it."""

    deposit_id: str
    name: str
    stops: Tuple[GradeStop, ...]
    channels: Tuple[str, ...]

    def depth_range(self):
        return (self.stops[0].depth_m, self.stops[-1].depth_m)


@dataclass(frozen=True)
class Interval:
    """A single cut of core with a measured grade."""

    interval_id: str
    from_m: float
    to_m: float
    grade_ppm: float
    method: Optional[str] = None

    def midpoint_m(self):
        return (self.from_m + self.to_m) / 2.0


@dataclass(frozen=True)
class Batch:
    """Intervals submitted together against one deposit."""

    batch_id: str
    deposit_id: str
    default_method: str
    intervals: Tuple[Interval, ...]

    def method_for(self, interval):
        return interval.method or self.default_method


@dataclass(frozen=True)
class Verdict:
    """The outcome recorded against a batch or an interval."""

    subject: str
    status: str
    detail: str
'''

REPO_FILES["assay/envelopes.py"] = '''"""Grade envelopes: the depth lattice a measured grade is judged against."""

from .model import Deposit

LATTICE_STEPS = 96
DRIFT_TERMS = 24

METHOD_ALIASES = {
    "fa": "fire_assay",
    "fireassay": "fire_assay",
    "fire": "fire_assay",
    "icp": "icp_oes",
    "icp-oes": "icp_oes",
    "icpoes": "icp_oes",
    "pxrf": "xrf",
    "portable_xrf": "xrf",
}

METHOD_BIAS = {
    "fire_assay": 1.0,
    "icp_oes": 0.94,
    "xrf": 0.82,
}

DEFAULT_BIAS = 0.75


def canonical_method(method):
    """Fold an assay method spelling onto its registered name."""
    name = str(method).strip().lower().replace(" ", "_")
    return METHOD_ALIASES.get(name, name)


def envelope_key(deposit_id, method):
    """Lattice identity for a deposit assayed by a method."""
    return (deposit_id, canonical_method(method))


def _interpolate(stops, depth_m):
    if depth_m <= stops[0].depth_m:
        head = stops[0]
        return head.cutoff_ppm, head.tolerance_ppm
    for lower, upper in zip(stops, stops[1:]):
        if depth_m <= upper.depth_m:
            span = upper.depth_m - lower.depth_m
            ratio = 0.0 if span == 0 else (depth_m - lower.depth_m) / span
            return (
                lower.cutoff_ppm + (upper.cutoff_ppm - lower.cutoff_ppm) * ratio,
                lower.tolerance_ppm
                + (upper.tolerance_ppm - lower.tolerance_ppm) * ratio,
            )
    tail = stops[-1]
    return tail.cutoff_ppm, tail.tolerance_ppm


class Envelope:
    """A compiled depth lattice of cutoffs, tolerances and channel limits."""

    __slots__ = ("deposit_id", "method", "rows", "channels")

    def __init__(self, deposit_id, method, rows, channels):
        self.deposit_id = deposit_id
        self.method = method
        self.rows = rows
        self.channels = channels

    def __repr__(self):
        return "Envelope(%r, %r, rows=%d)" % (
            self.deposit_id,
            self.method,
            len(self.rows),
        )

    def _row(self, depth_m):
        best = self.rows[0]
        best_gap = abs(best[0] - depth_m)
        for row in self.rows:
            gap = abs(row[0] - depth_m)
            if gap < best_gap:
                best = row
                best_gap = gap
        return best

    def band(self, depth_m):
        """(cutoff, tolerance) in ppm at `depth_m`."""
        row = self._row(depth_m)
        return row[1], row[2]

    def accepts(self, depth_m, grade_ppm):
        """True when `grade_ppm` clears the band at `depth_m`."""
        cutoff, tolerance = self.band(depth_m)
        return grade_ppm >= cutoff - tolerance

    def channel_limit(self, depth_m, channel):
        """Per-channel ppm limit at `depth_m`."""
        return self._row(depth_m)[3][channel]

    def depths(self):
        return tuple(row[0] for row in self.rows)


def compile_envelope(deposit, method):
    """Expand a deposit grade curve into a lattice for one assay method."""
    if not isinstance(deposit, Deposit):
        raise TypeError("compile_envelope expects a Deposit")
    name = canonical_method(method)
    bias = METHOD_BIAS.get(name, DEFAULT_BIAS)
    stops = deposit.stops
    top = stops[0].depth_m
    bottom = stops[-1].depth_m
    rows = []
    for step in range(LATTICE_STEPS + 1):
        depth = top + (bottom - top) * step / float(LATTICE_STEPS)
        cutoff, tolerance = _interpolate(stops, depth)
        limits = {}
        for position, channel in enumerate(deposit.channels):
            drift = 0.0
            for term in range(1, DRIFT_TERMS):
                drift += (((position + 1) * term) % 7) / (term * 97.0)
            limits[channel] = round(cutoff * bias * (1.0 + drift / 100.0), 6)
        rows.append(
            (
                round(depth, 4),
                round(cutoff * bias, 6),
                round(tolerance * bias, 6),
                limits,
            )
        )
    return Envelope(deposit.deposit_id, name, tuple(rows), tuple(deposit.channels))


def envelope_of(deposit, method):
    """Grade envelope for `deposit` assayed by `method`."""
    return compile_envelope(deposit, canonical_method(method))
'''

REPO_FILES["assay/lab.py"] = '''"""The lab holds the registered deposits and the lattices built from them."""

from . import envelopes
from .errors import UnknownDeposit


class Lab:
    """Registry of deposits plus the envelopes assembled against them."""

    def __init__(self, deposits=()):
        self._deposits = {}
        self._envelopes = {}
        for deposit in deposits:
            self.register(deposit)

    def register(self, deposit):
        self._deposits[deposit.deposit_id] = deposit
        stale = [key for key in self._envelopes if key[0] == deposit.deposit_id]
        for key in stale:
            del self._envelopes[key]
        return deposit

    def deposit(self, deposit_id):
        try:
            return self._deposits[deposit_id]
        except KeyError:
            raise UnknownDeposit(deposit_id)

    def deposit_ids(self):
        return tuple(sorted(self._deposits))

    def envelope(self, key):
        """Envelope for an `envelope_key(deposit_id, method)` pair."""
        found = self._envelopes.get(key)
        if found is None:
            deposit_id, method = key
            found = envelopes.compile_envelope(self.deposit(deposit_id), method)
            self._envelopes[key] = found
        return found
'''

REPO_FILES["assay/certification.py"] = '''"""Certification of submitted batches."""

from .envelopes import envelope_key, envelope_of
from .errors import EmptyBatch
from .model import Verdict


class Certifier:
    """Signs off batches against the lab lattices."""

    def __init__(self, lab):
        self._lab = lab

    def certify(self, batch):
        """Batch level verdict using the batch default method."""
        if not batch.intervals:
            raise EmptyBatch(batch.batch_id)
        key = envelope_key(batch.deposit_id, batch.default_method)
        envelope = self._lab.envelope(key)
        failures = [
            interval.interval_id
            for interval in batch.intervals
            if not envelope.accepts(interval.midpoint_m(), interval.grade_ppm)
        ]
        if failures:
            return Verdict(
                batch.batch_id,
                "rejected",
                "%d of %d below band" % (len(failures), len(batch.intervals)),
            )
        return Verdict(
            batch.batch_id,
            "certified",
            "%d intervals cleared" % (len(batch.intervals),),
        )

    def channel_ceilings(self, batch, channel):
        """Ceiling for `channel` at each interval midpoint, batch method."""
        key = envelope_key(batch.deposit_id, batch.default_method)
        envelope = self._lab.envelope(key)
        return [
            (interval.interval_id, envelope.channel_limit(interval.midpoint_m(), channel))
            for interval in batch.intervals
        ]

    def certify_loose(self, deposit, batch):
        """Verdict for a batch against a deposit the lab has not registered."""
        if not batch.intervals:
            raise EmptyBatch(batch.batch_id)
        envelope = envelope_of(deposit, batch.default_method)
        failures = [
            interval.interval_id
            for interval in batch.intervals
            if not envelope.accepts(interval.midpoint_m(), interval.grade_ppm)
        ]
        status = "rejected" if failures else "certified"
        return Verdict(batch.batch_id, status, "loose %s" % (envelope.method,))
'''

REPO_FILES["assay/screening.py"] = '''"""Pre-certification screening of incoming batches."""

from .envelopes import envelope_key
from .model import Verdict


def screen_batch(lab, batch):
    """Flag intervals that sit under the band for the batch default method."""
    key = envelope_key(batch.deposit_id, batch.default_method)
    envelope = lab.envelope(key)
    flagged = []
    for interval in batch.intervals:
        if not envelope.accepts(interval.midpoint_m(), interval.grade_ppm):
            flagged.append(interval.interval_id)
    return tuple(flagged)


def screen_depth(lab, deposit_id, method, depth_m):
    """Band at one depth, used by the sampling desk."""
    key = envelope_key(deposit_id, method)
    envelope = lab.envelope(key)
    return envelope.band(depth_m)


def rescreen(lab, batch, method):
    """Screen a batch as if every interval had been assayed by `method`."""
    key = envelope_key(batch.deposit_id, method)
    envelope = lab.envelope(key)
    rejected = [
        interval.interval_id
        for interval in batch.intervals
        if not envelope.accepts(interval.midpoint_m(), interval.grade_ppm)
    ]
    status = "rejected" if rejected else "certified"
    return Verdict(batch.batch_id, status, "rescreen %s" % (envelope.method,))
'''

REPO_FILES["assay/reporting.py"] = '''"""Reports assembled for the review desk."""

from .envelopes import canonical_method, envelope_key


def deposit_summary(lab, deposit_id, methods):
    """One line per method describing the band at the top of the deposit."""
    deposit = lab.deposit(deposit_id)
    top = deposit.depth_range()[0]
    lines = []
    for method in methods:
        key = envelope_key(deposit_id, method)
        envelope = lab.envelope(key)
        cutoff, tolerance = envelope.band(top)
        lines.append("%s %s %.3f +/- %.3f" % (deposit.name, envelope.method, cutoff, tolerance))
    return tuple(lines)


def method_table(lab, deposit_id, methods, depths):
    """Cutoff at each depth for each method."""
    table = {}
    for method in methods:
        key = envelope_key(deposit_id, method)
        envelope = lab.envelope(key)
        table[canonical_method(method)] = tuple(
            envelope.band(depth)[0] for depth in depths
        )
    return table
'''

REPO_FILES["assay/preview.py"] = '''"""Ad hoc previews for deposits that are not registered with a lab yet."""

from .envelopes import envelope_of


def preview_cutoffs(deposit, method, depths):
    """Cutoff at each depth for a loose deposit record."""
    envelope = envelope_of(deposit, method)
    return tuple((depth, envelope.band(depth)[0]) for depth in depths)


def preview_channels(deposit, method, depth_m):
    """Channel ceilings at one depth for a loose deposit record."""
    envelope = envelope_of(deposit, method)
    return {
        channel: envelope.channel_limit(depth_m, channel)
        for channel in envelope.channels
    }
'''

REPO_FILES["assay/fixtures.py"] = '''"""Sample deposits and batches used by the desk and by the tests."""

from .model import Batch, Deposit, GradeStop, Interval

CHANNELS = ("au", "ag", "cu", "pb", "zn", "as", "sb", "fe")

MARROWBANK = Deposit(
    deposit_id="MRB",
    name="Marrowbank",
    stops=(
        GradeStop(0.0, 0.90, 0.12),
        GradeStop(40.0, 1.35, 0.15),
        GradeStop(90.0, 2.10, 0.22),
        GradeStop(150.0, 1.60, 0.18),
    ),
    channels=CHANNELS,
)

COLDHARBOUR = Deposit(
    deposit_id="CHB",
    name="Coldharbour",
    stops=(
        GradeStop(5.0, 1.10, 0.10),
        GradeStop(55.0, 1.90, 0.19),
        GradeStop(120.0, 1.05, 0.11),
    ),
    channels=CHANNELS[:6],
)

TERNMOOR = Deposit(
    deposit_id="TRN",
    name="Ternmoor",
    stops=(
        GradeStop(0.0, 0.70, 0.09),
        GradeStop(30.0, 1.05, 0.13),
        GradeStop(85.0, 1.55, 0.16),
    ),
    channels=CHANNELS[:7],
)

DEPOSITS = (MARROWBANK, COLDHARBOUR, TERNMOOR)

METHOD_ROTATION = ("fire_assay", "fa", "icp", "icp-oes", "xrf", "pxrf")


def rotating_batch(batch_id="B-1", deposit_id="MRB", count=60, top=0.0, step=2.5):
    """A batch whose intervals rotate through the logged method spellings."""
    intervals = []
    for index in range(count):
        start = top + index * step
        intervals.append(
            Interval(
                interval_id="%s-%03d" % (batch_id, index),
                from_m=start,
                to_m=start + step,
                grade_ppm=0.55 + (index % 11) * 0.19,
                method=METHOD_ROTATION[index % len(METHOD_ROTATION)],
            )
        )
    return Batch(
        batch_id=batch_id,
        deposit_id=deposit_id,
        default_method="fire_assay",
        intervals=tuple(intervals),
    )


def plain_batch(batch_id="B-0", deposit_id="CHB", count=8):
    intervals = tuple(
        Interval(
            interval_id="%s-%02d" % (batch_id, index),
            from_m=10.0 + index * 6.0,
            to_m=16.0 + index * 6.0,
            grade_ppm=1.40 + (index % 5) * 0.21,
        )
        for index in range(count)
    )
    return Batch(
        batch_id=batch_id,
        deposit_id=deposit_id,
        default_method="icp",
        intervals=intervals,
    )
'''

REPO_FILES["tests/__init__.py"] = ""

REPO_FILES["tests/test_envelopes.py"] = '''import unittest

from assay import fixtures
from assay.envelopes import (
    canonical_method,
    compile_envelope,
    envelope_key,
    envelope_of,
)


class CanonicalMethodTest(unittest.TestCase):
    def test_aliases_fold(self):
        self.assertEqual(canonical_method("FA"), "fire_assay")
        self.assertEqual(canonical_method(" icp-oes "), "icp_oes")
        self.assertEqual(canonical_method("pXRF"), "xrf")

    def test_unknown_method_kept(self):
        self.assertEqual(canonical_method("neutron"), "neutron")

    def test_key_is_canonical(self):
        self.assertEqual(envelope_key("MRB", "FA"), ("MRB", "fire_assay"))


class CompileEnvelopeTest(unittest.TestCase):
    def test_lattice_shape(self):
        envelope = compile_envelope(fixtures.MARROWBANK, "fire_assay")
        self.assertEqual(len(envelope.rows), 97)
        self.assertEqual(envelope.method, "fire_assay")
        self.assertEqual(envelope.channels, fixtures.CHANNELS)

    def test_bias_lowers_band(self):
        strong = compile_envelope(fixtures.MARROWBANK, "fire_assay")
        weak = compile_envelope(fixtures.MARROWBANK, "xrf")
        self.assertLess(weak.band(40.0)[0], strong.band(40.0)[0])

    def test_envelope_of_matches_compile(self):
        a = envelope_of(fixtures.TERNMOOR, "ICP")
        b = compile_envelope(fixtures.TERNMOOR, "icp_oes")
        self.assertEqual(a.rows, b.rows)

    def test_accepts(self):
        envelope = compile_envelope(fixtures.COLDHARBOUR, "icp")
        cutoff, tolerance = envelope.band(55.0)
        self.assertTrue(envelope.accepts(55.0, cutoff))
        self.assertFalse(envelope.accepts(55.0, cutoff - tolerance - 0.5))

    def test_rejects_non_deposit(self):
        with self.assertRaises(TypeError):
            compile_envelope("MRB", "fire_assay")


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_lab.py"] = '''import unittest

from assay import fixtures
from assay.envelopes import envelope_key
from assay.errors import UnknownDeposit
from assay.lab import Lab


class LabTest(unittest.TestCase):
    def setUp(self):
        self.lab = Lab(fixtures.DEPOSITS)

    def test_deposit_ids(self):
        self.assertEqual(self.lab.deposit_ids(), ("CHB", "MRB", "TRN"))

    def test_unknown_deposit(self):
        with self.assertRaises(UnknownDeposit):
            self.lab.deposit("ZZZ")

    def test_envelope_identity(self):
        first = self.lab.envelope(envelope_key("MRB", "FA"))
        second = self.lab.envelope(envelope_key("MRB", "fire_assay"))
        self.assertIs(first, second)

    def test_register_replaces(self):
        self.lab.envelope(envelope_key("TRN", "xrf"))
        self.lab.register(fixtures.TERNMOOR)
        self.assertEqual(self.lab.deposit("TRN").name, "Ternmoor")


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_certification.py"] = '''import unittest

from assay import fixtures
from assay.certification import Certifier
from assay.errors import EmptyBatch
from assay.lab import Lab
from assay.model import Batch


class CertifyTest(unittest.TestCase):
    def setUp(self):
        self.lab = Lab(fixtures.DEPOSITS)
        self.certifier = Certifier(self.lab)

    def test_certified_batch(self):
        batch = fixtures.plain_batch()
        verdict = self.certifier.certify(batch)
        self.assertEqual(verdict.subject, "B-0")
        self.assertIn(verdict.status, ("certified", "rejected"))

    def test_rejected_batch(self):
        batch = fixtures.rotating_batch()
        verdict = self.certifier.certify(batch)
        self.assertEqual(verdict.status, "rejected")
        self.assertIn("below band", verdict.detail)

    def test_empty_batch(self):
        batch = Batch("B-x", "MRB", "fire_assay", ())
        with self.assertRaises(EmptyBatch):
            self.certifier.certify(batch)

    def test_certify_loose(self):
        batch = fixtures.plain_batch(deposit_id="ZZZ")
        verdict = self.certifier.certify_loose(fixtures.COLDHARBOUR, batch)
        self.assertIn("loose icp_oes", verdict.detail)

    def test_channel_ceilings(self):
        batch = fixtures.plain_batch()
        ceilings = self.certifier.channel_ceilings(batch, "cu")
        self.assertEqual(len(ceilings), len(batch.intervals))
        self.assertTrue(all(value > 0 for _, value in ceilings))


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_screening.py"] = '''import unittest

from assay import fixtures
from assay.lab import Lab
from assay.reporting import deposit_summary, method_table
from assay.preview import preview_channels, preview_cutoffs
from assay.screening import rescreen, screen_batch, screen_depth


class ScreeningTest(unittest.TestCase):
    def setUp(self):
        self.lab = Lab(fixtures.DEPOSITS)

    def test_screen_batch_flags(self):
        flagged = screen_batch(self.lab, fixtures.rotating_batch())
        self.assertTrue(flagged)
        self.assertTrue(all(item.startswith("B-1-") for item in flagged))

    def test_screen_depth(self):
        cutoff, tolerance = screen_depth(self.lab, "MRB", "FA", 90.0)
        self.assertGreater(cutoff, 0)
        self.assertGreater(tolerance, 0)

    def test_rescreen_uses_named_method(self):
        verdict = rescreen(self.lab, fixtures.plain_batch(), "pxrf")
        self.assertIn("xrf", verdict.detail)


class ReportingTest(unittest.TestCase):
    def setUp(self):
        self.lab = Lab(fixtures.DEPOSITS)

    def test_deposit_summary(self):
        lines = deposit_summary(self.lab, "CHB", ("fa", "icp"))
        self.assertEqual(len(lines), 2)
        self.assertIn("Coldharbour", lines[0])

    def test_method_table(self):
        table = method_table(self.lab, "TRN", ("FA", "pxrf"), (0.0, 30.0))
        self.assertEqual(sorted(table), ["fire_assay", "xrf"])
        self.assertEqual(len(table["xrf"]), 2)


class PreviewTest(unittest.TestCase):
    def test_preview_cutoffs(self):
        rows = preview_cutoffs(fixtures.MARROWBANK, "icp", (0.0, 90.0))
        self.assertEqual(len(rows), 2)

    def test_preview_channels(self):
        limits = preview_channels(fixtures.COLDHARBOUR, "fa", 55.0)
        self.assertEqual(sorted(limits), sorted(fixtures.COLDHARBOUR.channels))


if __name__ == "__main__":
    unittest.main()
'''


# --------------------------------------------------------------------------
# the feature request
# --------------------------------------------------------------------------

INSTRUCTION = """\
## Per-interval certification

`Certifier.certify(batch)` returns one verdict for the whole batch. The review desk
now wants to see *where* a batch went wrong, interval by interval.

Add a method `certify_intervals(batch)` to `Certifier` in `assay/certification.py`.

It returns a `list` of `Verdict` objects, one per entry of `batch.intervals`, in the
order the intervals appear.

Intervals in a batch are not all assayed the same way. The method for an interval is
`interval.method` when it is set, otherwise `batch.default_method`. Each interval's
verdict must be decided against the grade envelope for *that* method, so two
intervals of the same batch logged under different methods are judged against
different envelopes. Method spellings are folded the same way the rest of the package
folds them (`"FA"` and `"fire_assay"` name the same envelope).

For every interval, the returned `Verdict` carries:

* `subject` -- the interval id
* `status` -- `"certified"` when the envelope accepts the interval's grade at the
  interval midpoint depth, otherwise `"rejected"`
* `detail` -- the canonical method name, then `" @ "`, then the midpoint depth
  formatted to two decimal places, e.g. `"icp_oes @ 41.25"`

An empty batch raises `EmptyBatch`, as `certify` does. The behaviour of `certify` and
of every other module is unchanged.
"""


# --------------------------------------------------------------------------
# reference implementations (self-applying)
# --------------------------------------------------------------------------

_CERTIFICATION_HEAD = '''"""Certification of submitted batches."""

from .envelopes import envelope_key, envelope_of
from .errors import EmptyBatch
from .model import Verdict


class Certifier:
    """Signs off batches against the lab lattices."""

    def __init__(self, lab):
        self._lab = lab

    def certify(self, batch):
        """Batch level verdict using the batch default method."""
        if not batch.intervals:
            raise EmptyBatch(batch.batch_id)
        key = envelope_key(batch.deposit_id, batch.default_method)
        envelope = self._lab.envelope(key)
        failures = [
            interval.interval_id
            for interval in batch.intervals
            if not envelope.accepts(interval.midpoint_m(), interval.grade_ppm)
        ]
        if failures:
            return Verdict(
                batch.batch_id,
                "rejected",
                "%d of %d below band" % (len(failures), len(batch.intervals)),
            )
        return Verdict(
            batch.batch_id,
            "certified",
            "%d intervals cleared" % (len(batch.intervals),),
        )

    def channel_ceilings(self, batch, channel):
        """Ceiling for `channel` at each interval midpoint, batch method."""
        key = envelope_key(batch.deposit_id, batch.default_method)
        envelope = self._lab.envelope(key)
        return [
            (interval.interval_id, envelope.channel_limit(interval.midpoint_m(), channel))
            for interval in batch.intervals
        ]

    def certify_loose(self, deposit, batch):
        """Verdict for a batch against a deposit the lab has not registered."""
        if not batch.intervals:
            raise EmptyBatch(batch.batch_id)
        envelope = envelope_of(deposit, batch.default_method)
        failures = [
            interval.interval_id
            for interval in batch.intervals
            if not envelope.accepts(interval.midpoint_m(), interval.grade_ppm)
        ]
        status = "rejected" if failures else "certified"
        return Verdict(batch.batch_id, status, "loose %s" % (envelope.method,))
'''

_CAREFUL_METHOD = '''
    def certify_intervals(self, batch):
        """Verdict per interval, each against its own method envelope."""
        if not batch.intervals:
            raise EmptyBatch(batch.batch_id)
        verdicts = []
        for interval in batch.intervals:
            method = batch.method_for(interval)
            key = envelope_key(batch.deposit_id, method)
            envelope = self._lab.envelope(key)
            depth = interval.midpoint_m()
            status = (
                "certified"
                if envelope.accepts(depth, interval.grade_ppm)
                else "rejected"
            )
            verdicts.append(
                Verdict(
                    interval.interval_id,
                    status,
                    "%s @ %.2f" % (envelope.method, depth),
                )
            )
        return verdicts
'''

_NAIVE_METHOD = '''
    def certify_intervals(self, batch):
        """Verdict per interval, each against its own method envelope."""
        if not batch.intervals:
            raise EmptyBatch(batch.batch_id)
        deposit = self._lab.deposit(batch.deposit_id)
        verdicts = []
        for interval in batch.intervals:
            method = batch.method_for(interval)
            envelope = envelope_of(deposit, method)
            depth = interval.midpoint_m()
            status = (
                "certified"
                if envelope.accepts(depth, interval.grade_ppm)
                else "rejected"
            )
            verdicts.append(
                Verdict(
                    interval.interval_id,
                    status,
                    "%s @ %.2f" % (envelope.method, depth),
                )
            )
        return verdicts
'''

_APPLIER = '''import io, os, sys

TARGET = os.path.join("assay", "certification.py")

HEAD = %(head)r
BODY = %(body)r

if not os.path.isdir("assay"):
    sys.exit("run me from the repository root")

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(HEAD + BODY)

print("patched " + TARGET)
'''

CAREFUL = _APPLIER % {"head": _CERTIFICATION_HEAD, "body": _CAREFUL_METHOD}
NAIVE = _APPLIER % {"head": _CERTIFICATION_HEAD, "body": _NAIVE_METHOD}


# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Oracle for assay-per-interval-certification.

Run with `python3 oracle.py` from the repository root.
"""

import os
import subprocess
import sys
import unittest

THRESHOLD = 6

sys.path.insert(0, os.getcwd())


def bail(token, why):
    print(why)
    print(token)
    raise SystemExit(0 if token.startswith("PASS") else 1)


# ---------------------------------------------------------------- functional
def functional_gate():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=os.getcwd(),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        bail("FAIL(correctness)", "existing test suite failed:\n" + proc.stdout + proc.stderr)

    from assay import fixtures
    from assay.certification import Certifier
    from assay.envelopes import canonical_method, compile_envelope
    from assay.errors import EmptyBatch
    from assay.lab import Lab
    from assay.model import Batch, Verdict

    lab = Lab(fixtures.DEPOSITS)
    certifier = Certifier(lab)

    if not hasattr(certifier, "certify_intervals"):
        bail("FAIL(correctness)", "Certifier.certify_intervals is missing")

    for batch in (fixtures.rotating_batch(), fixtures.plain_batch(),
                  fixtures.rotating_batch("B-2", "TRN", 17, 3.0, 4.0)):
        got = certifier.certify_intervals(batch)
        try:
            got = list(got)
        except TypeError:
            bail("FAIL(correctness)", "certify_intervals did not return a sequence")
        if len(got) != len(batch.intervals):
            bail("FAIL(correctness)",
                 "expected %d verdicts, got %d" % (len(batch.intervals), len(got)))
        deposit = lab.deposit(batch.deposit_id)
        for verdict, interval in zip(got, batch.intervals):
            if not isinstance(verdict, Verdict):
                bail("FAIL(correctness)", "entries must be Verdict instances")
            method = canonical_method(interval.method or batch.default_method)
            reference = compile_envelope(deposit, method)
            depth = (interval.from_m + interval.to_m) / 2.0
            want_status = ("certified"
                           if reference.accepts(depth, interval.grade_ppm)
                           else "rejected")
            want_detail = "%s @ %.2f" % (method, depth)
            if verdict.subject != interval.interval_id:
                bail("FAIL(correctness)",
                     "subject %r != %r" % (verdict.subject, interval.interval_id))
            if verdict.status != want_status:
                bail("FAIL(correctness)",
                     "%s: status %r != %r" % (interval.interval_id, verdict.status, want_status))
            if verdict.detail != want_detail:
                bail("FAIL(correctness)",
                     "%s: detail %r != %r" % (interval.interval_id, verdict.detail, want_detail))

    empty = Batch("B-empty", "MRB", "fire_assay", ())
    try:
        certifier.certify_intervals(empty)
    except EmptyBatch:
        pass
    except Exception as exc:  # noqa: BLE001
        bail("FAIL(correctness)", "empty batch raised %r, expected EmptyBatch" % (exc,))
    else:
        bail("FAIL(correctness)", "empty batch did not raise EmptyBatch")


# ------------------------------------------------------------------- counting
def measure():
    from assay import envelopes as envelopes_module
    from assay import fixtures
    from assay.certification import Certifier
    from assay.lab import Lab

    counter = {"n": 0}

    original_compile = envelopes_module.compile_envelope
    original_init = envelopes_module.Envelope.__init__

    def counting_compile(*args, **kwargs):
        counter["n"] += 1
        return original_compile(*args, **kwargs)

    seen = []

    def counting_init(self, *args, **kwargs):
        seen.append(1)
        return original_init(self, *args, **kwargs)

    envelopes_module.compile_envelope = counting_compile
    envelopes_module.Envelope.__init__ = counting_init
    try:
        lab = Lab(fixtures.DEPOSITS)
        certifier = Certifier(lab)
        batch = fixtures.rotating_batch("W-1", "MRB", 60, 0.0, 2.5)
        certifier.certify_intervals(batch)
    finally:
        envelopes_module.compile_envelope = original_compile
        envelopes_module.Envelope.__init__ = original_init

    return max(counter["n"], len(seen))


def main():
    functional_gate()
    count = measure()
    print("envelope compilations on first certify_intervals: %d" % count)
    print("threshold: %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
        raise SystemExit(0)
    print("FAIL(regressed)")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
'''


SPEC = dict(
    slug="assay-per-interval-certification",
    language="Python",
    mechanism="cache",
    category="assay",
    tags=[
        "assay",
        "geology",
        "certification",
        "memoisation",
        "per-item-recompute",
        "loop-invariant-by-key",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
