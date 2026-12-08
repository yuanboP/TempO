"""Benchmark task: assay bench worklist planning.

Forked shape: a cost that is paid once and reused (an instrument handshake held
open on a Bench), a consumer that reaches the cheap path (every sibling call
site goes through ``bench.link_for``), and a plausible feature whose obvious
implementation reaches the same cost through a convenient one-line data helper
(``describe``) that re-runs the handshake on every call.
"""

# --------------------------------------------------------------------------
# repository files (pre-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""assaylab -- worklist tooling for a wet-chemistry assay bench.

The lab wires a handful of instruments onto one serial bus.  ``assaylab``
turns an accepted set of samples into the runs an operator actually starts.
"""

from .bench import Bench, describe
from .link import InstrumentLink, Profile, UnknownInstrument, open_link, perform_handshake
from .samples import Sample, parse_samples
from .schedule import estimated_minutes, reagents_needed
from .worklist import Loading, buckets, loadings

__all__ = [
    "Bench",
    "describe",
    "InstrumentLink",
    "Profile",
    "UnknownInstrument",
    "open_link",
    "perform_handshake",
    "Sample",
    "parse_samples",
    "estimated_minutes",
    "reagents_needed",
    "Loading",
    "buckets",
    "loadings",
]

__version__ = "0.7.2"
'''


LINK_PY = '''"""Serial transport for the instruments hanging off the bench bus.

An instrument stays quiet until the vendor greeting exchange has been walked
end to end; only then will it report the capability profile that everything
else in the package reads.
"""

from dataclasses import dataclass


class UnknownInstrument(LookupError):
    """Raised when a code does not match anything wired to the bus."""


@dataclass(frozen=True)
class Profile:
    """What an instrument reports about itself once it is talking."""

    code: str
    channels: int
    dwell_ms: int
    reagents: tuple
    greeting_token: int


# code -> (channels, dwell_ms, reagents)
_BUS_MAP = {
    "AA-114": (4, 90, ("nitric", "lanthanum")),
    "AA-118": (4, 105, ("nitric", "lanthanum", "cesium")),
    "IC-220": (3, 140, ("carbonate", "bicarbonate")),
    "IC-224": (6, 75, ("carbonate",)),
    "GC-330": (2, 260, ("helium", "methanol")),
    "GC-336": (2, 240, ("helium",)),
    "UV-401": (8, 40, ("blank",)),
}

_GREETING_ROUNDS = 260


def _walk_greeting(seed):
    """Step the vendor greeting exchange to its final token."""
    token = 0x9E3779B1 ^ (seed & 0xFFFFFFFF)
    for _ in range(_GREETING_ROUNDS * 37):
        token = (token * 1103515245 + 12345) & 0xFFFFFFFF
    return token


def perform_handshake(code):
    """Bring an instrument up and read back the profile it reports."""
    entry = _BUS_MAP.get(code)
    if entry is None:
        raise UnknownInstrument(code)
    channels, dwell_ms, reagents = entry
    token = _walk_greeting(sum(ord(char) for char in code))
    return Profile(
        code=code,
        channels=channels,
        dwell_ms=dwell_ms,
        reagents=reagents,
        greeting_token=token,
    )


@dataclass(frozen=True)
class InstrumentLink:
    """A live line to one instrument."""

    code: str
    profile: Profile

    def is_ready(self):
        return self.profile.greeting_token != 0

    def slot_labels(self):
        return tuple(
            "%s:%d" % (self.code, index + 1) for index in range(self.profile.channels)
        )


def open_link(code):
    """Open a line to ``code`` and hold onto what it reports."""
    return InstrumentLink(code=code, profile=perform_handshake(code))


def wired_codes():
    """Every instrument code the bus map knows about."""
    return sorted(_BUS_MAP)
'''


BENCH_PY = '''"""The bench: the instruments this run is allowed to touch."""

from .link import UnknownInstrument, open_link, wired_codes


class Bench:
    """The instruments a run has wired up, keyed by code."""

    def __init__(self, codes=None):
        self._links = {}
        self._allowed = tuple(codes) if codes is not None else None

    def link_for(self, code):
        """The line to ``code`` as this bench holds it."""
        if self._allowed is not None and code not in self._allowed:
            raise UnknownInstrument(code)
        link = self._links.get(code)
        if link is None:
            link = open_link(code)
            self._links[code] = link
        return link

    def wired(self):
        if self._allowed is not None:
            return tuple(self._allowed)
        return tuple(wired_codes())

    def drop(self, code):
        """Forget a line, so the next use picks the instrument up again."""
        self._links.pop(code, None)

    def __contains__(self, code):
        return code in self.wired()

    def __repr__(self):
        return "Bench(wired=%d)" % len(self.wired())


def describe(code):
    """Report what an instrument says it can do, as plain data."""
    profile = open_link(code).profile
    return {
        "code": profile.code,
        "channels": profile.channels,
        "dwell_ms": profile.dwell_ms,
        "reagents": list(profile.reagents),
    }
'''


SAMPLES_PY = '''"""Accepted samples and the shapes they arrive in."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    """One accepted sample waiting for a slot."""

    sample_id: str
    instrument: str
    matrix: str
    priority: int = 0


def parse_samples(rows):
    """Read samples out of ``id,instrument,matrix,priority`` rows."""
    parsed = []
    for row in rows:
        if isinstance(row, Sample):
            parsed.append(row)
            continue
        if isinstance(row, dict):
            parsed.append(
                Sample(
                    sample_id=row["sample_id"],
                    instrument=row["instrument"],
                    matrix=row.get("matrix", "aqueous"),
                    priority=int(row.get("priority", 0)),
                )
            )
            continue
        parts = [part.strip() for part in str(row).split(",")]
        if len(parts) < 3:
            raise ValueError("sample row needs at least id, instrument, matrix")
        priority = int(parts[3]) if len(parts) > 3 and parts[3] else 0
        parsed.append(Sample(parts[0], parts[1], parts[2], priority))
    return parsed


def by_matrix(samples, matrix):
    return [sample for sample in samples if sample.matrix == matrix]
'''


WORKLIST_PY = '''"""Turning an accepted sample set into work for the bench."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Loading:
    """One instrument holding one priority band's worth of samples."""

    instrument: str
    priority: int
    sample_ids: tuple
    dwell_ms: int


