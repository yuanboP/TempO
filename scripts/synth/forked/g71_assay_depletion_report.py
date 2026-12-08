"""Benchmark task: assay-depletion-report."""

# --------------------------------------------------------------------------
# repository files (pre-change)
# --------------------------------------------------------------------------

INIT_PY = r'''"""benchtop -- driver stack for the RX-4 bench analyzer."""

from .link import InstrumentLink, LinkError
from .plate import Plate, Well

__all__ = ["InstrumentLink", "LinkError", "Plate", "Well"]
__version__ = "2.6.1"
'''

REGISTERS_PY = r'''"""Address map for the RX-4 channel bus.

Wells live in a rectangular block; status words live below it.
"""

WELL_BASE = 0x0400
ROW_STRIDE = 0x0020
STATUS_BASE = 0x0100
STATUS_COUNT = 8


def well_address(row, col):
    """Bus address of the photometer channel behind one well."""
    if row < 0 or col < 0:
        raise ValueError("row and col must be non-negative")
    if col >= ROW_STRIDE:
        raise ValueError("column %d falls outside the row stride" % col)
    return WELL_BASE + row * ROW_STRIDE + col


def status_address(index):
    """Bus address of one of the head's status words."""
    if not 0 <= index < STATUS_COUNT:
        raise ValueError("status index %d out of range" % index)
    return STATUS_BASE + index


def is_well_address(address):
    return address >= WELL_BASE
'''

LINK_PY = r'''"""Framed transport to the analyzer head.

The head answers one frame at a time; a frame carries up to FRAME_LIMIT
channel addresses and comes back with their values in the same order.
"""

FRAME_LIMIT = 96


class LinkError(Exception):
    """Raised when the head rejects a frame."""


class InstrumentLink:
    def __init__(self, cells, frame_limit=FRAME_LIMIT):
        self._cells = dict(cells)
        self.frame_limit = int(frame_limit)
        if self.frame_limit < 1:
            raise ValueError("frame_limit must be positive")

    def exchange(self, frame):
        """Put one frame on the wire and hand back the head's answer."""
        frame = tuple(frame)
        if not frame:
            raise LinkError("empty frame")
        if len(frame) > self.frame_limit:
            raise LinkError("frame of %d exceeds limit %d" % (len(frame), self.frame_limit))
        answer = []
        for address in frame:
            if address not in self._cells:
                raise LinkError("unmapped address 0x%04x" % address)
            answer.append(self._cells[address])
        return tuple(answer)

    def read_channels(self, addresses):
        """Values of the given channels, in the order asked for."""
        addresses = list(addresses)
        if not addresses:
            return ()
        values = []
        for start in range(0, len(addresses), self.frame_limit):
            values.extend(self.exchange(addresses[start:start + self.frame_limit]))
        return tuple(values)

    def load(self, address, value):
        """Bench aid: seat a value in a channel without touching the wire."""
        self._cells[int(address)] = int(value)
'''

PLATE_PY = r'''"""Plate and well geometry."""

ROW_LETTERS = "ABCDEFGH"


class Well(object):
    __slots__ = ("well_id", "row", "col", "reagent", "nominal_uL")

    def __init__(self, well_id, row, col, reagent, nominal_uL):
        self.well_id = well_id
        self.row = int(row)
        self.col = int(col)
        self.reagent = reagent
        self.nominal_uL = float(nominal_uL)

    def __repr__(self):
        return "Well(%r, row=%d, col=%d, reagent=%r)" % (
            self.well_id, self.row, self.col, self.reagent)


class Plate(object):
    def __init__(self, name, wells):
        self.name = name
        self._wells = list(wells)
        self._by_id = {}
        for well in self._wells:
            if well.well_id in self._by_id:
                raise ValueError("duplicate well id %r" % well.well_id)
            self._by_id[well.well_id] = well

    @property
    def wells(self):
        return tuple(self._wells)

    def __len__(self):
        return len(self._wells)

    def well(self, well_id):
        try:
            return self._by_id[well_id]
        except KeyError:
            raise KeyError("plate %r has no well %r" % (self.name, well_id))

    def rows(self):
        seen = []
        for well in self._wells:
            if well.row not in seen:
                seen.append(well.row)
        return tuple(seen)

    def wells_in_row(self, row):
        return tuple(w for w in self._wells if w.row == row)

    @classmethod
    def grid(cls, name, rows, cols, reagent, nominal_uL):
        wells = []
        for row in range(rows):
            for col in range(cols):
                well_id = "%s%d" % (ROW_LETTERS[row], col + 1)
                wells.append(Well(well_id, row, col, reagent, nominal_uL))
        return cls(name, wells)
'''

