"""Grade a tipyard patch for correctness then for resolve_origin reuse."""

import sys
import traceback

sys.path.insert(0, ".")


def _fail_correctness(msg):
    print("FAIL(correctness)")
    sys.exit(0)


def _functional_gate():
    try:
        from tipyard.models import Ticket
        from tipyard.reports import tonnes_by_precinct
        from tipyard.sheet import compile_sheet
    except Exception:
        traceback.print_exc()
        _fail_correctness("import")

    def T(ref, mark, tonnes, moisture=0.4):
        return Ticket(ref, mark, tonnes, moisture)

    try:
        sheet = compile_sheet(
            [
                T("a", "Ash Meadow", 2.0),
                T("b", "Cinder Lane", 1.0),
                T("c", "Brook Cut", 3.0),
                T("d", "nowhere", 8.0),
            ]
        )
        got = tonnes_by_precinct(sheet)
        if got != {"north-ridge": 5.0, "mill-hollow": 1.0}:
            print("expected basic", {"north-ridge": 5.0, "mill-hollow": 1.0}, "got", got)
            _fail_correctness("basic")

        sheet2 = compile_sheet(
            [
                T("a", "Kiln Row", 1.0),
                T("b", "Ash Meadow", 2.0),
                T("c", "Quarry End", 4.0),
            ]
        )
        got2 = tonnes_by_precinct(sheet2)
        if list(got2.keys()) != ["mill-hollow", "north-ridge", "south-fen"]:
            print("expected order mill/north/south, got", list(got2.keys()))
            _fail_correctness("order")
        if got2["mill-hollow"] != 1.0 or got2["north-ridge"] != 2.0 or got2["south-fen"] != 4.0:
            print("order-case values", got2)
            _fail_correctness("order-values")

        sheet3 = compile_sheet(
            [
                T("a", "Cinder Lane", 1.5),
                T("b", "Kiln Row", 2.5),
                T("c", "Holly Rise", 0.5),
            ]
        )
        got3 = tonnes_by_precinct(sheet3)
        if got3 != {"mill-hollow": 4.0, "north-ridge": 0.5}:
            print("expected merged", {"mill-hollow": 4.0, "north-ridge": 0.5}, "got", got3)
            _fail_correctness("merge")

        if tonnes_by_precinct(compile_sheet([])) != {}:
            _fail_correctness("empty")

        if tonnes_by_precinct(compile_sheet([T("x", "zzz", 1.0)])) != {}:
            _fail_correctness("all-unresolved")

        sheet4 = compile_sheet(
            [
                T("a", "ash-meadow", 1.0),
                T("b", "Cinder Ln", 2.0),
            ]
        )
        got4 = tonnes_by_precinct(sheet4)
        if got4.get("north-ridge") != 1.0 or got4.get("mill-hollow") != 2.0:
            print("normalised marks", got4)
            _fail_correctness("normalise")

        before = sheet.tickets
        tonnes_by_precinct(sheet)
        if sheet.tickets is not before:
            _fail_correctness("mutated")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        _fail_correctness("exception")


def _patch_resolve():
    import tipyard.catchment as catchment

    orig = catchment.resolve_origin
    box = {"n": 0}

    def wrapped(mark, *args, **kwargs):
        box["n"] += 1
        return orig(mark, *args, **kwargs)

    for mod in list(sys.modules.values()):
        if mod is None:
            continue
        try:
            names = dir(mod)
        except Exception:
            continue
        for name in names:
            try:
                if getattr(mod, name, None) is orig:
                    setattr(mod, name, wrapped)
            except Exception:
                pass
    return box


def _workload_sheet():
    from tipyard.models import Ticket
    from tipyard.sheet import compile_sheet

    marks = [
        "Ash Meadow",
        "Brook Cut",
        "Alder Pad",
        "Cinder Lane",
        "Kiln Row",
        "Quarry End",
        "Reed Bed",
        "Silt Walk",
        "Capstan Yard",
        "ghost-1",
        "ghost-2",
    ]
    tickets = []
    for i in range(20):
        for mark in marks:
            tickets.append(
                Ticket(
                    ref="t-%d-%s" % (i, mark),
                    origin_mark=mark,
                    tonnes=0.25,
                    moisture=0.3,
                )
            )
    return compile_sheet(tickets)


def main():
    _functional_gate()

    from tipyard.reports import tonnes_by_precinct

    sheet = _workload_sheet()
    box = _patch_resolve()
    got = tonnes_by_precinct(sheet)
    observed = box["n"]
    threshold = 24
    print("observed=%d threshold=%d" % (observed, threshold))
    if not isinstance(got, dict) or not got:
        print("FAIL(correctness)")
        return
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