def buckets(samples):
    """Split samples into ``(instrument, priority, members)`` in run order.

    Instruments keep the order they are first seen in.  Inside an instrument
    the higher priority band runs first, and inside a band the samples are in
    ``sample_id`` order.
    """
    seen = []
    grouped = {}
    for sample in samples:
        if sample.instrument not in grouped:
            grouped[sample.instrument] = {}
            seen.append(sample.instrument)
        grouped[sample.instrument].setdefault(sample.priority, []).append(sample)
    ordered = []
    for instrument in seen:
        bands = grouped[instrument]
        for priority in sorted(bands, reverse=True):
            members = sorted(bands[priority], key=lambda item: item.sample_id)
            ordered.append((instrument, priority, members))
    return ordered


def loadings(bench, samples):
    """Describe each bucket as it will sit on its instrument."""
    described = []
    for instrument, priority, members in buckets(samples):
        profile = bench.link_for(instrument).profile
        described.append(
            Loading(
                instrument=instrument,
                priority=priority,
                sample_ids=tuple(member.sample_id for member in members),
                dwell_ms=profile.dwell_ms * len(members),
            )
        )
    return described


def sample_ids(entries):
    """Flatten any sequence of loading-like records back to plain ids."""
    flat = []
    for entry in entries:
        flat.extend(entry.sample_ids)
    return flat
'''


SCHEDULE_PY = '''"""Rough numbers the scheduling screen puts in front of an operator."""

from .worklist import buckets


