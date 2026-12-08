"""Benchmark task: observatory queue digest.

Forked contract: a descriptor that is compiled once and reused, a consumer that
reaches the memoised path, and a feature whose obvious implementation reaches a
single-shot convenience helper instead.
"""

CATALOG_PY = r'''"""Descriptor text as published by the dome controller's instrument bus."""

DESCRIPTORS = {
    "gemma-4k": """
aperture 3200
settle 12
band U 3000 4000 gain 180 floor 40
band B 3800 5000 gain 210 floor 55
band V 4900 5900 gain 195 floor 50
band R 5800 7200 gain 205 floor 48
limit exposure 30 900
limit airmass 100 240
""",
    "harrow-2m": """
aperture 2000
settle 25
band B 3800 5000 gain 160 floor 60
band V 4900 5900 gain 175 floor 58
band I 7000 9000 gain 140 floor 45
limit exposure 60 1200
limit airmass 100 200
""",
    "verne-cass": """
aperture 1500
settle 40
band V 4900 5900 gain 120 floor 70
band R 5800 7200 gain 130 floor 66
limit exposure 45 600
limit airmass 100 260
""",
}


def _rows(text):
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        out.append(line.split())
    return out


def _overlap(first, second):
    low = max(first[0], second[0])
    high = min(first[1], second[1])
    return high - low if high > low else 0


def compile_profile(key):
    """Turn one instrument's descriptor text into a usable profile."""
    aperture = 0
    settle = 0
    bands = {}
    limits = {}
    for row in _rows(DESCRIPTORS[key]):
        head = row[0]
        if head == "aperture":
            aperture = int(row[1])
        elif head == "settle":
            settle = int(row[1])
        elif head == "band":
            bands[row[1]] = {
                "low": int(row[2]),
                "high": int(row[3]),
                "gain": int(row[5]),
                "floor": int(row[7]),
            }
        elif head == "limit":
            limits[row[1]] = (int(row[2]), int(row[3]))
        else:
            raise ValueError("unreadable descriptor row: " + " ".join(row))

    for name, band in bands.items():
        neighbours = {}
        for other_name, other in bands.items():
            if other_name == name:
                continue
            width = _overlap((band["low"], band["high"]), (other["low"], other["high"]))
            if width:
                neighbours[other_name] = width
        band["neighbours"] = neighbours
        band["width"] = band["high"] - band["low"]
        band["throughput"] = round(band["gain"] * band["width"] / 1000)

    return {
        "key": key,
        "aperture": aperture,
        "settle": settle,
        "bands": bands,
        "limits": limits,
    }
'''

REGISTRY_PY = r'''"""Compiled instrument profiles, handed out for the length of a run."""

from . import catalog


class ProfileRegistry:
    """Serves compiled profiles to everything working on one night's queue."""

    def __init__(self):
        self._compiled = {}

    def profile(self, key):
        profile = self._compiled.get(key)
        if profile is None:
            profile = catalog.compile_profile(key)
            self._compiled[key] = profile
        return profile

    def bands(self, key):
        return self.profile(key)["bands"]

    def limits(self, key):
        return self.profile(key)["limits"]

    def touched(self):
        return sorted(self._compiled)


def profile_for(key):
    """The compiled profile for one instrument."""
    return ProfileRegistry().profile(key)


def limits_for(key):
    """The operating limits for one instrument."""
    return profile_for(key)["limits"]
'''

MODEL_PY = r'''"""The observation queue as the night assistant types it in."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    ident: str
    instrument: str
    band: str
    exposure_s: int
    airmass_x100: int


def parse_queue(text):
    queue = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        ident, instrument, band, exposure, airmass = line.split(",")
        queue.append(
            Observation(
                ident.strip(),
                instrument.strip(),
                band.strip(),
                int(exposure),
                int(airmass),
            )
        )
    return queue
'''

