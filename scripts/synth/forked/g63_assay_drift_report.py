"""Benchmark task: assay-drift-report."""

REPO_README = """# assaykit

Plate-reading toolkit for the bench: describe a staged assay protocol, hand it a
tray of well readings, get calibrated signals back.

    from assaykit import Runner, demo_protocol, demo_readings

    runner = Runner(demo_protocol())
    for score in runner.score_all(demo_readings(8)):
        print(score.well, score.signal, score.deviation)

Modules
-------
`protocol`  stage and protocol records
`planner`   turns a protocol into a calibration plan
`runner`    applies a plan to readings
`quality`   single-reading checks used by the intake desk
`reports`   tray-level summaries
`fixtures`  a demo panel used by the tests
"""

PROTOCOL_PY = '''"""Records describing a staged assay protocol."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Stage:
    """One bench step: a reagent, its prerequisites and its response curve."""

    name: str
    reagent: str
    requires: Tuple[str, ...] = ()
    gain: float = 1.0
    offset: float = 0.0


@dataclass(frozen=True)
class Protocol:
    """A named panel of stages plus the acceptance window for the panel."""

    name: str
    stages: Tuple[Stage, ...]
    target: float = 0.0
    tolerance: float = 0.0

    def stage(self, name: str) -> Stage:
        for stage in self.stages:
            if stage.name == name:
                return stage
        raise KeyError(name)

    def stage_names(self) -> Tuple[str, ...]:
        return tuple(stage.name for stage in self.stages)


@dataclass(frozen=True)
class Reading:
    """Raw channel values for a single well, one per stage in plan order."""

    well: str
    samples: Tuple[float, ...]


@dataclass(frozen=True)
class Score:
    """Calibrated outcome for one well."""

    well: str
    signal: float
    deviation: float
'''

ERRORS_PY = '''"""Exceptions raised by assaykit."""


class AssayError(Exception):
    """Base class for every assaykit failure."""


class ProtocolError(AssayError):
    """The protocol cannot be turned into a plan."""


class ReadingError(AssayError):
    """A reading does not match the plan it was scored against."""
'''

PLANNER_PY = '''"""Turn a protocol into the calibration plan a runner applies."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from .errors import ProtocolError
from .protocol import Protocol

CALIBRATORS = tuple(i / 64.0 for i in range(256))


@dataclass(frozen=True)
class Coefficient:
    stage: str
    gain: float
    offset: float
    span: float


@dataclass(frozen=True)
class Plan:
    protocol: str
    order: Tuple[str, ...]
    coefficients: Dict[str, Coefficient]
    baseline: float
    target: float
    tolerance: float

    def coefficient(self, stage: str) -> Coefficient:
        try:
            return self.coefficients[stage]
        except KeyError:
            raise ProtocolError("stage %r is not part of plan %r" % (stage, self.protocol))


def resolve_order(protocol: Protocol) -> Tuple[str, ...]:
    """Order the stages so every prerequisite is settled before its dependant."""
    names = set(protocol.stage_names())
    if len(names) != len(protocol.stages):
        raise ProtocolError("duplicate stage name in %r" % protocol.name)
    pending = {stage.name: set(stage.requires) for stage in protocol.stages}
    for name, requires in pending.items():
        unknown = requires - names
        if unknown:
            raise ProtocolError(
                "stage %r requires unknown stage %r" % (name, sorted(unknown)[0])
            )
    order = []
    while pending:
        ready = sorted(name for name, req in pending.items() if not req)
        if not ready:
            raise ProtocolError("stage cycle in protocol %r" % protocol.name)
        for name in ready:
            order.append(name)
            del pending[name]
        for req in pending.values():
            req.difference_update(ready)
    return tuple(order)


def build_plan(protocol: Protocol) -> Plan:
    """Settle the response curve of every stage and freeze it into a plan."""
    order = resolve_order(protocol)
    carry_gain = 1.0
    carry_offset = 0.0
    coefficients = {}
    spans = []
    for name in order:
        stage = protocol.stage(name)
        carry_gain *= stage.gain
        carry_offset += stage.offset * carry_gain
        curve = [carry_gain * point + carry_offset for point in CALIBRATORS]
        low = min(curve)
        high = max(curve)
        centre = sum(curve) / len(curve)
        span = round(high - low, 9)
        carry_offset = round(carry_offset + (centre - (high + low) / 2.0), 9)
        coefficients[name] = Coefficient(
            stage=name,
            gain=round(carry_gain, 9),
            offset=carry_offset,
            span=span,
        )
        spans.append(span)
    baseline = round(sum(spans) / (len(spans) * 100.0), 9)
    return Plan(
        protocol=protocol.name,
        order=order,
        coefficients=coefficients,
        baseline=baseline,
        target=protocol.target,
        tolerance=protocol.tolerance,
    )
'''