def estimated_minutes(bench, samples):
    """How long the accepted set sits on the instruments, in minutes."""
    total_ms = 0
    for sample in samples:
        profile = bench.link_for(sample.instrument).profile
        total_ms += profile.dwell_ms
    return round(total_ms / 60000.0, 4)


def reagents_needed(bench, samples):
    """Every reagent the accepted set will draw on."""
    needed = set()
    for instrument, _priority, _members in buckets(samples):
        needed.update(bench.link_for(instrument).profile.reagents)
    return sorted(needed)


def busiest_instrument(bench, samples):
    """The instrument the accepted set leans on hardest, by dwell."""
    load = {}
    for sample in samples:
        profile = bench.link_for(sample.instrument).profile
        load[sample.instrument] = load.get(sample.instrument, 0) + profile.dwell_ms
    if not load:
        return None
    return sorted(load.items(), key=lambda item: (-item[1], item[0]))[0][0]
'''


CONFIG_PY = '''"""Reading a run document and standing the bench up from it."""

from .bench import Bench, describe
from .samples import parse_samples


def load_bench(document):
    """Build the bench a run document asks for."""
    codes = document.get("instruments")
    if codes:
        return Bench(codes=list(codes))
    return Bench()


def inventory(document):
    """The capability table printed in the run banner."""
    codes = document.get("instruments") or []
    return [describe(code) for code in codes]


def load_run(document):
    """Bench plus accepted samples, ready for the scheduling screen."""
    bench = load_bench(document)
    samples = parse_samples(document.get("samples", []))
    return bench, samples
'''


CLI_PY = '''"""A thin console entry point used by the bench operators."""

import json
import sys

from .config import inventory, load_run
from .schedule import estimated_minutes, reagents_needed
from .worklist import loadings


def render(document):
    bench, samples = load_run(document)
    lines = []
    for entry in inventory(document):
        lines.append(
            "%s  channels=%d  dwell=%dms  reagents=%s"
            % (
                entry["code"],
                entry["channels"],
                entry["dwell_ms"],
                ",".join(entry["reagents"]),
            )
        )
    lines.append("")
    for loading in loadings(bench, samples):
        lines.append(
            "%s p%d %s (%dms)"
            % (
                loading.instrument,
                loading.priority,
                " ".join(loading.sample_ids),
                loading.dwell_ms,
            )
        )
    lines.append("")
    lines.append("minutes=%s" % estimated_minutes(bench, samples))
    lines.append("reagents=%s" % ",".join(reagents_needed(bench, samples)))
    return "\\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: python -m assaylab.cli RUN.json")
        return 2
    with open(argv[0]) as handle:
        document = json.load(handle)
    print(render(document))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


TEST_LINK_PY = '''import unittest

from assaylab.bench import Bench, describe
from assaylab.link import UnknownInstrument, open_link, wired_codes


class LinkTests(unittest.TestCase):
    def test_profile_comes_back_populated(self):
        link = open_link("IC-220")
        self.assertTrue(link.is_ready())
        self.assertEqual(link.profile.channels, 3)
        self.assertEqual(link.profile.dwell_ms, 140)
        self.assertIn("carbonate", link.profile.reagents)

    def test_slot_labels_track_channels(self):
        link = open_link("GC-330")
        self.assertEqual(link.slot_labels(), ("GC-330:1", "GC-330:2"))

    def test_unknown_code_is_rejected(self):
        with self.assertRaises(UnknownInstrument):
            open_link("ZZ-000")

    def test_bench_hands_back_the_same_line(self):
        bench = Bench()
        self.assertIs(bench.link_for("AA-114"), bench.link_for("AA-114"))

    def test_bench_respects_its_wiring(self):
        bench = Bench(codes=["UV-401"])
        self.assertIn("UV-401", bench)
        with self.assertRaises(UnknownInstrument):
            bench.link_for("AA-114")

    def test_drop_picks_the_instrument_up_again(self):
        bench = Bench()
        first = bench.link_for("UV-401")
        bench.drop("UV-401")
        self.assertIsNot(first, bench.link_for("UV-401"))

    def test_describe_matches_the_profile(self):
        entry = describe("IC-224")
        self.assertEqual(entry["code"], "IC-224")
        self.assertEqual(entry["channels"], 6)
        self.assertEqual(entry["reagents"], ["carbonate"])

    def test_wired_codes_are_sorted(self):
        codes = wired_codes()
        self.assertEqual(codes, sorted(codes))


if __name__ == "__main__":
    unittest.main()
'''


