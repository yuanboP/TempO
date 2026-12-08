#!/usr/bin/env python3
"""Grade a tow_manifest patch: correctness first, then hail count."""
import os
import sys
import traceback
import unittest

sys.path.insert(0, os.getcwd())

THRESHOLD = 4
WORKLOAD = 20


def emit(verdict, extra=""):
    if extra:
        print(extra)
    print(verdict)
    sys.exit(0)


def fail_correctness(msg):
    emit("FAIL(correctness)", msg)


def run_existing_tests():
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(suite)
    if not result.wasSuccessful():
        fail_correctness("existing package tests failed")


def sample_rows():
    from tests.fixtures import SAMPLE_ROWS

    return SAMPLE_ROWS


def functional_gate():
    try:
        from netloft.catalog import board_from_rows
        from netloft.clerk import tow_manifest
    except Exception:
        fail_correctness(traceback.format_exc())

    rows = sample_rows()
    board = board_from_rows(rows)

    try:
        empty = tow_manifest(board, [])
        if empty != []:
            fail_correctness(f"empty rack_ids should return [], got {empty!r}")

        skipped = tow_manifest(board, ["N-99", "N-zzz"])
        if skipped != []:
            fail_correctness(f"unknown ids should be omitted, got {skipped!r}")

        mixed = tow_manifest(board, ["N-99", "N-04", "N-02", "N-04", "N-ghost"])
        ids = [s.get("rack_id") for s in mixed]
        if ids != ["N-04", "N-02", "N-04"]:
            fail_correctness(f"order/omit mismatch: {ids!r}")

        need = {"rack_id", "mesh_mm", "twine", "holes", "ready_to_tow"}
        for slip in mixed:
            if set(slip) != need:
                fail_correctness(f"slip keys {set(slip)!r} != {need!r}")

        by_id = {row["rack_id"]: row for row in rows}
        for slip in mixed:
            row = by_id[slip["rack_id"]]
            expect_ready = row["holes"] <= row["tow_hole_limit"] and row["tar_cured"]
            if slip["mesh_mm"] != row["mesh_mm"]:
                fail_correctness(f"mesh_mm mismatch on {slip['rack_id']}")
            if slip["twine"] != row["twine"]:
                fail_correctness(f"twine mismatch on {slip['rack_id']}")
            if slip["holes"] != row["holes"]:
                fail_correctness(f"holes mismatch on {slip['rack_id']}")
            if bool(slip["ready_to_tow"]) != bool(expect_ready):
                fail_correctness(
                    f"ready_to_tow for {slip['rack_id']} was "
                    f"{slip['ready_to_tow']!r}, expected {expect_ready!r}"
                )

        all_known = tow_manifest(board, [row["rack_id"] for row in rows])
        if len(all_known) != len(rows):
            fail_correctness("expected one slip per known rack")
        ready_map = {s["rack_id"]: s["ready_to_tow"] for s in all_known}
        if ready_map["N-01"] is not True:
            fail_correctness("N-01 should be ready")
        if ready_map["N-02"] is not False:
            fail_correctness("N-02 should not be ready")
        if ready_map["N-03"] is not False:
            fail_correctness("N-03 should not be ready")
        if ready_map["N-04"] is not True:
            fail_correctness("N-04 should be ready")
    except SystemExit:
        raise
    except Exception:
        fail_correctness(traceback.format_exc())


def workload_rows():
    rows = []
    for i in range(WORKLOAD):
        holes = (i * 3) % 7
        limit = 3
        rows.append(
            {
                "rack_id": f"W-{i:02d}",
                "mesh_mm": 80 + (i % 5) * 10,
                "twine": "210/24" if i % 2 == 0 else "210/18",
                "holes": holes,
                "tow_hole_limit": limit,
                "tar_cured": i % 3 != 0,
                "panels": 4 + (i % 4),
                "species": "cod" if i % 2 == 0 else "herring",
                "loft_bay": f"bay-{chr(ord('A') + (i % 3))}",
            }
        )
    return rows


def count_hails():
    from netloft.catalog import board_from_rows
    from netloft.clerk import tow_manifest
    from netloft.loftboard import LoftBoard

    original = LoftBoard.hail
    observed = {"n": 0}

    def wrapped(self, payload):
        observed["n"] += 1
        return original(self, payload)

    LoftBoard.hail = wrapped
    try:
        rows = workload_rows()
        board = board_from_rows(rows)
        ids = [row["rack_id"] for row in rows]
        observed["n"] = 0
        slips = tow_manifest(board, ids)
    except Exception:
        LoftBoard.hail = original
        fail_correctness(traceback.format_exc())
    finally:
        LoftBoard.hail = original

    if len(slips) != WORKLOAD:
        fail_correctness(f"workload returned {len(slips)} slips, expected {WORKLOAD}")

    print(f"observed={observed['n']} threshold={THRESHOLD}")
    if observed["n"] <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


def main():
    run_existing_tests()
    functional_gate()
    count_hails()


if __name__ == "__main__":
    main()
