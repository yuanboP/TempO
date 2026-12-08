#!/usr/bin/env python3
import importlib
import os
import sys
import traceback

sys.path.insert(0, os.getcwd())


def fail_correctness(detail=""):
    if detail:
        print(detail)
    print("FAIL(correctness)")
    sys.exit(0)


def floor_ids(floor):
    ids = []
    pocket = floor.head
    while pocket is not None:
        ids.append(id(pocket))
        pocket = pocket.along
    return ids


def check_functional():
    try:
        from oast.floor import assemble_rail
        from oast.marks import GrowerMark
        from oast.ticket import TransferLine, draft_transfer
    except Exception as exc:
        fail_correctness("import failed: %s" % exc)

    try:
        empty = assemble_rail("east", [])
        none_lines = draft_transfer(
            empty, [GrowerMark("Wye", 2024, "A1"), GrowerMark("Kentish", 2021, "K9")]
        )
        if [ln.present for ln in none_lines] != [False, False]:
            fail_correctness("empty floor should report every mark absent")
        if any(ln.pocket_id or ln.bay is not None or ln.moisture is not None for ln in none_lines):
            fail_correctness("absent lines must leave pocket fields empty")

        if draft_transfer(empty, []) != []:
            fail_correctness("empty request must yield an empty list")

        floor = assemble_rail(
            "east",
            [
                ("a", "Wye/2024/A1", "fuggle", 9.0, 1),
                ("b", "Fuggle Hall/2024/F2", "golding", 8.4, 2),
                ("c", "Kentish Town Oast/2024/K3", "challenger", 10.1, 3),
                ("d", "Pilgrim Hop/2023/P9", "cascade", 7.7, 4),
            ],
        )
        before = floor_ids(floor)
        requested = [
            GrowerMark("Kentish", 2024, "K3"),
            GrowerMark("GoldingYard", 2019, "G1"),
            GrowerMark("Wye", 2024, "A1"),
            GrowerMark("FuggleHall", 2024, "F2"),
            GrowerMark("Wye", 2024, "A1"),
            GrowerMark("Pilgrim", 2023, "P9"),
        ]
        lines = draft_transfer(floor, requested)
        after = floor_ids(floor)
        if after != before:
            fail_correctness("draft_transfer must not mutate the rail")
        if [ln.mark for ln in lines] != requested:
            fail_correctness("lines must follow the request order")
        if not all(isinstance(ln, TransferLine) for ln in lines):
            fail_correctness("each item must be a TransferLine")

        expect = [
            ("c", True, 3, 10.1),
            (None, False, None, None),
            ("a", True, 1, 9.0),
            ("b", True, 2, 8.4),
            ("a", True, 1, 9.0),
            ("d", True, 4, 7.7),
        ]
        got = [(ln.pocket_id, ln.present, ln.bay, ln.moisture) for ln in lines]
        if got != expect:
            fail_correctness("field mismatch: %r" % (got,))
    except SystemExit:
        raise
    except Exception:
        fail_correctness(traceback.format_exc())


def measure():
    from oast.floor import assemble_rail
    from oast.marks import GrowerMark
    import oast.marks as marks_mod
    import oast.rail as rail_mod
    import oast.ticket as ticket_mod

    n_pockets = 32
    specs = []
    for i in range(n_pockets):
        specs.append(
            (
                "p%02d" % i,
                "Wye/2024/L%02d" % i,
                "fuggle",
                8.0 + (i % 5) * 0.3,
                (i % 6) + 1,
            )
        )
    floor = assemble_rail("measure", specs)
    requested = [GrowerMark("Wye", 2024, "L%02d" % i) for i in range(n_pockets - 1, -1, -1)]

    real = marks_mod.read_grower_mark
    observed = [0]

    def wrapped(pocket):
        observed[0] += 1
        return real(pocket)

    marks_mod.read_grower_mark = wrapped
    importlib.reload(rail_mod)
    importlib.reload(ticket_mod)
    draft_transfer = ticket_mod.draft_transfer

    observed[0] = 0
    try:
        lines = draft_transfer(floor, requested)
    except Exception:
        fail_correctness(traceback.format_exc())

    if len(lines) != n_pockets:
        fail_correctness("workload returned %d lines" % len(lines))
    for i, line in enumerate(lines):
        expect_idx = n_pockets - 1 - i
        if not line.present or line.pocket_id != "p%02d" % expect_idx:
            fail_correctness("workload line %d mismatch" % i)

    threshold = 80
    print("observed=%d threshold=%d" % (observed[0], threshold))
    if observed[0] <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


def main():
    check_functional()
    measure()


if __name__ == "__main__":
    main()