RUNNER_PY = '''"""Apply a calibration plan to well readings."""

from __future__ import annotations

from typing import Iterable, List

from .errors import ReadingError
from .planner import Plan, build_plan
from .protocol import Protocol, Reading, Score


class Runner:
    """Scores readings against one protocol."""

    def __init__(self, protocol: Protocol):
        self.protocol = protocol
        self._plan = None

    @property
    def plan(self) -> Plan:
        if self._plan is None:
            self._plan = build_plan(self.protocol)
        return self._plan

    def score(self, reading: Reading) -> Score:
        plan = self.plan
        if len(reading.samples) != len(plan.order):
            raise ReadingError(
                "well %r has %d channels, plan %r wants %d"
                % (reading.well, len(reading.samples), plan.protocol, len(plan.order))
            )
        total = plan.baseline
        for stage, sample in zip(plan.order, reading.samples):
            coefficient = plan.coefficient(stage)
            total += coefficient.gain * sample + coefficient.offset
        signal = round(total / len(plan.order), 6)
        return Score(well=reading.well, signal=signal, deviation=round(signal - plan.target, 6))

    def score_all(self, readings: Iterable[Reading]) -> List[Score]:
        return [self.score(reading) for reading in readings]
'''

QUALITY_PY = '''"""Checks the intake desk runs against a single well."""

from __future__ import annotations

from .protocol import Protocol, Reading
from .runner import Runner


def deviation(protocol: Protocol, reading: Reading) -> float:
    """How far one well sits from the protocol target."""
    return Runner(protocol).score(reading).deviation


def within_tolerance(protocol: Protocol, reading: Reading) -> bool:
    """Whether one well is inside the protocol acceptance window."""
    return abs(deviation(protocol, reading)) <= protocol.tolerance


def verdict(protocol: Protocol, reading: Reading) -> str:
    """A one-word call for the intake log."""
    return "accept" if within_tolerance(protocol, reading) else "review"
'''

REPORTS_PY = '''"""Tray-level summaries."""

from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple

from .protocol import Protocol, Reading
from .runner import Runner


def signal_table(protocol: Protocol, readings: Iterable[Reading]) -> List[Tuple[str, float]]:
    """Every well and its calibrated signal, in tray order."""
    runner = Runner(protocol)
    table = []
    for reading in readings:
        score = runner.score(reading)
        table.append((score.well, score.signal))
    return table


def worst_wells(
    protocol: Protocol, readings: Iterable[Reading], limit: int = 5
) -> List[Tuple[str, float]]:
    """The wells furthest from the target, worst first."""
    runner = Runner(protocol)
    ranked = []
    for reading in readings:
        score = runner.score(reading)
        ranked.append((score.well, round(abs(score.deviation), 4)))
    ranked.sort(key=lambda row: (-row[1], row[0]))
    return ranked[:limit]


def tray_mean(protocol: Protocol, readings: Sequence[Reading]) -> float:
    """Mean calibrated signal across the tray."""
    if not readings:
        return 0.0
    runner = Runner(protocol)
    total = 0.0
    for reading in readings:
        total += runner.score(reading).signal
    return round(total / len(readings), 6)


def stage_load(protocol: Protocol, readings: Sequence[Reading]) -> List[Tuple[str, float]]:
    """Mean raw channel value per stage, in plan order."""
    runner = Runner(protocol)
    order = runner.plan.order
    if not readings:
        return [(stage, 0.0) for stage in order]
    totals = [0.0] * len(order)
    for reading in readings:
        for index, sample in enumerate(reading.samples):
            totals[index] += sample
    return [
        (stage, round(totals[index] / len(readings), 6))
        for index, stage in enumerate(order)
    ]
'''

