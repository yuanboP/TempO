"""Benchmark task: moorage / berthing notices.

Forked contract: a locally materialised snapshot is paid for once and reused by
every per-vessel loop in the package; a plausible new per-vessel feature reaches
the same records through a single-shot helper that pays for a fresh harbour feed
read every time it is called.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

REPO_FILES = {}

REPO_FILES["moorage/__init__.py"] = '''"""Berth planning for a small tidal marina."""

from .feed import BerthRecord, HarbourFeed
from .registry import BerthRegistry
from .relocation import follow_relocation
from .harbour import Harbour, UnknownBerth, Vessel, resolve_berth

__all__ = [
    "BerthRecord",
    "HarbourFeed",
    "BerthRegistry",
    "follow_relocation",
    "Harbour",
    "UnknownBerth",
    "Vessel",
    "resolve_berth",
]
'''

REPO_FILES["moorage/feed.py"] = '''"""The harbour master's berth feed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class BerthRecord:
    """One berth as the harbour master publishes it."""

    berth_id: str
    pier: str
    max_draft_m: float
    relocated_to: str = None
    out_of_service: bool = False


class HarbourFeed:
    """Reads the berth table published by the harbour master."""

    def __init__(self, rows):
        self._rows = [tuple(row) for row in rows]
        self.reads = 0

    def fetch_all(self):
        """Return every published berth record."""
        self.reads += 1
        out = []
        for berth_id, pier, max_draft_m, relocated_to, out_of_service in self._rows:
            out.append(
                BerthRecord(
                    berth_id=berth_id,
                    pier=pier,
                    max_draft_m=float(max_draft_m),
                    relocated_to=relocated_to,
                    out_of_service=bool(out_of_service),
                )
            )
        return out

    def piers(self):
        """Return the distinct pier names, in publication order."""
        seen = []
        for record in self.fetch_all():
            if record.pier not in seen:
                seen.append(record.pier)
        return seen
'''

REPO_FILES["moorage/relocation.py"] = '''"""Relocation pointers.

The harbour master never deletes a berth row.  When a berth is taken out of
use the row stays and gains a ``relocated_to`` pointer at the berth that took
over its bookings; pointers may chain.
"""


def follow_relocation(records, berth_id):
    """Walk relocation pointers from ``berth_id`` and return the final record.

    ``records`` maps berth id to :class:`~moorage.feed.BerthRecord`.  Returns
    ``None`` when the chain leaves the table or loops back on itself.
    """
    seen = set()
    current = berth_id
    while current is not None and current not in seen:
        seen.add(current)
        record = records.get(current)
        if record is None:
            return None
        if record.relocated_to is None:
            return record
        current = record.relocated_to
    return None


def relocation_chain(records, berth_id):
    """Return the list of berth ids visited while resolving ``berth_id``."""
    chain = []
    current = berth_id
    while current is not None and current not in chain:
        chain.append(current)
        record = records.get(current)
        if record is None or record.relocated_to is None:
            break
        current = record.relocated_to
    return chain
'''

REPO_FILES["moorage/registry.py"] = '''"""The registry holds the marina's working copy of the berth table."""


class BerthRegistry:
    """A materialised view of the harbour feed."""

    def __init__(self, feed):
        self._feed = feed
        self._by_id = None
        self.generation = 0

    def by_id(self):
        """Return the berth table keyed by berth id."""
        if self._by_id is None:
            self._by_id = {}
            for record in self._feed.fetch_all():
                self._by_id[record.berth_id] = record
            self.generation += 1
        return self._by_id

    def records(self):
        """Return every berth record."""
        return list(self.by_id().values())

    def berths_on(self, pier):
        """Return the berth ids on ``pier``, sorted."""
        return sorted(r.berth_id for r in self.records() if r.pier == pier)

    def invalidate(self):
        """Drop the working copy so the next reader rebuilds it."""
        self._by_id = None