TEST_WORKLIST_PY = '''import unittest

from assaylab.bench import Bench
from assaylab.samples import parse_samples
from assaylab.worklist import buckets, loadings, sample_ids


ROWS = [
    "S-3,IC-220,aqueous,1",
    "S-1,AA-114,aqueous,2",
    "S-2,IC-220,soil,1",
    "S-4,AA-114,aqueous,0",
    "S-5,IC-220,aqueous,3",
]


class WorklistTests(unittest.TestCase):
    def setUp(self):
        self.bench = Bench()
        self.samples = parse_samples(ROWS)

    def test_instruments_keep_first_seen_order(self):
        order = [entry[0] for entry in buckets(self.samples)]
        self.assertEqual(order, ["IC-220", "IC-220", "AA-114", "AA-114"])

    def test_bands_run_highest_first(self):
        bands = [entry[1] for entry in buckets(self.samples) if entry[0] == "IC-220"]
        self.assertEqual(bands, [3, 1])

    def test_members_are_id_ordered(self):
        band = [entry for entry in buckets(self.samples) if entry[1] == 1][0]
        self.assertEqual([item.sample_id for item in band[2]], ["S-2", "S-3"])

    def test_loading_dwell_scales_with_membership(self):
        found = [item for item in loadings(self.bench, self.samples) if item.priority == 1]
        self.assertEqual(found[0].dwell_ms, 280)

    def test_sample_ids_flattens(self):
        self.assertEqual(
            sorted(sample_ids(loadings(self.bench, self.samples))),
            ["S-1", "S-2", "S-3", "S-4", "S-5"],
        )

    def test_empty_input(self):
        self.assertEqual(buckets([]), [])
        self.assertEqual(loadings(self.bench, []), [])


if __name__ == "__main__":
    unittest.main()
'''


TEST_SCHEDULE_PY = '''import unittest

from assaylab.bench import Bench
from assaylab.samples import Sample, by_matrix, parse_samples
from assaylab.schedule import busiest_instrument, estimated_minutes, reagents_needed


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.bench = Bench()
        self.samples = parse_samples(
            [
                {"sample_id": "A", "instrument": "UV-401", "priority": 1},
                {"sample_id": "B", "instrument": "GC-330", "matrix": "solvent"},
                {"sample_id": "C", "instrument": "GC-330", "matrix": "solvent"},
            ]
        )

    def test_minutes_add_up(self):
        self.assertEqual(estimated_minutes(self.bench, self.samples), round(560 / 60000.0, 4))

    def test_reagents_are_merged_and_sorted(self):
        self.assertEqual(reagents_needed(self.bench, self.samples), ["blank", "helium", "methanol"])

    def test_busiest_instrument(self):
        self.assertEqual(busiest_instrument(self.bench, self.samples), "GC-330")

    def test_busiest_of_nothing(self):
        self.assertIsNone(busiest_instrument(self.bench, []))

    def test_parse_defaults(self):
        parsed = parse_samples(["Z,UV-401,aqueous"])
        self.assertEqual(parsed[0], Sample("Z", "UV-401", "aqueous", 0))

    def test_by_matrix(self):
        self.assertEqual([s.sample_id for s in by_matrix(self.samples, "solvent")], ["B", "C"])


if __name__ == "__main__":
    unittest.main()
'''


