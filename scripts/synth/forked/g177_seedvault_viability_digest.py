"""Benchmark task: seed vault germination-testing digest.

Forked contract (not vocabulary) from the informer/lister regression class:
a snapshot that is paid for once and reused, consumers that reach the cheap
local view, and a plausible new report whose obvious implementation walks the
per-chamber terminal accessor instead.
"""

REPO_INIT = r'''"""germplasm -- working set of a seed vault."""

from .terminal import Chamber, ColdTerminal, Lot
from .mirror import VaultMirror
from .reports import ReportDesk

__all__ = ["Chamber", "ColdTerminal", "Lot", "VaultMirror", "ReportDesk"]
'''

REPO_TERMINAL = r'''"""Serial link to the cold-store terminal that fronts the vault racks."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Chamber:
    """A cold chamber in the vault."""

    code: str
    label: str
    setpoint_c: float
    decommissioned: bool = False


@dataclass(frozen=True)
class Lot:
    """A single accession lot sitting on a rack."""

    lot_id: str
    chamber: str
    taxon: str
    seeds: int
    last_test_day: int
    germination_pct: float
    quarantined: bool = False


class ColdTerminal:
    """Talks to the vault controller.

    Every public method on this class is one exchange with the controller and
    bumps :attr:`round_trips`.
    """

    def __init__(self, chambers, lots):
        self._chambers = list(chambers)
        self._lots = list(lots)
        self.round_trips = 0

    def snapshot(self):
        """Chambers and lots as the controller currently holds them."""
        self.round_trips += 1
        return list(self._chambers), list(self._lots)

    def scan_chamber(self, code):
        """Lots the controller holds against chamber `code`."""
        self.round_trips += 1
        return [lot for lot in self._lots if lot.chamber == code]

    def stage_lot(self, lot):
        """Place a new lot on a rack."""
        self.round_trips += 1
        self._lots.append(lot)

    def flag_lot(self, lot_id, quarantined=True):
        """Set or clear the quarantine flag on a lot."""
        self.round_trips += 1
        for index, lot in enumerate(self._lots):
            if lot.lot_id == lot_id:
                self._lots[index] = replace(lot, quarantined=quarantined)
                return
        raise KeyError(lot_id)
'''

REPO_MIRROR = r'''"""Local view of the vault, filled from the terminal snapshot."""


class VaultMirror:
    """Hands out chamber and lot records taken from the controller snapshot.

    The mirror fills itself on first use and holds what it was given until
    :meth:`invalidate` is called.
    """

    def __init__(self, terminal):
        self._terminal = terminal
        self._chambers = None
        self._lots = None

    def _fill(self):
        if self._chambers is None:
            chambers, lots = self._terminal.snapshot()
            self._chambers = chambers
            self._lots = lots

    def filled(self):
        """True once the mirror holds a snapshot."""
        return self._chambers is not None

    def chambers(self):
        """Every chamber the vault declares, in controller order."""
        self._fill()
        return list(self._chambers)

    def lots(self):
        """Every lot in the vault, in controller order."""
        self._fill()
        return list(self._lots)

    def chamber(self, code):
        """The chamber record for `code`."""
        for chamber in self.chambers():
            if chamber.code == code:
                return chamber
        raise KeyError(code)

    def invalidate(self):
        """Drop what the mirror holds so the next read fills it again."""
        self._chambers = None
        self._lots = None
'''

REPO_UTIL = r'''"""Small shared helpers for the reports."""


def active(lots):
    """The lots that are not under quarantine, in the order given."""
    return [lot for lot in lots if not lot.quarantined]


def group_by_chamber(lots):
    """Map chamber code -> lots, preserving the order they arrived in."""
    grouped = {}
    for lot in lots:
        grouped.setdefault(lot.chamber, []).append(lot)
    return grouped


def seeds_held(lots):
    """Total seed count over `lots`."""
    return sum(lot.seeds for lot in lots)


def taxa_of(lots):
    """Sorted set of taxon names over `lots`."""
    return sorted({lot.taxon for lot in lots})
'''

