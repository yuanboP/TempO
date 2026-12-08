"""Benchmark task: glasshouse irrigation -- bed report.

Forked contract: a transport whose handshake is paid once and reused across
callers (grpc channel reuse), a consumer that reaches the pooled path, and a
plausible read-only feature whose obvious implementation dials per item.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

REPO_FILES = {}

REPO_FILES["glasshouse/__init__.py"] = '''\
"""Control software for a heated glasshouse range.

Beds are watered through valve manifolds. Each manifold speaks a framed
protocol over its own address and has to be calibrated before it will accept
traffic.
"""

__all__ = ["controller", "estate", "link", "manifolds", "pool", "readings", "schedules"]

__version__ = "2.6.1"
'''

REPO_FILES["glasshouse/manifolds.py"] = '''\
"""Static description of the estate: manifolds, beds and the zones between."""

from dataclasses import dataclass


class UnknownManifold(KeyError):
    """No manifold is registered under that id."""


class UnknownBed(KeyError):
    """No bed is registered under that id."""


class UnknownZone(KeyError):
    """No zone is registered under that id."""


MIN_FIRMWARE = 40


@dataclass(frozen=True)
class Manifold:
    """A valve block sitting at the head of one or more beds."""

    manifold_id: str
    address: str
    firmware: int
    taps: int


@dataclass(frozen=True)
class Bed:
    """A planted bed the staff walk as a unit."""

    bed_id: str
    name: str
    aspect: str


@dataclass(frozen=True)
class Zone:
    """One tap on one manifold, serving one part of one bed."""

    zone_id: str
    bed: str
    manifold: str
    tap: int
    state: str = "active"


class Registry:
    """Lookup over the estate description."""

    def __init__(self, manifolds, beds, zones):
        self._manifolds = {m.manifold_id: m for m in manifolds}
        self._beds = {b.bed_id: b for b in beds}
        self._zones = {}
        self._by_bed = {}
        for zone in zones:
            if zone.bed not in self._beds:
                raise UnknownBed(zone.bed)
            if zone.manifold not in self._manifolds:
                raise UnknownManifold(zone.manifold)
            self._zones[zone.zone_id] = zone
            self._by_bed.setdefault(zone.bed, []).append(zone)

    def manifold(self, manifold_id):
        try:
            return self._manifolds[manifold_id]
        except KeyError:
            raise UnknownManifold(manifold_id) from None

    def bed(self, bed_id):
        try:
            return self._beds[bed_id]
        except KeyError:
            raise UnknownBed(bed_id) from None

    def zone(self, zone_id):
        try:
            return self._zones[zone_id]
        except KeyError:
            raise UnknownZone(zone_id) from None

    def zones_in(self, bed_id):
        """Every zone wired to *bed_id*, in the order the estate file lists it."""
        self.bed(bed_id)
        return tuple(self._by_bed.get(bed_id, ()))

    def manifold_ids(self):
        return tuple(self._manifolds)

    def bed_ids(self):
        return tuple(self._beds)
'''

REPO_FILES["glasshouse/link.py"] = '''\
"""Framed transport to a valve manifold."""

from .manifolds import MIN_FIRMWARE

CALIBRATION_ROUNDS = 4096
_MIX = 2654435761


class HandshakeError(RuntimeError):
    """The manifold refused, or was never asked for, a calibration frame."""


class TapError(IndexError):
    """The manifold has no such tap."""


def negotiate(manifold):
    """Exchange the calibration frame a manifold wants before it takes traffic."""
    if manifold.firmware < MIN_FIRMWARE:
        raise HandshakeError(
            "manifold %s runs firmware %d" % (manifold.manifold_id, manifold.firmware)
        )
    seed = 0
    for char in manifold.address:
        seed = (seed * 131 + ord(char)) & 0xFFFFFFFF
    digest = seed
    for round_no in range(CALIBRATION_ROUNDS):
        digest = (digest * 33 + seed + round_no) & 0xFFFFFFFF
    return {
        "manifold": manifold.manifold_id,
        "token": digest,
        "taps": manifold.taps,
    }


class ValveLink:
    """A calibrated conversation with one manifold."""

    def __init__(self, manifold):
        self.manifold = manifold
        self._session = None
        self._driven = {}

    def open(self):
        if self._session is None:
            self._session = negotiate(self.manifold)
        return self

    @property
    def token(self):
        self._require()
        return self._session["token"]

    def _require(self):
        if self._session is None:
            raise HandshakeError("link to %s is not open" % self.manifold.manifold_id)

    def _check(self, tap):
        if not 1 <= tap <= self._session["taps"]:
            raise TapError(tap)

    def _resting(self, tap):
        return ((self._session["token"] >> 7) + tap * 13) % 101

    def sample(self, tap):
        """Current moisture at *tap*, 0-100."""
        self._require()
        self._check(tap)
        return (self._session["token"] ^ (tap * _MIX)) % 101

    def position(self, tap):
        """Current valve position at *tap*, 0-100."""
        self._require()
        self._check(tap)
        return self._driven.get(tap, self._resting(tap))

    def drive(self, tap, position):
        """Move the valve at *tap* to *position*."""
        self._require()
        self._check(tap)
        if not 0 <= position <= 100:
            raise ValueError(position)
        self._driven[tap] = position
        return position

    def settle(self):
        """Let queued frames drain."""
        self._require()
        return len(self._driven)

    def close(self):
        self._session = None
        self._driven.clear()


def connect(manifold):
    """Open a link to *manifold*."""
    return ValveLink(manifold).open()
'''

REPO_FILES["glasshouse/pool.py"] = '''\
"""Links held on behalf of a running controller."""

from contextlib import contextmanager

from .link import ValveLink


class LinkPool:
    """Keeps one link per manifold for as long as the controller lives."""

    def __init__(self, registry):
        self._registry = registry
        self._links = {}

    def _link_for(self, manifold_id):
        link = self._links.get(manifold_id)
        if link is None:
            link = ValveLink(self._registry.manifold(manifold_id)).open()
            self._links[manifold_id] = link
        return link

    @contextmanager
    def lease(self, manifold_id):
        """Hand out the pool's link to *manifold_id* for the duration of a block."""
        link = self._link_for(manifold_id)
        try:
            yield link
        finally:
            link.settle()

    def held(self):
        return tuple(sorted(self._links))

    def drop(self, manifold_id):
        link = self._links.pop(manifold_id, None)
        if link is not None:
            link.close()

    def shutdown(self):
        for manifold_id in list(self._links):
            self.drop(manifold_id)