FIXTURES_PY = '''"""A demo panel the tests and the docs lean on."""

from __future__ import annotations

from typing import List

from .protocol import Protocol, Reading, Stage


def demo_protocol() -> Protocol:
    stages = (
        Stage("lyse", "buffer-a", (), 1.04, 0.12),
        Stage("bind", "resin-b", ("lyse",), 0.97, -0.05),
        Stage("wash", "buffer-c", ("bind",), 1.01, 0.03),
        Stage("elute", "eluent-d", ("wash",), 0.99, 0.08),
        Stage("detect", "none", ("elute",), 1.02, -0.02),
    )
    return Protocol("panel-v3", stages, target=1.35, tolerance=0.09)


def demo_readings(count: int = 24) -> List[Reading]:
    readings = []
    for index in range(count):
        samples = tuple(
            round(((index * 7 + channel * 13) % 19) / 10.0, 3) for channel in range(5)
        )
        readings.append(Reading(well="W%03d" % index, samples=samples))
    return readings
'''

INIT_PY = '''"""assaykit -- plate reading for staged assay protocols."""

from .errors import AssayError, ProtocolError, ReadingError
from .fixtures import demo_protocol, demo_readings
from .planner import Coefficient, Plan, build_plan, resolve_order
from .protocol import Protocol, Reading, Score, Stage
from .quality import deviation, verdict, within_tolerance
from .reports import signal_table, stage_load, tray_mean, worst_wells
from .runner import Runner

__all__ = [
    "AssayError",
    "Coefficient",
    "Plan",
    "Protocol",
    "ProtocolError",
    "Reading",
    "ReadingError",
    "Runner",
    "Score",
    "Stage",
    "build_plan",
    "demo_protocol",
    "demo_readings",
    "deviation",
    "resolve_order",
    "signal_table",
    "stage_load",
    "tray_mean",
    "verdict",
    "within_tolerance",
    "worst_wells",
]
'''

TEST_PLANNER_PY = '''import unittest

from assaykit import ProtocolError, build_plan, demo_protocol, resolve_order
from assaykit.protocol import Protocol, Stage


class ResolveOrderTests(unittest.TestCase):
    def test_demo_panel_is_a_chain(self):
        order = resolve_order(demo_protocol())
        self.assertEqual(order, ("lyse", "bind", "wash", "elute", "detect"))

    def test_independent_stages_sort_by_name(self):
        protocol = Protocol(
            "pair",
            (Stage("zeta", "r1"), Stage("alpha", "r2")),
        )
        self.assertEqual(resolve_order(protocol), ("alpha", "zeta"))

    def test_unknown_prerequisite(self):
        protocol = Protocol("bad", (Stage("only", "r1", ("ghost",)),))
        with self.assertRaises(ProtocolError):
            resolve_order(protocol)

    def test_cycle(self):
        protocol = Protocol(
            "loop",
            (Stage("a", "r1", ("b",)), Stage("b", "r2", ("a",))),
        )
        with self.assertRaises(ProtocolError):
            resolve_order(protocol)


class BuildPlanTests(unittest.TestCase):
    def test_plan_covers_every_stage(self):
        plan = build_plan(demo_protocol())
        self.assertEqual(set(plan.coefficients), set(plan.order))
        self.assertEqual(plan.target, 1.35)
        self.assertEqual(plan.tolerance, 0.09)

    def test_plan_is_deterministic(self):
        first = build_plan(demo_protocol())
        second = build_plan(demo_protocol())
        self.assertEqual(first.order, second.order)
        self.assertEqual(first.baseline, second.baseline)
        self.assertEqual(first.coefficients, second.coefficients)

    def test_unknown_coefficient(self):
        plan = build_plan(demo_protocol())
        with self.assertRaises(ProtocolError):
            plan.coefficient("nope")


if __name__ == "__main__":
    unittest.main()
'''

TEST_RUNNER_PY = '''import unittest

from assaykit import ReadingError, Runner, demo_protocol, demo_readings
from assaykit.protocol import Reading


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.protocol = demo_protocol()
        self.runner = Runner(self.protocol)

    def test_plan_is_settled_once_per_runner(self):
        self.assertIs(self.runner.plan, self.runner.plan)

    def test_score_shape(self):
        score = self.runner.score(demo_readings(1)[0])
        self.assertEqual(score.well, "W000")
        self.assertIsInstance(score.signal, float)
        self.assertAlmostEqual(score.deviation, score.signal - 1.35, places=6)

    def test_score_all_matches_score(self):
        readings = demo_readings(6)
        batched = self.runner.score_all(readings)
        singly = [self.runner.score(reading) for reading in readings]
        self.assertEqual(batched, singly)

    def test_wrong_channel_count(self):
        with self.assertRaises(ReadingError):
            self.runner.score(Reading("W999", (1.0, 2.0)))


if __name__ == "__main__":
    unittest.main()
'''

