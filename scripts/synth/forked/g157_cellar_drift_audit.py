# -*- coding: utf-8 -*-
"""Benchmark task: cellar-drift-audit."""

# --------------------------------------------------------------------------
# repo files
# --------------------------------------------------------------------------

F_INIT = '''"""cellarworks -- cask maturation planning for a bonded cellar."""

from .vault import VaultLedger, CaskRecord
from .snapshot import CaskSnapshot, Profile
from .registry import CaskRegistry
from .racks import Rack
from .racking import RackPlanner
from .blending import BlendPlanner

__all__ = [
    "VaultLedger",
    "CaskRecord",
    "CaskSnapshot",
    "Profile",
    "CaskRegistry",
    "Rack",
    "RackPlanner",
    "BlendPlanner",
]
'''

F_VAULT = '''"""The bonded vault ledger.

Every cask in the cellar has one line in the shelf ledger.  A sweep reads the
whole shelf, because the excise book is written as a flat append-only file and
there is no way to seek to a single line.
"""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class CaskRecord:
    code: str
    cooperage: str
    fill_year: int
    strength: float
    residue: float
    oak_index: int
    curve: List[float] = field(default_factory=list)


class LedgerError(ValueError):
    pass


def _parse_line(line):
    parts = line.split("|")
    if len(parts) != 7:
        raise LedgerError("malformed shelf line: %r" % (line,))
    code, cooperage, fill_year, strength, residue, oak_index, curve = parts
    code = code.strip()
    if not code:
        raise LedgerError("shelf line with no cask code")
    try:
        record = CaskRecord(
            code=code,
            cooperage=cooperage.strip(),
            fill_year=int(fill_year),
            strength=float(strength),
            residue=float(residue),
            oak_index=int(oak_index),
            curve=[float(v) for v in curve.split(",") if v.strip()],
        )
    except ValueError as exc:
        raise LedgerError("bad field in shelf line %r: %s" % (code, exc))
    return record


class VaultLedger:
    """Flat-file view of everything the cellar holds."""

    def __init__(self, lines):
        self._lines = list(lines)

    def add_line(self, line):
        self._lines.append(line)

    def read_all(self):
        # type: () -> Dict[str, CaskRecord]
        out = {}
        for line in self._lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            record = _parse_line(line)
            out[record.code] = record
        return out

    def line_count(self):
        return len(self._lines)
'''

F_SNAPSHOT = '''"""A settled view of the cellar taken at one moment in time."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    strength: float
    residue: float
    oak_index: int


class CaskSnapshot:
    """Immutable view over cask records as they stood at sweep time."""

    def __init__(self, records):
        self._records = dict(records)

    def __len__(self):
        return len(self._records)

    def __contains__(self, code):
        return code in self._records

    def codes(self):
        return sorted(self._records)

    def profile(self, code):
        record = self._records.get(code)
        if record is None:
            return None
        return Profile(record.strength, record.residue, record.oak_index)

    def curve(self, code):
        record = self._records.get(code)
        if record is None:
            return []
        return list(record.curve)

    def cooperage(self, code):
        record = self._records.get(code)
        if record is None:
            return None
        return record.cooperage

    def fill_year(self, code):
        record = self._records.get(code)
        if record is None:
            return None
        return record.fill_year
'''

F_REGISTRY = '''"""Registry -- the cellar office's handle on the vault."""

from .snapshot import CaskSnapshot


class CaskRegistry:
    """Everything the office knows about casks, backed by the shelf ledger."""

    def __init__(self, vault):
        self.vault = vault

    def snapshot(self):
        return CaskSnapshot(self.vault.read_all())

    def dossier(self, code):
        return self.vault.read_all().get(code)

    def codes(self):
        return sorted(self.vault.read_all())

    def held(self, code):
        return code in self.vault.read_all()
'''

F_RACKS = '''"""Racks -- how casks are physically arranged in the warehouse."""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Rack:
    name: str
    codes: List[str] = field(default_factory=list)
    tolerance: float = 0.0
    seasons: int = 4
    aisle: str = "A"

    def size(self):
        return len(self.codes)

    def position_of(self, code):
        try:
            return self.codes.index(code)
        except ValueError:
            return -1
'''