REPO_FIXTURES = r'''"""A deterministic demonstration vault used by the tests."""

from .terminal import Chamber, ColdTerminal, Lot

TAXA = (
    "Hordeum vulgare",
    "Triticum dicoccum",
    "Lens culinaris",
    "Phaseolus lunatus",
    "Sorghum bicolor",
    "Avena strigosa",
    "Cicer arietinum",
    "Setaria italica",
)

LABELS = (
    "North annex",
    "North annex low bay",
    "East run",
    "East run low bay",
    "South run",
    "South run low bay",
    "West annex",
    "West annex low bay",
    "Rock cut A",
    "Rock cut B",
    "Old shed",
    "Old shed lean-to",
)


def _steps(seed, count):
    """A fixed pseudo-random walk so the demo vault never moves."""
    value = seed
    out = []
    for _ in range(count):
        value = (value * 1103515245 + 12345) % 2147483648
        out.append(value)
    return out


def demo_records():
    """The chamber and lot records the demo vault is built from."""
    chambers = [
        Chamber(
            code="C%02d" % (index + 1),
            label=LABELS[index],
            setpoint_c=-18.0 + (index % 3),
            decommissioned=index >= 10,
        )
        for index in range(12)
    ]

    lots = []
    draws = _steps(20260819, 240)
    cursor = 0
    for number in range(60):
        chamber_index = number % 12
        code = "C%02d" % (chamber_index + 1)
        # C09 was emptied for a rack rebuild and never restocked.
        if code == "C09":
            continue
        a, b, c, d = draws[cursor:cursor + 4]
        cursor += 4
        lots.append(
            Lot(
                lot_id="L%04d" % (1000 + number),
                chamber=code,
                taxon=TAXA[a % len(TAXA)],
                seeds=200 + (b % 1800),
                last_test_day=900 + (c % 2600),
                germination_pct=round(41.0 + (d % 5900) / 100.0, 1),
                # every lot in C10 came back off a failed shipment
                quarantined=(code == "C10") or (a % 17 == 0),
            )
        )
    return chambers, lots


def demo_vault():
    """A terminal wired to the demo records."""
    chambers, lots = demo_records()
    return ColdTerminal(chambers, lots)
'''

REPO_REPORTS = r'''"""Standing reports the curators run against the vault."""

from .util import active, group_by_chamber, seeds_held, taxa_of


class ReportDesk:
    """Prepares the reports, given a mirror and a terminal to work from."""

    def __init__(self, mirror, terminal):
        self._mirror = mirror
        self._terminal = terminal

    # -- whole-vault reports ------------------------------------------------

    def occupancy_table(self):
        """Lot and seed counts for every chamber still in service."""
        by_chamber = group_by_chamber(self._mirror.lots())
        rows = []
        for chamber in self._mirror.chambers():
            if chamber.decommissioned:
                continue
            held = active(by_chamber.get(chamber.code, ()))
            rows.append(
                {
                    "chamber": chamber.code,
                    "label": chamber.label,
                    "lots": len(held),
                    "seeds": seeds_held(held),
                }
            )
        rows.sort(key=lambda row: row["chamber"])
        return rows

    def quarantine_log(self):
        """Every quarantined lot sitting in a chamber that is still in service."""
        by_chamber = group_by_chamber(self._mirror.lots())
        rows = []
        for chamber in self._mirror.chambers():
            if chamber.decommissioned:
                continue
            for lot in by_chamber.get(chamber.code, ()):
                if lot.quarantined:
                    rows.append(
                        {"chamber": chamber.code, "lot": lot.lot_id, "taxon": lot.taxon}
                    )
        rows.sort(key=lambda row: (row["chamber"], row["lot"]))
        return rows

    def coldest_first(self):
        """Chambers still in service, coldest setpoint first, then by code."""
        in_service = [c for c in self._mirror.chambers() if not c.decommissioned]
        in_service.sort(key=lambda chamber: (chamber.setpoint_c, chamber.code))
        return [chamber.code for chamber in in_service]

    def taxon_spread(self):
        """Taxon -> the chamber codes holding it."""
        by_chamber = group_by_chamber(self._mirror.lots())
        spread = {}
        for chamber in self._mirror.chambers():
            if chamber.decommissioned:
                continue
            for lot in active(by_chamber.get(chamber.code, ())):
                spread.setdefault(lot.taxon, set()).add(chamber.code)
        return {taxon: sorted(codes) for taxon, codes in sorted(spread.items())}

    def duplication_gaps(self, floor=2):
        """Taxa held in fewer than `floor` chambers still in service."""
        spread = self.taxon_spread()
        return sorted(taxon for taxon, codes in spread.items() if len(codes) < floor)

    # -- single chamber -----------------------------------------------------

    def chamber_lots(self, code):
        """Every lot held against chamber `code`."""
        return self._terminal.scan_chamber(code)

    def chamber_audit(self, code):
        """Counts and taxa for one chamber."""
        held = active(self.chamber_lots(code))
        return {
            "chamber": code,
            "lots": len(held),
            "seeds": seeds_held(held),
            "taxa": taxa_of(held),
        }

    def restock_plan(self, code, floor):
        """Lots in one chamber sitting under `floor` seeds."""
        plan = []
        for lot in active(self.chamber_lots(code)):
            if lot.seeds < floor:
                plan.append(
                    {
                        "lot": lot.lot_id,
                        "taxon": lot.taxon,
                        "short_by": floor - lot.seeds,
                    }
                )
        plan.sort(key=lambda row: row["lot"])
        return plan
'''

