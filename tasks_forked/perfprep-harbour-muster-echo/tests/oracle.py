import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from lockbook.chamber import ChamberLog
from lockbook.marks import stamp_pool
from lockbook.passage import Passage
from lockbook.sample import day_log
import lockbook.marks as marks


def fail_correctness(msg):
    print("FAIL(correctness)")
    sys.exit(1)


def close(a, b):
    return abs(a - b) < 1e-9


def check_functional():
    try:
        from lockbook.muster import Muster
    except Exception:
        fail_correctness("import")

    log = day_log()
    try:
        muster = log.muster("pool")
    except Exception:
        fail_correctness("muster")

    if not hasattr(muster, "echo"):
        fail_correctness("missing echo")

    try:
        empty = ChamberLog().muster("pool")
        if empty.echo("draught", "total") != []:
            fail_correctness("empty")
        try:
            empty.echo("draught", "median")
            fail_correctness("empty-op")
        except ValueError:
            pass
    except Exception:
        fail_correctness("empty-path")

    try:
        got = muster.echo("cargo_t", "total")
    except Exception:
        fail_correctness("echo-total")

    if not isinstance(got, list) or len(got) != len(muster):
        fail_correctness("alignment")

    ref = log.echo("pool", "cargo_t", "total")
    for a, b in zip(got, ref):
        if not close(a, b):
            fail_correctness("total-mismatch")

    try:
        peaks = muster.echo("wait_min", "peak")
    except Exception:
        fail_correctness("echo-peak")

    ref_peaks = log.echo("pool", "wait_min", "peak")
    for a, b in zip(peaks, ref_peaks):
        if not close(a, b):
            fail_correctness("peak-mismatch")

    if not close(got[0], got[1]) or not close(got[0], got[7]):
        fail_correctness("alias-membership")

    if close(got[0], got[2]):
        fail_correctness("distinct-pools")

    try:
        muster.echo("width", "total")
        fail_correctness("missing-field")
    except KeyError:
        pass
    except Exception:
        fail_correctness("field-exc")

    try:
        muster.echo("draught", "median")
        fail_correctness("missing-op")
    except ValueError:
        pass
    except Exception:
        fail_correctness("op-exc")

    flags = log.muster("flag")
    try:
        echoed = flags.echo("cargo_t", "total")
    except Exception:
        fail_correctness("flag-echo")
    ref_flags = log.echo("flag", "cargo_t", "total")
    for a, b in zip(echoed, ref_flags):
        if not close(a, b):
            fail_correctness("flag-mismatch")


def workload_muster():
    raw_pools = [
        "North Basin",
        " north basin ",
        "NORTH BASIN",
        "East Cut",
        "east cut",
        " EAST  CUT ",
        "Weir Arm",
        "weir arm",
        "South Reach",
        "south   reach",
    ]
    flags = ["NL", "BE", "DE", "FR"]
    log = ChamberLog()
    for i in range(480):
        log.add(
            Passage(
                vessel="V%d" % i,
                pool=raw_pools[i % len(raw_pools)],
                flag=flags[i % len(flags)],
                draught=1.0 + (i % 7) * 0.25,
                wait_min=i % 40,
                cargo_t=10.0 + (i % 11),
            )
        )
    return log.muster("pool")


def main():
    check_functional()

    muster = workload_muster()
    hits = {"n": 0}
    original = marks.stamp_pool

    def wrapped(name):
        hits["n"] += 1
        return original(name)

    marks.stamp_pool = wrapped
    try:
        painted = muster.echo("draught", "total")
    except Exception:
        marks.stamp_pool = original
        fail_correctness("workload")
    marks.stamp_pool = original

    if not isinstance(painted, list) or len(painted) != len(muster):
        fail_correctness("workload-shape")

    threshold = 40
    observed = hits["n"]
    print("count=%d threshold=%d" % (observed, threshold))
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
