#!/usr/bin/env python3
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))


def _fail_correctness():
    print("FAIL(correctness)")
    sys.exit(0)


def _expected_ids(chamber_id):
    return [f"{chamber_id}-a", f"{chamber_id}-b", f"{chamber_id}-c"]


def _functional_gate():
    try:
        from lockside.docket import DocketEntry, build_docket
        from lockside.waterway import seed_flight
    except Exception:
        _fail_correctness()

    try:
        office, cottage, chambers, _pounds = seed_flight(n_chambers=12)
        if len(chambers) != 12:
            _fail_correctness()
        for chamber in chambers:
            docket = build_docket(chamber, office, cottage)
            if not isinstance(docket, list):
                _fail_correctness()
            ids = [entry.craft_id for entry in docket]
            if ids != _expected_ids(chamber.id):
                _fail_correctness()
            for entry in docket:
                if getattr(entry, "chamber_id", None) != chamber.id:
                    _fail_correctness()
                if getattr(entry, "direction", None) != "descend":
                    _fail_correctness()
                if not isinstance(entry, DocketEntry):
                    _fail_correctness()
    except Exception:
        _fail_correctness()


def _cost_gate():
    import lockside.docket as docket_mod
    import lockside.office as office_mod
    from lockside.waterway import seed_flight

    office, cottage, chambers, _pounds = seed_flight(n_chambers=12)

    observed = {"n": 0}
    original = office_mod.Office.list_craft

    def wrapped(self, *args, **kwargs):
        observed["n"] += 1
        return original(self, *args, **kwargs)

    office_mod.Office.list_craft = wrapped
    docket_mod = importlib.reload(docket_mod)
    try:
        for chamber in chambers:
            docket_mod.build_docket(chamber, office, cottage)
    finally:
        office_mod.Office.list_craft = original

    threshold = 2
    count = observed["n"]
    print("count=%d threshold=%d" % (count, threshold))
    if count <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


def main():
    _functional_gate()
    _cost_gate()


if __name__ == "__main__":
    main()