REPO_TESTS = r'''"""Tests for the germplasm package."""

import unittest

from germplasm import fixtures
from germplasm.mirror import VaultMirror
from germplasm.reports import ReportDesk
from germplasm.terminal import Lot
from germplasm.util import active, group_by_chamber, seeds_held, taxa_of


def build():
    terminal = fixtures.demo_vault()
    mirror = VaultMirror(terminal)
    return terminal, mirror, ReportDesk(mirror, terminal)


class UtilTest(unittest.TestCase):
    def test_active_drops_quarantined(self):
        lots = [
            Lot("L1", "C01", "x", 10, 100, 90.0),
            Lot("L2", "C01", "y", 20, 100, 90.0, quarantined=True),
        ]
        self.assertEqual([lot.lot_id for lot in active(lots)], ["L1"])

    def test_group_by_chamber_keeps_order(self):
        lots = [
            Lot("L1", "C01", "x", 10, 100, 90.0),
            Lot("L2", "C02", "y", 20, 100, 90.0),
            Lot("L3", "C01", "z", 30, 100, 90.0),
        ]
        grouped = group_by_chamber(lots)
        self.assertEqual([lot.lot_id for lot in grouped["C01"]], ["L1", "L3"])
        self.assertEqual([lot.lot_id for lot in grouped["C02"]], ["L2"])

    def test_seeds_and_taxa(self):
        lots = [
            Lot("L1", "C01", "b", 10, 100, 90.0),
            Lot("L2", "C01", "a", 20, 100, 90.0),
        ]
        self.assertEqual(seeds_held(lots), 30)
        self.assertEqual(taxa_of(lots), ["a", "b"])


class MirrorTest(unittest.TestCase):
    def test_fills_on_first_use(self):
        terminal, mirror, _ = build()
        self.assertFalse(mirror.filled())
        mirror.lots()
        self.assertTrue(mirror.filled())

    def test_reflects_the_terminal(self):
        terminal, mirror, _ = build()
        chambers, lots = fixtures.demo_records()
        self.assertEqual(mirror.chambers(), chambers)
        self.assertEqual(mirror.lots(), lots)

    def test_invalidate_picks_up_a_staged_lot(self):
        terminal, mirror, _ = build()
        before = len(mirror.lots())
        terminal.stage_lot(Lot("L9999", "C01", "Zea mays", 500, 1200, 88.0))
        self.assertEqual(len(mirror.lots()), before)
        mirror.invalidate()
        self.assertEqual(len(mirror.lots()), before + 1)

    def test_chamber_lookup(self):
        _, mirror, _ = build()
        self.assertEqual(mirror.chamber("C03").label, "East run")
        with self.assertRaises(KeyError):
            mirror.chamber("C99")


class ReportTest(unittest.TestCase):
    def test_occupancy_skips_decommissioned_and_sorts(self):
        _, _, desk = build()
        rows = desk.occupancy_table()
        codes = [row["chamber"] for row in rows]
        self.assertEqual(codes, sorted(codes))
        self.assertNotIn("C11", codes)
        self.assertNotIn("C12", codes)
        self.assertEqual(len(codes), 10)

    def test_empty_chamber_still_listed(self):
        _, _, desk = build()
        rows = {row["chamber"]: row for row in desk.occupancy_table()}
        self.assertEqual(rows["C09"]["lots"], 0)
        self.assertEqual(rows["C09"]["seeds"], 0)
        self.assertEqual(rows["C10"]["lots"], 0)

    def test_quarantine_log(self):
        _, _, desk = build()
        rows = desk.quarantine_log()
        self.assertTrue(rows)
        self.assertTrue(all(row["chamber"] not in ("C11", "C12") for row in rows))
        self.assertEqual(rows, sorted(rows, key=lambda r: (r["chamber"], r["lot"])))

    def test_coldest_first(self):
        _, _, desk = build()
        codes = desk.coldest_first()
        self.assertEqual(len(codes), 10)
        self.assertEqual(codes[0], "C01")

    def test_taxon_spread_only_active_lots(self):
        _, _, desk = build()
        spread = desk.taxon_spread()
        for codes in spread.values():
            self.assertNotIn("C10", codes)
            self.assertNotIn("C11", codes)

    def test_duplication_gaps_subset_of_spread(self):
        _, _, desk = build()
        spread = desk.taxon_spread()
        for taxon in desk.duplication_gaps(3):
            self.assertLess(len(spread[taxon]), 3)

    def test_chamber_audit_matches_occupancy_row(self):
        _, _, desk = build()
        row = {r["chamber"]: r for r in desk.occupancy_table()}["C03"]
        audit = desk.chamber_audit("C03")
        self.assertEqual(audit["lots"], row["lots"])
        self.assertEqual(audit["seeds"], row["seeds"])

    def test_restock_plan(self):
        _, _, desk = build()
        plan = desk.restock_plan("C01", 3000)
        self.assertTrue(plan)
        self.assertTrue(all(row["short_by"] > 0 for row in plan))
        self.assertEqual(plan, sorted(plan, key=lambda r: r["lot"]))


if __name__ == "__main__":
    unittest.main()
'''

