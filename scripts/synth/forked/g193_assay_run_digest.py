"""Benchmark task: water-assay run digest.

Forked contract (from rust-lang/regex's "compiled regex reused vs recompiled per
match"): an expensive compiled object already exists, is already memoised for its
current callers, and a new feature can reach it either through the memo or through
a one-shot convenience wrapper that rebuilds it every call.
"""

REPO_FILES = {}

REPO_FILES["assay/__init__.py"] = '''"""Limit-schedule grading for water-quality assay runs."""

from .bands import BAND_ORDER, severity
from .calibration import calibration_context
from .certificates import issue_certificate
from .compiler import Evaluator, Verdict, build_evaluator
from .digest import analyte_totals, worst_band
from .oneshot import evaluate_reading
from .readings import Reading
from .registry import evaluator_for
from .schedules import load_schedule, schedule_ids
from .screening import screen_run
from .stations import Station
from .trends import exceedance_rate

__all__ = [
    "BAND_ORDER",
    "Evaluator",
    "Reading",
    "Station",
    "Verdict",
    "analyte_totals",
    "build_evaluator",
    "calibration_context",
    "evaluate_reading",
    "evaluator_for",
    "exceedance_rate",
    "issue_certificate",
    "load_schedule",
    "schedule_ids",
    "screen_run",
    "severity",
    "worst_band",
]
'''

REPO_FILES["assay/bands.py"] = '''"""Severity vocabulary shared by every part of the grader."""

BAND_ORDER = ("clear", "advisory", "action", "critical")


def severity(band):
    """Rank a band. Bands outside the vocabulary rank below everything."""
    if band in BAND_ORDER:
        return BAND_ORDER.index(band)
    return -1


def highest(bands):
    """Return the most severe band in an iterable, or "clear" if it is empty."""
    best = "clear"
    for band in bands:
        if severity(band) > severity(best):
            best = band
    return best
'''

REPO_FILES["assay/units.py"] = '''"""Concentration unit handling."""

UNIT_FACTORS = {
    "g/L": 1000.0,
    "mg/L": 1.0,
    "ug/L": 0.001,
}


class UnknownUnit(ValueError):
    pass


def convert(value, source, target):
    """Convert a concentration between two supported units."""
    try:
        factor = UNIT_FACTORS[source] / UNIT_FACTORS[target]
    except KeyError as exc:
        raise UnknownUnit(str(exc)) from exc
    return value * factor
'''

REPO_FILES["assay/readings.py"] = '''"""The raw datum coming off an instrument."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    analyte: str
    value: float
    unit: str
    sampled_at: str = ""

    def relabel(self, analyte):
        return Reading(analyte, self.value, self.unit, self.sampled_at)
'''

REPO_FILES["assay/stations.py"] = '''"""Sampling stations."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Station:
    code: str
    station_class: str
    drift_ppm: float = 0.0
'''

REPO_FILES["assay/schedules.py"] = '''"""The limit-schedule documents this deployment knows about."""

import copy

_DOCUMENTS = {
    "estuary-2019": {
        "id": "estuary-2019",
        "title": "Estuary monitoring limits (2019 revision)",
        "analytes": [
            {
                "key": "chloride",
                "unit": "mg/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 250.0},
                    {"band": "action", "ceiling": 400.0},
                    {"band": "critical", "ceiling": 900.0},
                ],
            },
            {
                "key": "nitrate",
                "unit": "mg/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 10.0},
                    {"band": "action", "ceiling": 25.0},
                ],
            },
            {
                "key": "lead",
                "unit": "ug/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 5.0},
                    {"band": "action", "ceiling": 15.0},
                    {"band": "critical", "ceiling": 60.0},
                ],
            },
            {
                "key": "arsenic",
                "unit": "ug/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 4.0},
                    {"band": "action", "ceiling": 10.0},
                ],
            },
        ],
        "matrix_adjustments": [
            {"analyte": "chloride", "station_class": "tidal", "factor": 1.6},
            {"analyte": "nitrate", "station_class": "karst", "factor": 0.8},
            {"analyte": "lead", "station_class": "karst", "factor": 0.9},
        ],
    },
    "wellfield-2021": {
        "id": "wellfield-2021",
        "title": "Wellfield abstraction limits (2021)",
        "analytes": [
            {
                "key": "nitrate",
                "unit": "mg/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 8.0},
                    {"band": "action", "ceiling": 20.0},
                ],
            },
            {
                "key": "lead",
                "unit": "ug/L",
                "clauses": [
                    {"band": "action", "ceiling": 10.0},
                    {"band": "critical", "ceiling": 40.0},
                ],
            },
        ],
        "matrix_adjustments": [
            {"analyte": "nitrate", "station_class": "inland", "factor": 1.1},
        ],
    },
    "outfall-2023": {
        "id": "outfall-2023",
        "title": "Consented outfall limits (2023)",
        "analytes": [
            {
                "key": "chloride",
                "unit": "mg/L",
                "clauses": [
                    {"band": "action", "ceiling": 600.0},
                ],
            },
            {
                "key": "arsenic",
                "unit": "ug/L",
                "clauses": [
                    {"band": "advisory", "ceiling": 3.0},
                    {"band": "critical", "ceiling": 25.0},
                ],
            },
        ],
        "matrix_adjustments": [],
    },
}


class UnknownSchedule(KeyError):
    pass


def schedule_ids():
    return sorted(_DOCUMENTS)


def load_schedule(schedule_id):
    """Return a private copy of a limit-schedule document."""
    try:
        document = _DOCUMENTS[schedule_id]
    except KeyError as exc:
        raise UnknownSchedule(schedule_id) from exc
    return copy.deepcopy(document)
'''

