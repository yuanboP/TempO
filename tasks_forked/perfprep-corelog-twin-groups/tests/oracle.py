"""Grades an implementation of ``stratum.dedupe.twin_groups``.

Run with ``python3 oracle.py`` from the repository root.
"""

import subprocess
import sys

THRESHOLD = 8

WORKLOAD_SRC = '''
from stratum.model import Core

OXIDES = ("Al2O3", "CaO", "Fe2O3", "K2O", "MgO")
BASE = {"Al2O3": 200.0, "CaO": 100.0, "Fe2O3": 60.0, "K2O": 40.0, "MgO": 30.0}


def rock(kind):
    readings = dict(BASE)
    readings["SiO2"] = 500.0 + 3.0 * kind
    readings[OXIDES[kind % 5]] = readings[OXIDES[kind % 5]] + 1.0 * (kind % 7)
    return readings


def workload(kinds=200, copies=2, blanks=6):
    cores = []
    n = 0
    for copy in range(copies):
        for kind in range(kinds):
            slot = (kind * 7 + copy * 3) % kinds
            cores.append(
                Core(
                    core_id="C%05d" % n,
                    borehole="BH-%d" % (n % 4),
                    depth_m=float(n),
                    readings=rock(slot),
                )
            )
            n += 1
    for i in range(blanks):
        cores.append(
            Core(core_id="Z%05d" % i, borehole="BH-9", depth_m=float(n), readings={})
        )
        n += 1
    return cores
'''

GATE_SRC = WORKLOAD_SRC + '''
import sys

from stratum import dedupe, profiles
from stratum.model import Core


def ids(groups):
    return [[c.core_id for c in g] for g in groups]


def expected(cores):
    index = profiles.profile_index(cores)
    buckets = {}
    order = []
    for core in cores:
        p = index[core.core_id]
        if not p:
            continue
        if p not in buckets:
            buckets[p] = []
            order.append(p)
        buckets[p].append(core)
    groups = [
        sorted(buckets[p], key=lambda c: (c.depth_m, c.core_id))
        for p in order
        if len(buckets[p]) > 1
    ]
    groups.sort(key=lambda g: (g[0].depth_m, g[0].core_id))
    return ids(groups)


def check(name, got, want):
    if got != want:
        print("gate %s: got %r want %r" % (name, got, want))
        sys.exit(1)


fn = getattr(dedupe, "twin_groups", None)
if fn is None:
    print("gate missing: stratum.dedupe.twin_groups is not defined")
    sys.exit(1)

check("empty", ids(fn([])), [])

sand = {"SiO2": 820.0, "Al2O3": 90.0, "K2O": 40.0, "Fe2O3": 50.0}
lime = {"CaO": 900.0, "MgO": 60.0, "SiO2": 40.0}
shale = {"SiO2": 480.0, "Al2O3": 300.0, "Fe2O3": 120.0, "K2O": 100.0}


def c(cid, readings, depth):
    return Core(core_id=cid, borehole="BH-1", depth_m=depth, readings=dict(readings))


tray = [
    c("A", sand, 1.0),
    c("B", lime, 2.0),
    c("C", {k: v * 4 for k, v in sand.items()}, 3.0),
    c("D", shale, 4.0),
    c("E", {}, 5.0),
    c("F", {}, 6.0),
    c("G", {k: v * 2 for k, v in lime.items()}, 7.0),
]
check("groups", ids(fn(tray)), [["A", "C"], ["B", "G"]])
check("singletons_dropped", ids(fn([c("A", sand, 1.0), c("B", lime, 2.0)])), [])
check(
    "order",
    ids(fn([c("Q", lime, 9.0), c("R", sand, 1.0), c("S", sand, 2.0), c("T", lime, 3.0)])),
    [["R", "S"], ["T", "Q"]],
)
check("blanks_only", ids(fn([c("A", {}, 1.0), c("B", {}, 2.0)])), [])
check("iterator_input", ids(fn(iter(tray))), [["A", "C"], ["B", "G"]])

big = workload()
check("workload", ids(fn(big)), expected(big))
print("gate ok")
'''

MEASURE_SRC = WORKLOAD_SRC + '''
import stratum.bench as bench
from stratum import dedupe

calls = [0]
_real = bench.run_panel


def counted(cores):
    calls[0] += 1
    return _real(cores)


bench.run_panel = counted

dedupe.twin_groups(workload())

bench.run_panel = _real
print("COUNT %d" % calls[0])
'''


def run(source):
    return subprocess.run(
        [sys.executable, "-c", source],
        capture_output=True,
        text=True,
        cwd=".",
    )


def main():
    gate = run(GATE_SRC)
    if gate.returncode != 0 or "gate ok" not in gate.stdout:
        detail = (gate.stdout + gate.stderr).strip().splitlines()
        print("correctness: " + (detail[-1] if detail else "twin_groups did not run"))
        print("FAIL(correctness)")
        return

    measured = run(MEASURE_SRC)
    count = None
    for line in measured.stdout.splitlines():
        if line.startswith("COUNT "):
            count = int(line.split()[1])
    if count is None:
        detail = (measured.stdout + measured.stderr).strip().splitlines()
        print("correctness: " + (detail[-1] if detail else "measurement did not run"))
        print("FAIL(correctness)")
        return

    print("panel runs on first use: %d (threshold: <= %d)" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