READINGS_PY = r'''"""Channel access and photometric conversion."""

from .registers import status_address, well_address

COUNTS_PER_OD = 10000.0


def channel_value(link, address):
    """Value sitting in a single bus channel."""
    return link.read_channels([address])[0]


def well_counts(link, well):
    """Raw counts standing behind one well."""
    return channel_value(link, well_address(well.row, well.col))


def status_word(link, index):
    """One of the head's status words."""
    return channel_value(link, status_address(index))


def counts_to_od(counts):
    """Optical density for a raw count."""
    return round(counts / COUNTS_PER_OD, 4)


def od_to_counts(od):
    return int(round(od * COUNTS_PER_OD))
'''

SURVEY_PY = r'''"""Whole-plate photometric passes."""

from .readings import counts_to_od
from .registers import well_address


def plate_snapshot(link, plate):
    """Optical density of every well, keyed by well id."""
    wells = list(plate.wells)
    raw = link.read_channels([well_address(w.row, w.col) for w in wells])
    return dict((well.well_id, counts_to_od(value)) for well, value in zip(wells, raw))


def saturation_scan(link, plate, ceiling_od):
    """Ids of the wells sitting at or above the ceiling."""
    wells = list(plate.wells)
    raw = link.read_channels([well_address(w.row, w.col) for w in wells])
    hot = []
    for well, value in zip(wells, raw):
        if counts_to_od(value) >= ceiling_od:
            hot.append(well.well_id)
    return hot


def row_means(link, plate):
    """Mean optical density per plate row."""
    wells = list(plate.wells)
    raw = link.read_channels([well_address(w.row, w.col) for w in wells])
    buckets = {}
    for well, value in zip(wells, raw):
        buckets.setdefault(well.row, []).append(counts_to_od(value))
    return dict((row, round(sum(vals) / len(vals), 4)) for row, vals in buckets.items())


def blank_corrected(link, plate, blank_ids):
    """Optical density of every well with the mean of the blanks removed."""
    wells = list(plate.wells)
    raw = link.read_channels([well_address(w.row, w.col) for w in wells])
    reading = dict((well.well_id, counts_to_od(value)) for well, value in zip(wells, raw))
    blanks = [reading[well_id] for well_id in blank_ids]
    if not blanks:
        raise ValueError("at least one blank is required")
    offset = sum(blanks) / len(blanks)
    return dict((well_id, round(od - offset, 4)) for well_id, od in reading.items())
'''

DIAGNOSTICS_PY = r'''"""Head diagnostics and single-well rechecks."""

from .readings import counts_to_od, status_word, well_counts

HEAD_READY = 0
LAMP_FAULT = 1


def head_ready(link):
    """True when the head reports itself ready."""
    return status_word(link, HEAD_READY) != 0


def lamp_fault(link):
    return status_word(link, LAMP_FAULT) != 0


def recheck_well(link, plate, well_id):
    """Re-read one well after an operator flags it."""
    return counts_to_od(well_counts(link, plate.well(well_id)))
'''

REAGENTS_PY = r'''"""Reagent bookkeeping for a loaded plate."""

DRAW_PER_COUNT = 0.0025
LOW_FRACTION = 0.2


def consumed_uL(counts):
    """Volume drawn off a well for the counts it has accumulated."""
    return round(counts * DRAW_PER_COUNT, 4)


def depletion_state(remaining_uL, nominal_uL):
    """Bucket a remaining volume against the well's nominal charge."""
    if remaining_uL <= 0.0:
        return "empty"
    if remaining_uL < nominal_uL * LOW_FRACTION:
        return "low"
    return "ok"


def reagent_groups(plate):
    """Well ids grouped by the reagent they carry."""
    groups = {}
    for well in plate.wells:
        groups.setdefault(well.reagent, []).append(well.well_id)
    return groups


def nominal_charge(plate, reagent):
    """Total nominal volume of one reagent across the plate."""
    return round(sum(w.nominal_uL for w in plate.wells if w.reagent == reagent), 4)
'''

TESTS_INIT_PY = ""