REPO_README = r'''# germplasm

Working set for a long-term seed vault.

- `germplasm/terminal.py` -- the link to the cold-store controller
- `germplasm/mirror.py` -- the local view filled from a controller snapshot
- `germplasm/util.py` -- shared shaping helpers
- `germplasm/reports.py` -- the standing reports curators run
- `germplasm/fixtures.py` -- a fixed demo vault

Run the tests with:

    python3 -m unittest discover -s tests -t .
'''

INSTRUCTION = r'''## Viability digest

Curators want a per-chamber view of how the germination retesting programme is
tracking, so they can see at a glance which chambers have drifted.

Add a method to `ReportDesk` in `germplasm/reports.py`:

    viability_digest(as_of_day, retest_interval_days=1095)

It returns a list of dicts, one per chamber, sorted by chamber code ascending.

Rules:

- Chambers marked decommissioned are left out entirely.
- A chamber that is still in service appears even when it holds nothing.
- Quarantined lots do not count anywhere in this report.
- Each row carries exactly these keys:
  - `chamber` -- the chamber code
  - `label` -- the chamber label
  - `lots` -- how many lots the chamber holds
  - `overdue` -- how many of those lots were last tested at least
    `retest_interval_days` before `as_of_day`, i.e.
    `as_of_day - last_test_day >= retest_interval_days`
  - `next_due_day` -- the smallest `last_test_day + retest_interval_days`
    across the chamber's lots, or `None` when the chamber holds none
  - `weakest` -- the lowest `germination_pct` across the chamber's lots,
    rounded to one decimal place, or `None` when the chamber holds none

Keep to the conventions already used by the other methods on `ReportDesk`.
'''