TEST_QUALITY_PY = '''import unittest

from assaykit import (
    Runner,
    demo_protocol,
    demo_readings,
    deviation,
    verdict,
    within_tolerance,
)


class QualityTests(unittest.TestCase):
    def setUp(self):
        self.protocol = demo_protocol()

    def test_deviation_matches_runner(self):
        reading = demo_readings(3)[2]
        self.assertEqual(
            deviation(self.protocol, reading),
            Runner(self.protocol).score(reading).deviation,
        )

    def test_within_tolerance_agrees_with_verdict(self):
        for reading in demo_readings(12):
            inside = within_tolerance(self.protocol, reading)
            self.assertEqual(verdict(self.protocol, reading), "accept" if inside else "review")

    def test_tray_has_both_verdicts(self):
        calls = {verdict(self.protocol, reading) for reading in demo_readings(24)}
        self.assertEqual(calls, {"accept", "review"})


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORTS_PY = '''import unittest

from assaykit import Runner, demo_protocol, demo_readings
from assaykit.reports import signal_table, stage_load, tray_mean, worst_wells


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.protocol = demo_protocol()
        self.readings = demo_readings(16)

    def test_signal_table_keeps_tray_order(self):
        table = signal_table(self.protocol, self.readings)
        self.assertEqual([row[0] for row in table], [r.well for r in self.readings])

    def test_worst_wells_is_sorted_and_capped(self):
        ranked = worst_wells(self.protocol, self.readings, limit=4)
        self.assertEqual(len(ranked), 4)
        self.assertEqual(ranked, sorted(ranked, key=lambda row: (-row[1], row[0])))

    def test_tray_mean(self):
        runner = Runner(self.protocol)
        expected = sum(runner.score(r).signal for r in self.readings) / len(self.readings)
        self.assertAlmostEqual(tray_mean(self.protocol, self.readings), expected, places=5)

    def test_tray_mean_of_nothing(self):
        self.assertEqual(tray_mean(self.protocol, []), 0.0)

    def test_stage_load_follows_plan_order(self):
        load = stage_load(self.protocol, self.readings)
        self.assertEqual(
            [row[0] for row in load], list(Runner(self.protocol).plan.order)
        )

    def test_stage_load_of_nothing(self):
        load = stage_load(self.protocol, [])
        self.assertEqual([row[1] for row in load], [0.0] * 5)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """## Flag the wells that have drifted

The intake desk reviews a tray one well at a time, but the bench leads want a
single list they can pin to the plate before it goes back out.

Add `drifting_wells(protocol, readings)` to `assaykit/reports.py`.

It takes a `Protocol` and an iterable of `Reading` records and returns a list of
`(well, deviation)` tuples covering only the wells whose deviation from the
protocol target falls outside the protocol tolerance -- that is, wells where the
absolute deviation is strictly greater than `protocol.tolerance`.

* `deviation` is the well's deviation as the runner reports it, rounded to 4
  decimal places, sign preserved (negative when the well reads under target).
* The list is ordered by absolute deviation, largest first. Wells with the same
  absolute deviation are ordered by well id ascending.
* A tray where nothing has drifted gives back an empty list.

Example:

```python
from assaykit import demo_protocol, demo_readings
from assaykit.reports import drifting_wells

drifting_wells(demo_protocol(), demo_readings(4))
```

No other module needs to change.
"""