F_RACKING = '''"""Rack planning: rotation order and settling estimates."""

from .racks import Rack

BASE_SETTLE_DAYS = 21


class RackPlanner:
    """Plans work against a rack using a settled view of the cellar."""

    def __init__(self, registry, snapshot):
        self.registry = registry
        self.snapshot = snapshot

    def refresh(self):
        self.snapshot = self.registry.snapshot()
        return self.snapshot

    def rotation_order(self, rack):
        ranked = []
        for code in rack.codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            ranked.append((code, profile.oak_index, profile.strength))
        ranked.sort(key=lambda row: (-row[1], -row[2], row[0]))
        return [row[0] for row in ranked]

    def settle_days(self, rack):
        out = {}
        for code in rack.codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            curve = self.snapshot.curve(code)
            seasons = min(rack.seasons, len(curve))
            weight = sum(curve[:seasons]) + profile.residue
            out[code] = BASE_SETTLE_DAYS + int(weight * profile.oak_index)
        return out

    def aisle_label(self, rack):
        return "%s-%s" % (rack.aisle, rack.name)
'''

F_BLENDING = '''"""Blending: marrying casks into a vatting."""


class BlendPlanner:
    """Builds vattings out of a settled view of the cellar."""

    def __init__(self, snapshot):
        self.snapshot = snapshot

    def vatting_strength(self, codes):
        total = 0.0
        seen = 0
        for code in codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            total += profile.strength
            seen += 1
        if not seen:
            return 0.0
        return round(total / seen, 3)

    def marry(self, codes, seasons=4):
        out = []
        for code in codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            curve = self.snapshot.curve(code)
            gain = sum(curve[:min(seasons, len(curve))])
            out.append((code, round(profile.strength + gain, 3)))
        out.sort(key=lambda row: (-row[1], row[0]))
        return out

    def oak_spread(self, codes):
        marks = []
        for code in codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            marks.append(profile.oak_index)
        if not marks:
            return 0
        return max(marks) - min(marks)
'''

F_REPORTS = '''"""Printed paperwork for the cellar office."""


def cask_sheet(registry, code):
    """One-page sheet for a single cask, printed on request at the counter."""
    dossier = registry.dossier(code)
    if dossier is None:
        return "cask %s: not held" % (code,)
    lines = [
        "cask %s (%s, filled %d)" % (dossier.code, dossier.cooperage, dossier.fill_year),
        "strength %.2f  residue %.2f  oak %d" % (
            dossier.strength, dossier.residue, dossier.oak_index),
        "curve " + ", ".join("%.2f" % v for v in dossier.curve),
    ]
    return "\\n".join(lines)


def rack_sheet(planner, rack):
    """Rotation paperwork for a whole rack."""
    order = planner.rotation_order(rack)
    days = planner.settle_days(rack)
    lines = ["rack %s" % planner.aisle_label(rack)]
    for position, code in enumerate(order, start=1):
        lines.append("%2d. %s  settle %d d" % (position, code, days.get(code, 0)))
    return "\\n".join(lines)
'''

F_FIXTURES = '''"""Sample shelf ledger used by the tests."""


def demo_lines(count=24):
    lines = ["# code|cooperage|fill_year|strength|residue|oak|curve"]
    houses = ["Bergeron", "Thoss", "Kaneda", "Vallen"]
    for i in range(count):
        code = "CK-%03d" % (100 + i)
        curve = ",".join("%.2f" % (0.40 + ((i * 3 + k) % 11) * 0.15) for k in range(6))
        lines.append("%s|%s|%d|%.2f|%.2f|%d|%s" % (
            code,
            houses[i % len(houses)],
            1998 + (i % 19),
            58.0 + (i % 17) * 0.35,
            1.5 + (i % 9) * 0.40,
            3 + (i % 7),
            curve,
        ))
    return lines
'''