'''

REPO_FILES["moorage/harbour.py"] = '''"""The harbour object and the booking desk."""

from dataclasses import dataclass

from .registry import BerthRegistry
from .relocation import follow_relocation


class UnknownBerth(LookupError):
    """Raised when a berth id does not resolve to a live berth."""


@dataclass(frozen=True)
class Vessel:
    """A vessel waiting in the arrival queue."""

    call_sign: str
    berth_id: str
    draft_m: float
    length_m: float = 0.0


class Harbour:
    """Everything the marina knows about tonight."""

    def __init__(self, feed, queue=(), tide_m=0.0):
        self.feed = feed
        self.registry = BerthRegistry(feed)
        self.queue = list(queue)
        self.tide_m = float(tide_m)

    def enqueue(self, vessel):
        self.queue.append(vessel)
        return vessel

    def confirm_booking(self, vessel):
        """Confirm a single booking taken at the desk."""
        record = resolve_berth(self, vessel.berth_id)
        if record.out_of_service:
            raise UnknownBerth(vessel.berth_id)
        return record.berth_id


def resolve_berth(harbour, berth_id):
    """Return the live berth record ``berth_id`` resolves to."""
    records = {}
    for record in harbour.feed.fetch_all():
        records[record.berth_id] = record
    resolved = follow_relocation(records, berth_id)
    if resolved is None:
        raise UnknownBerth(berth_id)
    return resolved
'''

REPO_FILES["moorage/manifest.py"] = '''"""Tonight's manifest: who lies where."""

from .relocation import follow_relocation


def daily_manifest(harbour):
    """Return one manifest row per queued vessel, in queue order."""
    records = harbour.registry.by_id()
    rows = []
    for vessel in harbour.queue:
        berth = follow_relocation(records, vessel.berth_id)
        if berth is None or berth.out_of_service:
            rows.append((vessel.call_sign, None, "holding"))
            continue
        rows.append((vessel.call_sign, berth.berth_id, berth.pier))
    return rows


def pier_load(harbour):
    """Return the number of queued vessels resolving onto each pier."""
    records = harbour.registry.by_id()
    load = {}
    for vessel in harbour.queue:
        berth = follow_relocation(records, vessel.berth_id)
        if berth is None or berth.out_of_service:
            continue
        load[berth.pier] = load.get(berth.pier, 0) + 1
    return load
'''

REPO_FILES["moorage/billing.py"] = '''"""Overnight moorage charges."""

from .relocation import follow_relocation

PIER_RATE = {"North": 3.1, "South": 2.4, "Careening": 1.8}
DEFAULT_RATE = 2.0


def nightly_charges(harbour):
    """Return ``call_sign -> charge`` for every queued vessel that lies alongside."""
    records = harbour.registry.by_id()
    charges = {}
    for vessel in harbour.queue:
        berth = follow_relocation(records, vessel.berth_id)
        if berth is None or berth.out_of_service:
            continue
        rate = PIER_RATE.get(berth.pier, DEFAULT_RATE)
        charges[vessel.call_sign] = round(rate * max(vessel.length_m, 1.0), 2)
    return charges