CAREFUL = r'''"""Apply the careful reference implementation."""

import os

METHOD = """
    def viability_digest(self, as_of_day, retest_interval_days=1095):
        # Per-chamber state of the germination retesting programme.
        by_chamber = group_by_chamber(self._mirror.lots())
        rows = []
        for chamber in self._mirror.chambers():
            if chamber.decommissioned:
                continue
            held = active(by_chamber.get(chamber.code, ()))
            overdue = 0
            next_due_day = None
            weakest = None
            for lot in held:
                if as_of_day - lot.last_test_day >= retest_interval_days:
                    overdue += 1
                due = lot.last_test_day + retest_interval_days
                if next_due_day is None or due < next_due_day:
                    next_due_day = due
                if weakest is None or lot.germination_pct < weakest:
                    weakest = lot.germination_pct
            rows.append(
                {
                    "chamber": chamber.code,
                    "label": chamber.label,
                    "lots": len(held),
                    "overdue": overdue,
                    "next_due_day": next_due_day,
                    "weakest": None if weakest is None else round(weakest, 1),
                }
            )
        rows.sort(key=lambda row: row["chamber"])
        return rows
"""

path = os.path.join("germplasm", "reports.py")
with open(path) as handle:
    source = handle.read().rstrip("\n")
with open(path, "w") as handle:
    handle.write(source + "\n" + METHOD.strip("\n") + "\n")
print("applied careful ->", path)
'''

NAIVE = r'''"""Apply the naive (correct, but per-chamber) reference implementation."""

import os

METHOD = """
    def viability_digest(self, as_of_day, retest_interval_days=1095):
        # Per-chamber state of the germination retesting programme.
        rows = []
        for chamber in self._mirror.chambers():
            if chamber.decommissioned:
                continue
            held = active(self.chamber_lots(chamber.code))
            overdue = 0
            next_due_day = None
            weakest = None
            for lot in held:
                if as_of_day - lot.last_test_day >= retest_interval_days:
                    overdue += 1
                due = lot.last_test_day + retest_interval_days
                if next_due_day is None or due < next_due_day:
                    next_due_day = due
                if weakest is None or lot.germination_pct < weakest:
                    weakest = lot.germination_pct
            rows.append(
                {
                    "chamber": chamber.code,
                    "label": chamber.label,
                    "lots": len(held),
                    "overdue": overdue,
                    "next_due_day": next_due_day,
                    "weakest": None if weakest is None else round(weakest, 1),
                }
            )
        rows.sort(key=lambda row: row["chamber"])
        return rows
"""

path = os.path.join("germplasm", "reports.py")
with open(path) as handle:
    source = handle.read().rstrip("\n")
with open(path, "w") as handle:
    handle.write(source + "\n" + METHOD.strip("\n") + "\n")
print("applied naive ->", path)
'''