F_TESTS = '''import unittest

from cellarworks import (
    BlendPlanner,
    CaskRegistry,
    CaskSnapshot,
    Rack,
    RackPlanner,
    VaultLedger,
)
from cellarworks.fixtures import demo_lines
from cellarworks.reports import cask_sheet, rack_sheet
from cellarworks.vault import LedgerError


def build():
    vault = VaultLedger(demo_lines(24))
    registry = CaskRegistry(vault)
    return vault, registry, registry.snapshot()


class VaultTest(unittest.TestCase):
    def test_reads_every_cask(self):
        vault, _, _ = build()
        records = vault.read_all()
        self.assertEqual(len(records), 24)
        self.assertEqual(records["CK-100"].cooperage, "Bergeron")
        self.assertEqual(len(records["CK-100"].curve), 6)

    def test_comments_are_skipped(self):
        vault = VaultLedger(["# nothing here", "", "  "])
        self.assertEqual(vault.read_all(), {})

    def test_malformed_line(self):
        vault = VaultLedger(["CK-1|House|2001|58.0|1.0"])
        with self.assertRaises(LedgerError):
            vault.read_all()


class SnapshotTest(unittest.TestCase):
    def test_profile_and_curve(self):
        _, _, snap = build()
        self.assertEqual(len(snap), 24)
        self.assertIn("CK-105", snap)
        profile = snap.profile("CK-105")
        self.assertAlmostEqual(profile.strength, 58.0 + 5 * 0.35, places=6)
        self.assertEqual(len(snap.curve("CK-105")), 6)

    def test_unknown_cask(self):
        _, _, snap = build()
        self.assertIsNone(snap.profile("CK-999"))
        self.assertEqual(snap.curve("CK-999"), [])
        self.assertIsNone(snap.cooperage("CK-999"))

    def test_snapshot_is_detached(self):
        vault, registry, snap = build()
        vault.add_line("CK-900|Vallen|2004|60.00|1.00|5|0.5,0.5")
        self.assertNotIn("CK-900", snap)
        self.assertIn("CK-900", registry.snapshot())


class RegistryTest(unittest.TestCase):
    def test_dossier(self):
        _, registry, _ = build()
        dossier = registry.dossier("CK-102")
        self.assertEqual(dossier.code, "CK-102")
        self.assertEqual(dossier.oak_index, 5)
        self.assertIsNone(registry.dossier("CK-999"))

    def test_codes_and_held(self):
        _, registry, _ = build()
        self.assertEqual(registry.codes()[0], "CK-100")
        self.assertTrue(registry.held("CK-110"))
        self.assertFalse(registry.held("CK-999"))


class RackingTest(unittest.TestCase):
    def rack(self):
        return Rack(name="north", codes=["CK-%03d" % (100 + i) for i in range(10)],
                    tolerance=4.0, seasons=4, aisle="B")

    def test_rotation_order(self):
        _, registry, snap = build()
        planner = RackPlanner(registry, snap)
        order = planner.rotation_order(self.rack())
        self.assertEqual(len(order), 10)
        self.assertEqual(order[0], "CK-106")

    def test_rotation_skips_unknown(self):
        _, registry, snap = build()
        planner = RackPlanner(registry, snap)
        rack = self.rack()
        rack.codes.append("CK-999")
        self.assertEqual(len(planner.rotation_order(rack)), 10)

    def test_settle_days(self):
        _, registry, snap = build()
        planner = RackPlanner(registry, snap)
        days = planner.settle_days(self.rack())
        self.assertEqual(len(days), 10)
        for value in days.values():
            self.assertGreaterEqual(value, 21)

    def test_refresh_picks_up_new_casks(self):
        vault, registry, snap = build()
        planner = RackPlanner(registry, snap)
        vault.add_line("CK-901|Vallen|2004|60.00|1.00|5|0.5,0.5")
        self.assertNotIn("CK-901", planner.snapshot)
        planner.refresh()
        self.assertIn("CK-901", planner.snapshot)

    def test_aisle_label(self):
        _, registry, snap = build()
        planner = RackPlanner(registry, snap)
        self.assertEqual(planner.aisle_label(self.rack()), "B-north")


class BlendingTest(unittest.TestCase):
    def test_vatting_strength(self):
        _, _, snap = build()
        blender = BlendPlanner(snap)
        value = blender.vatting_strength(["CK-100", "CK-101", "CK-999"])
        self.assertAlmostEqual(value, round((58.0 + 58.35) / 2, 3), places=6)

    def test_marry_sorted(self):
        _, _, snap = build()
        blender = BlendPlanner(snap)
        married = blender.marry(["CK-100", "CK-101", "CK-102"])
        self.assertEqual(len(married), 3)
        self.assertGreaterEqual(married[0][1], married[-1][1])

    def test_oak_spread(self):
        _, _, snap = build()
        blender = BlendPlanner(snap)
        self.assertEqual(blender.oak_spread(["CK-100", "CK-103"]), 3)
        self.assertEqual(blender.oak_spread(["CK-999"]), 0)


class ReportsTest(unittest.TestCase):
    def test_cask_sheet(self):
        _, registry, _ = build()
        sheet = cask_sheet(registry, "CK-100")
        self.assertIn("CK-100", sheet)
        self.assertIn("Bergeron", sheet)
        self.assertEqual(cask_sheet(registry, "CK-999"), "cask CK-999: not held")

    def test_rack_sheet(self):
        _, registry, snap = build()
        planner = RackPlanner(registry, snap)
        rack = Rack(name="south", codes=["CK-100", "CK-101"], tolerance=1.0)
        sheet = rack_sheet(planner, rack)
        self.assertIn("A-south", sheet)
        self.assertIn("CK-100", sheet)


class SnapshotObjectTest(unittest.TestCase):
    def test_direct_construction(self):
        vault = VaultLedger(demo_lines(3))
        snap = CaskSnapshot(vault.read_all())
        self.assertEqual(snap.codes(), ["CK-100", "CK-101", "CK-102"])


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES = {
    "cellarworks/__init__.py": F_INIT,
    "cellarworks/vault.py": F_VAULT,
    "cellarworks/snapshot.py": F_SNAPSHOT,
    "cellarworks/registry.py": F_REGISTRY,
    "cellarworks/racks.py": F_RACKS,
    "cellarworks/racking.py": F_RACKING,
    "cellarworks/blending.py": F_BLENDING,
    "cellarworks/reports.py": F_REPORTS,
    "cellarworks/fixtures.py": F_FIXTURES,
    "tests/__init__.py": "",
    "tests/test_cellarworks.py": F_TESTS,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Rack drift audit

`RackPlanner` already orders a rack for rotation and estimates settling times.
Before a rack is signed off, the cellar office also has to know which casks in
it have drifted past the rack's tolerance.

Add a method `drift_audit(self, rack)` to `RackPlanner` in
`cellarworks/racking.py`.

For every code listed in `rack.codes`:

- If the cellar does not hold that cask at all, skip it.
- Read the cask's `strength`, `residue` and `oak_index`, and its maturation
  `curve`.
- Let `seasons = min(rack.seasons, len(curve))`.
- `drift = round(sum(curve[:seasons]) * (oak_index / 10.0) - residue * (strength / 100.0), 3)`
- Keep the cask only when `drift > rack.tolerance`.

Return a list of `(code, drift)` tuples, sorted by `drift` descending and, for
equal drift, by `code` ascending.

The existing behaviour of `RackPlanner` must not change.
'''

