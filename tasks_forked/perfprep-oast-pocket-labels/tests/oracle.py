#!/usr/bin/env python3
import importlib
import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 3


def fail_correctness(detail=None):
    if detail:
        sys.stderr.write(detail + "\n")
    print("FAIL(correctness)")
    sys.exit(0)


def functional_gate():
    from oast.models import Lot
    from oast.pockets import pocket_labels, stitch_label
    from oast.ledger import compile_merchant_book

    book = compile_merchant_book()

    def lot(i, variety, kg=80.0):
        return Lot(lot_id=str(i), variety=variety, green_kg=kg)

    lots = [
        lot("A", "FUG"),
        lot("B", "NOPE"),
        lot("C", "CSC", 150.0),
        lot("D", "SAZ"),
        lot("E", "mystery"),
        lot("F", "Fuggle"),
    ]
    try:
        got = pocket_labels(lots)
    except Exception:
        fail_correctness(traceback.format_exc())

    if not isinstance(got, list):
        fail_correctness("pocket_labels must return a list")

    expected_ids = ["A", "C", "D", "F"]
    if [row.get("lot_id") for row in got] != expected_ids:
        fail_correctness("order or skip mismatch: %r" % (got,))

    want = {
        "A": book.card("FUG"),
        "C": book.card("CSC"),
        "D": book.card("SAZ"),
        "F": book.card("FUG"),
    }
    for row in got:
        if set(row.keys()) != {"lot_id", "variety", "alpha", "oils", "floor"}:
            fail_correctness("unexpected keys: %r" % (row,))
        card = want[row["lot_id"]]
        expect = stitch_label(
            row["lot_id"], card.name, card.alpha, card.oils, card.floor
        )
        if row != expect:
            fail_correctness("row mismatch: %r != %r" % (row, expect))

    try:
        empty = pocket_labels([])
    except Exception:
        fail_correctness(traceback.format_exc())
    if empty != []:
        fail_correctness("empty lots should yield no labels")


def workload_lots():
    from oast.models import Lot
    from oast.varieties import CODES

    lots = []
    for i, code in enumerate(CODES):
        lots.append(Lot(lot_id="W%d" % i, variety=code, green_kg=80.0 + i))
    lots.append(Lot(lot_id="U1", variety="NOPE", green_kg=10.0))
    lots.append(Lot(lot_id="U2", variety="ZZZ", green_kg=10.0))
    return lots


def count_compiles():
    import oast.ledger as ledger
    import oast.pockets as pockets

    orig = ledger.compile_merchant_book
    box = {"n": 0}

    def wrapped(*args, **kwargs):
        box["n"] += 1
        return orig(*args, **kwargs)

    ledger.compile_merchant_book = wrapped
    importlib.reload(pockets)
    try:
        pockets.pocket_labels(workload_lots())
    except Exception:
        fail_correctness(traceback.format_exc())
    finally:
        ledger.compile_merchant_book = orig
    return box["n"]


def main():
    try:
        functional_gate()
    except SystemExit:
        raise
    except Exception:
        fail_correctness(traceback.format_exc())

    observed = count_compiles()
    print("observed=%d threshold=%d" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