REPO_FILES["assay/compiler.py"] = '''"""Turn a limit-schedule document into an evaluator."""

from dataclasses import dataclass

from .units import convert

STATION_CLASSES = ("tidal", "inland", "karst")

_SETTLE_STEPS = 1200


@dataclass(frozen=True)
class Verdict:
    analyte: str
    band: str
    ceiling: float
    exceeded: bool


class Evaluator:
    """Grades readings against one schedule, for any station class."""

    def __init__(self, schedule_id, rules, units):
        self.schedule_id = schedule_id
        self._rules = rules
        self._units = units

    def analytes(self):
        return sorted(self._units)

    def apply(self, reading, context):
        rules = self._rules.get((reading.analyte, context["station_class"]))
        if rules is None:
            return Verdict(reading.analyte, "unrated", 0.0, False)
        value = convert(reading.value, reading.unit, self._units[reading.analyte])
        value *= context["drift"]
        for band, ceiling in rules:
            if value > ceiling:
                return Verdict(reading.analyte, band, ceiling, True)
        return Verdict(reading.analyte, "clear", 0.0, False)


def _settle(ceiling):
    """Settle a scaled ceiling with a running-mean refinement."""
    target = float(ceiling)
    settled = 0.0
    for step in range(1, _SETTLE_STEPS + 1):
        settled += (target - settled) / step
    return round(settled, 6)


def build_evaluator(schedule):
    """Resolve every clause of *schedule* for every station class."""
    adjustments = {}
    for entry in schedule.get("matrix_adjustments", ()):
        adjustments[(entry["analyte"], entry["station_class"])] = entry["factor"]

    rules = {}
    units = {}
    for analyte in schedule["analytes"]:
        key = analyte["key"]
        units[key] = analyte["unit"]
        for station_class in STATION_CLASSES:
            factor = adjustments.get((key, station_class), 1.0)
            resolved = []
            for clause in analyte["clauses"]:
                resolved.append((clause["band"], _settle(clause["ceiling"] * factor)))
            resolved.sort(key=lambda item: item[1], reverse=True)
            rules[(key, station_class)] = tuple(resolved)
    return Evaluator(schedule["id"], rules, units)
'''

REPO_FILES["assay/registry.py"] = '''"""Evaluators held for the schedules this process has touched."""

from . import compiler
from .schedules import load_schedule

_CACHE = {}


def evaluator_for(schedule_id):
    evaluator = _CACHE.get(schedule_id)
    if evaluator is None:
        evaluator = compiler.build_evaluator(load_schedule(schedule_id))
        _CACHE[schedule_id] = evaluator
    return evaluator


def forget(schedule_id=None):
    if schedule_id is None:
        _CACHE.clear()
    else:
        _CACHE.pop(schedule_id, None)
'''

