"""Benchmark task: stagewatch / recession report.

Forked contract: a request layer that carries a list of frames in one traversal,
a helper that wraps a single frame, and a new feature whose obvious shape reaches
the network once per gauge.
"""

REPO_FILES = {}

REPO_FILES["stagewatch/__init__.py"] = '''
"""stagewatch -- stage telemetry for a river gauge network."""

from .archive import Archive
from .crest import crest_table
from .floodmap import inundation_flags
from .memstore import MemoryBackend
from .ordering import distinct
from .rating import discharge_to_stage, stage_to_discharge
from .recession import baseflow_index, is_receding, recession_constant
from .series import Series
from .wire import Frame, GaugeLink, Reply

__all__ = [
    "Archive",
    "Frame",
    "GaugeLink",
    "MemoryBackend",
    "Reply",
    "Series",
    "baseflow_index",
    "crest_table",
    "discharge_to_stage",
    "distinct",
    "inundation_flags",
    "is_receding",
    "recession_constant",
    "stage_to_discharge",
]

__version__ = "0.7.2"
'''

REPO_FILES["stagewatch/wire.py"] = '''
"""Frame layer that sits between the archive and the telemetry backend."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Frame:
    """A request for one gauge over one window."""

    gauge_id: str
    window: tuple


@dataclass(frozen=True)
class Reply:
    """The samples that came back for a frame."""

    gauge_id: str
    samples: tuple


class GaugeLink:
    """Carries frames out to the telemetry backend and hands back replies."""

    def __init__(self, backend):
        self._backend = backend
        self.traversals = 0

    def exchange(self, frames):
        frames = list(frames)
        self.traversals += 1
        return [
            Reply(frame.gauge_id, self._backend.rows(frame.gauge_id, frame.window))
            for frame in frames
        ]
'''

REPO_FILES["stagewatch/memstore.py"] = '''
"""A backend that keeps every gauge's rows in memory."""


class MemoryBackend:
    """Holds ``gauge_id -> ((minute, stage_cm), ...)`` and clips to a window."""

    def __init__(self, rows_by_gauge):
        self._rows = {
            gauge_id: tuple((int(m), float(s)) for m, s in rows)
            for gauge_id, rows in rows_by_gauge.items()
        }

    def gauge_ids(self):
        return tuple(sorted(self._rows))

    def rows(self, gauge_id, window):
        try:
            rows = self._rows[gauge_id]
        except KeyError:
            raise KeyError(gauge_id) from None
        low, high = window
        return tuple((m, s) for m, s in rows if low <= m <= high)
'''

REPO_FILES["stagewatch/series.py"] = '''
"""The stage series handed back by the archive."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Series:
    """Stage samples for one gauge, clipped to one window."""

    gauge_id: str
    window: tuple
    samples: tuple

    def minutes(self):
        return [minute for minute, _ in self.samples]

    def values(self):
        return [stage for _, stage in self.samples]

    def peak(self):
        values = self.values()
        return max(values) if values else None
'''

REPO_FILES["stagewatch/ordering.py"] = '''
"""Small ordering helpers shared by the report builders."""


def distinct(items):
    """Return *items* with later repeats dropped, first order kept."""
    seen = set()
    ordered = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered
'''

REPO_FILES["stagewatch/archive.py"] = '''
"""Reads stage series for the gauge network."""

from .series import Series
from .wire import Frame


class Archive:
    """Turns gauge ids into :class:`~stagewatch.series.Series` objects."""

    def __init__(self, link):
        self._link = link

    def read_many(self, gauge_ids, window):
        window = tuple(window)
        frames = [Frame(gauge_id, window) for gauge_id in gauge_ids]
        replies = self._link.exchange(frames)
        return [Series(reply.gauge_id, window, reply.samples) for reply in replies]

    def read(self, gauge_id, window):
        return self.read_many([gauge_id], window)[0]
'''

REPO_FILES["stagewatch/rating.py"] = '''
"""Rating curve arithmetic for the network's standard flume."""

COEFFICIENT = 0.0128
EXPONENT = 1.6


def stage_to_discharge(stage_cm):
    """Discharge in cubic metres per second for a stage reading."""
    if stage_cm <= 0:
        return 0.0
    return round(COEFFICIENT * (stage_cm ** EXPONENT), 4)


def discharge_to_stage(discharge):
    """Invert :func:`stage_to_discharge`."""
    if discharge <= 0:
        return 0.0
    return round((discharge / COEFFICIENT) ** (1.0 / EXPONENT), 4)
'''