'''

REPO_FILES["glasshouse/readings.py"] = '''\
"""Record types the controller hands back."""

from collections import namedtuple

ZoneSample = namedtuple("ZoneSample", "zone_id moisture")

ZoneReading = namedtuple("ZoneReading", "zone_id tap moisture position")


def dampest(readings):
    """The wettest reading in *readings*, or None."""
    if not readings:
        return None
    return max(readings, key=lambda r: r.moisture)


def summarise(readings):
    """A one line summary of a run of readings."""
    if not readings:
        return "no zones"
    total = sum(r.moisture for r in readings)
    return "%d zones, mean moisture %d" % (len(readings), total // len(readings))
'''

REPO_FILES["glasshouse/controller.py"] = '''\
"""The object the rest of the estate software talks to."""

from .link import connect
from .pool import LinkPool
from .readings import ZoneReading, ZoneSample


class Controller:
    """Drives and samples individual zones."""

    def __init__(self, registry, pool=None):
        self._registry = registry
        self._pool = LinkPool(registry) if pool is None else pool

    @property
    def registry(self):
        return self._registry

    @property
    def pool(self):
        return self._pool

    def link_to(self, manifold_id):
        """Return a link to the manifold that *manifold_id* names."""
        return connect(self._registry.manifold(manifold_id))

    def self_test(self, manifold_id):
        """Walk every tap on a manifold and report the taps that answer."""
        link = self.link_to(manifold_id)
        try:
            answered = []
            for tap in range(1, link.manifold.taps + 1):
                if link.sample(tap) is not None:
                    answered.append(tap)
            return answered
        finally:
            link.close()

    def probe(self, zone_id):
        """One off reading taken by hand from the panel in the potting shed."""
        zone = self._registry.zone(zone_id)
        link = self.link_to(zone.manifold)
        try:
            return ZoneSample(zone.zone_id, link.sample(zone.tap))
        finally:
            link.close()

    def sample_zone(self, zone_id):
        """Current moisture at *zone_id*."""
        zone = self._registry.zone(zone_id)
        with self._pool.lease(zone.manifold) as link:
            return ZoneSample(zone.zone_id, link.sample(zone.tap))

    def zone_reading(self, zone_id):
        """Moisture and valve position at *zone_id*."""
        zone = self._registry.zone(zone_id)
        with self._pool.lease(zone.manifold) as link:
            return ZoneReading(
                zone.zone_id, zone.tap, link.sample(zone.tap), link.position(zone.tap)
            )

    def open_zone(self, zone_id, position=100):
        zone = self._registry.zone(zone_id)
        with self._pool.lease(zone.manifold) as link:
            return link.drive(zone.tap, position)

    def close_zone(self, zone_id):
        zone = self._registry.zone(zone_id)
        with self._pool.lease(zone.manifold) as link:
            return link.drive(zone.tap, 0)

    def shutdown(self):
        self._pool.shutdown()
'''

REPO_FILES["glasshouse/schedules.py"] = '''\
"""Bed wide routines the timer board calls overnight."""

from .readings import ZoneReading


def run_cycle(controller, bed_id, position=100, minutes=6):
    """Open every active zone in a bed, read it, and leave it open."""
    results = []
    for zone in controller.registry.zones_in(bed_id):
        if zone.state == "dormant":
            continue
        with controller.pool.lease(zone.manifold) as link:
            link.drive(zone.tap, position)
            results.append(
                ZoneReading(
                    zone.zone_id, zone.tap, link.sample(zone.tap), link.position(zone.tap)
                )
            )
    del minutes
    return results


def flush_bed(controller, bed_id):
    """Shut every zone in a bed, dormant ones included."""
    shut = []
    for zone in controller.registry.zones_in(bed_id):
        with controller.pool.lease(zone.manifold) as link:
            link.drive(zone.tap, 0)
        shut.append(zone.zone_id)
    return shut


def stagger(controller, zone_ids, position=100):
    """Open a hand picked run of zones one after another."""
    opened = []
    for zone_id in zone_ids:
        zone = controller.registry.zone(zone_id)
        with controller.pool.lease(zone.manifold) as link:
            link.drive(zone.tap, position)
        opened.append(zone.zone_id)
    return opened
'''

REPO_FILES["glasshouse/estate.py"] = '''\
"""The estate as it is actually wired, north range downwards."""

from .manifolds import Bed, Manifold, Registry, Zone

MANIFOLDS = (
    Manifold("m-a", "north.head.1", 61, 12),
    Manifold("m-b", "north.head.2", 61, 12),
    Manifold("m-c", "centre.head", 58, 12),
    Manifold("m-d", "south.head", 55, 8),
)

BEDS = (
    Bed("north-range", "North Range", "north"),
    Bed("south-house", "South House", "south"),
    Bed("cold-frame", "Cold Frame", "east"),
)

# Taps that are capped off at the manifold, or beds put to sleep for the season.
DORMANT = frozenset({("m-a", 4), ("m-b", 9), ("m-c", 2)})

_WIRING = (
    ("north-range", "m-a", range(1, 12)),
    ("north-range", "m-b", range(1, 12)),
    ("north-range", "m-c", range(1, 12)),
    ("south-house", "m-c", range(12, 13)),
    ("south-house", "m-d", range(1, 6)),
    ("cold-frame", "m-d", range(6, 9)),
)


def _zones():
    made = []
    counter = 0
    for bed_id, manifold_id, taps in _WIRING:
        for tap in taps:
            counter += 1
            state = "active"
            if (manifold_id, tap) in DORMANT or bed_id == "cold-frame":
                state = "dormant"
            made.append(Zone("z%03d" % counter, bed_id, manifold_id, tap, state))
    # The estate file lists each bed from the far end back towards the door.
    made.reverse()
    return tuple(made)


ZONES = _zones()


def build_registry():
    """The registry the timer board boots with."""
    return Registry(MANIFOLDS, BEDS, ZONES)
'''

REPO_FILES["tests/__init__.py"] = ""

REPO_FILES["tests/test_link.py"] = '''\
import unittest

from glasshouse.estate import build_registry
from glasshouse.link import HandshakeError, TapError, ValveLink, connect
from glasshouse.manifolds import Manifold


class LinkTests(unittest.TestCase):
    def setUp(self):
        self.registry = build_registry()
        self.manifold = self.registry.manifold("m-a")

    def test_connect_returns_open_link(self):
        link = connect(self.manifold)
        self.assertIsInstance(link.token, int)
        link.close()

    def test_unopened_link_refuses(self):
        link = ValveLink(self.manifold)
        with self.assertRaises(HandshakeError):
            link.sample(1)

    def test_old_firmware_refuses(self):
        stale = Manifold("m-x", "west.head", 12, 4)
        with self.assertRaises(HandshakeError):
            connect(stale)

    def test_readings_are_stable_across_links(self):
        first = connect(self.manifold)
        second = connect(self.manifold)
        for tap in range(1, self.manifold.taps + 1):
            self.assertEqual(first.sample(tap), second.sample(tap))
            self.assertEqual(first.position(tap), second.position(tap))

    def test_bad_tap(self):
        link = connect(self.manifold)
        with self.assertRaises(TapError):
            link.sample(99)

    def test_drive_changes_position(self):
        link = connect(self.manifold)
        link.drive(3, 40)
        self.assertEqual(link.position(3), 40)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_pool.py"] = '''\
import unittest

from glasshouse.estate import build_registry
from glasshouse.pool import LinkPool


class PoolTests(unittest.TestCase):
    def setUp(self):
        self.pool = LinkPool(build_registry())

    def tearDown(self):
        self.pool.shutdown()

    def test_lease_yields_a_usable_link(self):
        with self.pool.lease("m-a") as link:
            self.assertEqual(link.manifold.manifold_id, "m-a")
            self.assertIsInstance(link.sample(1), int)

    def test_lease_is_stable(self):
        with self.pool.lease("m-b") as first:
            pass
        with self.pool.lease("m-b") as second:
            pass
        self.assertIs(first, second)

    def test_held_tracks_manifolds(self):
        with self.pool.lease("m-a"):
            pass
        with self.pool.lease("m-c"):
            pass
        self.assertEqual(self.pool.held(), ("m-a", "m-c"))

    def test_drop_then_shutdown(self):
        with self.pool.lease("m-d"):
            pass
        self.pool.drop("m-d")
        self.assertEqual(self.pool.held(), ())


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_controller.py"] = '''\
import unittest

from glasshouse.controller import Controller
from glasshouse.estate import build_registry
from glasshouse.manifolds import UnknownBed, UnknownZone


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.controller = Controller(build_registry())

    def tearDown(self):
        self.controller.shutdown()

    def test_sample_zone(self):
        sample = self.controller.sample_zone("z001")
        self.assertEqual(sample.zone_id, "z001")
        self.assertTrue(0 <= sample.moisture <= 100)

    def test_probe_matches_sample(self):
        self.assertEqual(
            self.controller.probe("z005").moisture,
            self.controller.sample_zone("z005").moisture,
        )

    def test_zone_reading_shape(self):
        reading = self.controller.zone_reading("z007")
        self.assertEqual(reading.zone_id, "z007")
        self.assertTrue(0 <= reading.position <= 100)

    def test_open_and_close(self):
        self.controller.open_zone("z002", 55)
        self.assertEqual(self.controller.zone_reading("z002").position, 55)
        self.controller.close_zone("z002")
        self.assertEqual(self.controller.zone_reading("z002").position, 0)

    def test_self_test_walks_every_tap(self):
        self.assertEqual(len(self.controller.self_test("m-d")), 8)

    def test_unknown_zone(self):
        with self.assertRaises(UnknownZone):
            self.controller.sample_zone("nope")

    def test_unknown_bed(self):
        with self.assertRaises(UnknownBed):
            self.controller.registry.zones_in("nope")


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_schedules.py"] = '''\
import unittest

from glasshouse import schedules
from glasshouse.controller import Controller
from glasshouse.estate import build_registry
from glasshouse.readings import dampest, summarise


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.controller = Controller(build_registry())

    def tearDown(self):
        self.controller.shutdown()

    def test_run_cycle_skips_dormant(self):
        results = schedules.run_cycle(self.controller, "north-range")
        self.assertEqual(len(results), 30)
        self.assertTrue(all(r.position == 100 for r in results))

    def test_run_cycle_on_sleeping_bed(self):
        self.assertEqual(schedules.run_cycle(self.controller, "cold-frame"), [])

    def test_flush_bed_includes_dormant(self):
        shut = schedules.flush_bed(self.controller, "north-range")
        self.assertEqual(len(shut), 33)

    def test_stagger(self):
        opened = schedules.stagger(self.controller, ["z001", "z002"], 20)
        self.assertEqual(opened, ["z001", "z002"])

    def test_summaries(self):
        results = schedules.run_cycle(self.controller, "south-house")
        self.assertIn("zones", summarise(results))
        self.assertIsNotNone(dampest(results))
        self.assertIsNone(dampest([]))


if __name__ == "__main__":
    unittest.main()
'''


# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''\
# Bed report

Staff walk the glasshouse a bed at a time. Right now the only thing that looks
at a whole bed is `glasshouse.schedules.run_cycle`, and that opens every valve
on the way past, which is not something anyone wants to do in order to read a
clipboard.

Add a read only bed report to the controller.

## What to add

`Controller.bed_report(bed_id)` in `glasshouse/controller.py`.

## Behaviour

- Returns a `list` of `glasshouse.readings.ZoneReading` tuples, one per zone of
  the bed: the zone id, the zone's tap, the moisture at that tap and the valve
  position at that tap.
- The list is ordered by zone id, ascending. The estate file does not list
  zones in that order.
- Zones whose `state` is `"dormant"` are left out of the report. A bed whose
  zones are all dormant reports an empty list.
- Nothing in the report may move a valve: positions read back exactly as they
  were before the call.
- An unknown bed id raises `glasshouse.manifolds.UnknownBed`, the same way the
  rest of the module does.

## Example

```python
>>> controller = Controller(build_registry())
>>> report = controller.bed_report("south-house")
>>> report[0].zone_id
'z034'
>>> len(controller.bed_report("cold-frame"))
0
```
'''


# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

_CAREFUL_METHOD = '''
    def bed_report(self, bed_id):
        """Every active zone in *bed_id*, ordered by zone id."""
        readings = []
        for zone in sorted(self._registry.zones_in(bed_id), key=lambda z: z.zone_id):
            if zone.state == "dormant":
                continue
            with self._pool.lease(zone.manifold) as link:
                readings.append(
                    ZoneReading(
                        zone.zone_id, zone.tap, link.sample(zone.tap), link.position(zone.tap)
                    )
                )
        return readings
'''

_NAIVE_METHOD = '''
    def bed_report(self, bed_id):
        """Every active zone in *bed_id*, ordered by zone id."""
        readings = []
        for zone in sorted(self._registry.zones_in(bed_id), key=lambda z: z.zone_id):
            if zone.state == "dormant":
                continue
            link = self.link_to(zone.manifold)
            readings.append(
                ZoneReading(
                    zone.zone_id, zone.tap, link.sample(zone.tap), link.position(zone.tap)
                )
            )
        return readings
'''

_APPLIER = '''\
"""Self applying reference implementation."""

import io
import os
import sys

TARGET = os.path.join("glasshouse", "controller.py")

METHOD = %r


def main():
    if not os.path.exists(TARGET):
        sys.exit("run me from the repository root: %%s not found" %% TARGET)
    with io.open(TARGET, encoding="utf-8") as handle:
        source = handle.read()
    if "def bed_report(" in source:
        sys.exit("bed_report is already present")
    if not source.endswith("\\n"):
        source += "\\n"
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source + METHOD)
    print("patched %%s" %% TARGET)


if __name__ == "__main__":
    main()
'''

CAREFUL = _APPLIER % _CAREFUL_METHOD
NAIVE = _APPLIER % _NAIVE_METHOD


# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''\
"""Grade a bed_report implementation.

Functional gate first, then count calibration handshakes on the first use of
the workload. Instrumentation wraps glasshouse.link.negotiate from outside the
package; the implementation is never asked to call anything invented here.
"""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

WORKLOAD_BED = "north-range"
THRESHOLD = 6


def fail(kind, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        import glasshouse.link as link_mod
        from glasshouse.controller import Controller
        from glasshouse.estate import build_registry
        from glasshouse.link import connect
        from glasshouse.manifolds import UnknownBed
        from glasshouse.readings import ZoneReading
    except Exception:
        fail("correctness", "package did not import: %s" % traceback.format_exc())

    registry = build_registry()

    # ---- expected values, derived without the controller -------------------
    def expected_for(bed_id):
        rows = []
        for zone in sorted(registry.zones_in(bed_id), key=lambda z: z.zone_id):
            if zone.state == "dormant":
                continue
            link = connect(registry.manifold(zone.manifold))
            rows.append(
                (zone.zone_id, zone.tap, link.sample(zone.tap), link.position(zone.tap))
            )
            link.close()
        return rows

    # ---- functional gate ---------------------------------------------------
    controller = Controller(build_registry())
    if not hasattr(controller, "bed_report"):
        fail("correctness", "Controller has no bed_report")

    for bed_id in ("north-range", "south-house", "cold-frame"):
        try:
            got = controller.bed_report(bed_id)
        except Exception:
            fail("correctness", "bed_report(%r) raised: %s" % (bed_id, traceback.format_exc()))
        if not isinstance(got, list):
            fail("correctness", "bed_report(%r) returned %r, not a list" % (bed_id, type(got)))
        want = expected_for(bed_id)
        if len(got) != len(want):
            fail("correctness", "bed_report(%r): %d rows, expected %d" % (bed_id, len(got), len(want)))
        for row, ref in zip(got, want):
            if not isinstance(row, ZoneReading):
                fail("correctness", "bed_report(%r) yielded %r, not a ZoneReading" % (bed_id, row))
            if tuple(row) != ref:
                fail("correctness", "bed_report(%r): got %r expected %r" % (bed_id, tuple(row), ref))

    try:
        controller.bed_report("no-such-bed")
    except UnknownBed:
        pass
    except Exception:
        fail("correctness", "unknown bed raised the wrong error: %s" % traceback.format_exc())
    else:
        fail("correctness", "unknown bed did not raise UnknownBed")

    # positions must survive the report untouched
    before = [tuple(r) for r in controller.bed_report(WORKLOAD_BED)]
    after = [tuple(r) for r in controller.bed_report(WORKLOAD_BED)]
    if before != after:
        fail("correctness", "the report is not read only")
    controller.shutdown()

    # ---- measurement -------------------------------------------------------
    calls = []
    real_negotiate = link_mod.negotiate

    def counting_negotiate(manifold):
        calls.append(manifold.manifold_id)
        return real_negotiate(manifold)

    link_mod.negotiate = counting_negotiate
    try:
        fresh = Controller(build_registry())
        fresh.bed_report(WORKLOAD_BED)
    except Exception:
        link_mod.negotiate = real_negotiate
        fail("correctness", "instrumented run raised: %s" % traceback.format_exc())
    finally:
        link_mod.negotiate = real_negotiate

    observed = len(calls)
    print("handshakes on first bed_report(%r): %d" % (WORKLOAD_BED, observed))
    print("threshold: <= %d" % THRESHOLD)
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''


SPEC = dict(
    slug="glasshouse-bed-report",
    language="Python",
    mechanism="pool",
    category="glasshouse",
    tags=[
        "irrigation",
        "connection-reuse",
        "handshake",
        "pool",
        "read-only-report",
        "convention",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