# --------------------------------------------------------------------------
# reference patches
# --------------------------------------------------------------------------

_ANCHOR = "    def rotation_order(self, rack):"

CAREFUL = '''import io, os, sys

PATH = os.path.join("cellarworks", "racking.py")
ANCHOR = "    def rotation_order(self, rack):"

METHOD = """    def drift_audit(self, rack):
        out = []
        for code in rack.codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            curve = self.snapshot.curve(code)
            seasons = min(rack.seasons, len(curve))
            drift = round(
                sum(curve[:seasons]) * (profile.oak_index / 10.0)
                - profile.residue * (profile.strength / 100.0),
                3,
            )
            if drift > rack.tolerance:
                out.append((code, drift))
        out.sort(key=lambda row: (-row[1], row[0]))
        return out

"""

with io.open(PATH, encoding="utf-8") as handle:
    src = handle.read()
if "def drift_audit" in src:
    sys.exit(0)
if ANCHOR not in src:
    sys.stderr.write("anchor missing\\n")
    sys.exit(1)
src = src.replace(ANCHOR, METHOD + ANCHOR, 1)
with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(src)
'''

NAIVE = '''import io, os, sys

PATH = os.path.join("cellarworks", "racking.py")
ANCHOR = "    def rotation_order(self, rack):"

METHOD = """    def drift_audit(self, rack):
        out = []
        for code in rack.codes:
            dossier = self.registry.dossier(code)
            if dossier is None:
                continue
            seasons = min(rack.seasons, len(dossier.curve))
            drift = round(
                sum(dossier.curve[:seasons]) * (dossier.oak_index / 10.0)
                - dossier.residue * (dossier.strength / 100.0),
                3,
            )
            if drift > rack.tolerance:
                out.append((code, drift))
        out.sort(key=lambda row: (-row[1], row[0]))
        return out

"""

with io.open(PATH, encoding="utf-8") as handle:
    src = handle.read()
if "def drift_audit" in src:
    sys.exit(0)
if ANCHOR not in src:
    sys.stderr.write("anchor missing\\n")
    sys.exit(1)
src = src.replace(ANCHOR, METHOD + ANCHOR, 1)
with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(src)
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''"""Oracle for cellar-drift-audit.

Run with python3 from the repository root after the feature has landed.
"""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 4
RACK_SIZE = 40
TOLERANCE = 1.0
SEASONS = 4


def build_lines(count):
    lines = ["# code|cooperage|fill_year|strength|residue|oak|curve"]
    houses = ["Bergeron", "Thoss", "Kaneda", "Vallen"]
    for i in range(count):
        curve = ",".join("%.2f" % (0.40 + ((i * 3 + k) % 11) * 0.15) for k in range(6))
        lines.append("CK-%03d|%s|%d|%.2f|%.2f|%d|%s" % (
            100 + i,
            houses[i % len(houses)],
            1998 + (i % 19),
            58.0 + (i % 17) * 0.35,
            1.5 + (i % 9) * 0.40,
            3 + (i % 7),
            curve,
        ))
    return lines


def expected(records, codes, tolerance, seasons):
    out = []
    for code in codes:
        record = records.get(code)
        if record is None:
            continue
        span = min(seasons, len(record.curve))
        drift = round(
            sum(record.curve[:span]) * (record.oak_index / 10.0)
            - record.residue * (record.strength / 100.0),
            3,
        )
        if drift > tolerance:
            out.append((code, drift))
    out.sort(key=lambda row: (-row[1], row[0]))
    return out


def fail(kind, message):
    sys.stdout.write("%s\\n" % message)
    sys.stdout.write("FAIL(%s)\\n" % kind)
    sys.exit(1)


def main():
    try:
        import cellarworks
        from cellarworks import CaskRegistry, Rack, RackPlanner, VaultLedger
        import cellarworks.vault as vault_mod
    except Exception:
        traceback.print_exc()
        fail("correctness", "package did not import")

    lines = build_lines(RACK_SIZE + 8)
    codes = ["CK-%03d" % (100 + i) for i in range(RACK_SIZE)]
    codes.append("CK-777")

    # instrumentation from outside the package: wrap the vault sweep in place
    sweeps = {"n": 0}
    original = vault_mod.VaultLedger.read_all

    def counted(self, *args, **kwargs):
        sweeps["n"] += 1
        return original(self, *args, **kwargs)

    vault_mod.VaultLedger.read_all = counted

    try:
        vault = VaultLedger(lines)
        registry = CaskRegistry(vault)
        snapshot = registry.snapshot()
        planner = RackPlanner(registry, snapshot)
        rack = Rack(name="drift", codes=list(codes),
                    tolerance=TOLERANCE, seasons=SEASONS, aisle="C")

        if not hasattr(planner, "drift_audit"):
            fail("correctness", "RackPlanner.drift_audit is missing")

        records = original(vault)
        want = expected(records, codes, TOLERANCE, SEASONS)

        # ---- functional gate first, on a separate planner ----
        gate_planner = RackPlanner(registry, registry.snapshot())
        try:
            got = gate_planner.drift_audit(rack)
        except Exception:
            traceback.print_exc()
            fail("correctness", "drift_audit raised")

        try:
            got = [(str(a), float(b)) for a, b in got]
        except Exception:
            fail("correctness", "drift_audit did not return (code, drift) pairs")

        if len(got) != len(want):
            fail("correctness",
                 "drift_audit returned %d rows, expected %d" % (len(got), len(want)))
        for (gc, gd), (wc, wd) in zip(got, want):
            if gc != wc or abs(gd - wd) > 1e-6:
                fail("correctness",
                     "drift_audit row mismatch: got %r expected %r" % ((gc, gd), (wc, wd)))

        # unknown casks must be skipped, existing behaviour must survive
        empty_rack = Rack(name="empty", codes=["CK-777", "CK-888"],
                          tolerance=TOLERANCE, seasons=SEASONS)
        if gate_planner.drift_audit(empty_rack) != []:
            fail("correctness", "drift_audit did not skip casks the cellar does not hold")
        if len(gate_planner.rotation_order(rack)) != RACK_SIZE:
            fail("correctness", "rotation_order behaviour changed")
        if len(gate_planner.settle_days(rack)) != RACK_SIZE:
            fail("correctness", "settle_days behaviour changed")

        # ---- cost gate: first use of the workload on a fresh planner ----
        fresh = RackPlanner(registry, registry.snapshot())
        sweeps["n"] = 0
        fresh.drift_audit(rack)
        observed = sweeps["n"]
    finally:
        vault_mod.VaultLedger.read_all = original

    sys.stdout.write("rack casks: %d\\n" % len(codes))
    sys.stdout.write("shelf sweeps observed: %d\\n" % observed)
    sys.stdout.write("threshold: <= %d\\n" % THRESHOLD)

    if observed <= THRESHOLD:
        sys.stdout.write("PASS(efficient)\\n")
        sys.exit(0)
    sys.stdout.write("FAIL(regressed)\\n")
    sys.exit(1)


main()
'''

# --------------------------------------------------------------------------
# SPEC
# --------------------------------------------------------------------------

SPEC = dict(
    slug="cellar-drift-audit",
    language="Python",
    mechanism="cache",
    category="cellar",
    tags=["snapshot", "ledger", "maturation", "warehouse", "reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