REPO_FILES["assay/calibration.py"] = '''"""Per-station correction applied to every reading."""


def calibration_context(station):
    """Build the correction context an evaluator needs for *station*."""
    return {
        "code": station.code,
        "station_class": station.station_class,
        "drift": 1.0 + station.drift_ppm / 1_000_000.0,
    }
'''

REPO_FILES["assay/oneshot.py"] = '''"""Single-reading entry point used by the command line."""

from . import compiler
from .calibration import calibration_context
from .schedules import load_schedule


def evaluate_reading(schedule_id, reading, station):
    """Grade one reading against *schedule_id* for *station*."""
    evaluator = compiler.build_evaluator(load_schedule(schedule_id))
    return evaluator.apply(reading, calibration_context(station))
'''

REPO_FILES["assay/screening.py"] = '''"""Screening a whole sampling run."""

from .calibration import calibration_context
from .registry import evaluator_for


def screen_run(schedule_id, station, readings):
    """Grade every reading of a run, in order."""
    evaluator = evaluator_for(schedule_id)
    context = calibration_context(station)
    verdicts = []
    for reading in readings:
        verdicts.append(evaluator.apply(reading, context))
    return verdicts


def flagged(schedule_id, station, readings):
    """Return only the readings that crossed a ceiling."""
    evaluator = evaluator_for(schedule_id)
    context = calibration_context(station)
    out = []
    for reading in readings:
        if evaluator.apply(reading, context).exceeded:
            out.append(reading)
    return out
'''

REPO_FILES["assay/certificates.py"] = '''"""Compliance certificates for a sampling run."""

from .bands import highest
from .calibration import calibration_context
from .registry import evaluator_for


def issue_certificate(schedule_id, station, readings):
    """Produce the certificate body for a run."""
    evaluator = evaluator_for(schedule_id)
    context = calibration_context(station)
    bands = []
    breaches = 0
    for reading in readings:
        verdict = evaluator.apply(reading, context)
        bands.append(verdict.band)
        if verdict.exceeded:
            breaches += 1
    return {
        "station": station.code,
        "schedule": schedule_id,
        "readings": len(readings),
        "breaches": breaches,
        "band": highest(bands),
    }
'''

REPO_FILES["assay/trends.py"] = '''"""Simple trend figures over a run."""

from .calibration import calibration_context
from .registry import evaluator_for


def exceedance_rate(schedule_id, station, readings):
    """Fraction of readings in a run that crossed a ceiling."""
    if not readings:
        return 0.0
    evaluator = evaluator_for(schedule_id)
    context = calibration_context(station)
    crossed = 0
    for reading in readings:
        if evaluator.apply(reading, context).exceeded:
            crossed += 1
    return crossed / len(readings)


def worst_by_analyte(schedule_id, station, readings):
    """Highest value seen per analyte, in the unit it was reported in."""
    evaluator = evaluator_for(schedule_id)
    context = calibration_context(station)
    peaks = {}
    for reading in readings:
        evaluator.apply(reading, context)
        current = peaks.get(reading.analyte)
        if current is None or reading.value > current:
            peaks[reading.analyte] = reading.value
    return peaks
'''

REPO_FILES["assay/digest.py"] = '''"""Roll-ups over verdicts that have already been produced."""

from .bands import severity


def analyte_totals(verdicts):
    """Count verdicts per analyte, in first-seen order."""
    totals = {}
    for verdict in verdicts:
        totals[verdict.analyte] = totals.get(verdict.analyte, 0) + 1
    return totals


def worst_band(verdicts):
    """The most severe band across a sequence of verdicts."""
    best = "clear"
    for verdict in verdicts:
        if severity(verdict.band) > severity(best):
            best = verdict.band
    return best
'''

REPO_FILES["assay/cli.py"] = '''"""A very small command line for spot checks."""

import argparse

from .oneshot import evaluate_reading
from .readings import Reading
from .schedules import schedule_ids
from .stations import Station


def build_parser():
    parser = argparse.ArgumentParser(prog="assay")
    parser.add_argument("--schedule", required=True, choices=schedule_ids())
    parser.add_argument("--analyte", required=True)
    parser.add_argument("--value", required=True, type=float)
    parser.add_argument("--unit", default="mg/L")
    parser.add_argument("--station", default="UNKNOWN")
    parser.add_argument("--station-class", default="inland")
    parser.add_argument("--drift-ppm", default=0.0, type=float)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    station = Station(args.station, args.station_class, args.drift_ppm)
    reading = Reading(args.analyte, args.value, args.unit)
    verdict = evaluate_reading(args.schedule, reading, station)
    print("{0} {1} {2}".format(verdict.analyte, verdict.band, verdict.ceiling))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

REPO_FILES["tests/__init__.py"] = ""

REPO_FILES["tests/test_assay.py"] = '''import unittest