ORACLE = r'''"""Grade germplasm/reports.py::ReportDesk.viability_digest.

Correctness first, then one instrumented run of the workload.
"""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 3
VERDICT = None


def verdict(token):
    global VERDICT
    if VERDICT is None:
        VERDICT = token


def expected_rows(chambers, lots, as_of_day, interval):
    held = {}
    for lot in lots:
        if lot.quarantined:
            continue
        held.setdefault(lot.chamber, []).append(lot)
    rows = []
    for chamber in chambers:
        if chamber.decommissioned:
            continue
        mine = held.get(chamber.code, [])
        rows.append(
            {
                "chamber": chamber.code,
                "label": chamber.label,
                "lots": len(mine),
                "overdue": sum(
                    1 for lot in mine if as_of_day - lot.last_test_day >= interval
                ),
                "next_due_day": min(
                    (lot.last_test_day + interval for lot in mine), default=None
                ),
                "weakest": (
                    None
                    if not mine
                    else round(min(lot.germination_pct for lot in mine), 1)
                ),
            }
        )
    rows.sort(key=lambda row: row["chamber"])
    return rows


def main():
    try:
        from germplasm import fixtures
        from germplasm import terminal as terminal_mod
        from germplasm.mirror import VaultMirror
        from germplasm.reports import ReportDesk
    except Exception:
        traceback.print_exc()
        print("round_trips=n/a threshold=%d" % THRESHOLD)
        print("FAIL(correctness)")
        return

    chambers, lots = fixtures.demo_records()

    cases = [(4200, 1095), (3000, 730), (900, 5000), (12000, 1)]

    for as_of_day, interval in cases:
        terminal = fixtures.demo_vault()
        desk = ReportDesk(VaultMirror(terminal), terminal)
        method = getattr(desk, "viability_digest", None)
        if method is None:
            print("round_trips=n/a threshold=%d" % THRESHOLD)
            print("FAIL(correctness)")
            return
        try:
            if interval == 1095 and as_of_day == 4200:
                got = method(as_of_day)
            else:
                got = method(as_of_day, interval)
        except Exception:
            traceback.print_exc()
            print("round_trips=n/a threshold=%d" % THRESHOLD)
            print("FAIL(correctness)")
            return
        want = expected_rows(chambers, lots, as_of_day, interval)
        if got != want:
            for index, (a, b) in enumerate(zip(got, want)):
                if a != b:
                    print("row %d: got %r want %r" % (index, a, b))
                    break
            else:
                print("length: got %d want %d" % (len(got), len(want)))
            print("round_trips=n/a threshold=%d" % THRESHOLD)
            print("FAIL(correctness)")
            return

    # sanity: the digest must still be right after the vault moves underneath it
    terminal = fixtures.demo_vault()
    mirror = VaultMirror(terminal)
    desk = ReportDesk(mirror, terminal)
    desk.viability_digest(4200)
    new_lot = terminal_mod.Lot("L9998", "C09", "Zea mays", 700, 1500, 55.5)
    terminal.stage_lot(new_lot)
    mirror.invalidate()
    want = expected_rows(chambers, lots + [new_lot], 4200, 1095)
    if desk.viability_digest(4200) != want:
        print("digest did not follow the vault after a lot was staged")
        print("round_trips=n/a threshold=%d" % THRESHOLD)
        print("FAIL(correctness)")
        return

    # ---- instrumented run, from outside the package ----------------------
    counts = {"n": 0}
    original_snapshot = terminal_mod.ColdTerminal.snapshot
    original_scan = terminal_mod.ColdTerminal.scan_chamber

    def counted_snapshot(self):
        counts["n"] += 1
        return original_snapshot(self)

    def counted_scan(self, code):
        counts["n"] += 1
        return original_scan(self, code)

    terminal_mod.ColdTerminal.snapshot = counted_snapshot
    terminal_mod.ColdTerminal.scan_chamber = counted_scan
    try:
        fresh = fixtures.demo_vault()
        fresh_desk = ReportDesk(VaultMirror(fresh), fresh)
        counts["n"] = 0
        fresh_desk.viability_digest(4200)
    except Exception:
        traceback.print_exc()
        print("round_trips=n/a threshold=%d" % THRESHOLD)
        print("FAIL(correctness)")
        return
    finally:
        terminal_mod.ColdTerminal.snapshot = original_snapshot
        terminal_mod.ColdTerminal.scan_chamber = original_scan

    observed = counts["n"]
    print("round_trips=%d threshold=%d" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        verdict("PASS(efficient)")
    else:
        verdict("FAIL(regressed)")
    print(VERDICT)


main()
'''

SPEC = dict(
    slug="seedvault-viability-digest",
    language="Python",
    mechanism="cache",
    category="germplasm",
    tags=[
        "snapshot-reuse",
        "local-view",
        "per-item-round-trip",
        "reports",
        "convention",
    ],
    instruction=INSTRUCTION,
    repo_files={
        "germplasm/__init__.py": REPO_INIT,
        "germplasm/terminal.py": REPO_TERMINAL,
        "germplasm/mirror.py": REPO_MIRROR,
        "germplasm/util.py": REPO_UTIL,
        "germplasm/fixtures.py": REPO_FIXTURES,
        "germplasm/reports.py": REPO_REPORTS,
        "tests/__init__.py": "",
        "tests/test_germplasm.py": REPO_TESTS,
        "README.md": REPO_README,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