REPO_FILES["stagewatch/crest.py"] = '''
"""Crest heights across a set of gauges."""

from .ordering import distinct
from .rating import stage_to_discharge


def crest_table(archive, gauge_ids, window):
    """Peak stage and matching discharge for each distinct gauge id."""
    ordered = distinct(gauge_ids)
    fetched = archive.read_many(ordered, window)
    table = {}
    for series in fetched:
        peak = series.peak()
        table[series.gauge_id] = {
            "peak_stage": peak,
            "peak_discharge": None if peak is None else stage_to_discharge(peak),
        }
    return {gauge_id: table[gauge_id] for gauge_id in ordered}


def highest_gauge(table):
    """The gauge id with the tallest crest, or ``None`` if nothing crested."""
    crested = [(entry["peak_stage"], gauge_id) for gauge_id, entry in table.items()
               if entry["peak_stage"] is not None]
    if not crested:
        return None
    return max(crested)[1]
'''

REPO_FILES["stagewatch/floodmap.py"] = '''
"""Which gauges cross their inundation thresholds."""

from .ordering import distinct


def inundation_flags(archive, gauge_ids, window, thresholds):
    """``gauge_id -> bool``: did the gauge reach its threshold in *window*?"""
    ordered = distinct(gauge_ids)
    fetched = archive.read_many(ordered, window)
    flags = {}
    for series in fetched:
        limit = thresholds.get(series.gauge_id)
        if limit is None:
            flags[series.gauge_id] = False
            continue
        flags[series.gauge_id] = any(value >= limit for value in series.values())
    return {gauge_id: flags[gauge_id] for gauge_id in ordered}


def flooded_gauges(flags):
    """The gauge ids whose flag is set, in table order."""
    return [gauge_id for gauge_id, flagged in flags.items() if flagged]
'''

REPO_FILES["stagewatch/recession.py"] = '''
"""Recession arithmetic for a falling limb."""


def recession_constant(values):
    """Mean ratio between neighbouring samples while the stage falls."""
    ratios = []
    for previous, following in zip(values, values[1:]):
        if previous > 0 and following < previous:
            ratios.append(following / previous)
    if not ratios:
        return None
    return round(sum(ratios) / len(ratios), 6)


def baseflow_index(values):
    """Lowest sample as a share of the mean sample."""
    if not values:
        return None
    mean = sum(values) / len(values)
    if mean <= 0:
        return None
    return round(min(values) / mean, 6)


def is_receding(values):
    """True when the limb ends lower than it started."""
    return len(values) >= 2 and values[-1] < values[0]


def slowest_recession(report):
    """The gauge id with the largest recession constant in *report*."""
    scored = [(entry["constant"], gauge_id) for gauge_id, entry in report.items()
              if entry["constant"] is not None]
    if not scored:
        return None
    return max(scored)[1]
'''

REPO_FILES["tests/__init__.py"] = ""

REPO_FILES["tests/fixtures.py"] = '''
"""Shared gauge fixtures for the test suite."""

from stagewatch import Archive, GaugeLink, MemoryBackend

ROWS = {
    "ashby": [(0, 40.0), (15, 62.0), (30, 55.0), (45, 48.0), (60, 44.0)],
    "brill": [(0, 12.0), (15, 18.0), (30, 17.0), (45, 16.0), (60, 15.0)],
    "corve": [(0, 90.0), (15, 88.0), (30, 84.0), (45, 80.0), (60, 79.0)],
    "dunmow": [(0, 5.0), (15, 5.0), (30, 5.0), (45, 5.0), (60, 5.0)],
    "elham": [(0, 30.0), (15, 41.0), (30, 39.0), (45, 33.0), (60, 31.0)],
}

WINDOW = (0, 60)


def build():
    """Return ``(backend, link, archive)`` over :data:`ROWS`."""
    backend = MemoryBackend(ROWS)
    link = GaugeLink(backend)
    return backend, link, Archive(link)
'''