from assay import (
    Reading,
    Station,
    analyte_totals,
    build_evaluator,
    calibration_context,
    evaluate_reading,
    evaluator_for,
    exceedance_rate,
    issue_certificate,
    load_schedule,
    schedule_ids,
    screen_run,
    severity,
    worst_band,
)
from assay.registry import forget
from assay.units import convert

TIDAL = Station("HK-04", "tidal", 250.0)
INLAND = Station("BR-11", "inland", 0.0)
KARST = Station("CV-02", "karst", -120.0)


class ScheduleTests(unittest.TestCase):
    def test_ids(self):
        self.assertEqual(
            schedule_ids(), ["estuary-2019", "outfall-2023", "wellfield-2021"]
        )

    def test_load_returns_a_copy(self):
        first = load_schedule("estuary-2019")
        first["analytes"] = []
        self.assertTrue(load_schedule("estuary-2019")["analytes"])


class EvaluatorTests(unittest.TestCase):
    def test_bands_ladder(self):
        evaluator = build_evaluator(load_schedule("estuary-2019"))
        context = calibration_context(INLAND)
        self.assertEqual(
            evaluator.apply(Reading("nitrate", 4.0, "mg/L"), context).band, "clear"
        )
        self.assertEqual(
            evaluator.apply(Reading("nitrate", 12.0, "mg/L"), context).band, "advisory"
        )
        self.assertEqual(
            evaluator.apply(Reading("nitrate", 40.0, "mg/L"), context).band, "action"
        )

    def test_matrix_adjustment(self):
        evaluator = build_evaluator(load_schedule("estuary-2019"))
        tidal = evaluator.apply(Reading("chloride", 300.0, "mg/L"), calibration_context(TIDAL))
        inland = evaluator.apply(Reading("chloride", 300.0, "mg/L"), calibration_context(INLAND))
        self.assertEqual(tidal.band, "clear")
        self.assertEqual(inland.band, "advisory")

    def test_unit_conversion(self):
        evaluator = build_evaluator(load_schedule("estuary-2019"))
        context = calibration_context(INLAND)
        as_ug = evaluator.apply(Reading("lead", 22.0, "ug/L"), context)
        as_mg = evaluator.apply(Reading("lead", 0.022, "mg/L"), context)
        self.assertEqual(as_ug.band, as_mg.band)
        self.assertEqual(as_ug.band, "action")

    def test_unknown_analyte(self):
        evaluator = build_evaluator(load_schedule("outfall-2023"))
        verdict = evaluator.apply(Reading("nitrate", 99.0, "mg/L"), calibration_context(INLAND))
        self.assertEqual(verdict.band, "unrated")
        self.assertFalse(verdict.exceeded)


class RegistryTests(unittest.TestCase):
    def test_same_evaluator_back(self):
        forget()
        first = evaluator_for("wellfield-2021")
        self.assertIs(first, evaluator_for("wellfield-2021"))
        forget("wellfield-2021")
        self.assertIsNot(first, evaluator_for("wellfield-2021"))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.readings = [
            Reading("chloride", 480.0, "mg/L"),
            Reading("nitrate", 3.0, "mg/L"),
            Reading("lead", 61.0, "ug/L"),
            Reading("arsenic", 1.0, "ug/L"),
        ]

    def test_screen_run_order(self):
        verdicts = screen_run("estuary-2019", INLAND, self.readings)
        self.assertEqual(
            [v.band for v in verdicts], ["action", "clear", "critical", "clear"]
        )

    def test_certificate(self):
        body = issue_certificate("estuary-2019", INLAND, self.readings)
        self.assertEqual(body["breaches"], 2)
        self.assertEqual(body["band"], "critical")
        self.assertEqual(body["station"], "BR-11")

    def test_exceedance_rate(self):
        self.assertEqual(exceedance_rate("estuary-2019", INLAND, self.readings), 0.5)
        self.assertEqual(exceedance_rate("estuary-2019", INLAND, []), 0.0)

    def test_oneshot_matches_run(self):
        for reading in self.readings:
            self.assertEqual(
                evaluate_reading("estuary-2019", reading, KARST),
                screen_run("estuary-2019", KARST, [reading])[0],
            )

    def test_digest_helpers(self):
        verdicts = screen_run("estuary-2019", INLAND, self.readings)
        self.assertEqual(analyte_totals(verdicts)["chloride"], 1)
        self.assertEqual(worst_band(verdicts), "critical")
        self.assertEqual(severity("clear"), 0)