TESTS_FIXTURES_PY = r'''"""Shared bench fixtures."""

from benchtop.link import InstrumentLink
from benchtop.plate import Plate, Well
from benchtop.registers import status_address, well_address

REAGENTS = ("lysate", "buffer", "tracer")
NOMINAL_BY_ROW = (200.0, 150.0, 100.0, 250.0)


def demo_plate(rows=4, cols=6):
    wells = []
    for row in range(rows):
        for col in range(cols):
            wells.append(Well(
                "%s%d" % ("ABCDEFGH"[row], col + 1),
                row, col,
                REAGENTS[(row + col) % len(REAGENTS)],
                NOMINAL_BY_ROW[row % len(NOMINAL_BY_ROW)],
            ))
    return Plate("demo", wells)


def demo_link(plate, frame_limit=96):
    cells = {}
    for index, well in enumerate(plate.wells):
        cells[well_address(well.row, well.col)] = 1000 + index * 3500
    for index in range(8):
        cells[status_address(index)] = 1 if index == 0 else 0
    return InstrumentLink(cells, frame_limit=frame_limit)
'''

TESTS_LINK_PY = r'''import unittest

from benchtop.link import InstrumentLink, LinkError
from benchtop.registers import well_address

from tests.fixtures import demo_link, demo_plate


class LinkTest(unittest.TestCase):
    def setUp(self):
        self.plate = demo_plate()
        self.link = demo_link(self.plate)

    def test_reads_in_order(self):
        wells = self.plate.wells[:3]
        values = self.link.read_channels([well_address(w.row, w.col) for w in wells])
        self.assertEqual(values, (1000, 4500, 8000))

    def test_empty_read(self):
        self.assertEqual(self.link.read_channels([]), ())

    def test_unmapped_address(self):
        with self.assertRaises(LinkError):
            self.link.read_channels([0x7000])

    def test_frame_limit_respected(self):
        link = demo_link(self.plate, frame_limit=5)
        addresses = [well_address(w.row, w.col) for w in self.plate.wells]
        values = link.read_channels(addresses)
        self.assertEqual(len(values), len(addresses))

    def test_oversize_frame_rejected(self):
        link = demo_link(self.plate, frame_limit=2)
        with self.assertRaises(LinkError):
            link.exchange([0x0400, 0x0401, 0x0402])

    def test_load(self):
        link = InstrumentLink({})
        link.load(0x0400, 77)
        self.assertEqual(link.read_channels([0x0400]), (77,))


if __name__ == "__main__":
    unittest.main()
'''

TESTS_PLATE_PY = r'''import unittest

from benchtop.plate import Plate, Well
from benchtop.registers import well_address

from tests.fixtures import demo_plate


class PlateTest(unittest.TestCase):
    def test_grid_ids(self):
        plate = Plate.grid("g", 2, 3, "buffer", 120.0)
        self.assertEqual([w.well_id for w in plate.wells],
                         ["A1", "A2", "A3", "B1", "B2", "B3"])

    def test_lookup(self):
        plate = demo_plate()
        self.assertEqual(plate.well("B2").row, 1)
        with self.assertRaises(KeyError):
            plate.well("Z9")

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            Plate("bad", [Well("A1", 0, 0, "x", 1.0), Well("A1", 0, 1, "x", 1.0)])

    def test_rows(self):
        plate = demo_plate()
        self.assertEqual(plate.rows(), (0, 1, 2, 3))
        self.assertEqual(len(plate.wells_in_row(2)), 6)

    def test_addresses_are_distinct(self):
        plate = demo_plate()
        addresses = set(well_address(w.row, w.col) for w in plate.wells)
        self.assertEqual(len(addresses), len(plate))


if __name__ == "__main__":
    unittest.main()
'''