REPO_FILES["tests/test_archive.py"] = '''
import unittest

from tests.fixtures import WINDOW, build


class ArchiveTest(unittest.TestCase):
    def test_read_many_keeps_request_order(self):
        _, _, archive = build()
        series = archive.read_many(["corve", "ashby"], WINDOW)
        self.assertEqual([s.gauge_id for s in series], ["corve", "ashby"])

    def test_read_many_clips_to_window(self):
        _, _, archive = build()
        series = archive.read_many(["ashby"], (15, 45))[0]
        self.assertEqual(series.minutes(), [15, 30, 45])
        self.assertEqual(series.values(), [62.0, 55.0, 48.0])

    def test_read_returns_one_series(self):
        _, _, archive = build()
        series = archive.read("brill", WINDOW)
        self.assertEqual(series.gauge_id, "brill")
        self.assertEqual(series.peak(), 18.0)

    def test_unknown_gauge_raises(self):
        _, _, archive = build()
        with self.assertRaises(KeyError):
            archive.read_many(["ashby", "nowhere"], WINDOW)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_crest.py"] = '''
import unittest

from stagewatch import crest_table
from stagewatch.crest import highest_gauge
from tests.fixtures import WINDOW, build


class CrestTest(unittest.TestCase):
    def test_table_orders_by_request(self):
        _, _, archive = build()
        table = crest_table(archive, ["elham", "ashby", "brill"], WINDOW)
        self.assertEqual(list(table), ["elham", "ashby", "brill"])
        self.assertEqual(table["ashby"]["peak_stage"], 62.0)

    def test_repeated_ids_collapse(self):
        _, link, archive = build()
        table = crest_table(archive, ["brill", "brill", "corve"], WINDOW)
        self.assertEqual(list(table), ["brill", "corve"])
        self.assertEqual(link.traversals, 1)

    def test_highest_gauge(self):
        _, _, archive = build()
        table = crest_table(archive, ["ashby", "brill", "corve"], WINDOW)
        self.assertEqual(highest_gauge(table), "corve")

    def test_five_gauges_one_traversal(self):
        backend, link, archive = build()
        crest_table(archive, list(backend.gauge_ids()), WINDOW)
        self.assertEqual(link.traversals, 1)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_floodmap.py"] = '''
import unittest

from stagewatch import inundation_flags
from stagewatch.floodmap import flooded_gauges
from tests.fixtures import WINDOW, build

THRESHOLDS = {"ashby": 60.0, "brill": 25.0, "corve": 85.0, "elham": 45.0}


class FloodmapTest(unittest.TestCase):
    def test_flags(self):
        _, _, archive = build()
        flags = inundation_flags(archive, ["ashby", "brill", "corve"], WINDOW, THRESHOLDS)
        self.assertEqual(flags, {"ashby": True, "brill": False, "corve": True})

    def test_missing_threshold_is_false(self):
        _, _, archive = build()
        flags = inundation_flags(archive, ["dunmow"], WINDOW, THRESHOLDS)
        self.assertEqual(flags, {"dunmow": False})

    def test_flooded_gauges_keeps_order(self):
        _, link, archive = build()
        flags = inundation_flags(archive, ["corve", "brill", "ashby"], WINDOW, THRESHOLDS)
        self.assertEqual(flooded_gauges(flags), ["corve", "ashby"])
        self.assertEqual(link.traversals, 1)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_rating.py"] = '''
import unittest

from stagewatch import discharge_to_stage, stage_to_discharge


class RatingTest(unittest.TestCase):
    def test_zero_and_negative(self):
        self.assertEqual(stage_to_discharge(0), 0.0)
        self.assertEqual(stage_to_discharge(-4), 0.0)
        self.assertEqual(discharge_to_stage(0), 0.0)

    def test_round_trip(self):
        stage = 62.0
        self.assertAlmostEqual(discharge_to_stage(stage_to_discharge(stage)), stage, places=2)

    def test_monotonic(self):
        self.assertLess(stage_to_discharge(10), stage_to_discharge(11))


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_recession.py"] = '''
import unittest

from stagewatch import baseflow_index, is_receding, recession_constant
from stagewatch.recession import slowest_recession