REPORTING_PY = r'''"""Summaries the duty astronomer reads before the dome opens."""

from .registry import ProfileRegistry


def band_coverage(queue):
    """Instrument -> the bands this queue actually asks that instrument for."""
    registry = ProfileRegistry()
    coverage = {}
    for obs in queue:
        bands = registry.bands(obs.instrument)
        seen = coverage.setdefault(obs.instrument, set())
        if obs.band in bands:
            seen.add(obs.band)
    return {key: sorted(value) for key, value in coverage.items()}


def settle_budget(queue):
    """Seconds the queue spends waiting for instruments to settle."""
    registry = ProfileRegistry()
    total = 0
    for obs in queue:
        total += registry.profile(obs.instrument)["settle"]
    return total


def throughput_table(queue):
    """(ident, throughput) for every observation, None when the band is absent."""
    registry = ProfileRegistry()
    rows = []
    for obs in queue:
        band = registry.bands(obs.instrument).get(obs.band)
        rows.append((obs.ident, band["throughput"] if band else None))
    return rows


def instruments_used(queue):
    """The instruments a queue names, in the order they first appear."""
    order = []
    for obs in queue:
        if obs.instrument not in order:
            order.append(obs.instrument)
    return order
'''

CLI_PY = r'''"""Small operator commands run one at a time from the dome console."""

import sys

from .model import parse_queue
from .registry import limits_for, profile_for
from .reporting import band_coverage, settle_budget


def describe(key):
    """Human readable summary of a single instrument."""
    profile = profile_for(key)
    lines = ["%s aperture %d settle %ds" % (profile["key"], profile["aperture"], profile["settle"])]
    for name in sorted(profile["bands"]):
        band = profile["bands"][name]
        lines.append("  band %s %d-%d throughput %d" % (name, band["low"], band["high"], band["throughput"]))
    low, high = limits_for(key)["exposure"]
    lines.append("  exposure %d-%ds" % (low, high))
    return lines


def summarise(text):
    queue = parse_queue(text)
    lines = ["settle budget %ds" % settle_budget(queue)]
    for instrument, bands in sorted(band_coverage(queue).items()):
        lines.append("  %s %s" % (instrument, ",".join(bands)))
    return lines


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "describe":
        for line in describe(argv[1]):
            print(line)
        return 0
    for line in summarise(sys.stdin.read()):
        print(line)
    return 0
'''

INIT_PY = r'''"""nocturne -- queue paperwork for a small observatory."""

from .model import Observation, parse_queue
from .registry import ProfileRegistry, limits_for, profile_for

__all__ = ["Observation", "parse_queue", "ProfileRegistry", "limits_for", "profile_for"]
'''

TEST_CATALOG = r'''from nocturne.catalog import DESCRIPTORS, compile_profile


def test_every_descriptor_compiles():
    for key in DESCRIPTORS:
        profile = compile_profile(key)
        assert profile["key"] == key
        assert profile["bands"]
        assert "exposure" in profile["limits"]
        assert "airmass" in profile["limits"]


def test_band_geometry():
    profile = compile_profile("gemma-4k")
    band = profile["bands"]["U"]
    assert band["width"] == 1000
    assert band["throughput"] == 180
    assert band["neighbours"] == {"B": 200}


def test_neighbours_are_symmetric():
    for key in DESCRIPTORS:
        bands = compile_profile(key)["bands"]
        for name, band in bands.items():
            for other, width in band["neighbours"].items():
                assert bands[other]["neighbours"][name] == width


def test_unknown_instrument():
    try:
        compile_profile("nope")
    except KeyError:
        return
    raise AssertionError("expected KeyError")
'''

TEST_REGISTRY = r'''from nocturne.registry import ProfileRegistry, limits_for, profile_for


def test_registry_hands_back_one_profile():
    registry = ProfileRegistry()
    assert registry.profile("gemma-4k") is registry.profile("gemma-4k")


def test_touched_tracks_what_was_asked_for():
    registry = ProfileRegistry()
    registry.profile("harrow-2m")
    registry.bands("gemma-4k")
    assert registry.touched() == ["gemma-4k", "harrow-2m"]


def test_helpers_agree_with_registry():
    registry = ProfileRegistry()
    assert limits_for("harrow-2m") == registry.limits("harrow-2m")
    assert profile_for("verne-cass")["key"] == "verne-cass"


def test_limits_shape():
    assert limits_for("verne-cass")["exposure"] == (45, 600)
'''