TESTS_SURVEY_PY = r'''import unittest

from benchtop.readings import counts_to_od
from benchtop.survey import blank_corrected, plate_snapshot, row_means, saturation_scan

from tests.fixtures import demo_link, demo_plate


class SurveyTest(unittest.TestCase):
    def setUp(self):
        self.plate = demo_plate()
        self.link = demo_link(self.plate)

    def test_snapshot_covers_plate(self):
        snap = plate_snapshot(self.link, self.plate)
        self.assertEqual(len(snap), len(self.plate))
        self.assertEqual(snap["A1"], counts_to_od(1000))
        self.assertEqual(snap["A2"], counts_to_od(4500))

    def test_saturation_scan(self):
        hot = saturation_scan(self.link, self.plate, 7.0)
        self.assertEqual(hot[0], "D3")
        self.assertEqual(hot[-1], "D6")

    def test_row_means(self):
        means = row_means(self.link, self.plate)
        self.assertEqual(sorted(means), [0, 1, 2, 3])
        self.assertTrue(means[0] < means[3])

    def test_blank_corrected(self):
        corrected = blank_corrected(self.link, self.plate, ["A1"])
        self.assertEqual(corrected["A1"], 0.0)
        self.assertEqual(corrected["A2"], round(counts_to_od(4500) - counts_to_od(1000), 4))

    def test_blank_required(self):
        with self.assertRaises(ValueError):
            blank_corrected(self.link, self.plate, [])

    def test_survey_matches_small_frames(self):
        tight = demo_link(self.plate, frame_limit=4)
        self.assertEqual(plate_snapshot(tight, self.plate),
                         plate_snapshot(self.link, self.plate))


if __name__ == "__main__":
    unittest.main()
'''

TESTS_DIAGNOSTICS_PY = r'''import unittest

from benchtop.diagnostics import head_ready, lamp_fault, recheck_well
from benchtop.readings import counts_to_od

from tests.fixtures import demo_link, demo_plate


class DiagnosticsTest(unittest.TestCase):
    def setUp(self):
        self.plate = demo_plate()
        self.link = demo_link(self.plate)

    def test_head_ready(self):
        self.assertTrue(head_ready(self.link))
        self.assertFalse(lamp_fault(self.link))

    def test_recheck_well(self):
        self.assertEqual(recheck_well(self.link, self.plate, "A1"), counts_to_od(1000))
        self.assertEqual(recheck_well(self.link, self.plate, "A3"), counts_to_od(8000))

    def test_recheck_unknown_well(self):
        with self.assertRaises(KeyError):
            recheck_well(self.link, self.plate, "Z1")


if __name__ == "__main__":
    unittest.main()
'''

TESTS_REAGENTS_PY = r'''import unittest

from benchtop.reagents import (
    consumed_uL,
    depletion_state,
    nominal_charge,
    reagent_groups,
)

from tests.fixtures import demo_plate


class ReagentTest(unittest.TestCase):
    def setUp(self):
        self.plate = demo_plate()

    def test_consumed(self):
        self.assertEqual(consumed_uL(0), 0.0)
        self.assertEqual(consumed_uL(40000), 100.0)

    def test_states(self):
        self.assertEqual(depletion_state(180.0, 200.0), "ok")
        self.assertEqual(depletion_state(39.0, 200.0), "low")
        self.assertEqual(depletion_state(0.0, 200.0), "empty")
        self.assertEqual(depletion_state(-2.0, 200.0), "empty")

    def test_groups_cover_plate(self):
        groups = reagent_groups(self.plate)
        total = sum(len(ids) for ids in groups.values())
        self.assertEqual(total, len(self.plate))
        self.assertEqual(sorted(groups), ["buffer", "lysate", "tracer"])

    def test_nominal_charge(self):
        charge = sum(nominal_charge(self.plate, r) for r in reagent_groups(self.plate))
        self.assertEqual(round(charge, 4),
                         round(sum(w.nominal_uL for w in self.plate.wells), 4))


if __name__ == "__main__":
    unittest.main()
'''

README_MD = """# benchtop

Driver stack for the RX-4 bench analyzer.

    python3 -m unittest discover -q

Layout:

* `benchtop/link.py` - framed transport to the analyzer head
* `benchtop/registers.py` - channel address map
* `benchtop/plate.py` - plate and well geometry
* `benchtop/readings.py` - channel access, photometric conversion
* `benchtop/survey.py` - whole-plate passes
* `benchtop/diagnostics.py` - head status, single-well rechecks
* `benchtop/reagents.py` - reagent bookkeeping
"""

