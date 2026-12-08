"""Grade the coverage-notes feature.

Run from the repository root with ``python3 oracle.py``.
"""

import sys
import traceback

THRESHOLD = 4

ROWS = [
    ("OV-1", "Riverbank setback", "R4-1##-*-{N,S}", 2),
    ("OV-2", "Heritage core", "R?-220-*-*", 1),
    ("OV-3", "Airport cone", "{R,Q}-*-*-{E,W}", 3),
]

SUFFIXES = ("N", "S", "E", "W")


def workload():
    from cadastre.parcels import Parcel

    parcels = []
    for i in range(96):
        code = "R%d-1%02d-%02d-%s" % (
            4 if i % 3 else 7,
            (i * 7) % 100,
            i % 40,
            SUFFIXES[i % 4],
        )
        parcels.append(Parcel(code=code, owner="owner %d" % i, area_m2=100 + i))
    parcels.append(Parcel(code="R4-118-07", owner="short", area_m2=1))
    parcels.append(Parcel(code="R4-118-07-N-2", owner="long", area_m2=2))
    return parcels


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def main():
    sys.path.insert(0, ".")
    try:
        from cadastre import masks, overlays
    except Exception:
        traceback.print_exc()
        fail("correctness", "cadastre did not import")

    note_type = getattr(overlays, "CoverageNote", None)
    if note_type is None:
        fail("correctness", "cadastre.overlays.CoverageNote is missing")

    parcels = workload()

    # ---- functional gate -------------------------------------------------
    try:
        index = overlays.register_from_rows(ROWS)
        if not hasattr(index, "coverage_notes"):
            fail("correctness", "ZoningIndex.coverage_notes is missing")
        for rule_id, _title, pattern, _tier in ROWS:
            got = index.coverage_notes(rule_id, parcels)
            if not isinstance(got, list):
                fail("correctness", "%s: coverage_notes did not return a list" % rule_id)
            if len(got) != len(parcels):
                fail(
                    "correctness",
                    "%s: expected %d notes, got %d"
                    % (rule_id, len(parcels), len(got)),
                )
            for parcel, note in zip(parcels, got):
                if not isinstance(note, note_type):
                    fail("correctness", "%s: note is not a CoverageNote" % rule_id)
                if note.code != parcel.code:
                    fail(
                        "correctness",
                        "%s: note order/code wrong: %r != %r"
                        % (rule_id, note.code, parcel.code),
                    )
                want_covered = masks.matches(pattern, parcel.code)
                if bool(note.covered) is not want_covered:
                    fail(
                        "correctness",
                        "%s: %s covered=%r expected %r"
                        % (rule_id, parcel.code, note.covered, want_covered),
                    )
                want_note = masks.explain(pattern, parcel.code)
                if note.note != want_note:
                    fail(
                        "correctness",
                        "%s: %s note %r expected %r"
                        % (rule_id, parcel.code, note.note, want_note),
                    )
        if index.coverage_notes("OV-1", []) != []:
            fail("correctness", "coverage_notes on an empty roll should be empty")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail("correctness", "coverage_notes raised")

    # ---- cost of the first use ------------------------------------------
    real_build = masks.build_mask
    calls = {"n": 0}

    def counting_build(pattern):
        calls["n"] += 1
        return real_build(pattern)

    fresh = overlays.register_from_rows(ROWS)
    masks.build_mask = counting_build
    try:
        fresh.coverage_notes("OV-1", parcels)
    finally:
        masks.build_mask = real_build

    observed = calls["n"]
    print("mask builds on first use: %d (threshold %d)" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