TEST_REPORTING = r'''from nocturne.model import parse_queue
from nocturne.reporting import (
    band_coverage,
    instruments_used,
    settle_budget,
    throughput_table,
)

QUEUE = parse_queue(
    """
    obs-1, gemma-4k, V, 300, 150
    obs-2, gemma-4k, R, 240, 180
    obs-3, harrow-2m, I, 600, 140
    obs-4, verne-cass, Q, 120, 150
    """
)


def test_band_coverage_skips_absent_bands():
    assert band_coverage(QUEUE) == {
        "gemma-4k": ["R", "V"],
        "harrow-2m": ["I"],
        "verne-cass": [],
    }


def test_settle_budget_adds_up():
    assert settle_budget(QUEUE) == 12 + 12 + 25 + 40


def test_throughput_table():
    assert throughput_table(QUEUE) == [
        ("obs-1", 195),
        ("obs-2", 287),
        ("obs-3", 280),
        ("obs-4", None),
    ]


def test_instruments_used_keeps_order():
    assert instruments_used(QUEUE) == ["gemma-4k", "harrow-2m", "verne-cass"]
'''

TEST_CLI = r'''from nocturne.cli import describe, summarise


def test_describe_lists_bands():
    lines = describe("verne-cass")
    assert lines[0].startswith("verne-cass aperture 1500")
    assert any("band R" in line for line in lines)
    assert lines[-1] == "  exposure 45-600s"


def test_summarise_reads_a_queue():
    lines = summarise("obs-1, harrow-2m, V, 300, 150\nobs-2, harrow-2m, B, 300, 150\n")
    assert lines[0] == "settle budget 50s"
    assert lines[1] == "  harrow-2m B,V"
'''

TEST_MODEL = r'''from nocturne.model import parse_queue


def test_parse_queue_ignores_blanks_and_comments():
    queue = parse_queue(
        """
        # first light
        obs-1, gemma-4k, V, 300, 150

        obs-2, verne-cass, R, 120, 210
        """
    )
    assert [obs.ident for obs in queue] == ["obs-1", "obs-2"]
    assert queue[1].airmass_x100 == 210
    assert queue[0].exposure_s == 300
'''

_DIGEST_TAIL = r'''    for obs in queue:
        profile = %s
        band = profile["bands"].get(obs.band)
        if band is None:
            rows.append(
                {
                    "ident": obs.ident,
                    "instrument": obs.instrument,
                    "band": obs.band,
                    "status": "unknown-band",
                    "headroom_s": None,
                }
            )
            continue
        floor_s, ceiling_s = profile["limits"]["exposure"]
        airmass_ceiling = profile["limits"]["airmass"][1]
        if obs.exposure_s > ceiling_s:
            status = "over-exposure"
        elif obs.exposure_s < floor_s:
            status = "under-exposure"
        elif obs.airmass_x100 > airmass_ceiling:
            status = "over-airmass"
        else:
            status = "ok"
        rows.append(
            {
                "ident": obs.ident,
                "instrument": obs.instrument,
                "band": obs.band,
                "status": status,
                "headroom_s": ceiling_s - obs.exposure_s,
            }
        )
    return rows
'''

_HEAD = r'''def queue_digest(queue):
    """A verdict row for every observation in the queue."""
    rows = []
'''

_CAREFUL_BODY = _HEAD + "    registry = ProfileRegistry()\n" + (
    _DIGEST_TAIL % "registry.profile(obs.instrument)"
)

_NAIVE_BODY = _HEAD + (_DIGEST_TAIL % "profile_for(obs.instrument)")

_APPLY = r'''
import io

PATH = "nocturne/reporting.py"

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

if IMPORT_OLD != IMPORT_NEW:
    assert IMPORT_OLD in source, "import line moved"
    source = source.replace(IMPORT_OLD, IMPORT_NEW, 1)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n\n\n" + BODY)

print("patched " + PATH)
'''

