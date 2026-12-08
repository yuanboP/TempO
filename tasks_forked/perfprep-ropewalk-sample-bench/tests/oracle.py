#!/usr/bin/env python3
"""Grade a sample-bench patch."""

from __future__ import annotations

import sys
import traceback


def _fail_correctness(reason: str) -> None:
    print("FAIL(correctness)")
    sys.exit(0)


def functional_gate() -> None:
    from ropewalk.bench import Bench
    from ropewalk.coil import Coil
    from ropewalk.order import WorkOrder

    standing = Bench()
    standing.register_lay("hawser", "S:3/Z:2/S:3")
    if not standing.check_coil("hawser", Coil(["S3", "Z2", "S3"])):
        raise AssertionError("standing check lost")
    if standing.check_coil("hawser", Coil(["S3", "Z9", "S3"])):
        raise AssertionError("standing reject lost")

    order = WorkOrder("job", "S:2/Z:2")
    standing.adopt_order(order)
    if not standing.check_coil("job", Coil(["S2", "Z2"])):
        raise AssertionError("adopted order lost")

    bench = Bench()
    if bench.grade_coil(Coil(["S1"])) != {}:
        raise AssertionError("unmounted grade must be empty")

    bench.mount_samples({})
    if bench.grade_coil(Coil(["S1"])) != {}:
        raise AssertionError("empty mapping must grade empty")

    bench.mount_samples(
        {
            "tight": "S:3/Z:2/S:3",
            "loose": "S:1-5/Z:2/S:1-5",
            "other": "S:8/Z:8",
        }
    )
    hit = bench.grade_coil(Coil(["S3", "Z2", "S3"]))
    if set(hit) != {"tight", "loose", "other"}:
        raise AssertionError("grade keys mismatch: %r" % hit)
    if hit["tight"] is not True or hit["loose"] is not True or hit["other"] is not False:
        raise AssertionError("grade values mismatch: %r" % hit)

    miss = bench.grade_coil(Coil(["S3", "Z2"]))
    if any(miss.values()):
        raise AssertionError("wrong-length coil must miss every sample")

    bench.mount_samples({"only": "S:4/Z:4"})
    replaced = bench.grade_coil(Coil(["S4", "Z4"]))
    if replaced != {"only": True}:
        raise AssertionError("remount did not replace mapping: %r" % replaced)
    if bench.grade_coil(Coil(["S3", "Z2", "S3"])) != {"only": False}:
        raise AssertionError("remount still accepts old diagram")

    twin = Bench()
    twin.register_lay("ref", "S:2-4/Z:1-3")
    twin.mount_samples({"copy": "S:2-4/Z:1-3"})
    for seq, expect in (
        (["S2", "Z1"], True),
        (["S4", "Z3"], True),
        (["S2", "Z4"], False),
        (["S1", "Z1"], False),
    ):
        coil = Coil(seq)
        standing_ok = twin.check_coil("ref", coil)
        graded = twin.grade_coil(coil)
        if standing_ok != expect or graded != {"copy": expect}:
            raise AssertionError("acceptance drifted for %r" % seq)


def _patch_compile(counter):
    import sys as _sys

    import ropewalk.lay as lay_mod

    orig = lay_mod.compile_lay

    def wrapped(diagram):
        counter[0] += 1
        return orig(diagram)

    for module in list(_sys.modules.values()):
        if module is None:
            continue
        try:
            names = vars(module)
        except TypeError:
            continue
        for key, value in list(names.items()):
            if value is orig:
                try:
                    setattr(module, key, wrapped)
                except Exception:
                    pass
    return orig


def measure() -> int:
    from ropewalk.bench import Bench
    from ropewalk.coil import Coil

    counter = [0]
    _patch_compile(counter)

    samples = {
        "a": "S:1/Z:2/S:1",
        "b": "S:2/Z:2/S:2",
        "c": "S:3/Z:2/S:3",
        "d": "S:4/Z:2/S:4",
        "e": "S:5/Z:2/S:5",
    }
    bench = Bench()
    bench.mount_samples(samples)
    coils = [
        Coil(["S1", "Z2", "S1"]),
        Coil(["S2", "Z2", "S2"]),
        Coil(["S3", "Z2", "S3"]),
        Coil(["S4", "Z2", "S4"]),
        Coil(["S5", "Z2", "S5"]),
        Coil(["S3", "Z9", "S3"]),
        Coil(["S2", "Z2"]),
        Coil(["S5", "Z2", "S5"]),
    ]
    for coil in coils:
        bench.grade_coil(coil)
    return counter[0]


THRESHOLD = 12


def main() -> None:
    try:
        functional_gate()
    except Exception:
        traceback.print_exc()
        _fail_correctness("functional")

    try:
        count = measure()
    except Exception:
        traceback.print_exc()
        _fail_correctness("measure")

    print("count=%d threshold=%d" % (count, THRESHOLD))
    if count > THRESHOLD:
        print("FAIL(regressed)")
    else:
        print("PASS(efficient)")


if __name__ == "__main__":
    main()