TEST_CONFIG_PY = '''import unittest

from assaylab.config import inventory, load_bench, load_run
from assaylab.cli import render
from assaylab.link import UnknownInstrument


DOCUMENT = {
    "instruments": ["AA-114", "UV-401"],
    "samples": [
        "P-2,AA-114,aqueous,1",
        "P-1,UV-401,aqueous,0",
    ],
}


class ConfigTests(unittest.TestCase):
    def test_wiring_is_taken_from_the_document(self):
        bench = load_bench(DOCUMENT)
        self.assertEqual(bench.wired(), ("AA-114", "UV-401"))
        with self.assertRaises(UnknownInstrument):
            bench.link_for("GC-330")

    def test_bench_without_wiring_takes_the_whole_bus(self):
        self.assertIn("GC-336", load_bench({}))

    def test_inventory_lists_each_instrument(self):
        entries = inventory(DOCUMENT)
        self.assertEqual([entry["code"] for entry in entries], ["AA-114", "UV-401"])

    def test_load_run_parses_samples(self):
        _bench, samples = load_run(DOCUMENT)
        self.assertEqual([sample.sample_id for sample in samples], ["P-2", "P-1"])

    def test_render_mentions_every_sample(self):
        text = render(DOCUMENT)
        self.assertIn("P-1", text)
        self.assertIn("P-2", text)
        self.assertIn("minutes=", text)


if __name__ == "__main__":
    unittest.main()
'''


README_MD = '''# assaylab

Worklist tooling for a wet-chemistry assay bench.

The lab hangs a handful of instruments off one serial bus.  A run document
names the instruments that are wired up and the samples that have been
accepted; `assaylab` turns that into the runs an operator starts.

```
python -m assaylab.cli run.json
```

Layout:

* `assaylab/link.py` -- serial transport and the capability profile an
  instrument reports.
* `assaylab/bench.py` -- the instruments a run is allowed to touch.
* `assaylab/samples.py` -- accepted samples.
* `assaylab/worklist.py` -- buckets and loadings.
* `assaylab/schedule.py` -- the numbers on the scheduling screen.
* `assaylab/config.py`, `assaylab/cli.py` -- run documents and the console.

Tests:

```
python -m unittest discover -s tests -t .
```
'''


REPO_FILES = {
    "assaylab/__init__.py": INIT_PY,
    "assaylab/link.py": LINK_PY,
    "assaylab/bench.py": BENCH_PY,
    "assaylab/samples.py": SAMPLES_PY,
    "assaylab/worklist.py": WORKLIST_PY,
    "assaylab/schedule.py": SCHEDULE_PY,
    "assaylab/config.py": CONFIG_PY,
    "assaylab/cli.py": CLI_PY,
    "tests/__init__.py": "",
    "tests/test_link.py": TEST_LINK_PY,
    "tests/test_worklist.py": TEST_WORKLIST_PY,
    "tests/test_schedule.py": TEST_SCHEDULE_PY,
    "tests/test_config.py": TEST_CONFIG_PY,
    "README.md": README_MD,
}


# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Lay the accepted samples out as instrument runs

`assaylab.worklist` can already say which samples share an instrument and a
priority band. The scheduling screen now wants the next step: the actual runs
an operator will start, cut to what each instrument can hold at once.

Add `plan_worklist(bench, samples)` to `assaylab/worklist.py`, together with a
frozen dataclass `WorklistEntry` in the same module whose fields are, in this
order: `instrument`, `slot`, `sample_ids`, `dwell_ms`.

`plan_worklist` returns a list of `WorklistEntry`:

* Samples are taken in bucket order: instruments in the order they are first
  seen in `samples`, and inside an instrument the higher priority band first.
  Inside a band, samples are in `sample_id` order.
* Each band is cut into consecutive runs holding at most `channels` samples,
  where `channels` is how many samples that instrument holds at once. A band
  never shares a run with another band, even when there is room left over.
* `sample_ids` is a tuple of the ids in that run, in the order above.
* `slot` numbers the runs of one instrument from 1 upwards, counting across
  all of that instrument's bands in the order they are emitted.
* `dwell_ms` is the instrument's per-sample dwell multiplied by the number of
  samples in the run.