class UnitTests(unittest.TestCase):
    def test_round_trip(self):
        self.assertAlmostEqual(convert(2.5, "mg/L", "ug/L"), 2500.0)
        self.assertAlmostEqual(convert(2500.0, "ug/L", "mg/L"), 2.5)


if __name__ == "__main__":
    unittest.main()
'''


INSTRUCTION = '''## Run digest for a sampling run

`assay/digest.py` currently rolls up verdicts that somebody else has already
produced. Field staff want the same shape of answer starting from the raw
readings instead, so add a new entry point to that module:

```python
run_digest(schedule_id, station, readings) -> dict
```

Grade every reading in `readings` against limit schedule `schedule_id` for
`station`, then return one summary per analyte:

```python
{
    "chloride": {"count": 12, "exceedances": 3, "worst_band": "action"},
    "nitrate":  {"count": 12, "exceedances": 0, "worst_band": "clear"},
}
```

* `count` is how many readings named that analyte.
* `exceedances` is how many of those crossed a ceiling.
* `worst_band` is the most severe band any of that analyte's readings reached,
  ranked the way `assay.bands` ranks bands, and `"clear"` when none of them
  crossed a ceiling.
* Analyte keys appear in the order each analyte is first seen in `readings`.
* An empty `readings` sequence gives back an empty dict.

Grading must agree reading-for-reading with the rest of the package: the same
schedule clauses, the same station-class matrix adjustments, the same unit
conversion and the same drift correction.
'''


_FOLD = '''    summary = {}
    for reading in readings:
        verdict = %s
        entry = summary.get(reading.analyte)
        if entry is None:
            entry = {"count": 0, "exceedances": 0, "worst_band": "clear"}
            summary[reading.analyte] = entry
        entry["count"] += 1
        if verdict.exceeded:
            entry["exceedances"] += 1
        if severity(verdict.band) > severity(entry["worst_band"]):
            entry["worst_band"] = verdict.band
    return summary
'''


CAREFUL_BODY = (
    'def run_digest(schedule_id, station, readings):\n'
    '    """Summarise a run of raw readings, one entry per analyte."""\n'
    '    evaluator = evaluator_for(schedule_id)\n'
    '    context = calibration_context(station)\n'
    + (_FOLD % "evaluator.apply(reading, context)")
)

NAIVE_BODY = (
    'def run_digest(schedule_id, station, readings):\n'
    '    """Summarise a run of raw readings, one entry per analyte."""\n'
    + (_FOLD % "evaluate_reading(schedule_id, reading, station)")
)


_APPLY_TEMPLATE = '''import os

PATH = os.path.join("assay", "digest.py")
ANCHOR = "from .bands import severity"
IMPORTS = %(imports)r
BODY = %(body)r

source = open(PATH).read()
if "def run_digest" in source:
    raise SystemExit("run_digest already present")
if ANCHOR not in source:
    raise SystemExit("anchor import line missing from assay/digest.py")
source = source.replace(ANCHOR, ANCHOR + IMPORTS, 1)
source = source.rstrip("\\n") + "\\n\\n\\n" + BODY
with open(PATH, "w") as handle:
    handle.write(source)
print("patched " + PATH)
'''

CAREFUL = _APPLY_TEMPLATE % {
    "imports": "\nfrom .calibration import calibration_context\nfrom .registry import evaluator_for",
    "body": CAREFUL_BODY,
}

NAIVE = _APPLY_TEMPLATE % {
    "imports": "\nfrom .oneshot import evaluate_reading",
    "body": NAIVE_BODY,
}


ORACLE = '''"""Grade a run_digest implementation.

Functional gate first, then count how many times the package builds an
evaluator while serving one digest of one run.
"""