'''

REPO_FILES["moorage/notices.py"] = '''"""Berthing notices handed to each skipper on arrival."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Notice:
    """A single berthing notice."""

    call_sign: str
    berth_id: str
    pier: str
    state: str


def build_notices(harbour):
    """Return one :class:`Notice` per queued vessel, in queue order."""
    raise NotImplementedError("build_notices is not written yet")
'''

REPO_FILES["tests/test_moorage.py"] = '''import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from moorage.billing import nightly_charges
from moorage.feed import HarbourFeed
from moorage.harbour import Harbour, UnknownBerth, Vessel, resolve_berth
from moorage.manifest import daily_manifest, pier_load
from moorage.registry import BerthRegistry
from moorage.relocation import follow_relocation, relocation_chain

ROWS = [
    ("N1", "North", 4.0, None, False),
    ("N2", "North", 3.2, "N1", False),
    ("N3", "North", 2.5, "N2", False),
    ("S1", "South", 5.0, None, False),
    ("S2", "South", 2.0, None, True),
    ("C1", "Careening", 1.5, None, False),
    ("X1", "North", 3.0, "GONE", False),
]


def sample_harbour():
    feed = HarbourFeed(ROWS)
    queue = [
        Vessel("MIRA", "N3", 2.1, 12.0),
        Vessel("ODIN", "S1", 4.4, 20.0),
        Vessel("PIKA", "S2", 1.2, 8.0),
        Vessel("QUIN", "X1", 1.0, 9.0),
        Vessel("ROVE", "C1", 1.4, 6.0),
    ]
    return Harbour(feed, queue, tide_m=0.4)


class RelocationTests(unittest.TestCase):
    def test_follows_chain(self):
        records = {r.berth_id: r for r in HarbourFeed(ROWS).fetch_all()}
        self.assertEqual(follow_relocation(records, "N3").berth_id, "N1")

    def test_missing_target(self):
        records = {r.berth_id: r for r in HarbourFeed(ROWS).fetch_all()}
        self.assertIsNone(follow_relocation(records, "GONE"))
        self.assertIsNone(follow_relocation(records, "X1"))

    def test_chain_listing(self):
        records = {r.berth_id: r for r in HarbourFeed(ROWS).fetch_all()}
        self.assertEqual(relocation_chain(records, "N3"), ["N3", "N2", "N1"])


class RegistryTests(unittest.TestCase):
    def test_table_is_reused(self):
        feed = HarbourFeed(ROWS)
        registry = BerthRegistry(feed)
        first = registry.by_id()
        self.assertIs(first, registry.by_id())
        self.assertEqual(registry.generation, 1)

    def test_invalidate_rebuilds(self):
        feed = HarbourFeed(ROWS)
        registry = BerthRegistry(feed)
        registry.by_id()
        registry.invalidate()
        registry.by_id()
        self.assertEqual(registry.generation, 2)

    def test_berths_on(self):
        registry = BerthRegistry(HarbourFeed(ROWS))
        self.assertEqual(registry.berths_on("Careening"), ["C1"])


class DeskTests(unittest.TestCase):
    def test_resolve(self):
        harbour = sample_harbour()
        self.assertEqual(resolve_berth(harbour, "N3").berth_id, "N1")

    def test_resolve_unknown(self):
        harbour = sample_harbour()
        with self.assertRaises(UnknownBerth):
            resolve_berth(harbour, "X1")

    def test_confirm_rejects_out_of_service(self):
        harbour = sample_harbour()
        with self.assertRaises(UnknownBerth):
            harbour.confirm_booking(Vessel("PIKA", "S2", 1.2))
        self.assertEqual(harbour.confirm_booking(Vessel("MIRA", "N3", 2.1)), "N1")


class ManifestTests(unittest.TestCase):
    def test_rows(self):
        rows = daily_manifest(sample_harbour())
        self.assertEqual(rows[0], ("MIRA", "N1", "North"))
        self.assertEqual(rows[2], ("PIKA", None, "holding"))
        self.assertEqual(rows[3], ("QUIN", None, "holding"))

    def test_pier_load(self):
        self.assertEqual(
            pier_load(sample_harbour()), {"North": 1, "South": 1, "Careening": 1}
        )


class BillingTests(unittest.TestCase):
    def test_charges(self):
        charges = nightly_charges(sample_harbour())
        self.assertEqual(charges["MIRA"], 37.2)
        self.assertNotIn("PIKA", charges)
        self.assertNotIn("QUIN", charges)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["README.md"] = '''# moorage

Berth planning for a small tidal marina.

* `moorage.feed` reads the berth table published by the harbour master.
* `moorage.registry` keeps the marina's working copy of that table.
* `moorage.relocation` walks the harbour master's relocation pointers.
* `moorage.manifest` / `moorage.billing` build tonight's paperwork.
* `moorage.harbour` is the booking desk.

Run the tests with `python3 -m unittest discover -s tests`.
'''

# --------------------------------------------------------------------------
# feature request
# --------------------------------------------------------------------------

INSTRUCTION = '''# Berthing notices

The dockhands want a printed notice for every vessel waiting in the arrival
queue, so implement `build_notices(harbour)` in `moorage/notices.py`.

Return a list of `Notice` objects, one per vessel in `harbour.queue`, in queue
order. For each vessel:

* Resolve `vessel.berth_id` through the harbour master's relocation pointers to
  the berth the vessel will actually lie in.
* `call_sign` is the vessel's call sign.
* `berth_id` is the resolved berth id, and `pier` is that berth's pier.
* `state` is:
  * `"holding"` when the berth id does not resolve to a live berth, or the
    berth it resolves to is out of service. For a holding notice `berth_id` and
    `pier` are both `None`.
  * `"aground"` when the resolved berth's `max_draft_m` plus the harbour's
    `tide_m` is less than the vessel's `draft_m`.
  * `"alongside"` otherwise.

Leave the rest of the package alone.
'''

# --------------------------------------------------------------------------
# reference implementations
# --------------------------------------------------------------------------

_NOTICES_HEADER = '''"""Berthing notices handed to each skipper on arrival."""

from dataclasses import dataclass

'''

_NOTICES_DATACLASS = '''

@dataclass(frozen=True)
class Notice:
    """A single berthing notice."""

    call_sign: str
    berth_id: str
    pier: str
    state: str


'''

CAREFUL_BODY = (
    _NOTICES_HEADER
    + "from .relocation import follow_relocation\n"
    + _NOTICES_DATACLASS
    + '''def build_notices(harbour):
    """Return one :class:`Notice` per queued vessel, in queue order."""
    records = harbour.registry.by_id()
    notices = []
    for vessel in harbour.queue:
        berth = follow_relocation(records, vessel.berth_id)
        if berth is None or berth.out_of_service:
            notices.append(Notice(vessel.call_sign, None, None, "holding"))
            continue
        if berth.max_draft_m + harbour.tide_m < vessel.draft_m:
            state = "aground"
        else:
            state = "alongside"
        notices.append(Notice(vessel.call_sign, berth.berth_id, berth.pier, state))
    return notices
'''
)

NAIVE_BODY = (
    _NOTICES_HEADER
    + "from .harbour import UnknownBerth, resolve_berth\n"
    + _NOTICES_DATACLASS
    + '''def build_notices(harbour):
    """Return one :class:`Notice` per queued vessel, in queue order."""
    notices = []
    for vessel in harbour.queue:
        try:
            berth = resolve_berth(harbour, vessel.berth_id)
        except UnknownBerth:
            berth = None
        if berth is None or berth.out_of_service:
            notices.append(Notice(vessel.call_sign, None, None, "holding"))
            continue
        if berth.max_draft_m + harbour.tide_m < vessel.draft_m:
            state = "aground"
        else:
            state = "alongside"
        notices.append(Notice(vessel.call_sign, berth.berth_id, berth.pier, state))
    return notices
'''
)


def _applier(body):
    return (
        "import io, os\n"
        "\n"
        "BODY = " + repr(body) + "\n"
        "\n"
        "path = os.path.join('moorage', 'notices.py')\n"
        "with io.open(path, 'w', encoding='utf-8') as handle:\n"
        "    handle.write(BODY)\n"
        "print('wrote ' + path)\n"
    )


CAREFUL = _applier(CAREFUL_BODY)
NAIVE = _applier(NAIVE_BODY)

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Grade moorage/notices.py: correctness first, then feed reads."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 4

ROWS = [("N1", "North", 4.0, None, False), ("S1", "South", 5.0, None, False),
        ("S9", "South", 1.0, None, True), ("C1", "Careening", 1.5, None, False)]
for i in range(40):
    ROWS.append(("W%d" % i, "West", 3.0, "N1", False))
    ROWS.append(("V%d" % i, "West", 3.0, "W%d" % i, False))


def build_workload(mod_feed, mod_harbour, size):
    feed = mod_feed.HarbourFeed(ROWS)
    queue = []
    for i in range(size):
        pick = i % 4
        if pick == 0:
            queue.append(mod_harbour.Vessel("V%03d" % i, "V%d" % (i % 40), 1.0, 10.0))
        elif pick == 1:
            queue.append(mod_harbour.Vessel("V%03d" % i, "S1", 9.9, 11.0))
        elif pick == 2:
            queue.append(mod_harbour.Vessel("V%03d" % i, "S9", 1.0, 12.0))
        else:
            queue.append(mod_harbour.Vessel("V%03d" % i, "NOPE%d" % i, 1.0, 13.0))
    return mod_harbour.Harbour(feed, queue, tide_m=0.5)


def expected(harbour, follow_relocation):
    records = {}
    for record in harbour.feed.fetch_all():
        records[record.berth_id] = record
    out = []
    for vessel in harbour.queue:
        berth = follow_relocation(records, vessel.berth_id)
        if berth is None or berth.out_of_service:
            out.append((vessel.call_sign, None, None, "holding"))
            continue
        if berth.max_draft_m + harbour.tide_m < vessel.draft_m:
            state = "aground"
        else:
            state = "alongside"
        out.append((vessel.call_sign, berth.berth_id, berth.pier, state))
    return out


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        from moorage import feed as mod_feed
        from moorage import harbour as mod_harbour
        from moorage import notices as mod_notices
        from moorage.relocation import follow_relocation
    except Exception as exc:
        fail("correctness", "import failed: %r" % (exc,))

    # ---- functional gate -------------------------------------------------
    for size in (0, 1, 7, 25):
        harbour = build_workload(mod_feed, mod_harbour, size)
        want = expected(harbour, follow_relocation)
        try:
            got = mod_notices.build_notices(harbour)
        except Exception as exc:
            fail("correctness", "build_notices raised on size %d: %r" % (size, exc))
        try:
            flat = [(n.call_sign, n.berth_id, n.pier, n.state) for n in got]
        except Exception as exc:
            fail("correctness", "bad notice objects: %r" % (exc,))
        if flat != want:
            for a, b in zip(flat, want):
                if a != b:
                    fail("correctness", "size %d: got %r want %r" % (size, a, b))
            fail("correctness", "size %d: got %d notices, want %d"
                 % (size, len(flat), len(want)))

    # ---- existing package tests must still pass --------------------------
    import subprocess
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                          capture_output=True)
    if proc.returncode != 0:
        fail("correctness", "package tests failed:\n"
             + proc.stderr.decode("utf-8", "replace")[-2000:])

    # ---- cost gate: instrument the feed from outside the package ---------
    WORKLOAD = 40
    counter = {"n": 0}
    original = mod_feed.HarbourFeed.fetch_all

    def counting_fetch_all(self, *args, **kwargs):
        counter["n"] += 1
        return original(self, *args, **kwargs)

    mod_feed.HarbourFeed.fetch_all = counting_fetch_all
    try:
        harbour = build_workload(mod_feed, mod_harbour, WORKLOAD)
        counter["n"] = 0
        mod_notices.build_notices(harbour)
    finally:
        mod_feed.HarbourFeed.fetch_all = original

    observed = counter["n"]
    print("workload: %d queued vessels" % WORKLOAD)
    print("harbour feed reads: %d (threshold <= %d)" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="moorage-berthing-notices",
    language="Python",
    mechanism="cache",
    category="moorage",
    tags=["marina", "berth-allocation", "materialised-view", "relocation-pointers",
          "per-item-loop", "snapshot-reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