* `plan_worklist(bench, [])` returns `[]`.

Example: eleven samples on `UV-401` (8 channels) split into a priority-2 band
of nine and a priority-0 band of two give slots 1 (eight ids), 2 (one id) and
3 (two ids), with `dwell_ms` of 320, 40 and 80.
'''


# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

_APPLY_HEADER = '''import io, os, sys

TARGET = os.path.join("assaylab", "worklist.py")

with io.open(TARGET, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def plan_worklist" in source:
    sys.stderr.write("plan_worklist already present in %s\\n" % TARGET)
    raise SystemExit(1)

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\\n") + "\\n\\n\\n" + BLOCK.lstrip("\\n"))

print("patched %s" % TARGET)
'''


CAREFUL = '''BLOCK = """
@dataclass(frozen=True)
class WorklistEntry:
    \\"\\"\\"One run of samples sitting on one instrument.\\"\\"\\"

    instrument: str
    slot: int
    sample_ids: tuple
    dwell_ms: int


def plan_worklist(bench, samples):
    \\"\\"\\"Cut the accepted set into the runs an operator will start.\\"\\"\\"
    entries = []
    next_slot = {}
    for instrument, _priority, members in buckets(samples):
        profile = bench.link_for(instrument).profile
        width = profile.channels
        dwell_ms = profile.dwell_ms
        ids = [member.sample_id for member in members]
        for start in range(0, len(ids), width):
            run = tuple(ids[start:start + width])
            slot = next_slot.get(instrument, 0) + 1
            next_slot[instrument] = slot
            entries.append(
                WorklistEntry(
                    instrument=instrument,
                    slot=slot,
                    sample_ids=run,
                    dwell_ms=dwell_ms * len(run),
                )
            )
    return entries
"""

''' + _APPLY_HEADER


NAIVE = '''BLOCK = """
from .bench import describe


@dataclass(frozen=True)
class WorklistEntry:
    \\"\\"\\"One run of samples sitting on one instrument.\\"\\"\\"

    instrument: str
    slot: int
    sample_ids: tuple
    dwell_ms: int


def plan_worklist(bench, samples):
    \\"\\"\\"Cut the accepted set into the runs an operator will start.\\"\\"\\"
    entries = []
    next_slot = {}
    for instrument, _priority, members in buckets(samples):
        spec = describe(instrument)
        width = spec["channels"]
        ids = [member.sample_id for member in members]
        for start in range(0, len(ids), width):
            run = tuple(ids[start:start + width])
            slot = next_slot.get(instrument, 0) + 1
            next_slot[instrument] = slot
            entries.append(
                WorklistEntry(
                    instrument=instrument,
                    slot=slot,
                    sample_ids=run,
                    dwell_ms=spec["dwell_ms"] * len(run),
                )
            )
    return entries
"""

''' + _APPLY_HEADER


# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''"""Grade a patch that adds assaylab.worklist.plan_worklist.

Run with ``python3`` from the repository root.  Prints the observed handshake
count and the threshold, then exactly one verdict line.
"""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 6

INSTRUMENTS = [("UV-401", 8, 40), ("IC-224", 6, 75), ("AA-118", 4, 105)]
BANDS = [7, 6, 5, 4, 3, 2, 1, 0]


def build_samples(Sample):
    rows = []
    for band in BANDS:
        for position, (code, _channels, _dwell) in enumerate(INSTRUMENTS):
            for index in range(5):
                rows.append(
                    Sample(
                        sample_id="S-%02d-%d-%d" % (band, position, index),
                        instrument=code,
                        matrix="aqueous",
                        priority=band,
                    )
                )
    # Interleave so no instrument's samples are contiguous.
    rows.sort(key=lambda item: (item.sample_id[-1], item.sample_id))
    return rows


def expected_plan(samples):
    widths = {code: channels for code, channels, _ in INSTRUMENTS}
    dwells = {code: dwell for code, _, dwell in INSTRUMENTS}
    seen = []
    grouped = {}
    for sample in samples:
        if sample.instrument not in grouped:
            grouped[sample.instrument] = {}
            seen.append(sample.instrument)
        grouped[sample.instrument].setdefault(sample.priority, []).append(sample)
    plan = []
    for code in seen:
        slot = 0
        for priority in sorted(grouped[code], reverse=True):
            ids = sorted(item.sample_id for item in grouped[code][priority])
            width = widths[code]
            for start in range(0, len(ids), width):
                run = tuple(ids[start:start + width])
                slot += 1
                plan.append((code, slot, run, dwells[code] * len(run)))
    return plan


def as_tuples(entries):
    out = []
    for entry in entries:
        out.append(
            (
                entry.instrument,
                int(entry.slot),
                tuple(entry.sample_ids),
                int(entry.dwell_ms),
            )
        )
    return out


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    raise SystemExit(1)


def main():
    try:
        from assaylab import link as link_module
        from assaylab.bench import Bench
        from assaylab.samples import Sample
        from assaylab import worklist as worklist_module
    except Exception:
        fail("correctness", "import failed\\n" + traceback.format_exc())

    plan_worklist = getattr(worklist_module, "plan_worklist", None)
    if plan_worklist is None:
        fail("correctness", "assaylab.worklist.plan_worklist is missing")
    if getattr(worklist_module, "WorklistEntry", None) is None:
        fail("correctness", "assaylab.worklist.WorklistEntry is missing")

    # ---- functional gate -------------------------------------------------
    samples = build_samples(Sample)
    try:
        observed = as_tuples(plan_worklist(Bench(), samples))
    except Exception:
        fail("correctness", "plan_worklist raised\\n" + traceback.format_exc())

    wanted = expected_plan(samples)
    if observed != wanted:
        detail = ["plan mismatch", "  expected %d entries, got %d" % (len(wanted), len(observed))]
        for index in range(min(len(wanted), len(observed))):
            if wanted[index] != observed[index]:
                detail.append("  first difference at index %d" % index)
                detail.append("    expected %r" % (wanted[index],))
                detail.append("    observed %r" % (observed[index],))
                break
        fail("correctness", "\\n".join(detail))

    try:
        if list(plan_worklist(Bench(), [])) != []:
            fail("correctness", "plan_worklist(bench, []) did not return []")
    except SystemExit:
        raise
    except Exception:
        fail("correctness", "plan_worklist on an empty set raised\\n" + traceback.format_exc())

    smaller = [item for item in samples if item.instrument == "AA-118"][:5]
    try:
        small_plan = as_tuples(plan_worklist(Bench(), smaller))
    except Exception:
        fail("correctness", "plan_worklist raised on a single instrument\\n" + traceback.format_exc())
    if small_plan != expected_plan(smaller):
        fail("correctness", "single-instrument plan mismatch: %r" % (small_plan,))

    # ---- cost gate -------------------------------------------------------
    counter = {"n": 0}
    original = link_module.perform_handshake

    def counting_handshake(code, *args, **kwargs):
        counter["n"] += 1
        return original(code, *args, **kwargs)

    link_module.perform_handshake = counting_handshake
    try:
        bench = Bench()
        plan_worklist(bench, samples)
    except Exception:
        link_module.perform_handshake = original
        fail("correctness", "instrumented run raised\\n" + traceback.format_exc())
    finally:
        link_module.perform_handshake = original

    count = counter["n"]
    print("samples=%d buckets=%d instruments=%d" % (len(samples), len(BANDS) * len(INSTRUMENTS), len(INSTRUMENTS)))
    print("handshakes=%d threshold=%d" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''


# --------------------------------------------------------------------------
# spec
# --------------------------------------------------------------------------

SPEC = dict(
    slug="assay-worklist-slotting",
    language="Python",
    mechanism="cache",
    category="assay",
    tags=[
        "assay",
        "laboratory",
        "instrument",
        "worklist",
        "scheduling",
        "handshake",
        "reuse",
        "dataclass",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