import sys

sys.path.insert(0, ".")

BUILD_LIMIT = 4

import assay  # noqa: E402
from assay import calibration, certificates, compiler, digest  # noqa: E402
from assay import oneshot, registry, schedules, screening, trends  # noqa: E402
from assay.bands import severity  # noqa: E402
from assay.readings import Reading  # noqa: E402
from assay.stations import Station  # noqa: E402

SCHEDULE = "estuary-2019"
STATION = Station("HK-04", "tidal", 320.0)

SLOTS = [
    ("chloride", "mg/L", 120.0, 47.0),
    ("nitrate", "mg/L", 2.0, 3.5),
    ("lead", "ug/L", 1.0, 2.75),
    ("arsenic", "ug/L", 0.5, 1.25),
]


def workload():
    readings = []
    for index in range(60):
        for analyte, unit, base, step in SLOTS:
            value = base + step * ((index * 7) % 23)
            readings.append(Reading(analyte, round(value, 4), unit, "t%03d" % index))
    return readings


def fold(verdicts):
    summary = {}
    for verdict in verdicts:
        entry = summary.get(verdict.analyte)
        if entry is None:
            entry = {"count": 0, "exceedances": 0, "worst_band": "clear"}
            summary[verdict.analyte] = entry
        entry["count"] += 1
        if verdict.exceeded:
            entry["exceedances"] += 1
        if severity(verdict.band) > severity(entry["worst_band"]):
            entry["worst_band"] = verdict.band
    return summary


def fail(reason, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % reason)
    raise SystemExit(1)


run_digest = getattr(digest, "run_digest", None)
if not callable(run_digest):
    fail("correctness", "assay.digest.run_digest is missing")

READINGS = workload()

# ---- functional gate -------------------------------------------------------
expected = fold(screening.screen_run(SCHEDULE, STATION, READINGS))
try:
    observed = run_digest(SCHEDULE, STATION, READINGS)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "run_digest raised %r" % (exc,))

if not isinstance(observed, dict):
    fail("correctness", "expected a dict, got %r" % type(observed).__name__)
if list(observed) != list(expected):
    fail("correctness", "analyte keys %r, expected %r" % (list(observed), list(expected)))
for analyte, want in expected.items():
    got = observed[analyte]
    if not isinstance(got, dict):
        fail("correctness", "%s summary is %r" % (analyte, type(got).__name__))
    for field in ("count", "exceedances", "worst_band"):
        if field not in got:
            fail("correctness", "%s summary is missing %r" % (analyte, field))
        if got[field] != want[field]:
            fail(
                "correctness",
                "%s.%s = %r, expected %r" % (analyte, field, got[field], want[field]),
            )

if run_digest(SCHEDULE, STATION, []) != {}:
    fail("correctness", "an empty run should give back an empty dict")

single = run_digest(SCHEDULE, STATION, [Reading("nitrate", 55.0, "mg/L")])
if single != {"nitrate": {"count": 1, "exceedances": 1, "worst_band": "action"}}:
    fail("correctness", "single-reading digest was %r" % (single,))

other = run_digest("wellfield-2021", Station("BR-11", "inland", 0.0), READINGS)
if other != fold(
    screening.screen_run("wellfield-2021", Station("BR-11", "inland", 0.0), READINGS)
):
    fail("correctness", "digest disagrees with the package on wellfield-2021")

# ---- instrumentation -------------------------------------------------------
original = compiler.build_evaluator
builds = []


def counting_build_evaluator(schedule):
    builds.append(schedule.get("id"))
    return original(schedule)


for name, module in list(sys.modules.items()):
    if name != "assay" and not name.startswith("assay."):
        continue
    for attribute in list(vars(module)):
        if getattr(module, attribute, None) is original:
            setattr(module, attribute, counting_build_evaluator)

registry.forget()
del builds[:]

run_digest(SCHEDULE, STATION, READINGS)
count = len(builds)

print("readings in run: %d" % len(READINGS))
print("evaluator builds observed: %d" % count)
print("threshold: %d" % BUILD_LIMIT)

if count <= BUILD_LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
'''


SPEC = dict(
    slug="assay-run-digest",
    language="Python",
    mechanism="cache",
    category="assay",
    tags=["cache", "compiled-rules", "registry", "aggregation", "water-quality"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
