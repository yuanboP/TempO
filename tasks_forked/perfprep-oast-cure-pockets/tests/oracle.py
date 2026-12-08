#!/usr/bin/env python3
import sys
import traceback


def fail_correctness(msg=""):
    if msg:
        print(msg)
    print("FAIL(correctness)")
    sys.exit(1)


def main():
    try:
        from oasting.kiln import Kiln, bound_floors, unbind
        from oasting.samples import cure_pockets, dry_sample
        from oasting.types import Pocket, Reading
        from oasting.varieties import target_moisture
    except Exception:
        traceback.print_exc()
        fail_correctness("import failed")

    def expected_reading(pocket):
        kiln = Kiln("probe")
        kiln.kindle()
        return kiln.draw(pocket)

    def same_reading(got, want):
        return (
            isinstance(got, Reading)
            and got.label == want.label
            and got.variety == want.variety
            and got.moisture == want.moisture
            and got.dry_kg == want.dry_kg
        )

    try:
        empty = cure_pockets([], "func-empty")
        if empty != []:
            fail_correctness("empty sequence must yield an empty list")

        one = Pocket("L1", "Fuggle", 18.0, 0.79)
        got_one = cure_pockets([one], "func-one")
        if len(got_one) != 1 or not same_reading(got_one[0], expected_reading(one)):
            fail_correctness("single pocket reading mismatch")

        batch = [
            Pocket("K1", "Goldings", 20.0, 0.80),
            Pocket("K2", "Challenger", 19.0, 0.77),
            Pocket("K3", "Saaz", 15.5, 0.74),
            Pocket("K4", "Goldings", 21.0, 0.08),
        ]
        got_batch = cure_pockets(batch, "func-batch")
        if [r.label for r in got_batch] != ["K1", "K2", "K3", "K4"]:
            fail_correctness("order of readings must follow the pockets")
        for pocket, reading in zip(batch, got_batch):
            want = expected_reading(pocket)
            if not same_reading(reading, want):
                fail_correctness("reading mismatch for %s" % pocket.label)

        iso = Pocket("S1", "Hallertau", 1.4, 0.76)
        sample = dry_sample(iso, "func-iso")
        via_cure = cure_pockets([iso], "func-iso-2")
        if not same_reading(via_cure[0], sample):
            fail_correctness("cure_pockets must agree with dry_sample on a pocket")

        target = target_moisture("Target")
        high = Pocket("T1", "Target", 12.0, 0.85)
        if cure_pockets([high], "func-target")[0].moisture != target:
            fail_correctness("moisture must settle to the variety target")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness("exception during functional gate")

    import oasting.kiln as kilnmod

    observed = {"n": 0}
    original = kilnmod.Kiln.kindle

    def wrapped(self, *args, **kwargs):
        observed["n"] += 1
        return original(self, *args, **kwargs)

    kilnmod.Kiln.kindle = wrapped

    workload = [
        Pocket("W%02d" % i, "Cascade", 14.0 + (i % 5), 0.80)
        for i in range(24)
    ]
    try:
        result = cure_pockets(workload, "oracle-workload-floor")
        if len(result) != 24:
            fail_correctness("workload returned %s readings" % len(result))
        if [r.label for r in result] != [p.label for p in workload]:
            fail_correctness("workload order mismatch")
    except Exception:
        traceback.print_exc()
        fail_correctness("exception during workload")

    count = observed["n"]
    threshold = 4
    print("kindle count=%s threshold=%s" % (count, threshold))
    if count <= threshold:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


if __name__ == "__main__":
    main()