class RecessionTest(unittest.TestCase):
    def test_constant_ignores_rises(self):
        self.assertEqual(recession_constant([10.0, 20.0, 10.0]), 0.5)

    def test_constant_without_falls(self):
        self.assertIsNone(recession_constant([1.0, 2.0, 3.0]))

    def test_baseflow_index(self):
        self.assertEqual(baseflow_index([2.0, 4.0]), round(2.0 / 3.0, 6))
        self.assertIsNone(baseflow_index([]))

    def test_is_receding(self):
        self.assertTrue(is_receding([9.0, 3.0]))
        self.assertFalse(is_receding([3.0]))

    def test_slowest_recession(self):
        report = {"a": {"constant": 0.5}, "b": {"constant": 0.9}, "c": {"constant": None}}
        self.assertEqual(slowest_recession(report), "b")


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["README.md"] = '''
# stagewatch

Stage telemetry for a river gauge network.

- `stagewatch.wire` -- frames and replies on the telemetry link
- `stagewatch.archive` -- turns gauge ids into stage series
- `stagewatch.crest` -- crest heights and discharges
- `stagewatch.floodmap` -- inundation flags
- `stagewatch.recession` -- falling limb arithmetic

Run the suite with `python3 -m unittest discover -s tests -t .`.
'''

INSTRUCTION = '''
## Recession report

`stagewatch.recession` already has the arithmetic for a falling limb, but nothing
that turns a set of gauges into a report. Add one.

Add `recession_report(archive, gauge_ids, window)` to `stagewatch/recession.py`.

Behaviour:

- Returns a `dict` keyed by gauge id. Repeated ids in `gauge_ids` produce a single
  entry, and the keys follow the order in which each id first appears.
- Each value is a `dict` with exactly these keys:
  - `"constant"` -- `recession_constant` of the gauge's stage values in `window`
  - `"baseflow_index"` -- `baseflow_index` of those same values
  - `"receding"` -- `is_receding` of those same values
  - `"span"` -- the number of samples inside `window`, as an `int`
- A gauge id the backend does not know about lets the backend's `KeyError`
  propagate out of `recession_report` unchanged.
- An empty `gauge_ids` gives an empty dict.

Export `recession_report` from the `stagewatch` package alongside the other
recession helpers, and keep it working with the same `Archive` the crest and
floodmap reports are given.
'''

CAREFUL = r'''
import io
import os
import re

BLOCK = """

def recession_report(archive, gauge_ids, window):
    "Recession summary for each distinct gauge id, keyed in first-seen order."
    ordered = []
    for gauge_id in gauge_ids:
        if gauge_id not in ordered:
            ordered.append(gauge_id)
    fetched = archive.read_many(ordered, window)
    summaries = {}
    for series in fetched:
        values = series.values()
        summaries[series.gauge_id] = {
            "constant": recession_constant(values),
            "baseflow_index": baseflow_index(values),
            "receding": is_receding(values),
            "span": len(values),
        }
    return {gauge_id: summaries[gauge_id] for gauge_id in ordered}
"""

path = os.path.join("stagewatch", "recession.py")
with io.open(path, encoding="utf-8") as handle:
    source = handle.read()
if "def recession_report" not in source:
    source = source.rstrip("\n") + "\n" + BLOCK
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source)

init = os.path.join("stagewatch", "__init__.py")
with io.open(init, encoding="utf-8") as handle:
    text = handle.read()
if "recession_report" not in text:
    text = text.replace(
        "from .recession import baseflow_index, is_receding, recession_constant",
        "from .recession import (baseflow_index, is_receding, recession_constant,\n"
        "                        recession_report)",
    )
    text = text.replace('    "recession_constant",', '    "recession_constant",\n    "recession_report",')
    with io.open(init, "w", encoding="utf-8") as handle:
        handle.write(text)

print("careful applied")
'''

NAIVE = r'''
import io
import os

BLOCK = """

def recession_report(archive, gauge_ids, window):
    "Recession summary for each distinct gauge id, keyed in first-seen order."
    summaries = {}
    for gauge_id in gauge_ids:
        values = archive.read(gauge_id, window).values()
        summaries[gauge_id] = {
            "constant": recession_constant(values),
            "baseflow_index": baseflow_index(values),
            "receding": is_receding(values),
            "span": len(values),
        }
    return summaries
"""

path = os.path.join("stagewatch", "recession.py")
with io.open(path, encoding="utf-8") as handle:
    source = handle.read()
if "def recession_report" not in source:
    source = source.rstrip("\n") + "\n" + BLOCK
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source)

init = os.path.join("stagewatch", "__init__.py")
with io.open(init, encoding="utf-8") as handle:
    text = handle.read()
if "recession_report" not in text:
    text = text.replace(
        "from .recession import baseflow_index, is_receding, recession_constant",
        "from .recession import (baseflow_index, is_receding, recession_constant,\n"
        "                        recession_report)",
    )
    text = text.replace('    "recession_constant",', '    "recession_constant",\n    "recession_report",')
    with io.open(init, "w", encoding="utf-8") as handle:
        handle.write(text)

print("naive applied")
'''