ORACLE = r'''"""Grades assaykit drifting_wells."""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 4
WORKLOAD = 64


def fail(reason):
    print("FAIL(%s)" % reason)
    sys.exit(0)


try:
    import assaykit
    from assaykit import planner
    from assaykit.fixtures import demo_protocol, demo_readings
    from assaykit.protocol import Reading
    from assaykit.runner import Runner
    from assaykit.reports import drifting_wells
except Exception:
    traceback.print_exc()
    fail("correctness")


def expected_for(protocol, readings):
    runner = Runner(protocol)
    rows = []
    for reading in readings:
        value = round(runner.score(reading).deviation, 4)
        if abs(value) > protocol.tolerance:
            rows.append((reading.well, value))
    rows.sort(key=lambda row: (-abs(row[1]), row[0]))
    return rows


def normalise(rows):
    out = []
    for row in rows:
        row = tuple(row)
        if len(row) != 2:
            raise ValueError("row %r is not a (well, deviation) pair" % (row,))
        out.append((row[0], round(float(row[1]), 4)))
    return out


protocol = demo_protocol()

# --- functional gate -------------------------------------------------------
try:
    for size in (0, 1, 5, 24, 40):
        readings = demo_readings(size)
        got = normalise(drifting_wells(protocol, readings))
        want = expected_for(protocol, readings)
        if got != want:
            print("size %d: got %r want %r" % (size, got, want))
            fail("correctness")

    calm = [Reading("C%02d" % i, (0.0, 0.0, 0.0, 0.0, 0.0)) for i in range(4)]
    calm_expected = expected_for(protocol, calm)
    if normalise(drifting_wells(protocol, calm)) != calm_expected:
        fail("correctness")

    tray = demo_readings(24)
    if normalise(drifting_wells(protocol, iter(tray))) != expected_for(protocol, tray):
        fail("correctness")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    fail("correctness")

# --- cost gate -------------------------------------------------------------
original = planner.build_plan
calls = [0]


def counted(*args, **kwargs):
    calls[0] += 1
    return original(*args, **kwargs)


patched = 0
for name, module in list(sys.modules.items()):
    if name != "assaykit" and not name.startswith("assaykit."):
        continue
    if getattr(module, "build_plan", None) is original:
        setattr(module, "build_plan", counted)
        patched += 1

if not patched:
    print("could not instrument build_plan")
    fail("correctness")

workload = demo_readings(WORKLOAD)
workload_expected = expected_for(protocol, workload)
if not workload_expected:
    print("workload has no drifting wells")
    fail("correctness")

calls[0] = 0
try:
    result = normalise(drifting_wells(protocol, workload))
except Exception:
    traceback.print_exc()
    fail("correctness")

observed = calls[0]

if result != workload_expected:
    fail("correctness")

print("build_plan calls on %d readings: %d (threshold %d)" % (WORKLOAD, observed, THRESHOLD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

CAREFUL = r"""
# Reference implementation: the settled plan is reused across the tray.

import io
import os

PATH = os.path.join("assaykit", "reports.py")

ADDITION = '''

def drifting_wells(protocol, readings):
    "The wells outside the protocol tolerance, furthest first."
    runner = Runner(protocol)
    drifted = []
    for reading in readings:
        score = runner.score(reading)
        value = round(score.deviation, 4)
        if abs(value) > protocol.tolerance:
            drifted.append((reading.well, value))
    drifted.sort(key=lambda row: (-abs(row[1]), row[0]))
    return drifted
'''

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

if "def drifting_wells(" in source:
    raise SystemExit("drifting_wells already present in %s" % PATH)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("patched %s" % PATH)
"""


NAIVE = r"""
# Reference implementation: correct, but the desk check is reused per well.

import io
import os

PATH = os.path.join("assaykit", "reports.py")
IMPORT_ANCHOR = "from .runner import Runner"
IMPORT_BLOCK = "from .quality import deviation\nfrom .runner import Runner"

ADDITION = '''

def drifting_wells(protocol, readings):
    "The wells outside the protocol tolerance, furthest first."
    drifted = []
    for reading in readings:
        value = round(deviation(protocol, reading), 4)
        if abs(value) > protocol.tolerance:
            drifted.append((reading.well, value))
    drifted.sort(key=lambda row: (-abs(row[1]), row[0]))
    return drifted
'''

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

if "def drifting_wells(" in source:
    raise SystemExit("drifting_wells already present in %s" % PATH)

if IMPORT_ANCHOR not in source:
    raise SystemExit("import anchor missing from %s" % PATH)

source = source.replace(IMPORT_ANCHOR, IMPORT_BLOCK, 1)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("patched %s" % PATH)
"""


SPEC = dict(
    slug="assay-drift-report",
    language="Python",
    mechanism="cache",
    category="assay",
    tags=["calibration", "plate-reader", "plan-reuse", "reports", "laboratory"],
    instruction=INSTRUCTION,
    repo_files={
        "README.md": REPO_README,
        "assaykit/__init__.py": INIT_PY,
        "assaykit/errors.py": ERRORS_PY,
        "assaykit/protocol.py": PROTOCOL_PY,
        "assaykit/planner.py": PLANNER_PY,
        "assaykit/runner.py": RUNNER_PY,
        "assaykit/quality.py": QUALITY_PY,
        "assaykit/reports.py": REPORTS_PY,
        "assaykit/fixtures.py": FIXTURES_PY,
        "tests/__init__.py": "",
        "tests/test_planner.py": TEST_PLANNER_PY,
        "tests/test_runner.py": TEST_RUNNER_PY,
        "tests/test_quality.py": TEST_QUALITY_PY,
        "tests/test_reports.py": TEST_REPORTS_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
