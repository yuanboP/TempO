"""Grade germplasm/reports.py::ReportDesk.viability_digest.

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
