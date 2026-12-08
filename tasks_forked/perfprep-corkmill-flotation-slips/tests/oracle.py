#!/usr/bin/env python3
import os
import sys
import tempfile
import traceback

sys.path.insert(0, os.getcwd())


def fail_correctness(detail=""):
    if detail:
        print(detail)
    print("FAIL(correctness)")
    raise SystemExit(0)


def check_correctness():
    try:
        from corkmill.forest import bind_office, install_stand
        from corkmill.shift import PressShift
        from corkmill.slips import flotation_slips, lot_tag
        from corkmill.stopper import Stopper
    except Exception:
        fail_correctness(traceback.format_exc())

    tmp = tempfile.TemporaryDirectory()
    try:
        bind_office(os.path.join(tmp.name, "office"))
        install_stand(
            "alentejo-4",
            grade="flor",
            sink_limit=8,
            float_floor=0.82,
            moisture_cap=6.5,
            grain="tight",
        )
        install_stand(
            "catalonia-2",
            grade="superior",
            sink_limit=12,
            float_floor=0.74,
            moisture_cap=8.0,
            grain="open",
        )
        shift = PressShift(["alentejo-4", "catalonia-2"])

        def stopper(mark, stand_id="alentejo-4", buoyancy=0.90, moisture=5.0):
            return Stopper(
                mark=mark,
                stand_id=stand_id,
                buoyancy=buoyancy,
                moisture=moisture,
                diameter_mm=24,
                length_mm=45,
            )

        if lot_tag(stopper("A1")) != "alentejo-4:A1":
            fail_correctness("lot_tag no longer matches stand:mark")

        empty = flotation_slips(shift, [])
        if empty != []:
            fail_correctness("empty stoppers must return []")

        tray = [
            stopper("A1", buoyancy=0.90),
            stopper("A2", buoyancy=0.70),
            stopper("C1", stand_id="catalonia-2", buoyancy=0.80),
            stopper("C2", stand_id="catalonia-2", buoyancy=0.70),
        ]
        slips = flotation_slips(shift, tray)
        if not isinstance(slips, list) or len(slips) != 4:
            fail_correctness("expected four slips, got %r" % (slips,))

        expected = [
            {"mark": "A1", "grade": "flor", "sink_limit": 8, "pass": True},
            {"mark": "A2", "grade": "flor", "sink_limit": 8, "pass": False},
            {"mark": "C1", "grade": "superior", "sink_limit": 12, "pass": True},
            {"mark": "C2", "grade": "superior", "sink_limit": 12, "pass": False},
        ]
        for i, (got, want) in enumerate(zip(slips, expected)):
            if not isinstance(got, dict):
                fail_correctness("slip %d is not a dict: %r" % (i, got))
            for key in ("mark", "grade", "sink_limit", "pass"):
                if key not in got:
                    fail_correctness("slip %d missing %s" % (i, key))
                if got[key] != want[key]:
                    fail_correctness(
                        "slip %d %s: got %r want %r" % (i, key, got[key], want[key])
                    )

        try:
            flotation_slips(shift, [stopper("X", stand_id="missing-stand")])
        except Exception:
            pass
        else:
            fail_correctness("unknown stand should not produce a silent slip")
    except SystemExit:
        raise
    except Exception:
        fail_correctness(traceback.format_exc())
    finally:
        tmp.cleanup()


def measure():
    import corkmill.forest as forest
    from corkmill.forest import bind_office, install_stand
    from corkmill.shift import PressShift
    from corkmill.slips import flotation_slips
    from corkmill.stopper import Stopper

    orig = forest.query_stand
    box = {"n": 0}

    def wrapped(stand_id):
        box["n"] += 1
        return orig(stand_id)

    forest.query_stand = wrapped

    tmp = tempfile.TemporaryDirectory()
    try:
        bind_office(os.path.join(tmp.name, "office"))
        install_stand(
            "alentejo-4",
            grade="flor",
            sink_limit=8,
            float_floor=0.82,
            moisture_cap=6.5,
            grain="tight",
        )
        install_stand(
            "catalonia-2",
            grade="superior",
            sink_limit=12,
            float_floor=0.74,
            moisture_cap=8.0,
            grain="open",
        )
        shift = PressShift(["alentejo-4", "catalonia-2"])
        tray = []
        for i in range(12):
            tray.append(
                Stopper(
                    mark="A%d" % i,
                    stand_id="alentejo-4",
                    buoyancy=0.90,
                    moisture=5.0,
                    diameter_mm=24,
                    length_mm=45,
                )
            )
            tray.append(
                Stopper(
                    mark="C%d" % i,
                    stand_id="catalonia-2",
                    buoyancy=0.80,
                    moisture=6.0,
                    diameter_mm=24,
                    length_mm=45,
                )
            )
        box["n"] = 0
        slips = flotation_slips(shift, tray)
        if not isinstance(slips, list) or len(slips) != 24:
            fail_correctness("workload returned %r" % (slips,))
        return box["n"]
    finally:
        forest.query_stand = orig
        tmp.cleanup()


def main():
    check_correctness()
    try:
        observed = measure()
    except SystemExit:
        raise
    except Exception:
        fail_correctness(traceback.format_exc())
    threshold = 3
    print("count=%d threshold=%d" % (observed, threshold))
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