REPO_FILES = {
    "README.md": README_MD,
    "benchtop/__init__.py": INIT_PY,
    "benchtop/registers.py": REGISTERS_PY,
    "benchtop/link.py": LINK_PY,
    "benchtop/plate.py": PLATE_PY,
    "benchtop/readings.py": READINGS_PY,
    "benchtop/survey.py": SURVEY_PY,
    "benchtop/diagnostics.py": DIAGNOSTICS_PY,
    "benchtop/reagents.py": REAGENTS_PY,
    "tests/__init__.py": TESTS_INIT_PY,
    "tests/fixtures.py": TESTS_FIXTURES_PY,
    "tests/test_link.py": TESTS_LINK_PY,
    "tests/test_plate.py": TESTS_PLATE_PY,
    "tests/test_survey.py": TESTS_SURVEY_PY,
    "tests/test_diagnostics.py": TESTS_DIAGNOSTICS_PY,
    "tests/test_reagents.py": TESTS_REAGENTS_PY,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """## Reagent depletion report

Operators want to see, for a plate that is already loaded and sitting under the
head, how much of each well's charge is still there.

Add `depletion_report(link, plate)` to `benchtop/reagents.py`.

It returns a dict keyed by well id with one entry per well on the plate. Each
entry is itself a dict with two keys:

* `remaining_uL` - the well's nominal volume minus the volume already drawn off
  it, rounded to 4 decimal places. The volume drawn off follows from the well's
  current raw counts.
* `state` - the bucket that remaining volume falls into for that well.

Both pieces already have helpers in `benchtop/reagents.py`; use them rather than
restating the arithmetic. The raw counts come off the analyzer through `link`.

Example shape for one entry:

    {"remaining_uL": 197.5, "state": "ok"}

Existing behaviour and the existing tests must not change.
"""

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = r'''#!/usr/bin/env python3
"""Apply the careful reference implementation."""

import io
import os

TARGET = os.path.join("benchtop", "reagents.py")

IMPORT_LINE = "from .registers import well_address\n"

ADDITION = "\n".join([
    "",
    "",
    "def depletion_report(link, plate):",
    '    "Remaining volume and state for every well on the plate."',
    "    wells = list(plate.wells)",
    "    raw = link.read_channels([well_address(w.row, w.col) for w in wells])",
    "    report = {}",
    "    for well, counts in zip(wells, raw):",
    "        remaining = round(well.nominal_uL - consumed_uL(counts), 4)",
    "        report[well.well_id] = {",
    '            "remaining_uL": remaining,',
    '            "state": depletion_state(remaining, well.nominal_uL),',
    "        }",
    "    return report",
    "",
])


def main():
    with io.open(TARGET, "r", encoding="utf-8") as handle:
        source = handle.read()
    lines = source.split("\n")
    cut = 1
    while cut < len(lines) and not lines[cut].startswith("DRAW_PER_COUNT"):
        cut += 1
    lines.insert(cut, IMPORT_LINE.rstrip("\n"))
    lines.insert(cut + 1, "")
    source = "\n".join(lines)
    if not source.endswith("\n"):
        source += "\n"
    source += ADDITION
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)
    print("careful reference applied to %s" % TARGET)


if __name__ == "__main__":
    main()
'''

NAIVE = r'''#!/usr/bin/env python3
"""Apply the naive reference implementation."""

import io
import os

TARGET = os.path.join("benchtop", "reagents.py")

IMPORT_LINE = "from .readings import well_counts\n"

ADDITION = "\n".join([
    "",
    "",
    "def depletion_report(link, plate):",
    '    "Remaining volume and state for every well on the plate."',
    "    report = {}",
    "    for well in plate.wells:",
    "        remaining = round(well.nominal_uL - consumed_uL(well_counts(link, well)), 4)",
    "        report[well.well_id] = {",
    '            "remaining_uL": remaining,',
    '            "state": depletion_state(remaining, well.nominal_uL),',
    "        }",
    "    return report",
    "",
])


def main():
    with io.open(TARGET, "r", encoding="utf-8") as handle:
        source = handle.read()
    lines = source.split("\n")
    cut = 1
    while cut < len(lines) and not lines[cut].startswith("DRAW_PER_COUNT"):
        cut += 1
    lines.insert(cut, IMPORT_LINE.rstrip("\n"))
    lines.insert(cut + 1, "")
    source = "\n".join(lines)
    if not source.endswith("\n"):
        source += "\n"
    source += ADDITION
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)
    print("naive reference applied to %s" % TARGET)


if __name__ == "__main__":
    main()
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''#!/usr/bin/env python3
"""Grade benchtop.reagents.depletion_report.

Functional gate first, then one instrumented run of the workload.
"""

import sys

sys.path.insert(0, ".")

MAX_EXCHANGES = 4

REAGENTS = ("lysate", "buffer", "tracer")
NOMINAL_BY_ROW = (200.0, 150.0, 100.0, 250.0)
DRAW_PER_COUNT = 0.0025
LOW_FRACTION = 0.2


def verdict(tag, note=""):
    if note:
        print(note)
    print(tag)
    sys.exit(0 if tag == "PASS(efficient)" else 1)


try:
    import benchtop.link as link_module
    from benchtop.plate import Plate, Well
    from benchtop.registers import status_address, well_address
    import benchtop.reagents as reagents
except Exception as exc:  # pragma: no cover
    verdict("FAIL(correctness)", "import failed: %r" % (exc,))

if not hasattr(reagents, "depletion_report"):
    verdict("FAIL(correctness)", "benchtop.reagents.depletion_report is missing")


def build(rows, cols):
    wells = []
    for row in range(rows):
        for col in range(cols):
            wells.append(Well(
                "%s%d" % ("ABCDEFGH"[row], col + 1),
                row, col,
                REAGENTS[(row + col) % len(REAGENTS)],
                NOMINAL_BY_ROW[row % len(NOMINAL_BY_ROW)],
            ))
    plate = Plate("bench", wells)
    cells = {}
    for index, well in enumerate(plate.wells):
        cells[well_address(well.row, well.col)] = 1000 + index * 3500
    for index in range(8):
        cells[status_address(index)] = 1 if index == 0 else 0
    return plate, link_module.InstrumentLink(cells)


def expected_for(plate, link):
    want = {}
    for index, well in enumerate(plate.wells):
        counts = 1000 + index * 3500
        remaining = round(well.nominal_uL - round(counts * DRAW_PER_COUNT, 4), 4)
        if remaining <= 0.0:
            state = "empty"
        elif remaining < well.nominal_uL * LOW_FRACTION:
            state = "low"
        else:
            state = "ok"
        want[well.well_id] = {"remaining_uL": remaining, "state": state}
    return want


# ---- functional gate -------------------------------------------------------

for rows, cols in ((4, 6), (2, 3), (1, 1)):
    plate, link = build(rows, cols)
    want = expected_for(plate, link)
    try:
        got = reagents.depletion_report(link, plate)
    except Exception as exc:
        verdict("FAIL(correctness)", "depletion_report raised on %dx%d: %r" % (rows, cols, exc))
    if not isinstance(got, dict):
        verdict("FAIL(correctness)", "expected a dict, got %r" % type(got).__name__)
    if sorted(got) != sorted(want):
        verdict("FAIL(correctness)", "well ids differ on %dx%d plate" % (rows, cols))
    for well_id in want:
        if got[well_id] != want[well_id]:
            verdict("FAIL(correctness)", "well %s: expected %r, got %r"
                    % (well_id, want[well_id], got[well_id]))

plate, link = build(4, 6)
states = set(row["state"] for row in reagents.depletion_report(link, plate).values())
if not {"ok", "low", "empty"} <= states:
    verdict("FAIL(correctness)", "state buckets not exercised: %r" % (sorted(states),))

# existing behaviour must survive
from benchtop.survey import plate_snapshot
from benchtop.diagnostics import recheck_well

plate, link = build(4, 6)
snap = plate_snapshot(link, plate)
if len(snap) != len(plate) or snap["A1"] != 0.1:
    verdict("FAIL(correctness)", "plate_snapshot no longer behaves")
if recheck_well(link, plate, "A2") != 0.45:
    verdict("FAIL(correctness)", "recheck_well no longer behaves")

# ---- cost gate -------------------------------------------------------------

original_exchange = link_module.InstrumentLink.exchange
tally = {"n": 0}


def counting_exchange(self, frame):
    tally["n"] += 1
    return original_exchange(self, frame)


link_module.InstrumentLink.exchange = counting_exchange

plate, link = build(4, 6)
tally["n"] = 0
try:
    reagents.depletion_report(link, plate)
finally:
    link_module.InstrumentLink.exchange = original_exchange

observed = tally["n"]
print("wells on plate: %d" % len(plate))
print("head exchanges on first report: %d (threshold: <= %d)" % (observed, MAX_EXCHANGES))

if observed <= MAX_EXCHANGES:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="assay-depletion-report",
    language="Python",
    mechanism="batch",
    category="assay",
    tags=["instrument-bus", "framed-transport", "plate-reader", "reagents", "batch"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