_IMPORT = "from .registry import ProfileRegistry"

CAREFUL = (
    '"""Careful reference: one registry serves the whole queue."""\n\n'
    + "IMPORT_OLD = %r\n" % _IMPORT
    + "IMPORT_NEW = %r\n" % _IMPORT
    + "BODY = %r\n" % _CAREFUL_BODY
    + _APPLY
)

NAIVE = (
    '"""Naive reference: correct, but each row is looked up on its own."""\n\n'
    + "IMPORT_OLD = %r\n" % _IMPORT
    + "IMPORT_NEW = %r\n" % (_IMPORT + ", profile_for")
    + "BODY = %r\n" % _NAIVE_BODY
    + _APPLY
)

ORACLE = r'''"""Grades a queue_digest implementation. Run with python3 from the repo root."""

import sys
import traceback

sys.path.insert(0, ".")

from nocturne import catalog, reporting
from nocturne.model import Observation

THRESHOLD = 8

PLAN = [
    ("gemma-4k", "V", 300, 150),
    ("harrow-2m", "B", 600, 140),
    ("verne-cass", "R", 500, 200),
    ("gemma-4k", "U", 1200, 150),
    ("harrow-2m", "V", 30, 140),
    ("verne-cass", "V", 120, 300),
    ("gemma-4k", "Z", 300, 150),
    ("harrow-2m", "R", 300, 140),
    ("verne-cass", "U", 300, 150),
    ("gemma-4k", "B", 30, 100),
    ("gemma-4k", "R", 900, 240),
    ("harrow-2m", "I", 1201, 140),
    ("verne-cass", "V", 44, 150),
    ("gemma-4k", "V", 301, 241),
    ("harrow-2m", "B", 60, 201),
    ("verne-cass", "R", 600, 260),
    ("gemma-4k", "U", 500, 120),
    ("harrow-2m", "V", 700, 180),
    ("verne-cass", "V", 90, 90),
    ("gemma-4k", "B", 29, 110),
    ("harrow-2m", "I", 59, 110),
    ("verne-cass", "R", 601, 110),
    ("gemma-4k", "R", 450, 239),
    ("harrow-2m", "B", 1200, 200),
]

QUEUE = [
    Observation("obs-%02d" % (index + 1), instrument, band, exposure, airmass)
    for index, (instrument, band, exposure, airmass) in enumerate(PLAN)
]

REAL_COMPILE = catalog.compile_profile
KEYS = ["ident", "instrument", "band", "status", "headroom_s"]


def expected_rows(queue):
    rows = []
    for obs in queue:
        profile = REAL_COMPILE(obs.instrument)
        row = {"ident": obs.ident, "instrument": obs.instrument, "band": obs.band}
        if obs.band not in profile["bands"]:
            row["status"] = "unknown-band"
            row["headroom_s"] = None
            rows.append(row)
            continue
        floor_s, ceiling_s = profile["limits"]["exposure"]
        if obs.exposure_s > ceiling_s:
            row["status"] = "over-exposure"
        elif obs.exposure_s < floor_s:
            row["status"] = "under-exposure"
        elif obs.airmass_x100 > profile["limits"]["airmass"][1]:
            row["status"] = "over-airmass"
        else:
            row["status"] = "ok"
        row["headroom_s"] = ceiling_s - obs.exposure_s
        rows.append(row)
    return rows


def fail_correctness(message):
    print("gate: " + message)
    print("FAIL(correctness)")
    raise SystemExit(1)


def compare(got, want, label):
    if not isinstance(got, list):
        fail_correctness("%s: expected a list, got %r" % (label, type(got).__name__))
    if len(got) != len(want):
        fail_correctness("%s: expected %d rows, got %d" % (label, len(want), len(got)))
    for index, (row, reference) in enumerate(zip(got, want)):
        if not isinstance(row, dict):
            fail_correctness("%s: row %d is not a dict" % (label, index))
        if sorted(row) != sorted(KEYS):
            fail_correctness("%s: row %d has keys %r" % (label, index, sorted(row)))
        for key in KEYS:
            if row[key] != reference[key]:
                fail_correctness(
                    "%s: row %d key %r -> %r, expected %r"
                    % (label, index, key, row[key], reference[key])
                )


digest = getattr(reporting, "queue_digest", None)
if not callable(digest):
    fail_correctness("nocturne.reporting.queue_digest is missing")

calls = []


def counted(key):
    calls.append(key)
    return REAL_COMPILE(key)


catalog.compile_profile = counted
try:
    observed_rows = digest(QUEUE)
except Exception:
    catalog.compile_profile = REAL_COMPILE
    traceback.print_exc()
    fail_correctness("queue_digest raised on the night queue")
finally:
    observed = len(calls)
    catalog.compile_profile = REAL_COMPILE

compare(observed_rows, expected_rows(QUEUE), "night queue")

if digest([]) != []:
    fail_correctness("an empty queue must give an empty list")

extra = [
    Observation("solo-1", "verne-cass", "R", 45, 260),
    Observation("solo-2", "verne-cass", "B", 45, 260),
    Observation("solo-3", "harrow-2m", "I", 1200, 201),
]
compare(digest(extra), expected_rows(extra), "edge cases")

for name in ("band_coverage", "settle_budget", "throughput_table"):
    if not callable(getattr(reporting, name, None)):
        fail_correctness("existing report function %s disappeared" % name)
settle = sum(REAL_COMPILE(obs.instrument)["settle"] for obs in QUEUE)
if reporting.settle_budget(QUEUE) != settle:
    fail_correctness("settle_budget no longer agrees with the descriptors")

print("descriptor compiles on first digest: %d (threshold %d)" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

INSTRUCTION = r'''## Queue digest