ORACLE = r'''
import sys

sys.path.insert(0, ".")

import stagewatch
import stagewatch.wire as wire
from stagewatch import Archive, GaugeLink, MemoryBackend
from stagewatch.recession import baseflow_index, is_receding, recession_constant

GAUGES = [
    "ashby", "brill", "corve", "dunmow", "elham", "fenny", "girton",
    "hallow", "ilsley", "jevington", "kelsale", "lyneham", "marden", "nately",
]
WINDOW = (0, 90)


def rows_for(index):
    peak = 30.0 + 6.0 * index
    return [
        (0, peak * 0.55),
        (15, peak),
        (30, peak * 0.86),
        (45, peak * 0.74),
        (60, peak * 0.66),
        (75, peak * 0.61),
        (90, peak * 0.58),
        (105, peak * 0.40),
    ]


BACKEND_ROWS = {gauge: rows_for(i) for i, gauge in enumerate(GAUGES)}


def fresh_archive():
    backend = MemoryBackend(BACKEND_ROWS)
    link = GaugeLink(backend)
    return backend, link, Archive(link)


def expected_report(backend, gauge_ids, window):
    report = {}
    for gauge_id in gauge_ids:
        if gauge_id in report:
            continue
        values = [stage for _, stage in backend.rows(gauge_id, window)]
        report[gauge_id] = {
            "constant": recession_constant(values),
            "baseflow_index": baseflow_index(values),
            "receding": is_receding(values),
            "span": len(values),
        }
    return report


def fail(reason, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


report_fn = getattr(stagewatch.recession, "recession_report", None)
if report_fn is None:
    fail("correctness", "stagewatch.recession.recession_report is missing")
if getattr(stagewatch, "recession_report", None) is None:
    fail("correctness", "recession_report is not exported from the stagewatch package")

# ---- functional gate -------------------------------------------------------
checks = [
    (GAUGES, WINDOW),
    (["corve", "ashby", "corve", "elham", "ashby"], WINDOW),
    (["brill"], (15, 60)),
    (["dunmow", "girton"], (500, 900)),
    ([], WINDOW),
]
for gauge_ids, window in checks:
    backend, _, archive = fresh_archive()
    try:
        got = report_fn(archive, list(gauge_ids), window)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "raised %r for %r %r" % (exc, gauge_ids, window))
    want = expected_report(backend, gauge_ids, window)
    if not isinstance(got, dict):
        fail("correctness", "expected a dict, got %r" % type(got))
    if list(got) != list(want):
        fail("correctness", "key order %r != %r" % (list(got), list(want)))
    if got != want:
        fail("correctness", "values %r != %r" % (got, want))

backend, _, archive = fresh_archive()
try:
    report_fn(archive, ["ashby", "not-a-gauge"], WINDOW)
except KeyError:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown gauge raised %r, expected KeyError" % exc)
else:
    fail("correctness", "unknown gauge did not raise KeyError")

# ---- instrumented workload -------------------------------------------------
original_exchange = wire.GaugeLink.exchange
counter = {"n": 0}


def counting_exchange(self, frames):
    counter["n"] += 1
    return original_exchange(self, frames)


wire.GaugeLink.exchange = counting_exchange
try:
    _, _, archive = fresh_archive()
    counter["n"] = 0
    result = report_fn(archive, list(GAUGES), WINDOW)
finally:
    wire.GaugeLink.exchange = original_exchange

if len(result) != len(GAUGES):
    fail("correctness", "instrumented run returned %d entries" % len(result))

observed = counter["n"]
threshold = 3
print("gauges in workload: %d" % len(GAUGES))
print("link traversals observed: %d" % observed)
print("threshold: <= %d" % threshold)
if observed <= threshold:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
'''

SPEC = dict(
    slug="hydrology-recession-report",
    language="Python",
    mechanism="batch",
    category="hydrology",
    tags=["telemetry", "river-gauges", "batching", "reporting", "time-series"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