`nocturne/reporting.py` produces one summary per topic. The duty astronomer would
also like a row-by-row verdict on a night's queue.

Add `queue_digest(queue)` to `nocturne/reporting.py`. It takes a list of
`nocturne.model.Observation` and returns a list of dicts, one per observation, in
queue order. Every dict has exactly these keys:

- `ident`, `instrument`, `band` -- copied from the observation
- `status` -- one of `"unknown-band"`, `"over-exposure"`, `"under-exposure"`,
  `"over-airmass"`, `"ok"`
- `headroom_s` -- the instrument's largest allowed exposure minus the
  observation's `exposure_s`, or `None` when the status is `"unknown-band"`

Decide the status with the first rule that applies:

1. the observation's band is not one of the instrument's bands -> `"unknown-band"`
2. `exposure_s` is above the instrument's `exposure` limit maximum -> `"over-exposure"`
3. `exposure_s` is below the instrument's `exposure` limit minimum -> `"under-exposure"`
4. `airmass_x100` is above the instrument's `airmass` limit maximum -> `"over-airmass"`
5. otherwise -> `"ok"`

`headroom_s` is filled in on every row except the `"unknown-band"` ones, including
rows whose status is not `"ok"`; it may be negative.

An empty queue gives an empty list. Leave the existing report functions and the
existing tests as they are.
'''

REPO_FILES = {
    "nocturne/__init__.py": INIT_PY,
    "nocturne/catalog.py": CATALOG_PY,
    "nocturne/registry.py": REGISTRY_PY,
    "nocturne/model.py": MODEL_PY,
    "nocturne/reporting.py": REPORTING_PY,
    "nocturne/cli.py": CLI_PY,
    "tests/test_catalog.py": TEST_CATALOG,
    "tests/test_registry.py": TEST_REGISTRY,
    "tests/test_model.py": TEST_MODEL,
    "tests/test_reporting.py": TEST_REPORTING,
    "tests/test_cli.py": TEST_CLI,
}

SPEC = dict(
    slug="observatory-queue-digest",
    language="Python",
    mechanism="cache",
    category="observatory",
    tags=["observatory", "instrument-profiles", "registry", "reporting", "reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
